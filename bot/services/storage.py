"""Хранилище альбомов и фотографий полностью внутри приватного Telegram-канала.

Без VPS-диска и без внешних БД:
1. Фотографии и альбомы (включая оригиналы без сжатия) сохраняются в приватном
   Telegram-канале через file_id без скачивания на диск.
2. Метаданные публикаций (код, msg_ids, постоянные file_id для веб-галереи,
   владелец, дата, подпись) хранятся в закреплённом JSON-файле `photobot_index.json`
   в том же канале и обновляются на месте (`edit_message_media`).
3. Веб-галерея получает постоянные `file_id` из индекса и проксирует оригиналы
   напрямую с CDN Telegram без раскрытия `BOT_TOKEN`.
"""

from __future__ import annotations

import asyncio
import io
import json
import logging
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Literal

from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.types import BufferedInputFile, InputMediaDocument, InputMediaPhoto

from bot.links import encode_publication_code

logger = logging.getLogger(__name__)

INDEX_FILENAME = "photobot_index.json"
INDEX_CAPTION = (
    "🗂 Служебный индекс Telegram-фотобота.\n"
    "Не удаляйте и не открепляйте это сообщение."
)


class StorageError(RuntimeError):
    """Ошибка работы с каналом-хранилищем Telegram."""


class PublicationLimitError(StorageError):
    """Превышен лимит публикаций для пользователя."""


@dataclass(slots=True)
class MediaItem:
    """Один элемент (фотография) внутри публикации."""

    file_id: str
    file_unique_id: str = ""
    is_document: bool = False
    mime_type: str = "image/jpeg"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> MediaItem:
        return cls(
            file_id=str(data["file_id"]),
            file_unique_id=str(data.get("file_unique_id", "")),
            is_document=bool(data.get("is_document", False)),
            mime_type=str(data.get("mime_type", "image/jpeg")),
        )


@dataclass(slots=True)
class PublicationRecord:
    """Метаданные одной публикации (фото или альбома) в индексе."""

    code: str
    msg_ids: list[int]
    owner_id: int
    kind: Literal["photo", "album"]
    count: int
    caption: str
    created_at: str
    items: list[MediaItem] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "msg_ids": self.msg_ids,
            "owner_id": self.owner_id,
            "kind": self.kind,
            "count": self.count,
            "caption": self.caption,
            "created_at": self.created_at,
            "items": [item.to_dict() for item in self.items],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PublicationRecord:
        raw_items = data.get("items", [])
        items = [MediaItem.from_dict(x) for x in raw_items if isinstance(x, dict) and "file_id" in x]
        return cls(
            code=str(data["code"]),
            msg_ids=[int(x) for x in data["msg_ids"]],
            owner_id=int(data["owner_id"]),
            kind="album" if data.get("kind") == "album" else "photo",
            count=int(data.get("count", len(data["msg_ids"]))),
            caption=str(data.get("caption", "")),
            created_at=str(data.get("created_at", "")),
            items=items,
        )


def _deduplicate_items(items: list[MediaItem]) -> list[MediaItem]:
    """Удаляет дубликаты фото внутри одного альбома, сохраняя исходный порядок."""
    seen: set[str] = set()
    unique: list[MediaItem] = []
    for item in items:
        key = item.file_unique_id or item.file_id
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)
    return unique


