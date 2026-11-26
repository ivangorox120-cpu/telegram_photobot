"""Хранилище публикаций полностью внутри приватного Telegram-канала.

Никаких внешних баз данных, локальных дисков и файловых хранилищ:
1. Сами фотографии и альбомы отправляются в приватный канал-хранилище через Telegram file_id
   (без скачивания изображений на сервер).
2. Реестр публикаций пользователей («Мои публикации», проверка владельца, лимиты) и
   временные черновики (для serverless-устойчивости) хранятся в одном маленьком JSON-файле
   `photobot_index.json`, закреплённом в том же приватном канале.
3. При просмотре по ссылке бот копирует сообщение(я) напрямую из канала-хранилища через
   `copy_message` / `copy_messages`.
"""

from __future__ import annotations

import asyncio
import io
import json
import logging
from dataclasses import asdict, dataclass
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
DRAFT_TTL_SECONDS = 3600  # 1 час


class StorageError(RuntimeError):
    """Ошибка работы с каналом-хранилищем Telegram."""


class PublicationLimitError(StorageError):
    """Превышен лимит публикаций для пользователя."""


@dataclass(slots=True)
class PublicationRecord:
    """Метаданные одной публикации в индексе."""

    code: str
    msg_ids: list[int]
    owner_id: int
    kind: Literal["photo", "album"]
    count: int
    caption: str
    created_at: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PublicationRecord:
        return cls(
            code=str(data["code"]),
            msg_ids=[int(x) for x in data["msg_ids"]],
            owner_id=int(data["owner_id"]),
            kind="album" if data.get("kind") == "album" else "photo",
            count=int(data.get("count", len(data["msg_ids"]))),
            caption=str(data.get("caption", "")),
            created_at=str(data.get("created_at", "")),
        )


