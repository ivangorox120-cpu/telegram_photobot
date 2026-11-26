"""Автотесты основных сценариев Telegram-фотобота.

Запуск:
    python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import asyncio
import os
import sys
import types
import unittest
from dataclasses import dataclass
from unittest.mock import patch

# Позволяет запускать unit-тесты логики даже без установленного aiogram
if "aiogram" not in sys.modules:
    try:
        import aiogram  # noqa: F401
    except ImportError:
        aiogram_mod = types.ModuleType("aiogram")
        exceptions_mod = types.ModuleType("aiogram.exceptions")
        types_mod = types.ModuleType("aiogram.types")

        class _BaseMiddleware:
            pass

        class _TelegramAPIError(Exception):
            pass

        class _TelegramBadRequest(_TelegramAPIError):
            pass

        class _TelegramForbiddenError(_TelegramAPIError):
            pass

        class _BufferedInputFile:
            def __init__(self, file: bytes, filename: str) -> None:
                self.data = file
                self.filename = filename

        class _InputMediaDocument:
            def __init__(self, media: _BufferedInputFile, caption: str | None = None) -> None:
                self.media = media
                self.caption = caption

        class _InputMediaPhoto:
            def __init__(self, media: str, caption: str | None = None) -> None:
                self.media = media
                self.caption = caption

        aiogram_mod.Bot = object
        aiogram_mod.BaseMiddleware = _BaseMiddleware
        exceptions_mod.TelegramAPIError = _TelegramAPIError
        exceptions_mod.TelegramBadRequest = _TelegramBadRequest
        exceptions_mod.TelegramForbiddenError = _TelegramForbiddenError
        types_mod.BufferedInputFile = _BufferedInputFile
        types_mod.InputMediaDocument = _InputMediaDocument
        types_mod.InputMediaPhoto = _InputMediaPhoto
        types_mod.Message = object
        types_mod.CallbackQuery = object
        types_mod.TelegramObject = object

        sys.modules["aiogram"] = aiogram_mod
        sys.modules["aiogram.exceptions"] = exceptions_mod
        sys.modules["aiogram.types"] = types_mod

from aiogram.exceptions import TelegramBadRequest

from bot.config import ConfigError, Settings
from bot.links import (
    MAX_START_PAYLOAD_LENGTH,
    build_deep_link,
    build_share_url,
    decode_publication_code,
    encode_publication_code,
)
from bot.middlewares.antispam import ThrottlingMiddleware
from bot.services.storage import INDEX_FILENAME, PublicationLimitError, TelegramChannelStorage
from bot.services.validator import validate_caption, validate_photo_message


@dataclass
class _FakePhotoSize:
    file_id: str
    file_size: int = 100_000


@dataclass
class _FakeDocument:
    file_name: str = ""
    mime_type: str = ""
    data: bytes = b""


class _FakeMessage:
    def __init__(
        self,
        *,
        message_id: int = 1,
        photo: list[_FakePhotoSize] | None = None,
        document: _FakeDocument | None = None,
        video: object | None = None,
        animation: object | None = None,
        sticker: object | None = None,
        voice: object | None = None,
        audio: object | None = None,
        caption: str | None = None,
    ) -> None:
        self.message_id = message_id
        self.photo = photo
        self.document = document
        self.video = video
        self.animation = animation
        self.sticker = sticker
        self.voice = voice
        self.audio = audio
        self.caption = caption


class _FakeChat:
    def __init__(self, pinned_message: _FakeMessage | None = None) -> None:
        self.pinned_message = pinned_message


class _FakeBot:
    """Имитирует Telegram Bot API для канала-хранилища в памяти."""

    def __init__(self, channel_id: int) -> None:
        self.channel_id = channel_id
        self._next_msg_id = 100
        self.channel_messages: dict[int, dict] = {}
        self.pinned_message_id: int | None = None
        self.copied_log: list[tuple[int, list[int]]] = []
        self.edit_media_calls = 0

    def _alloc_id(self) -> int:
        mid = self._next_msg_id
        self._next_msg_id += 1
        return mid

    async def get_chat(self, chat_id: int) -> _FakeChat:
        assert chat_id == self.channel_id
        if self.pinned_message_id and self.pinned_message_id in self.channel_messages:
            entry = self.channel_messages[self.pinned_message_id]
            doc = _FakeDocument(file_name=entry["filename"], data=entry["data"])
            return _FakeChat(pinned_message=_FakeMessage(message_id=self.pinned_message_id, document=doc))
        return _FakeChat(pinned_message=None)

    async def download(self, document: _FakeDocument, destination) -> None:
        destination.write(document.data)

    async def send_document(
        self, chat_id: int, document, caption: str | None = None, disable_notification: bool = True
    ) -> _FakeMessage:
        assert chat_id == self.channel_id
        mid = self._alloc_id()
        self.channel_messages[mid] = {
            "type": "document",
            "filename": document.filename,
            "data": document.data,
            "caption": caption,
        }
        return _FakeMessage(message_id=mid)

    async def edit_message_media(self, chat_id: int, message_id: int, media) -> None:
        assert chat_id == self.channel_id
        if message_id not in self.channel_messages:
            raise TelegramBadRequest("message not found")
        self.edit_media_calls += 1
        self.channel_messages[message_id] = {
            "type": "document",
            "filename": media.media.filename,
            "data": media.media.data,
            "caption": media.caption,
        }

    async def pin_chat_message(
        self, chat_id: int, message_id: int, disable_notification: bool = True
    ) -> None:
        assert chat_id == self.channel_id
        self.pinned_message_id = message_id

    async def send_photo(
        self, chat_id: int, photo: str, caption: str | None = None, disable_notification: bool = True
    ) -> _FakeMessage:
        assert chat_id == self.channel_id
        mid = self._alloc_id()
        self.channel_messages[mid] = {"type": "photo", "file_id": photo, "caption": caption}
        return _FakeMessage(message_id=mid)

    async def send_media_group(
        self, chat_id: int, media: list, disable_notification: bool = True
    ) -> list[_FakeMessage]:
        assert chat_id == self.channel_id
        result: list[_FakeMessage] = []
        for item in media:
            mid = self._alloc_id()
            self.channel_messages[mid] = {
                "type": "photo",
                "file_id": item.media,
                "caption": item.caption,
            }
            result.append(_FakeMessage(message_id=mid))
        return result

    async def copy_message(
        self, chat_id: int, from_chat_id: int, message_id: int, reply_markup=None
    ) -> None:
        assert from_chat_id == self.channel_id
        if message_id not in self.channel_messages:
            raise TelegramBadRequest("Bad Request: message to copy not found")
        self.copied_log.append((chat_id, [message_id]))

    async def copy_messages(self, chat_id: int, from_chat_id: int, message_ids: list[int]) -> None:
        assert from_chat_id == self.channel_id
        for mid in message_ids:
            if mid not in self.channel_messages:
                raise TelegramBadRequest("Bad Request: message to copy not found")
        self.copied_log.append((chat_id, list(message_ids)))

    async def delete_message(self, chat_id: int, message_id: int) -> None:
        assert chat_id == self.channel_id
        if message_id not in self.channel_messages:
            raise TelegramBadRequest("message to delete not found")
        del self.channel_messages[message_id]

    async def delete_messages(self, chat_id: int, message_ids: list[int]) -> None:
        assert chat_id == self.channel_id
        for mid in message_ids:
            self.channel_messages.pop(mid, None)


class TestLinks(unittest.TestCase):
    def setUp(self) -> None:
        self.secret = b"test-secret-key-123"

    def test_single_photo_roundtrip(self) -> None:
        code = encode_publication_code([123456], self.secret)
        self.assertLessEqual(len(code), MAX_START_PAYLOAD_LENGTH)
        self.assertTrue(code.startswith("p_"))

        decoded = decode_publication_code(code, self.secret)
        self.assertIsNotNone(decoded)
        assert decoded is not None
        self.assertEqual(decoded.kind, "photo")
        self.assertEqual(decoded.message_ids, (123456,))

    def test_contiguous_album_roundtrip(self) -> None:
        ids = [500, 501, 502, 503]
        code = encode_publication_code(ids, self.secret)
        self.assertTrue(code.startswith("a_"))
        self.assertLessEqual(len(code), MAX_START_PAYLOAD_LENGTH)

        decoded = decode_publication_code(code, self.secret)
        self.assertIsNotNone(decoded)
        assert decoded is not None
        self.assertEqual(decoded.kind, "album")
        self.assertEqual(decoded.message_ids, tuple(ids))

    def test_non_contiguous_album_roundtrip(self) -> None:
        ids = [500, 502, 505, 506]
        code = encode_publication_code(ids, self.secret)
        self.assertTrue(code.startswith("g_"))
        self.assertLessEqual(len(code), MAX_START_PAYLOAD_LENGTH)

        decoded = decode_publication_code(code, self.secret)
        self.assertIsNotNone(decoded)
        assert decoded is not None
        self.assertEqual(decoded.kind, "album")
        self.assertEqual(decoded.message_ids, tuple(ids))

    def test_rejects_tampered_and_invalid_links(self) -> None:
        code = encode_publication_code([42], self.secret)
        tampered = code[:-1] + ("0" if code[-1] != "0" else "1")

        self.assertIsNone(decode_publication_code(tampered, self.secret))
        self.assertIsNone(decode_publication_code(code, b"wrong-secret"))
        self.assertIsNone(decode_publication_code("", self.secret))
        self.assertIsNone(decode_publication_code("p_invalid_sig", self.secret))
        self.assertIsNone(decode_publication_code("a" * 65, self.secret))

    def test_build_deep_link_and_share_url(self) -> None:
        link = build_deep_link("@my_photo_bot", "p_1a_12345678")
        self.assertEqual(link, "https://t.me/my_photo_bot?start=p_1a_12345678")
        share = build_share_url(link, "Летний закат")
        self.assertTrue(share.startswith("https://t.me/share/url?url="))


class TestConfig(unittest.TestCase):
    def test_valid_config_and_errors(self) -> None:
        env = {
            "BOT_TOKEN": "123456:ABCDEF",
            "STORAGE_CHANNEL_ID": "-1001234567890",
            "MAX_PUBLICATIONS_PER_USER": "25",
            "RATE_LIMIT_SECONDS": "1.5",
        }
        with patch.dict(os.environ, env, clear=True):
            cfg = Settings.from_env()
            self.assertEqual(cfg.storage_channel_id, -1001234567890)
            self.assertEqual(cfg.max_publications_per_user, 25)
            self.assertEqual(cfg.rate_limit_seconds, 1.5)
            self.assertEqual(len(cfg.link_secret), 32)

        with patch.dict(os.environ, {"BOT_TOKEN": "123:ABC", "STORAGE_CHANNEL_ID": "12345"}, clear=True):
            with self.assertRaises(ConfigError):
                Settings.from_env()


class TestValidator(unittest.TestCase):
    def test_photo_and_invalid_media(self) -> None:
        msg_ok = _FakeMessage(photo=[_FakePhotoSize("small", 1000), _FakePhotoSize("large", 50000)])
        res = validate_photo_message(msg_ok)
        self.assertTrue(res.ok)
        self.assertEqual(res.file_id, "large")

        msg_big = _FakeMessage(photo=[_FakePhotoSize("huge", 15 * 1024 * 1024)])
        self.assertFalse(validate_photo_message(msg_big).ok)

        msg_doc_img = _FakeMessage(document=_FakeDocument(mime_type="image/png"))
        res_doc = validate_photo_message(msg_doc_img)
        self.assertFalse(res_doc.ok)
        self.assertIn("как фотографию", res_doc.error_message)

        msg_video = _FakeMessage(video=object())
        self.assertFalse(validate_photo_message(msg_video).ok)

    def test_caption_validation(self) -> None:
        ok, cleaned = validate_caption("  Привет!  ", max_length=20)
        self.assertTrue(ok)
        self.assertEqual(cleaned, "Привет!")

        ok_long, err = validate_caption("x" * 25, max_length=20)
        self.assertFalse(ok_long)
        self.assertIn("25", err)


class TestAntispam(unittest.TestCase):
    def test_rate_limit_and_album_bypass(self) -> None:
        mw = ThrottlingMiddleware(rate_limit=1.0, callback_limit=0.5)
        self.assertTrue(mw.is_allowed(10, now=100.0))
        self.assertFalse(mw.is_allowed(10, now=100.3))
        self.assertTrue(mw.is_allowed(10, now=101.1))

        # Альбом с одним media_group_id не должен блокироваться антиспамом
        self.assertTrue(mw.is_allowed(20, media_group_id="grp1", now=200.0))
        self.assertTrue(mw.is_allowed(20, media_group_id="grp1", now=200.05))
        self.assertTrue(mw.is_allowed(20, media_group_id="grp1", now=200.10))


class TestTelegramChannelStorage(unittest.IsolatedAsyncioTestCase):
    async def test_full_lifecycle_photo_album_reload_limit_and_delete(self) -> None:
        channel_id = -100999888777
        secret = b"storage-test-secret"
        bot = _FakeBot(channel_id)
        storage = TelegramChannelStorage(channel_id, secret, max_publications_per_user=2)

        # 1. Публикация одиночного фото
        rec1 = await storage.publish_photos(bot, user_id=777, file_ids=["file_1"], caption="Закат")
        self.assertEqual(rec1.kind, "photo")
        self.assertIsNotNone(bot.pinned_message_id)
        self.assertEqual(bot.channel_messages[bot.pinned_message_id]["filename"], INDEX_FILENAME)

        # 2. Повторное открытие фото разными пользователями
        self.assertTrue(await storage.copy_publication_to_chat(bot, 1001, rec1.msg_ids))
        self.assertTrue(await storage.copy_publication_to_chat(bot, 1002, rec1.msg_ids))
        self.assertEqual(len(bot.copied_log), 2)

        # 3. Публикация альбома (индекс обновляется in-place через edit_message_media)
        rec2 = await storage.publish_photos(
            bot, user_id=777, file_ids=["f1", "f2", "f3"], caption="Поездка"
        )
        self.assertEqual(rec2.kind, "album")
        self.assertEqual(rec2.count, 3)
        self.assertGreaterEqual(bot.edit_media_calls, 1)
        self.assertTrue(await storage.copy_publication_to_chat(bot, 1003, rec2.msg_ids))

        # 4. Проверка лимита публикаций (max = 2)
        with self.assertRaises(PublicationLimitError):
            await storage.publish_photos(bot, user_id=777, file_ids=["file_3"], caption="Лишнее")

        # 5. Холодный старт (serverless): новый экземпляр читает всё из закреплённого файла канала
        cold_storage = TelegramChannelStorage(channel_id, secret, max_publications_per_user=2)
        restored = await cold_storage.list_user_publications(bot, user_id=777)
        self.assertEqual([r.code for r in restored], [rec2.code, rec1.code])

        # 6. Чужой пользователь не может удалить публикацию автора
        self.assertFalse(await cold_storage.delete_user_publication(bot, user_id=888, code=rec1.code))

        # 7. Удаление автором стирает фото из канала, и старая ссылка перестаёт работать
        self.assertTrue(await cold_storage.delete_user_publication(bot, user_id=777, code=rec1.code))
        self.assertFalse(await cold_storage.copy_publication_to_chat(bot, 1004, rec1.msg_ids))

        # 8. Черновики для serverless-подписи
        await cold_storage.save_draft(bot, user_id=555, file_ids=["d1"], awaiting_caption=True)
        draft = await cold_storage.get_draft(bot, user_id=555)
        self.assertIsNotNone(draft)
        assert draft is not None
        self.assertTrue(draft.awaiting_caption)
        await cold_storage.clear_draft(bot, user_id=555)
        self.assertIsNone(await cold_storage.get_draft(bot, user_id=555))


if __name__ == "__main__":
    unittest.main()