class TelegramChannelStorage:
    """Управляет публикациями и JSON-индексом внутри приватного канала Telegram."""

    def __init__(
        self,
        channel_id: int,
        link_secret: bytes,
        max_publications_per_user: int = 50,
    ) -> None:
        self.channel_id = channel_id
        self.link_secret = link_secret
        self.max_publications_per_user = max_publications_per_user

        self._lock = asyncio.Lock()
        self._loaded = False
        self._pinned_message_id: int | None = None
        self._users: dict[str, list[PublicationRecord]] = {}
        self._by_code: dict[str, PublicationRecord] = {}

    async def ensure_loaded(self, bot: Bot, force_reload: bool = False) -> None:
        """Загружает JSON-индекс из закреплённого сообщения канала-хранилища."""
        async with self._lock:
            if self._loaded and not force_reload:
                return
            await self._load_index_unlocked(bot)

    async def _load_index_unlocked(self, bot: Bot) -> None:
        try:
            chat = await bot.get_chat(self.channel_id)
        except (TelegramBadRequest, TelegramForbiddenError) as exc:
            raise StorageError(
                "Нет доступа к каналу-хранилищу. Убедитесь, что бот добавлен в приватный канал "
                "как администратор с правами на публикацию, редактирование, удаление и закрепление сообщений."
            ) from exc

        pinned = chat.pinned_message
        if pinned and pinned.document and pinned.document.file_name == INDEX_FILENAME:
            self._pinned_message_id = pinned.message_id
            buffer = io.BytesIO()
            await bot.download(pinned.document, destination=buffer)
            self._deserialize_index(buffer.getvalue())
            logger.info(
                "Индекс загружен из канала %s (pinned msg_id=%s, публикаций=%s)",
                self.channel_id,
                self._pinned_message_id,
                len(self._by_code),
            )
        else:
            self._pinned_message_id = None
            self._users = {}
            self._by_code = {}
            logger.info("Закреплённый индекс в канале %s не найден, создан новый.", self.channel_id)

        self._loaded = True

    def _deserialize_index(self, raw_bytes: bytes) -> None:
        self._users = {}
        self._by_code = {}
        if not raw_bytes:
            return
        try:
            payload = json.loads(raw_bytes.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            logger.warning("Повреждённый JSON индекса в канале, инициализируется пустой индекс.")
            return

        users_raw = payload.get("users", {})
        for uid, items in users_raw.items():
            if not isinstance(items, list):
                continue
            parsed = [PublicationRecord.from_dict(item) for item in items]
            self._users[str(uid)] = parsed
            for rec in parsed:
                self._by_code[rec.code] = rec

    def _serialize_index(self) -> bytes:
        payload = {
            "version": 2,
            "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "users": {
                uid: [rec.to_dict() for rec in records]
                for uid, records in self._users.items()
                if records
            },
        }
        return json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

    async def _persist_index_unlocked(self, bot: Bot) -> None:
        data = self._serialize_index()
        input_file = BufferedInputFile(data, filename=INDEX_FILENAME)

        if self._pinned_message_id is not None:
            try:
                await bot.edit_message_media(
                    chat_id=self.channel_id,
                    message_id=self._pinned_message_id,
                    media=InputMediaDocument(media=input_file, caption=INDEX_CAPTION),
                )
                return
            except TelegramBadRequest as exc:
                if "message is not modified" in str(exc).lower():
                    return
                logger.warning("Не удалось обновить закреплённый индекс in-place: %s", exc)

        sent = await bot.send_document(
            chat_id=self.channel_id,
            document=BufferedInputFile(data, filename=INDEX_FILENAME),
            caption=INDEX_CAPTION,
            disable_notification=True,
        )
        self._pinned_message_id = sent.message_id
        try:
            await bot.pin_chat_message(
                chat_id=self.channel_id,
                message_id=sent.message_id,
                disable_notification=True,
            )
        except TelegramBadRequest as exc:
            logger.warning("Не удалось закрепить индекс в канале (проверьте права бота): %s", exc)

    async def publish_media(
        self,
        bot: Bot,
        user_id: int,
        items: list[MediaItem],
        caption: str = "",
    ) -> PublicationRecord:
        """Сохраняет 1 фото или альбом (до 10 фото, в т.ч. оригиналы без сжатия) в канал."""
        unique_items = _deduplicate_items(items)[:10]
        if not unique_items:
            raise ValueError("Нет фотографий для публикации")

        await self.ensure_loaded(bot)

        async with self._lock:
            existing = self._users.get(str(user_id), [])
            if (
                self.max_publications_per_user > 0
                and len(existing) >= self.max_publications_per_user
            ):
                raise PublicationLimitError(
                    f"Достигнут лимит публикаций ({self.max_publications_per_user}). "
                    "Удалите одну из старых публикаций в разделе «🖼 Мои публикации»."
                )

        clean_caption = caption.strip() or None
        saved_items: list[MediaItem] = []

        try:
            if len(unique_items) == 1:
                one = unique_items[0]
                if one.is_document:
                    sent = await bot.send_document(
                        chat_id=self.channel_id,
                        document=one.file_id,
                        caption=clean_caption,
                        disable_notification=True,
                    )
                    stored_fid = sent.document.file_id if getattr(sent, "document", None) else one.file_id
                else:
                    sent = await bot.send_photo(
                        chat_id=self.channel_id,
                        photo=one.file_id,
                        caption=clean_caption,
                        disable_notification=True,
                    )
                    stored_fid = sent.photo[-1].file_id if getattr(sent, "photo", None) else one.file_id
                msg_ids = [sent.message_id]
                saved_items.append(
                    MediaItem(
                        file_id=stored_fid,
                        file_unique_id=one.file_unique_id,
                        is_document=one.is_document,
                        mime_type=one.mime_type,
                    )
                )
                kind: Literal["photo", "album"] = "photo"
            else:
                # Telegram send_media_group не разрешает смешивать Photo и Document в одной группе
                all_docs = all(item.is_document for item in unique_items)
                all_photos = all(not item.is_document for item in unique_items)

                if all_docs:
                    media = [
                        InputMediaDocument(
                            media=item.file_id,
                            caption=clean_caption if idx == 0 else None,
                        )
                        for idx, item in enumerate(unique_items)
                    ]
                    sent_messages = await bot.send_media_group(
                        chat_id=self.channel_id,
                        media=media,
                        disable_notification=True,
                    )
                elif all_photos:
                    media = [
                        InputMediaPhoto(
                            media=item.file_id,
                            caption=clean_caption if idx == 0 else None,
                        )
                        for idx, item in enumerate(unique_items)
                    ]
                    sent_messages = await bot.send_media_group(
                        chat_id=self.channel_id,
                        media=media,
                        disable_notification=True,
                    )
                else:
                    # Смешанный альбом: отправляем по порядку, сохраняя единый альбом в индексе
                    sent_messages = []
                    for idx, item in enumerate(unique_items):
                        item_cap = clean_caption if idx == 0 else None
                        if item.is_document:
                            m = await bot.send_document(
                                chat_id=self.channel_id,
                                document=item.file_id,
                                caption=item_cap,
                                disable_notification=True,
                            )
                        else:
                            m = await bot.send_photo(
                                chat_id=self.channel_id,
                                photo=item.file_id,
                                caption=item_cap,
                                disable_notification=True,
                            )
                        sent_messages.append(m)

                msg_ids = [m.message_id for m in sent_messages]
                for orig, sent_msg in zip(unique_items, sent_messages):
                    if orig.is_document and getattr(sent_msg, "document", None):
                        stored_fid = sent_msg.document.file_id
                    elif not orig.is_document and getattr(sent_msg, "photo", None):
                        stored_fid = sent_msg.photo[-1].file_id
                    else:
                        stored_fid = orig.file_id
                    saved_items.append(
                        MediaItem(
                            file_id=stored_fid,
                            file_unique_id=orig.file_unique_id,
                            is_document=orig.is_document,
                            mime_type=orig.mime_type,
                        )
                    )
                kind = "album"
        except (TelegramBadRequest, TelegramForbiddenError) as exc:
            raise StorageError(
                "Не удалось сохранить фотографию в канале-хранилище. "
                "Проверьте права администратора бота в канале."
            ) from exc

        code = encode_publication_code(msg_ids, self.link_secret)
        preview_caption = (clean_caption or "")[:200]
        record = PublicationRecord(
            code=code,
            msg_ids=msg_ids,
            owner_id=user_id,
            kind=kind,
            count=len(saved_items),
            caption=preview_caption,
            created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            items=saved_items,
        )

        async with self._lock:
            user_records = self._users.setdefault(str(user_id), [])
            user_records.insert(0, record)
            self._by_code[record.code] = record
            await self._persist_index_unlocked(bot)

        return record

    async def publish_photos(
        self,
        bot: Bot,
        user_id: int,
        file_ids: list[str],
        caption: str = "",
    ) -> PublicationRecord:
        """Обратная совместимость: публикация списка file_id фотографий."""
        items = [MediaItem(file_id=fid, file_unique_id=fid) for fid in file_ids]
        return await self.publish_media(bot=bot, user_id=user_id, items=items, caption=caption)

    async def get_publication_by_code(self, bot: Bot, code: str) -> PublicationRecord | None:
        """Возвращает публикацию по её коду (используется веб-галереей и просмотром)."""
        await self.ensure_loaded(bot)
        async with self._lock:
            rec = self._by_code.get(code)
        if rec is None:
            # На случай если индекс обновился другим инстансом
            await self.ensure_loaded(bot, force_reload=True)
            async with self._lock:
                rec = self._by_code.get(code)
        return rec

    async def list_user_publications(self, bot: Bot, user_id: int) -> list[PublicationRecord]:
        """Возвращает список публикаций пользователя (от новых к старым)."""
        await self.ensure_loaded(bot)
        async with self._lock:
            return list(self._users.get(str(user_id), []))

    async def get_user_publication(
        self, bot: Bot, user_id: int, code: str
    ) -> PublicationRecord | None:
        """Находит конкретную публикацию, принадлежащую указанному пользователю."""
        await self.ensure_loaded(bot)
        async with self._lock:
            for rec in self._users.get(str(user_id), []):
                if rec.code == code:
                    return rec
        return None

    async def delete_user_publication(self, bot: Bot, user_id: int, code: str) -> bool:
        """Удаляет публикацию из канала-хранилища и из индекса (только для владельца)."""
        await self.ensure_loaded(bot)
        async with self._lock:
            records = self._users.get(str(user_id), [])
            target: PublicationRecord | None = None
            for rec in records:
                if rec.code == code:
                    target = rec
                    break
            if target is None:
                return False

            try:
                if len(target.msg_ids) == 1:
                    await bot.delete_message(
                        chat_id=self.channel_id,
                        message_id=target.msg_ids[0],
                    )
                else:
                    await bot.delete_messages(
                        chat_id=self.channel_id,
                        message_ids=target.msg_ids,
                    )
            except TelegramBadRequest as exc:
                logger.info("Сообщение публикации %s уже отсутствует в канале: %s", code, exc)

            self._users[str(user_id)] = [rec for rec in records if rec.code != code]
            self._by_code.pop(code, None)
            await self._persist_index_unlocked(bot)
            return True

    async def copy_publication_to_chat(
        self,
        bot: Bot,
        target_chat_id: int,
        message_ids: tuple[int, ...] | list[int],
        reply_markup: Any = None,
    ) -> bool:
        """Отправляет сохранённую публикацию пользователю напрямую из канала-хранилища."""
        ids = list(message_ids)
        try:
            if len(ids) == 1:
                await bot.copy_message(
                    chat_id=target_chat_id,
                    from_chat_id=self.channel_id,
                    message_id=ids[0],
                    reply_markup=reply_markup,
                )
            else:
                await bot.copy_messages(
                    chat_id=target_chat_id,
                    from_chat_id=self.channel_id,
                    message_ids=ids,
                )
            return True
        except TelegramBadRequest as exc:
            logger.info("Публикация (ids=%s) недоступна в канале: %s", ids, exc)
            return False