@dataclass(slots=True)
class PendingDraft:
    """Черновик публикации (пока пользователь добавляет подпись).

    Хранится в индексе канала, чтобы многошаговый сценарий работал даже на
    stateless serverless-платформах (например, Vercel) без потери состояния.
    """

    file_ids: list[str]
    caption: str
    awaiting_caption: bool
    updated_at: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PendingDraft:
        return cls(
            file_ids=[str(x) for x in data.get("file_ids", [])],
            caption=str(data.get("caption", "")),
            awaiting_caption=bool(data.get("awaiting_caption", False)),
            updated_at=float(data.get("updated_at", 0.0)),
        )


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
        self._drafts: dict[str, PendingDraft] = {}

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
            raw_bytes = buffer.getvalue()
            self._deserialize_index(raw_bytes)
            logger.info(
                "Индекс загружен из канала %s (pinned msg_id=%s)",
                self.channel_id,
                self._pinned_message_id,
            )
        else:
            self._pinned_message_id = None
            self._users = {}
            self._drafts = {}
            logger.info("Закреплённый индекс в канале %s не найден, создан новый.", self.channel_id)

        self._loaded = True

    def _deserialize_index(self, raw_bytes: bytes) -> None:
        if not raw_bytes:
            self._users = {}
            self._drafts = {}
            return
        try:
            payload = json.loads(raw_bytes.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            logger.warning("Повреждённый JSON индекса в канале, инициализируется пустой индекс.")
            self._users = {}
            self._drafts = {}
            return

        users_raw = payload.get("users", {})
        self._users = {
            str(uid): [PublicationRecord.from_dict(item) for item in items]
            for uid, items in users_raw.items()
            if isinstance(items, list)
        }

        now_ts = datetime.now(timezone.utc).timestamp()
        drafts_raw = payload.get("drafts", {})
        self._drafts = {}
        for uid, draft_data in drafts_raw.items():
            if not isinstance(draft_data, dict):
                continue
            draft = PendingDraft.from_dict(draft_data)
            if now_ts - draft.updated_at <= DRAFT_TTL_SECONDS and draft.file_ids:
                self._drafts[str(uid)] = draft

    def _serialize_index(self) -> bytes:
        now_ts = datetime.now(timezone.utc).timestamp()
        active_drafts = {
            uid: draft.to_dict()
            for uid, draft in self._drafts.items()
            if now_ts - draft.updated_at <= DRAFT_TTL_SECONDS and draft.file_ids
        }
        payload = {
            "version": 1,
            "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "users": {
                uid: [rec.to_dict() for rec in records]
                for uid, records in self._users.items()
                if records
            },
            "drafts": active_drafts,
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
                # Если сообщение не изменилось — всё ок; иначе пересоздадим закреплённый индекс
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

    # --- Работа с черновиками (для надёжного многошагового диалога) ---

    async def save_draft(
        self,
        bot: Bot,
        user_id: int,
        file_ids: list[str],
        caption: str = "",
        awaiting_caption: bool = False,
    ) -> PendingDraft:
        await self.ensure_loaded(bot)
        draft = PendingDraft(
            file_ids=list(file_ids),
            caption=caption,
            awaiting_caption=awaiting_caption,
            updated_at=datetime.now(timezone.utc).timestamp(),
        )
        async with self._lock:
            self._drafts[str(user_id)] = draft
            await self._persist_index_unlocked(bot)
        return draft

    async def get_draft(self, bot: Bot, user_id: int) -> PendingDraft | None:
        await self.ensure_loaded(bot)
        async with self._lock:
            draft = self._drafts.get(str(user_id))
            if not draft:
                return None
            if datetime.now(timezone.utc).timestamp() - draft.updated_at > DRAFT_TTL_SECONDS:
                self._drafts.pop(str(user_id), None)
                return None
            return draft

    async def clear_draft(self, bot: Bot, user_id: int) -> None:
        await self.ensure_loaded(bot)
        async with self._lock:
            if str(user_id) in self._drafts:
                self._drafts.pop(str(user_id), None)
                await self._persist_index_unlocked(bot)

    # --- Публикация, получение и удаление фотографий ---

    async def publish_photos(
        self,
        bot: Bot,
        user_id: int,
        file_ids: list[str],
        caption: str = "",
    ) -> PublicationRecord:
        """Сохраняет фото (или альбом) в канал-хранилище и регистрирует публикацию."""
        if not file_ids:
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

        try:
            if len(file_ids) == 1:
                sent = await bot.send_photo(
                    chat_id=self.channel_id,
                    photo=file_ids[0],
                    caption=clean_caption,
                    disable_notification=True,
                )
                msg_ids = [sent.message_id]
                kind: Literal["photo", "album"] = "photo"
            else:
                media = [
                    InputMediaPhoto(
                        media=fid,
                        caption=clean_caption if idx == 0 else None,
                    )
                    for idx, fid in enumerate(file_ids[:10])
                ]
                sent_messages = await bot.send_media_group(
                    chat_id=self.channel_id,
                    media=media,
                    disable_notification=True,
                )
                msg_ids = [m.message_id for m in sent_messages]
                kind = "album"
        except (TelegramBadRequest, TelegramForbiddenError) as exc:
            raise StorageError(
                "Не удалось сохранить фотографию в канале-хранилище. "
                "Проверьте права администратора бота в канале."
            ) from exc

        code = encode_publication_code(msg_ids, self.link_secret)
        preview_caption = (clean_caption or "")[:120]
        record = PublicationRecord(
            code=code,
            msg_ids=msg_ids,
            owner_id=user_id,
            kind=kind,
            count=len(msg_ids),
            caption=preview_caption,
            created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        )

        async with self._lock:
            user_records = self._users.setdefault(str(user_id), [])
            user_records.insert(0, record)  # Новые публикации сверху
            self._drafts.pop(str(user_id), None)
            await self._persist_index_unlocked(bot)

        return record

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

            # Удаляем сами сообщения с фото в канале-хранилище, чтобы старые ссылки перестали работать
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
                # Если сообщение уже удалено вручную в канале, всё равно очищаем индекс
                logger.info("Сообщение публикации %s уже отсутствует в канале: %s", code, exc)

            self._users[str(user_id)] = [rec for rec in records if rec.code != code]
            await self._persist_index_unlocked(bot)
            return True

    async def copy_publication_to_chat(
        self,
        bot: Bot,
        target_chat_id: int,
        message_ids: tuple[int, ...] | list[int],
        reply_markup: Any = None,
    ) -> bool:
        """Отправляет сохранённую публикацию пользователю напрямую из канала-хранилища.

        Возвращает True при успехе и False, если публикация удалена или не существует.
        """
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
