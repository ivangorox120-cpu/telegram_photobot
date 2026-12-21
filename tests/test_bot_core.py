"""Автотесты Telegram-фотобота v2 (одиночные фото, альбомы 2 и 10 фото, Media Group, галерея).

Запуск:
    python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import urllib.request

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
            def __init__(self, media, caption: str | None = None) -> None:
                self.media = media
                self.caption = caption

        class _InputMediaPhoto:
            def __init__(self, media: str, caption: str | None = None) -> None:
                self.media = media
                self.caption = caption

        class _Message:
            pass

        aiogram_mod.Bot = object
        aiogram_mod.Dispatcher = object
        class _DummyFilter:
            def __init__(self, *a, **kw): pass
            def __getattr__(self, _name): return _DummyFilter()
            def __call__(self, *a, **kw): return _DummyFilter()
            def __or__(self, _other): return _DummyFilter()
            def __and__(self, _other): return _DummyFilter()
            def __invert__(self): return _DummyFilter()
            def __eq__(self, _other): return _DummyFilter()
            def __ne__(self, _other): return _DummyFilter()

        class _DummyRouter:
            def __init__(self, *a, **kw): pass
            def __getattr__(self, _name):
                def _dec(*a, **kw):
                    return lambda fn: fn
                return _dec

        aiogram_mod.Router = _DummyRouter
        aiogram_mod.F = _DummyFilter()
        aiogram_mod.BaseMiddleware = _BaseMiddleware
        exceptions_mod.TelegramAPIError = _TelegramAPIError
        exceptions_mod.TelegramBadRequest = _TelegramBadRequest
        exceptions_mod.TelegramForbiddenError = _TelegramForbiddenError
        types_mod.BufferedInputFile = _BufferedInputFile
        types_mod.InputMediaDocument = _InputMediaDocument
        types_mod.InputMediaPhoto = _InputMediaPhoto
        types_mod.Message = _Message
        types_mod.CallbackQuery = object
        types_mod.TelegramObject = object
        class _StubObj:
            def __init__(self, **kwargs):
                self.__dict__.update(kwargs)

        types_mod.InlineKeyboardButton = _StubObj
        types_mod.InlineKeyboardMarkup = _StubObj
        types_mod.MenuButtonWebApp = object
        types_mod.Update = object
        types_mod.WebAppInfo = object

        client_mod = types.ModuleType("aiogram.client")
        client_default_mod = types.ModuleType("aiogram.client.default")
        client_default_mod.DefaultBotProperties = object
        enums_mod = types.ModuleType("aiogram.enums")
        enums_mod.ParseMode = type("ParseMode", (), {"HTML": "HTML"})
        filters_mod = types.ModuleType("aiogram.filters")
        filters_mod.Command = object
        filters_mod.CommandStart = object
        filters_mod.CommandObject = object

        sys.modules["aiogram"] = aiogram_mod
        sys.modules["aiogram.exceptions"] = exceptions_mod
        sys.modules["aiogram.types"] = types_mod
        sys.modules["aiogram.client"] = client_mod
        sys.modules["aiogram.client.default"] = client_default_mod
        sys.modules["aiogram.enums"] = enums_mod
        aiogram_mod.__path__ = []
        fsm_mod = types.ModuleType("aiogram.fsm")
        fsm_mod.__path__ = []
        fsm_storage_mod = types.ModuleType("aiogram.fsm.storage")
        fsm_storage_mod.__path__ = []
        fsm_memory_mod = types.ModuleType("aiogram.fsm.storage.memory")
        fsm_memory_mod.MemoryStorage = object
        fsm_context_mod = types.ModuleType("aiogram.fsm.context")
        fsm_context_mod.FSMContext = object
        fsm_state_mod = types.ModuleType("aiogram.fsm.state")
        fsm_state_mod.State = type("State", (), {"__init__": lambda self, *a, **kw: None})
        fsm_state_mod.StatesGroup = object
        types_mod.ReplyKeyboardMarkup = object
        types_mod.KeyboardButton = object
        types_mod.ReplyKeyboardRemove = object
        types_mod.BotCommand = object
        types_mod.ErrorEvent = object
        types_mod.Chat = object
        types_mod.User = object
        types_mod.FSInputFile = object
        filters_mod.Command = _DummyFilter
        filters_mod.CommandStart = _DummyFilter
        filters_mod.CommandObject = object

        sys.modules["aiogram.filters"] = filters_mod
        sys.modules["aiogram.fsm"] = fsm_mod
        sys.modules["aiogram.fsm.storage"] = fsm_storage_mod
        sys.modules["aiogram.fsm.storage.memory"] = fsm_memory_mod
        sys.modules["aiogram.fsm.context"] = fsm_context_mod
        sys.modules["aiogram.fsm.state"] = fsm_state_mod

from aiogram.exceptions import TelegramBadRequest
from aiogram.types import Message as AiogramMessage

from bot.config import ConfigError, Settings
from bot.links import (
    MAX_START_PAYLOAD_LENGTH,
    build_deep_link,
    build_gallery_url,
    build_share_url,
    decode_publication_code,
    encode_publication_code,
)
from bot.middlewares.album import AlbumMiddleware
from bot.middlewares.antispam import ThrottlingMiddleware
from bot.services.storage import (
    INDEX_FILENAME,
    CommentRecord,
    MediaItem,
    PublicationLimitError,
    TelegramChannelStorage,
)
from bot.services.validator import is_supported_image_message, validate_caption, validate_photo_message
from bot.web.gallery import render_album_page_html


@dataclass
class _FakePhotoSize:
    file_id: str
    file_unique_id: str = ""
    file_size: int = 100_000

    def __post_init__(self) -> None:
        if not self.file_unique_id:
            self.file_unique_id = f"u_{self.file_id}"


@dataclass
class _FakeDocument:
    file_id: str = "doc_1"
    file_unique_id: str = ""
    file_name: str = ""
    mime_type: str = ""
    file_size: int = 100_000
    data: bytes = b""

    def __post_init__(self) -> None:
        if not self.file_unique_id:
            self.file_unique_id = f"u_{self.file_id}"


class _FakeMessage(AiogramMessage):
    def __init__(
        self,
        *,
        message_id: int = 1,
        media_group_id: str | None = None,
        photo: list[_FakePhotoSize] | None = None,
        document: _FakeDocument | None = None,
        video: object | None = None,
        animation: object | None = None,
        sticker: object | None = None,
        voice: object | None = None,
        audio: object | None = None,
        caption: str | None = None,
    ) -> None:
        object.__setattr__(self, "message_id", message_id)
        object.__setattr__(self, "media_group_id", media_group_id)
        object.__setattr__(self, "photo", photo)
        object.__setattr__(self, "document", document)
        object.__setattr__(self, "video", video)
        object.__setattr__(self, "animation", animation)
        object.__setattr__(self, "sticker", sticker)
        object.__setattr__(self, "voice", voice)
        object.__setattr__(self, "audio", audio)
        object.__setattr__(self, "caption", caption)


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
        if isinstance(document, str):
            self.channel_messages[mid] = {"type": "doc_media", "file_id": document, "caption": caption}
            return _FakeMessage(message_id=mid, document=_FakeDocument(file_id=document))
        self.channel_messages[mid] = {
            "type": "document",
            "filename": document.filename,
            "data": document.data,
            "caption": caption,
        }
        fname = (document.filename or "").lower()
        if fname.endswith((".mp3", ".m4a", ".ogg", ".wav", ".flac")):
            return _FakeMessage(message_id=mid, audio=_FakeDocument(file_id=f"aud_{mid}", file_name=document.filename))
        if fname.endswith((".mp4", ".webm", ".mov")):
            return _FakeMessage(message_id=mid, video=_FakeDocument(file_id=f"vid_{mid}", file_name=document.filename))
        return _FakeMessage(message_id=mid, document=_FakeDocument(file_id=f"doc_{mid}", file_name=document.filename))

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
        return _FakeMessage(message_id=mid, photo=[_FakePhotoSize(file_id=photo)])

    async def send_media_group(
        self, chat_id: int, media: list, disable_notification: bool = True
    ) -> list[_FakeMessage]:
        assert chat_id == self.channel_id
        result: list[_FakeMessage] = []
        for item in media:
            mid = self._alloc_id()
            self.channel_messages[mid] = {
                "type": "group_item",
                "file_id": item.media,
                "caption": item.caption,
            }
            result.append(_FakeMessage(message_id=mid, photo=[_FakePhotoSize(file_id=item.media)]))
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

    def test_single_photo_and_albums_roundtrip(self) -> None:
        code1 = encode_publication_code([123456], self.secret)
        self.assertLessEqual(len(code1), MAX_START_PAYLOAD_LENGTH)
        self.assertEqual(decode_publication_code(code1, self.secret).message_ids, (123456,))

        ids2 = [500, 501]
        code2 = encode_publication_code(ids2, self.secret)
        self.assertEqual(decode_publication_code(code2, self.secret).message_ids, tuple(ids2))

        ids10 = list(range(800, 810))
        code10 = encode_publication_code(ids10, self.secret)
        self.assertLessEqual(len(code10), MAX_START_PAYLOAD_LENGTH)
        self.assertEqual(decode_publication_code(code10, self.secret).message_ids, tuple(ids10))

    def test_gallery_url_and_tamper_rejection(self) -> None:
        code = encode_publication_code([42, 43], self.secret)
        self.assertEqual(
            build_gallery_url("https://example.onrender.com/", code, "my_bot"),
            f"https://example.onrender.com/a/{code}",
        )
        self.assertEqual(
            build_gallery_url("", code, "my_bot"),
            f"https://t.me/my_bot?start={code}",
        )
        tampered = code[:-1] + ("0" if code[-1] != "0" else "1")
        self.assertIsNone(decode_publication_code(tampered, self.secret))
        self.assertTrue(build_share_url("https://example.onrender.com/a/x").startswith("https://t.me/share/url"))


class TestValidatorAndConfig(unittest.TestCase):
    def test_supports_compressed_and_original_uncompressed_images(self) -> None:
        msg_photo = _FakeMessage(photo=[_FakePhotoSize("small"), _FakePhotoSize("large")])
        res_photo = validate_photo_message(msg_photo)
        self.assertTrue(res_photo.ok)
        self.assertFalse(res_photo.is_document)
        self.assertEqual(res_photo.file_id, "large")

        msg_png = _FakeMessage(document=_FakeDocument(file_id="orig_png", mime_type="image/png"))
        self.assertTrue(is_supported_image_message(msg_png))
        res_png = validate_photo_message(msg_png)
        self.assertTrue(res_png.ok)
        self.assertTrue(res_png.is_document)
        self.assertEqual(res_png.mime_type, "image/png")

        msg_pdf = _FakeMessage(document=_FakeDocument(file_id="doc_pdf", mime_type="application/pdf"))
        self.assertFalse(is_supported_image_message(msg_pdf))
        self.assertFalse(validate_photo_message(msg_pdf).ok)

    def test_render_external_url_autodetect(self) -> None:
        env = {
            "BOT_TOKEN": "123456:ABCDEF",
            "STORAGE_CHANNEL_ID": "-1001234567890",
            "RENDER_EXTERNAL_URL": "https://photobot.onrender.com/",
        }
        with patch.dict(os.environ, env, clear=True):
            cfg = Settings.from_env()
            self.assertEqual(cfg.public_base_url, "https://photobot.onrender.com")


class TestAlbumMiddleware(unittest.IsolatedAsyncioTestCase):
    async def test_collects_2_and_10_photo_albums_once_in_order(self) -> None:
        mw = AlbumMiddleware(idle_latency=0.2, max_wait=1.5)
        captured: list[list[int]] = []

        async def _handler(event, data):
            album = data.get("album", [event])
            captured.append([m.message_id for m in album])

        # Альбом из 2 фото
        m1 = _FakeMessage(message_id=10, media_group_id="grp_2", photo=[_FakePhotoSize("p1")])
        m2 = _FakeMessage(message_id=11, media_group_id="grp_2", photo=[_FakePhotoSize("p2")])
        await asyncio.gather(mw(_handler, m1, {}), mw(_handler, m2, {}))
        self.assertEqual(captured, [[10, 11]])

        # Альбом из 10 фото (приходят не по порядку + один дубликат message_id)
        captured.clear()
        msgs_10 = [
            _FakeMessage(message_id=mid, media_group_id="grp_10", photo=[_FakePhotoSize(f"f{mid}")])
            for mid in [25, 21, 29, 22, 24, 21, 28, 23, 26, 30, 27]
        ]

        async def _send_delayed(msg, delay):
            await asyncio.sleep(delay)
            await mw(_handler, msg, {})

        await asyncio.gather(*[_send_delayed(m, i * 0.03) for i, m in enumerate(msgs_10)])
        # Хендлер вызван ровно ОДИН раз, порядок строго отсортирован, дубликат удалён
        self.assertEqual(len(captured), 1)
        self.assertEqual(captured[0], list(range(21, 31)))


class TestStorageAndGallery(unittest.IsolatedAsyncioTestCase):
    async def test_single_2_and_10_photo_albums_dedup_reload_and_delete(self) -> None:
        channel_id = -100999888777
        secret = b"storage-test-secret"
        bot = _FakeBot(channel_id)
        storage = TelegramChannelStorage(channel_id, secret, max_publications_per_user=5)

        # 1 фото
        rec1 = await storage.publish_media(
            bot, user_id=777, items=[MediaItem("f1", "u1")], caption="Один кадр"
        )
        self.assertEqual(rec1.count, 1)
        self.assertEqual(rec1.kind, "photo")

        # Альбом из 2 оригинальных PNG-документов + 1 дубликат (должно остаться 2)
        rec2 = await storage.publish_media(
            bot,
            user_id=777,
            items=[
                MediaItem("d1", "ud1", is_document=True, mime_type="image/png"),
                MediaItem("d1_dup", "ud1", is_document=True, mime_type="image/png"),
                MediaItem("d2", "ud2", is_document=True, mime_type="image/png"),
            ],
            caption="Оригиналы PNG",
        )
        self.assertEqual(rec2.count, 2)
        self.assertEqual(rec2.kind, "album")
        self.assertEqual([i.file_id for i in rec2.items], ["d1", "d2"])

        # Альбом из 10 фотографий
        rec10 = await storage.publish_media(
            bot,
            user_id=777,
            items=[MediaItem(f"p{i}", f"up{i}") for i in range(10)],
            caption="Большой альбом",
        )
        self.assertEqual(rec10.count, 10)
        self.assertEqual(len(rec10.msg_ids), 10)

        # Холодный старт и проверка API-выдачи по коду
        cold = TelegramChannelStorage(channel_id, secret, max_publications_per_user=5)
        found = await cold.get_publication_by_code(bot, rec10.code)
        self.assertIsNotNone(found)
        assert found is not None
        self.assertEqual(found.count, 10)
        self.assertEqual(len(found.items), 10)

        # Удаление
        self.assertTrue(await cold.delete_user_publication(bot, user_id=777, code=rec1.code))
        self.assertIsNone(await cold.get_publication_by_code(bot, rec1.code))

    def test_gallery_html_contains_required_controls_and_escapes_code(self) -> None:
        html_doc = render_album_page_html('a_10_3_abcdef12"><script>')
        self.assertNotIn('"><script>', html_doc)
        self.assertIn("← Назад", html_doc)
        self.assertIn("Вперёд →", html_doc)
        self.assertIn("Оригинал", html_doc)
        self.assertIn("На весь экран", html_doc)
        self.assertIn("telegram-web-app.js", html_doc)
        self.assertIn("touchstart", html_doc)




    def test_v41_gpu_enhancer_startup_cleanup_and_subtitle_fixes(self) -> None:
        import json
        import tempfile
        from bot.services.subtitles import SubtitleService
        from bot.web.miniapp import render_miniapp_html
        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        self.assertIn("Версия: v110", html)
        # GPU enhancer startup race fix, seek redraw, cached uniforms, cleanup & honest label
        self.assertIn('videoEl.addEventListener("playing", () => start())', html)
        self.assertIn('videoEl.addEventListener("canplay"', html)
        self.assertIn('videoEl.addEventListener("loadeddata"', html)
        self.assertIn('videoEl.addEventListener("seeked"', html)
        self.assertIn("WEBGL_lose_context", html)
        self.assertIn("v._fpCtrl.cleanup()", html)
        self.assertIn("без нейросети", html)
        self.assertIn("Улучшение качества (4K GPU)", html)
        # Non-silent subtitle polling error handling + retry UI
        self.assertIn("[FrankPhoto Subtitles] poll error:", html)
        self.assertIn("Повторить перевод субтитров", html)

        # SubtitleService diagnostics & MyMemory warning filter
        with tempfile.TemporaryDirectory() as td:
            svc = SubtitleService(local_whisper_enabled=False, cache_dir=td)
            st = svc.get_provider_status()
            self.assertFalse(st["asr_configured"])
            self.assertIn("LOCAL_WHISPER_ENABLED=0", st["asr_error"])
            self.assertTrue(st["text_only"])
            self.assertFalse(st["dubbing_enabled"])
            self.assertEqual(svc._norm_gtx_lang("zh"), "zh-CN")
            self.assertEqual(svc._norm_gtx_lang("auto"), "auto")

            # Verify MyMemory warning text is rejected rather than returned as fake subtitle
            orig_urlopen = urllib.request.urlopen
            class _FakeResp:
                def __enter__(self): return self
                def __exit__(self, *a): return False
                def read(self):
                    return json.dumps({
                        "responseStatus": 200,
                        "responseData": {"translatedText": "MYMEMORY WARNING: YOU USED ALL AVAILABLE FREE TRANSLATIONS"},
                    }).encode("utf-8")
            urllib.request.urlopen = lambda *a, **kw: _FakeResp()
            try:
                with self.assertRaises(RuntimeError):
                    svc._translate_single_mymemory("Hello world", "en", "ru")
            finally:
                urllib.request.urlopen = orig_urlopen

    def test_v42_youtube_player_autohide_scrubber_and_pyav_decode(self) -> None:
        from pathlib import Path
        from bot.services.subtitles import SubtitleService
        from bot.web.miniapp import render_miniapp_html

        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        self.assertIn("Версия: v110", html)
        # YouTube auto-hide controls & smooth scrubber
        self.assertIn("controls-hidden", html)
        self.assertIn("scheduleHideControls", html)
        self.assertIn("yt-controls-hidden", html)
        self.assertIn("fp-scrub-tooltip", html)
        self.assertIn("tickScrubRaf", html)
        # Aspect-locked crisp CAS enhancer & honest 4K badge
        self.assertIn("canvasEl.style.aspectRatio", html)
        self.assertIn("longOut >= 3200 && srcLong >= 1200", html)
        # Telegram fullscreen black chrome sync
        self.assertIn('applyChromeColors("#000000")', html)
        # PyAV metadata_errors bypass helper & av>=12.0.0 pin
        self.assertTrue(hasattr(SubtitleService, "_decode_audio_to_float32_16k"))
        req_text = (Path(__file__).resolve().parent.parent / "requirements.txt").read_text(encoding="utf-8")
        self.assertIn("av>=12.0.0", req_text)


    def test_v72_studio_editor_overhaul_present(self):
        from bot.web.miniapp import _load_inline_editor_assets, render_miniapp_html
        _load_inline_editor_assets.cache_clear()
        html = render_miniapp_html()
        for marker in [
            "Версия: v110",
            "FrankPhotoStudioCore",
            "FrankPhotoStudioDB_v74",
            "fpe-svg-ic",
            "evalObjectAnimation",
            "applyCanvasEffectOverlay",
            "evalTransition",
            "wipe_left",
            "animCombo",
            "--fp-safe-top",
            "--android-inset-top",
            "rebuildOverlaysDOM",
            "updateOverlaysFrame",
            "requestVideoSeek",
            "fpe-tl-playhead-hit",
            "fpe-tl-playhead-head",
            "startPlayheadDrag",
            "clientXToSec",
            "TEXT_TEMPLATES",
            "TEXT_BUBBLES",
            "TEXT_EFFECTS",
            "drawRichTextOnCanvas",
            "attachTextTransformHandles",
            "fpe-text-subtabs",
            "typewriter",
            "fpeProjectTitleBtn",
            "fpeSettingsBtn",
            "fpePreviewToggleBtn",
            "fpeFitToggleBtn",
            "fpeExpAbortBtn",
            "SPEED_CURVES",
            "evalClipTransform",
            "synthesizeSfxBlob",
            "extractWaveformPeaks",
            "parseSrtOrVtt",
            "drawSelectionPath",
            "freezeFrameAtPlayhead",
            "extractAudioFromSelectedClip",
            "toggleVoiceRecording",
        ]:
            self.assertIn(marker, html, f"Missing v72 editor marker: {marker}")

    async def test_v78_hashtags_hidden_in_feed_profile_persistence_and_usernames(self):
        import asyncio
        from bot.services.storage import TelegramChannelStorage, UserProfile, UserProfile, ValidationError
        from bot.web.miniapp import _load_inline_editor_assets, render_miniapp_html

        _load_inline_editor_assets.cache_clear()
        html = render_miniapp_html()
        self.assertIn("Версия: v110", html)
        # Хэштеги убраны из карточек ленты, но остаются в открытом посте (#albumTagsBar)
        self.assertNotIn("item.hashtags.slice(0, 3)", html)
        self.assertIn('const tagsBar = $("albumTagsBar");', html)

        bot = _FakeBot(-1005767555918)
        st = TelegramChannelStorage(-1005767555918, b"secret")
        await st.upsert_profile(bot, UserProfile(id=101, display_name="Alice"))
        await st.upsert_profile(bot, UserProfile(id=202, display_name="Bob"))

        # 1. Юзернейм из 1 английского символа разрешён
        p1 = await st.update_user_profile(bot, 101, {"display_name": "Alice Pro", "custom_username": "a", "bio": "Saved bio"})
        self.assertEqual(p1.custom_username, "a")
        self.assertEqual(p1.effective_display_name(), "Alice Pro")

        # 2. Юзернейм с английскими буквами и спецсимволами разрешён и сохраняет регистр
        p1b = await st.update_user_profile(bot, 101, {"custom_username": "User_99.!$"})
        self.assertEqual(p1b.custom_username, "User_99.!$")

        # 3. Русские/неанглийские буквы и пробелы отклоняются
        for bad_u in ("Иван", "user имя", "用户", "مستخدم", "test_ф"):
            with self.assertRaises(ValidationError):
                await st.update_user_profile(bot, 101, {"custom_username": bad_u})

        # 4. Регистронезависимая уникальность (User, user, USER — один юзернейм)
        with self.assertRaises(ValidationError) as ctx_err:
            await st.update_user_profile(bot, 202, {"custom_username": "USER_99.!$"})
        self.assertEqual(str(ctx_err.exception), "Этот юзернейм уже занят")

        # 5. Конкурентная одновременная регистрация одинакового юзернейма: успешен ровно один
        r_conc = await asyncio.gather(
            st.update_user_profile(bot, 101, {"custom_username": "Race_Tag!"}),
            st.update_user_profile(bot, 202, {"custom_username": "race_tag!"}),
            return_exceptions=True,
        )
        ok_cnt = sum(1 for r in r_conc if not isinstance(r, Exception))
        err_msgs = [str(r) for r in r_conc if isinstance(r, Exception)]
        self.assertEqual(ok_cnt, 1)
        self.assertEqual(err_msgs, ["Этот юзернейм уже занят"])

        # 6. Постоянное сохранение после перезапуска (новая инстанция storage читает индекс)
        st2 = TelegramChannelStorage(-1005767555918, b"secret")
        await st2.ensure_loaded(bot)
        restored = st2.get_cached_profile(101)
        self.assertIsNotNone(restored)
        self.assertEqual(restored.effective_display_name(), "Alice Pro")
        self.assertEqual(restored.bio, "Saved bio")

    async def test_v79_multi_account_video_visibility_permanent_url_and_restart(self):
        from api.webhook import _album_to_card
        from bot.services.storage import TelegramChannelStorage, UserProfile, UserProfile
        from bot.web.miniapp import _load_inline_editor_assets, render_miniapp_html

        _load_inline_editor_assets.cache_clear()
        html = render_miniapp_html()
        self.assertIn("Версия: v110", html)
        self.assertIn("fallbackVideoUrl", html)
        self.assertIn("Повторить", html)

        bot = _FakeBot(-1005767555918)
        st = TelegramChannelStorage(-1005767555918, b"secret_v79")
        user_a = await st.upsert_profile(bot, UserProfile(id=1001, display_name="Author A", username="author_a"))
        user_b = await st.upsert_profile(bot, UserProfile(id=2002, display_name="Viewer B", username="viewer_b"))

        # 1. Пользователь A загружает видео
        fake_mp4 = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom" + b"\x00" * 512
        rec = await st.publish_uploaded_files(
            bot,
            user_a,
            [("demo.mp4", fake_mp4, "video/mp4")],
            title="Видео для всех",
            visibility="public",
        )
        self.assertTrue(rec.code)

        # 2. Пользователь A видит публикацию в своей ленте
        feed_a, _, _ = await st.list_recommended_feed(bot, tab="fresh", viewer_id=user_a.id)
        self.assertIn(rec.code, [r.code for r in feed_a])

        # 3-4. Пользователь B открывает ленту под другим аккаунтом и видит ту же публикацию с тем же code
        feed_b, _, _ = await st.list_recommended_feed(bot, tab="fresh", viewer_id=user_b.id)
        rec_for_b = next((r for r in feed_b if r.code == rec.code), None)
        self.assertIsNotNone(rec_for_b)

        # 5. Карточка содержит постоянный серверный URL (/media/<code>/0), а не blob:/file://
        card = _album_to_card(rec_for_b)
        self.assertEqual(card["code"], rec.code)
        self.assertEqual(card["video_url"], f"/media/{rec.code}/0")
        self.assertFalse(card["cover_url"].startswith("blob:"))
        self.assertFalse(card["video_url"].startswith("blob:"))
        self.assertFalse(card["video_url"].startswith("file://"))

        # 6-8. Пользователь A вышел (гость/другой аккаунт) + полный перезапуск storage -> B по-прежнему видит видео
        st_restarted = TelegramChannelStorage(-1005767555918, b"secret_v79")
        await st_restarted.ensure_loaded(bot)
        feed_b_after, _, _ = await st_restarted.list_recommended_feed(bot, tab="fresh", viewer_id=user_b.id)
        self.assertIn(rec.code, [r.code for r in feed_b_after])
        rec_guest = await st_restarted.get_publication_by_code(bot, rec.code)
        self.assertIsNotNone(rec_guest)
        self.assertEqual(rec_guest.items[0].media_type, "video")

        # 9. Старая запись в индексе с needs_review и local_cv_v1 автоматически становится видимой для другого пользователя
        from bot.services.storage import PublicationRecord
        legacy_dict = rec.to_dict()
        legacy_dict["content_rating"] = "needs_review"
        legacy_dict["content_rating_version"] = "local_cv_v1"
        legacy_dict["content_rating_frames"] = 4
        restored_legacy = PublicationRecord.from_dict(legacy_dict)
        self.assertEqual(restored_legacy.content_rating, "safe")
        self.assertTrue(restored_legacy.is_visible_for_viewer(viewer_allow_nsfw=False, viewer_id=user_b.id))

    async def test_v82_non_blocking_post_reads_during_slow_index_persist(self):
        import asyncio
        import time
        from bot.services.storage import TelegramChannelStorage, UserProfile, UserProfile
        from bot.web.miniapp import _load_inline_editor_assets, render_miniapp_html

        _load_inline_editor_assets.cache_clear()
        html = render_miniapp_html()
        self.assertIn("Версия: v110", html)
        self.assertIn("_inflightGetMap", html)

        bot = _FakeBot(-1005767555918)
        st = TelegramChannelStorage(-1005767555918, b"secret_v82")
        u = await st.upsert_profile(bot, UserProfile(id=501, display_name="Reader"))
        rec = await st.publish_uploaded_files(
            bot, u, [("p.jpg", b"\xff\xd8\xff" + b"x" * 64, "image/jpeg")], title="Пост без лагов"
        )

        orig_edit = bot.edit_message_media
        async def slow_edit(*args, **kwargs):
            await asyncio.sleep(0.4)
            return await orig_edit(*args, **kwargs)
        bot.edit_message_media = slow_edit

        view_task = asyncio.create_task(st.record_view(bot, rec.code, "u:9001"))
        await asyncio.sleep(0.05)
        t0 = time.monotonic()
        got = await st.get_publication_by_code(bot, rec.code)
        sim = await st.get_similar_publications(bot, rec.code, viewer_id=9001)
        read_elapsed = time.monotonic() - t0
        await view_task

        self.assertIsNotNone(got)
        self.assertIsInstance(sim, list)
        self.assertLess(read_elapsed, 0.2)

    async def test_v83_admin_panel_stats_test_uploads_test_bots_and_cleanup(self):
        import asyncio
        from bot.config import Settings
        from bot.handlers.admin import _is_admin, _render_admin_home, _render_bots_panel, _render_load_panel, _render_stats, _render_uploads_panel
        from bot.services.admin_suite import AdminSuite
        from bot.services.storage import TelegramChannelStorage, UserProfile, UserProfile

        # 1. Права администратора: владелец 8414054937 имеет доступ, посторонний — нет
        settings = Settings(bot_token="123:ABC", storage_channel_id=-1005767555918, link_secret=b"sec", admin_ids=(8414054937,))
        self.assertTrue(_is_admin(8414054937, settings))
        self.assertFalse(_is_admin(111222333, settings))

        bot = _FakeBot(-1005767555918)
        st = TelegramChannelStorage(-1005767555918, b"sec_v83")
        suite = AdminSuite()

        # Создаём одного реального пользователя и публикацию
        real_u = await st.upsert_profile(bot, UserProfile(id=55501, display_name="Real User"))
        await st.publish_uploaded_files(
            bot, real_u, [("real.jpg", b"\xff\xd8\xff" + b"a" * 64, "image/jpeg")], title="Реальный пост"
        )

        # 2. Главное меню и статистика до тестовых ботов
        home_txt, home_kb = await _render_admin_home(bot, st, suite)
        self.assertIn("Админ-панель FrankPhoto", home_txt)
        cb_datas = [btn.callback_data for row in home_kb.inline_keyboard for btn in row]
        for expected_cb in ("adm:stats:all", "adm:uploads", "adm:bots", "adm:load", "adm:reports", "adm:blocked"):
            self.assertIn(expected_cb, cb_datas)

        # 3. Тестовые загрузки (фото + видео + параллельно) с автоудалением
        up_report = await suite.upload_runner.run_suite(bot, st, mode="all", auto_cleanup=True)
        self.assertTrue(up_report["ok"])
        self.assertEqual(up_report["failed"], 0)
        self.assertGreaterEqual(up_report["passed"], 7)
        self.assertEqual(up_report["cleaned"], up_report["passed"])
        up_txt, _ = _render_uploads_panel(suite)
        self.assertIn("Успешно:", up_txt)

        # 4. Создание и запуск тестовых ботов с проверкой реальной активности
        created_bots = await suite.simulator.create_bots(bot, st, 3)
        self.assertEqual(len(created_bots), 3)
        suite.simulator.set_intensity("high")
        suite.simulator.set_duration(20)
        started = await suite.simulator.start(bot, st, load_test=False)
        self.assertTrue(started)
        await asyncio.sleep(0.35)
        await suite.simulator.stop()
        self.assertFalse(suite.simulator.running)
        total_bot_actions = sum(b.actions for b in suite.simulator.bots.values())
        self.assertGreaterEqual(total_bot_actions, 1)

        # 5. Статистика отделяет реальных пользователей от тестовых аккаунтов
        stats = await st.get_admin_statistics(bot, period="all")
        self.assertEqual(stats["real_users"], 1)
        self.assertGreaterEqual(stats["test_users"], 3)
        self.assertEqual(stats["publications"], 1)
        st_txt, _ = await _render_stats(bot, st, suite, period="week")
        self.assertIn("Тестовых аккаунтов", st_txt)

        # 6. Панель нагрузочного теста
        load_txt, _ = _render_load_panel(suite)
        self.assertIn("нагрузочное тестирование", load_txt.lower())

        # 7. Полное удаление тестовых аккаунтов и их данных без влияния на реального пользователя
        purged = await suite.simulator.purge_all(bot, st)
        self.assertGreaterEqual(purged["profiles"], 3)
        stats_after = await st.get_admin_statistics(bot, period="all")
        self.assertEqual(stats_after["real_users"], 1)
        self.assertEqual(stats_after["test_users"], 0)
        self.assertEqual(stats_after["publications"], 1)
        bots_txt, _ = _render_bots_panel(suite)
        self.assertIn("Создано аккаунтов: <b>0</b>", bots_txt)


    def test_v84_purge_and_stats_never_touch_real_10_digit_users(self) -> None:
        async def _run() -> None:
            from bot.services.admin_suite import AdminSuite
            from bot.services.storage import TelegramChannelStorage, UserProfile, UserProfile

            bot = _FakeBot(channel_id=-1005767555918)
            storage = TelegramChannelStorage(channel_id=-1005767555918, link_secret=b"test-secret")
            suite = AdminSuite()

            # Реальные пользователи с 10-значными Telegram ID (как у владельца 8414054937)
            owner = UserProfile(id=8414054937, display_name="Иван", username="Inanich228")
            other = UserProfile(id=5123456789, display_name="Frank 2.0", username="frank20")
            await storage.upsert_profile(bot, owner)
            await storage.upsert_profile(bot, other)

            rec1 = await storage.publish_uploaded_files(
                bot, owner, [("real1.png", b"\x89PNG\r\n\x1a\n" + b"0" * 64, "image/png")], title="Пост Ивана"
            )
            rec2 = await storage.publish_uploaded_files(
                bot, other, [("real2.png", b"\x89PNG\r\n\x1a\n" + b"1" * 64, "image/png")], title="LEWD GOD"
            )
            await storage.add_comment(bot, code=rec2.code, text="Отличный пост!", profile=owner)
            await storage.toggle_reaction(bot, owner.id, rec2.code, "👍", actor_name=owner.display_name)

            # Создаём 2 тест-бота и делаем ими публикацию
            bots = await suite.simulator.create_bots(bot, storage, 2)
            self.assertEqual(len(bots), 2)
            test_prof = storage.get_cached_profile(bots[0].user_id)
            self.assertIsNotNone(test_prof)
            assert test_prof is not None
            self.assertTrue(test_prof.is_test_account)
            await storage.publish_uploaded_files(
                bot, test_prof, [("bot.png", b"\x89PNG\r\n\x1a\n" + b"2" * 64, "image/png")], title="Пост бота"
            )

            # Статистика обязана считать 10-значных пользователей РЕАЛЬНЫМИ
            stats = await storage.get_admin_statistics(bot, period="all")
            self.assertEqual(stats["real_users"], 2)
            self.assertEqual(stats["test_users"], 2)
            self.assertEqual(stats["publications"], 2)
            self.assertEqual(stats["test_publications"], 1)

            # Очистка тест-ботов обязана удалить ТОЛЬКО тест-ботов и сохранить 100% данных реальных пользователей
            removed = await suite.simulator.purge_all(bot, storage, protected_ids={8414054937})
            self.assertEqual(removed["profiles"], 2)
            self.assertEqual(removed["publications"], 1)

            self.assertIsNotNone(storage.get_cached_profile(8414054937))
            self.assertIsNotNone(storage.get_cached_profile(5123456789))
            self.assertIsNotNone(await storage.get_publication_by_code(bot, rec1.code))
            kept_rec2 = await storage.get_publication_by_code(bot, rec2.code)
            self.assertIsNotNone(kept_rec2)
            assert kept_rec2 is not None
            self.assertEqual(len(kept_rec2.comments), 1)
            self.assertEqual(kept_rec2.reactions.get("8414054937"), "👍")

            # Проверка экспорта и восстановления резервной копии индекса
            backup = await storage.export_index_bytes(bot)
            storage._by_code.clear()
            storage._profiles.clear()
            restored = await storage.restore_index_bytes(bot, backup)
            self.assertEqual(restored["profiles"], 2)
            self.assertEqual(restored["publications"], 2)

        asyncio.run(_run())



    def test_v85_recover_from_channel_media_and_chunks(self) -> None:
        async def _run() -> None:
            from types import SimpleNamespace
            from bot.services.storage import TelegramChannelStorage, UserProfile, UserProfile

            class _ChannelBot(_FakeBot):
                def __init__(self, channel_id: int) -> None:
                    super().__init__(channel_id)
                    self.channel_msgs: dict[int, Any] = {}
                    self._next_mid = 20

                async def send_message(self, chat_id: int, text: str, **kwargs: Any) -> Any:
                    self._next_mid += 1
                    return SimpleNamespace(message_id=self._next_mid, text=text)

                async def forward_message(self, chat_id: int, from_chat_id: int, message_id: int, **kwargs: Any) -> Any:
                    if message_id not in self.channel_msgs:
                        from aiogram.exceptions import TelegramBadRequest
                        raise TelegramBadRequest("message to forward not found")
                    src = self.channel_msgs[message_id]
                    self._next_mid += 1
                    return SimpleNamespace(
                        message_id=self._next_mid,
                        document=getattr(src, "document", None),
                        photo=getattr(src, "photo", None),
                        video=getattr(src, "video", None),
                        caption=getattr(src, "caption", None),
                        date=1764600000,
                        forward_origin=SimpleNamespace(date=getattr(src, "date", 1764500000)),
                    )

                async def delete_message(self, chat_id: int, message_id: int) -> bool:
                    return True

            bot = _ChannelBot(channel_id=-1005767555918)
            # Альбом из 2 фото с заголовком
            bot.channel_msgs[2] = SimpleNamespace(
                document=SimpleNamespace(file_id="fid_a1", file_unique_id="u_a1", file_name="img1.jpg", mime_type="image/jpeg", file_size=1024),
                caption="LEWD GOD",
                date=1764500100,
            )
            bot.channel_msgs[3] = SimpleNamespace(
                document=SimpleNamespace(file_id="fid_a2", file_unique_id="u_a2", file_name="img2.jpg", mime_type="image/jpeg", file_size=2048),
                caption="",
                date=1764500102,
            )
            # Тестовый файл — должен игнорироваться
            bot.channel_msgs[4] = SimpleNamespace(
                document=SimpleNamespace(file_id="fid_t", file_unique_id="u_t", file_name="test_small.png", mime_type="image/png", file_size=500),
                caption="[TEST] Фото PNG",
                date=1764500200,
            )
            # Видео из 2 чанков + превью
            bot.channel_msgs[5] = SimpleNamespace(
                document=SimpleNamespace(file_id="fid_th", file_unique_id="u_th", file_name="thumb_1.jpg", mime_type="image/jpeg", file_size=300),
                caption="",
                date=1764500500,
            )
            bot.channel_msgs[6] = SimpleNamespace(
                document=SimpleNamespace(file_id="fid_v0", file_unique_id="u_v0", file_name="clip.mp4.part000", mime_type="application/octet-stream", file_size=16000000),
                caption="Клип",
                date=1764500501,
            )
            bot.channel_msgs[7] = SimpleNamespace(
                document=SimpleNamespace(file_id="fid_v1", file_unique_id="u_v1", file_name="clip.mp4.part001", mime_type="application/octet-stream", file_size=5000000),
                caption="",
                date=1764500502,
            )

            storage = TelegramChannelStorage(channel_id=-1005767555918, link_secret=b"test-secret")
            owner = UserProfile(id=8414054937, display_name="Иван", username="Inanich228")
            res = await storage.recover_from_channel(bot, owner_profile=owner, max_scan=50)
            self.assertEqual(res["mode"], "channel_media")
            self.assertEqual(res["restored_publications"], 2)
            self.assertEqual(res["restored_files"], 3)

            pubs = await storage.list_public_publications(bot)
            self.assertEqual(len(pubs), 2)
            titles = {p.title for p in pubs}
            self.assertEqual(titles, {"LEWD GOD", "Клип"})
            clip = next(p for p in pubs if p.title == "Клип")
            self.assertEqual(clip.items[0].media_type, "video")
            self.assertEqual(clip.items[0].thumb_file_id, "fid_th")
            self.assertEqual(clip.items[0].chunk_file_ids, ["fid_v0", "fid_v1"])

        asyncio.run(_run())



    def test_v90_legacy_link_resolution_and_setauthor(self) -> None:
        async def _run() -> None:
            from bot.links import encode_publication_code
            from bot.services.storage import MediaItem, PublicationRecord, TelegramChannelStorage, UserProfile

            bot = _FakeBot(channel_id=-1005767555918)
            storage = TelegramChannelStorage(channel_id=-1005767555918, link_secret=b"test-secret")
            ivan = UserProfile(id=8414054937, display_name="Иван", username="Inanich228")
            frank = UserProfile(id=5123456789, display_name="RealTgName", custom_display_name="Frank 2.0", username="frank20")
            await storage.upsert_profile(bot, ivan)
            await storage.upsert_profile(bot, frank)

            # Восстановленный пост включает 7 msg_ids (6 фото + 1 cover.jpg)
            recovered_mids = [10, 11, 12, 13, 14, 15, 16]
            new_code = encode_publication_code(recovered_mids, b"test-secret")
            rec = PublicationRecord(
                code=new_code,
                msg_ids=recovered_mids,
                owner_id=ivan.id,
                kind="album",
                count=7,
                caption="LEWD GOD",
                created_at="2026-11-28T00:00:00+00:00",
                title="LEWD GOD",
                author_name="Иван",
                items=[MediaItem(file_id=f"f{m}", file_unique_id=f"u{m}", msg_id=m) for m in recovered_mids],
            )
            storage._users[str(ivan.id)] = [rec]
            storage._by_code[new_code] = rec
            storage._loaded = True

            # Старая ссылка была закодирована из 6 msg_ids ([10..15]) — должна открывать восстановленный пост!
            old_code = encode_publication_code([10, 11, 12, 13, 14, 15], b"test-secret")
            self.assertNotEqual(old_code, new_code)
            resolved = await storage.get_publication_by_code(bot, old_code)
            self.assertIsNotNone(resolved)
            assert resolved is not None
            self.assertEqual(resolved.title, "LEWD GOD")

            # Переназначение автора по названию поста и имени пользователя
            res = await storage.admin_reassign_publication_author(bot, "LEWD GOD", "Frank 2.0")
            self.assertEqual(res["new_author_id"], frank.id)
            self.assertEqual(res["new_author_name"], "Frank 2.0")
            self.assertEqual(resolved.owner_id, frank.id)
            self.assertEqual(len(storage._users.get(str(ivan.id), [])), 0)
            self.assertEqual(len(storage._users.get(str(frank.id), [])), 1)

        asyncio.run(_run())



    def test_v91_auto_author_and_exact_link_recovery(self) -> None:
        async def _run() -> None:
            from types import SimpleNamespace
            from bot.links import encode_publication_code
            from bot.services.storage import TelegramChannelStorage, UserProfile, UserProfile

            class _MetaChannelBot(_FakeBot):
                def __init__(self, channel_id: int) -> None:
                    super().__init__(channel_id)
                    self.channel_msgs: dict[int, Any] = {}
                    self._next_mid = 30

                async def send_message(self, chat_id: int, text: str, **kwargs: Any) -> Any:
                    self._next_mid += 1
                    return SimpleNamespace(message_id=self._next_mid, text=text)

                async def forward_message(self, chat_id: int, from_chat_id: int, message_id: int, **kwargs: Any) -> Any:
                    if message_id not in self.channel_msgs:
                        from aiogram.exceptions import TelegramBadRequest
                        raise TelegramBadRequest("not found")
                    src = self.channel_msgs[message_id]
                    self._next_mid += 1
                    return SimpleNamespace(
                        message_id=self._next_mid,
                        document=src.document,
                        caption=src.caption,
                        date=1764600000,
                        forward_origin=SimpleNamespace(date=src.date),
                    )

                async def delete_message(self, chat_id: int, message_id: int) -> bool:
                    return True

            bot = _MetaChannelBot(channel_id=-1005767555918)
            bot.channel_msgs[10] = SimpleNamespace(
                document=SimpleNamespace(file_id="f10", file_unique_id="u10", file_name="p1.jpg", mime_type="image/jpeg", file_size=1000),
                caption="LEWD GOD\n#fp_meta uid=5123456789 author=Frank 2.0",
                date=1764500100,
            )
            bot.channel_msgs[11] = SimpleNamespace(
                document=SimpleNamespace(file_id="f11", file_unique_id="u11", file_name="p2.jpg", mime_type="image/jpeg", file_size=1000),
                caption="",
                date=1764500101,
            )
            bot.channel_msgs[12] = SimpleNamespace(
                document=SimpleNamespace(file_id="f12", file_unique_id="u12", file_name="cover.jpg", mime_type="image/jpeg", file_size=500),
                caption="",
                date=1764500102,
            )

            storage = TelegramChannelStorage(channel_id=-1005767555918, link_secret=b"test-secret")
            admin = UserProfile(id=8414054937, display_name="Иван", username="Inanich228")
            res = await storage.recover_from_channel(bot, owner_profile=admin, max_scan=50)
            self.assertEqual(res["restored_publications"], 1)

            orig_code = encode_publication_code([10, 11], b"test-secret")
            rec = await storage.get_publication_by_code(bot, orig_code)
            self.assertIsNotNone(rec)
            assert rec is not None
            self.assertEqual(rec.code, orig_code)
            self.assertEqual(rec.title, "LEWD GOD")
            self.assertEqual(rec.owner_id, 5123456789)
            self.assertEqual(rec.author_name, "Frank 2.0")
            self.assertIsNotNone(rec.cover_item)

        asyncio.run(_run())



    def test_v97_safe_merge_audit_and_multi_account_visibility(self) -> None:
        async def _run() -> None:
            from bot.links import encode_publication_code
            from bot.services.storage import MediaItem, PublicationRecord, TelegramChannelStorage, UserProfile

            bot = _FakeBot(channel_id=-1005767555918)
            # 1) Создаём "старый бэкап" с 10-значным Frank 2.0, описанием, хэштегами, лайками и комментариями
            old_st = TelegramChannelStorage(channel_id=-1005767555918, link_secret=b"test-secret")
            frank = UserProfile(
                id=5123456789,
                display_name="FrankTg",
                custom_display_name="Frank 2.0",
                username="frank20",
                photo_url="https://example.com/frank.jpg",
            )
            await old_st.upsert_profile(bot, frank)
            old_code = encode_publication_code([10, 11, 12], b"test-secret")
            old_rec = PublicationRecord(
                code=old_code,
                msg_ids=[10, 11, 12],
                owner_id=frank.id,
                kind="album",
                count=3,
                caption="LEWD GOD",
                title="LEWD GOD",
                description="Оригинальное описание",
                hashtags=["game", "art"],
                author_name="Frank 2.0",
                views=791,
                reactions={"930687295": "👍"},
                created_at="2026-11-28T10:00:00+00:00",
                items=[MediaItem(file_id=f"f{m}", file_unique_id=f"u{m}", msg_id=m) for m in (10, 11, 12)],
            )
            old_st._users[str(frank.id)] = [old_rec]
            old_st._by_code[old_code] = old_rec
            old_st._loaded = True
            backup_bytes = old_st._serialize_index()

            # 2) Текущая база после потери: 9-значный юзер + новый 10-значный юзер + пост LEWD GOD записан на Ивана без описания
            cur_st = TelegramChannelStorage(channel_id=-1005767555918, link_secret=b"test-secret")
            ivan = UserProfile(id=8414054937, display_name="Иван", username="Inanich228")
            u9 = UserProfile(id=930687295, display_name="User9")
            await cur_st.upsert_profile(bot, ivan)
            await cur_st.upsert_profile(bot, u9)
            rec_cur = PublicationRecord(
                code=encode_publication_code([10, 11, 12, 13], b"test-secret"),
                msg_ids=[10, 11, 12, 13],
                owner_id=ivan.id,
                kind="album",
                count=4,
                caption="LEWD GOD",
                title="LEWD GOD",
                author_name="Иван",
                created_at="2026-11-28T10:00:00+00:00",
                items=[MediaItem(file_id=f"f{m}", file_unique_id=f"u{m}", msg_id=m) for m in (10, 11, 12, 13)],
            )
            cur_st._users[str(ivan.id)] = [rec_cur]
            cur_st._by_code[rec_cur.code] = rec_cur
            cur_st._loaded = True

            # 3) Безопасное слияние: не удаляет Ивана и User9, восстанавливает Frank 2.0, переносит авторство, без дубликатов!
            summary = await cur_st.merge_index_bytes(bot, backup_bytes, save_rollback_backup=True)
            self.assertEqual(summary["profiles"], 3)
            self.assertEqual(summary["publications"], 1)
            self.assertEqual(summary["enriched_publications"], 1)

            # Старая ссылка работает и ведёт на LEWD GOD с автором Frank 2.0
            resolved = await cur_st.get_publication_by_code(bot, old_code)
            self.assertIsNotNone(resolved)
            assert resolved is not None
            self.assertEqual(resolved.owner_id, frank.id)
            self.assertEqual(resolved.author_name, "Frank 2.0")
            self.assertEqual(resolved.description, "Оригинальное описание")
            self.assertEqual(resolved.views, 791)

            # Проверка видимости под 3 разными аккаунтами (админ, автор, сторонний зритель)
            for viewer_id in (ivan.id, frank.id, u9.id):
                feed, total, _ = await cur_st.list_recommended_feed(bot, tab="fresh", viewer_id=viewer_id, limit=20)
                self.assertEqual(total, 1)
                self.assertEqual(feed[0].title, "LEWD GOD")

            # Проверка аудита БД
            audit = await cur_st.audit_database(bot)
            self.assertEqual(audit["total_profiles"], 3)
            self.assertEqual(audit["ids_9_or_less"], 1)
            self.assertEqual(audit["ids_10_or_more"], 2)
            self.assertEqual(audit["missing_author_profile"], 0)
            self.assertEqual(audit["missing_media"], 0)
            self.assertEqual(audit["duplicate_publications"], 0)
            self.assertEqual(audit["restricted_visibility"], 0)
            self.assertEqual(audit["valid_links"], 1)

        asyncio.run(_run())



    def test_v98_reliable_post_save_all_10_scenarios(self) -> None:
        async def _run() -> None:
            from bot.services.storage import TelegramChannelStorage, UserProfile, UserProfile

            bot = _FakeBot(channel_id=-1005767555918)
            st = TelegramChannelStorage(channel_id=-1005767555918, link_secret=b"test-secret")
            author = UserProfile(id=5123456789, display_name="Frank 2.0", username="frank20")
            viewer = UserProfile(id=930687295, display_name="ViewerUser", username="viewer1")
            await st.upsert_profile(bot, author)
            await st.upsert_profile(bot, viewer)

            png = b"\x89PNG\r\n\x1a\n" + b"A" * 128
            mp4 = b"\x00\x00\x00\x18ftypmp42" + b"B" * 256

            # Сценарий 2: пост с 1 фото
            rec1 = await st.publish_uploaded_files(bot, author, [("p1.png", png, "image/png")], title="Один кадр")
            self.assertEqual(len(rec1.items), 1)
            orig_code_1 = rec1.code

            # Сценарий 1 и 8: сохранение текста, описания и хэштегов без повторной загрузки медиа
            upd1 = await st.update_publication(
                bot, author.id, orig_code_1,
                title="Один кадр (ред.)", description="Новое описание #testtag", hashtags="#game #art",
            )
            self.assertEqual(upd1.code, orig_code_1)
            self.assertEqual(upd1.owner_id, author.id)
            self.assertIn("game", upd1.hashtags)
            self.assertIn("art", upd1.hashtags)

            # Сценарий 3: пост с несколькими фото
            rec_photos = await st.publish_uploaded_files(
                bot, author, [(f"ph{i}.png", png, "image/png") for i in range(4)], title="Фотоальбом"
            )
            self.assertEqual(len(rec_photos.items), 4)

            # Сценарий 4: пост с несколькими видео
            rec_vids = await st.publish_uploaded_files(
                bot, author, [(f"v{i}.mp4", mp4, "video/mp4") for i in range(3)], title="Видеоальбом"
            )
            self.assertEqual(len(rec_vids.items), 3)
            self.assertTrue(all(it.media_type == "video" for it in rec_vids.items))

            # Сценарий 5: большой альбом (12 фото + 4 видео = 16 медиа) + сохранение при медленном Telegram
            big_files = [(f"bp{i}.png", png, "image/png") for i in range(12)] + [
                (f"bv{i}.mp4", mp4, "video/mp4") for i in range(4)
            ]
            rec_big = await st.publish_uploaded_files(bot, author, big_files, title="Большой альбом")
            self.assertEqual(len(rec_big.items), 16)
            big_code = rec_big.code

            # Сценарий 6: удаление одного медиафайла из существующего поста (ссылка и автор сохраняются)
            deleted_all, after_del = await st.delete_photo_from_publication(bot, author.id, big_code, 2)
            self.assertFalse(deleted_all)
            self.assertIsNotNone(after_del)
            assert after_del is not None
            self.assertEqual(after_del.code, big_code)
            self.assertEqual(after_del.owner_id, author.id)
            self.assertEqual(len(after_del.items), 15)

            # Сценарий 7: добавление нового медиафайла в существующий пост без потери старых
            after_add = await st.append_uploaded_files(bot, author.id, big_code, [("extra.mp4", mp4, "video/mp4")])
            self.assertEqual(after_add.code, big_code)
            self.assertEqual(after_add.owner_id, author.id)
            self.assertEqual(len(after_add.items), 16)

            # Сценарий 9: временная ошибка Telegram при сохранении -> не падает с 504, данные сохраняются, повтор идемпотентен
            orig_flush = st._flush_index_bytes
            async def _failing_flush(b, d, s):
                raise TimeoutError("simulated telegram timeout")
            st._flush_index_bytes = _failing_flush  # type: ignore[method-assign]
            try:
                upd_retry = await st.update_publication(
                    bot, author.id, big_code, description="Обновлено при лаге Telegram", hashtags="#bigalbum"
                )
                self.assertEqual(upd_retry.description, "Обновлено при лаге Telegram")
                self.assertEqual(upd_retry.code, big_code)
            finally:
                st._flush_index_bytes = orig_flush  # type: ignore[method-assign]
            # Повторное сохранение после восстановления Telegram
            upd_ok = await st.update_publication(
                bot, author.id, big_code, description="Обновлено при лаге Telegram", hashtags="#bigalbum"
            )
            self.assertEqual(upd_ok.code, big_code)
            self.assertEqual(len(st._users[str(author.id)]), 4)  # дубликатов не создано

            # Сценарий 10: открытие отредактированного поста другим пользователем
            opened_by_other = await st.get_publication_by_code(bot, big_code)
            self.assertIsNotNone(opened_by_other)
            assert opened_by_other is not None
            self.assertEqual(opened_by_other.description, "Обновлено при лаге Telegram")
            self.assertEqual(len(opened_by_other.items), 16)
            feed_other, total_other, _ = await st.list_recommended_feed(bot, tab="fresh", viewer_id=viewer.id, limit=20)
            self.assertEqual(total_other, 4)
            self.assertTrue(any(r.code == big_code for r in feed_other))

        asyncio.run(_run())



    def test_v99_search_and_setauthor_by_custom_display_name(self) -> None:
        async def _run() -> None:
            from bot.services.storage import TelegramChannelStorage, UserProfile, UserProfile

            bot = _FakeBot(channel_id=-1005767555918)
            st = TelegramChannelStorage(channel_id=-1005767555918, link_secret=b"test-secret")
            frank = UserProfile(id=5123456789, display_name="TelegramOrigName", username="tg_orig")
            await st.upsert_profile(bot, frank)
            # Пользователь задаёт кастомное имя "Frank 2.0" и кастомный юзернейм "frank_custom"
            await st.update_user_profile(bot, frank.id, {"display_name": "Frank 2.0", "custom_username": "frank_custom"})

            png = b"\x89PNG\r\n\x1a\n" + b"Z" * 96
            rec = await st.publish_uploaded_files(bot, frank, [("a.png", png, "image/png")], title="Тест кастомного имени")
            # Симулируем устаревшее author_name на посте
            rec.author_name = "TelegramOrigName"

            # 1) Поиск в ленте по кастомному имени "Frank 2.0" и кастомному @frank_custom находит пост!
            found_by_custom, cnt1, _ = await st.list_recommended_feed(bot, tab="fresh", query="Frank 2.0")
            self.assertEqual(cnt1, 1)
            self.assertEqual(found_by_custom[0].code, rec.code)

            found_by_u, cnt2, _ = await st.list_recommended_feed(bot, tab="fresh", query="@frank_custom")
            self.assertEqual(cnt2, 1)

            # 2) /finduser находит по кастомному имени (включая без пробела "Frank2.0")
            users_hit = await st.search_profiles_by_query(bot, "Frank 2.0")
            self.assertEqual(len(users_hit), 1)
            self.assertEqual(users_hit[0]["id"], frank.id)
            users_compact = await st.search_profiles_by_query(bot, "Frank2.0")
            self.assertEqual(len(users_compact), 1)

            # 3) /setauthor находит по кастомному имени даже без пробела
            res = await st.admin_reassign_publication_author(bot, rec.code, "Frank2.0")
            self.assertEqual(res["new_author_id"], frank.id)
            self.assertEqual(res["new_author_name"], "Frank 2.0")

        asyncio.run(_run())



    def test_v100_username_regex_js_render_and_nfkc_unicode_font_search(self) -> None:
        from bot.web.miniapp import render_miniapp_html
        html_out = render_miniapp_html("", "FrankPhoto_bot", "")
        self.assertIn("{1,32}", html_out)
        self.assertNotIn("{1, 32}", html_out)

        async def _run() -> None:
            from bot.services.storage import TelegramChannelStorage, UserProfile, UserProfile
            bot = _FakeBot(channel_id=-1005767555918)
            st = TelegramChannelStorage(channel_id=-1005767555918, link_secret=b"test-secret")
            fancy = UserProfile(id=8837936398, display_name="𝙵𝚛𝚊𝚗𝚔 𝟸.𝟶", username="FrankSS67")
            await st.upsert_profile(bot, fancy)
            png = b"\x89PNG\r\n\x1a\n" + b"Q" * 64
            rec = await st.publish_uploaded_files(bot, fancy, [("f.png", png, "image/png")], title="LEWD GOD")

            found = await st.search_profiles_by_query(bot, "Frank 2.0")
            self.assertEqual(len(found), 1)
            self.assertEqual(found[0]["id"], 8837936398)

            res = await st.admin_reassign_publication_author(bot, "LEWD GOD", "Frank 2.0")
            self.assertEqual(res["new_author_id"], 8837936398)

            feed_hit, cnt, _ = await st.list_recommended_feed(bot, tab="fresh", query="Frank 2.0")
            self.assertEqual(cnt, 1)
            self.assertEqual(feed_hit[0].code, rec.code)

        asyncio.run(_run())



    def test_v101_video_avatar_video_banner_full_cover_and_persistence(self) -> None:
        from bot.web.miniapp import render_miniapp_html
        html_out = render_miniapp_html("", "FrankPhoto_bot", "")
        # Проверяем полноразмерную обложку на всю площадь профиля, видеоаватар и видеообложку
        self.assertIn("position: absolute;\n      inset: 0;\n      width: 100%;\n      height: 100%;", html_out)
        self.assertIn("prof-banner-media", html_out)
        self.assertIn("peUploadVideoAvatarBtn", html_out)
        self.assertIn("peUploadVideoBannerBtn", html_out)
        self.assertIn("_ensureAutoplayVideo", html_out)

        async def _run() -> None:
            from bot.services.storage import TelegramChannelStorage, UserProfile, UserProfile
            bot = _FakeBot(channel_id=-1005767555918)
            st = TelegramChannelStorage(channel_id=-1005767555918, link_secret=b"test-secret")
            u = UserProfile(id=8837936398, display_name="Frank 2.0", username="FrankSS67")
            viewer = UserProfile(id=930687295, display_name="Viewer")
            await st.upsert_profile(bot, u)
            await st.upsert_profile(bot, viewer)

            png = b"\x89PNG\r\n\x1a\n" + b"P" * 128
            mp4 = b"\x00\x00\x00\x18ftypmp42" + b"V" * 256

            # 1) Обычная аватарка (фото)
            p_img_av = await st.upload_profile_media(bot, u.id, "avatar", "av.png", png, "image/png")
            self.assertEqual(p_img_av.to_public_dict()["avatar_media_type"], "photo")

            # 2) Видеоаватарка (MP4)
            p_vid_av = await st.upload_profile_media(bot, u.id, "avatar", "av.mp4", mp4, "video/mp4")
            pub_av = p_vid_av.to_public_dict()
            self.assertEqual(pub_av["avatar_media_type"], "video")
            self.assertIn("/media/profile/8837936398/avatar", pub_av["photo_url"])

            # 3) Обычная обложка (фото)
            p_img_bn = await st.upload_profile_media(bot, u.id, "banner", "bn.png", png, "image/png")
            self.assertEqual(p_img_bn.to_public_dict()["banner_media_type"], "photo")

            # 4) Видеообложка (MP4)
            p_vid_bn = await st.upload_profile_media(bot, u.id, "banner", "bn.mp4", mp4, "video/mp4")
            pub_bn = p_vid_bn.to_public_dict()
            self.assertEqual(pub_bn["banner_media_type"], "video")
            self.assertIn("/media/profile/8837936398/banner", pub_bn["banner_url"])

            # 5) Сохранение после полного перезапуска (холодный старт нового экземпляра storage)
            cold = TelegramChannelStorage(channel_id=-1005767555918, link_secret=b"test-secret")
            author_view = await cold.get_author_profile(bot, u.id, viewer_id=viewer.id)
            self.assertEqual(author_view["avatar_media_type"], "video")
            self.assertEqual(author_view["banner_media_type"], "video")
            self.assertTrue(author_view["photo_url"].startswith("/media/profile/8837936398/avatar"))
            self.assertTrue(author_view["banner_url"].startswith("/media/profile/8837936398/banner"))

            # 6) Удаление видеоаватарки и видеообложки
            cleared = await cold.update_user_profile(bot, u.id, {"reset_avatar": True, "clear_banner": True})
            cd = cleared.to_public_dict()
            self.assertEqual(cd["avatar_media_type"], "photo")
            self.assertEqual(cd["banner_media_type"], "photo")
            self.assertEqual(cd["banner_url"], "")

        asyncio.run(_run())



    def test_v102_unlimited_chunked_profile_video_and_no_18mb_cap(self) -> None:
        from bot.web.miniapp import render_miniapp_html
        html_out = render_miniapp_html("", "FrankPhoto_bot", "")
        self.assertNotIn("Видео для профиля должно быть до 18 МБ", html_out)
        self.assertNotIn("превышает допустимый размер 500 МБ", html_out)
        self.assertIn("uploadProfileFileChunked", html_out)

        async def _run() -> None:
            from bot.services.storage import TelegramChannelStorage, UserProfile, UserProfile
            bot = _FakeBot(channel_id=-1005767555918)
            st = TelegramChannelStorage(channel_id=-1005767555918, link_secret=b"test-secret")
            # Уменьшаем размер чанка для быстрого теста, симулируя файл > TELEGRAM_SINGLE_LIMIT_BYTES
            st.TELEGRAM_SINGLE_LIMIT_BYTES = 1024
            st.TELEGRAM_CHUNK_BYTES = 512
            u = UserProfile(id=8837936398, display_name="Frank 2.0", username="FrankSS67")
            viewer = UserProfile(id=930687295, display_name="Viewer")
            await st.upsert_profile(bot, u)
            await st.upsert_profile(bot, viewer)

            big_mp4 = b"\x00\x00\x00\x18ftypmp42" + b"X" * 1600  # > 1024 -> 4 lossless чанка по 512 Б

            # 1) Крупная видеоаватарка без сжатия и без ограничения 18 МБ
            p_av = await st.upload_profile_media(bot, u.id, "avatar", "huge_avatar.mp4", big_mp4, "video/mp4")
            self.assertEqual(p_av.avatar_mime_type, "video/mp4")
            self.assertGreaterEqual(len(p_av.avatar_chunk_file_ids), 3)
            self.assertEqual(p_av.avatar_file_size, len(big_mp4))
            self.assertEqual(p_av.to_public_dict()["avatar_media_type"], "video")

            # 2) Крупная видеообложка без сжатия
            p_bn = await st.upload_profile_media(bot, u.id, "banner", "huge_banner.mp4", big_mp4, "video/mp4")
            self.assertGreaterEqual(len(p_bn.banner_chunk_file_ids), 3)
            self.assertEqual(p_bn.banner_file_size, len(big_mp4))
            self.assertEqual(p_bn.to_public_dict()["banner_media_type"], "video")

            # 3) После перезапуска другой пользователь видит чанкованные видеоаватар и видеообложку
            cold = TelegramChannelStorage(channel_id=-1005767555918, link_secret=b"test-secret")
            author_view = await cold.get_author_profile(bot, u.id, viewer_id=viewer.id)
            self.assertEqual(author_view["avatar_media_type"], "video")
            self.assertEqual(author_view["banner_media_type"], "video")

            av_item = await cold.get_profile_media_item(bot, u.id, "avatar")
            bn_item = await cold.get_profile_media_item(bot, u.id, "banner")
            self.assertIsNotNone(av_item)
            self.assertIsNotNone(bn_item)
            assert av_item is not None and bn_item is not None
            self.assertGreaterEqual(len(av_item.chunk_file_ids), 3)
            self.assertGreaterEqual(len(bn_item.chunk_file_ids), 3)

        asyncio.run(_run())



    def test_v103_edit_post_cover_index_and_custom_cover(self) -> None:
        from api.webhook import _album_to_card
        from bot.web.miniapp import render_miniapp_html
        html_out = render_miniapp_html("", "FrankPhoto_bot", "")
        self.assertIn("editCustomCoverBtn", html_out)
        self.assertIn("editCoverIndex", html_out)

        async def _run() -> None:
            from bot.services.storage import TelegramChannelStorage, UserProfile, UserProfile
            bot = _FakeBot(channel_id=-1005767555918)
            st = TelegramChannelStorage(channel_id=-1005767555918, link_secret=b"test-secret")
            author = UserProfile(id=8837936398, display_name="Frank 2.0")
            await st.upsert_profile(bot, author)
            png = b"\x89PNG\r\n\x1a\n" + b"C" * 128
            rec = await st.publish_uploaded_files(
                bot, author, [("p0.png", png, "image/png"), ("p1.png", png, "image/png"), ("p2.png", png, "image/png")], title="Album"
            )
            orig_code = rec.code

            # 1) Выбор 3-го фото (index=2) как обложки — _album_to_card обязан вернуть /media/<code>/2!
            upd = await st.update_publication(bot, author.id, orig_code, cover_index=2)
            self.assertEqual(upd.cover_index, 2)
            card1 = _album_to_card(upd)
            self.assertEqual(card1["cover_url"], f"/media/{orig_code}/2")

            # 2) Загрузка отдельного кастомного превью — ссылка поста и файлы сохраняются, _album_to_card ведёт на /cover
            upd2 = await st.update_publication_cover(bot, author.id, orig_code, "my_cover.png", png, "image/png")
            self.assertEqual(upd2.code, orig_code)
            self.assertEqual(len(upd2.items), 3)
            self.assertIsNotNone(upd2.cover_item)
            card2 = _album_to_card(upd2)
            self.assertTrue(card2["cover_url"].startswith(f"/media/{orig_code}/cover"))

        asyncio.run(_run())



    def test_v104_auto_resize_description_textarea(self) -> None:
        from bot.web.miniapp import render_miniapp_html
        html_out = render_miniapp_html("", "FrankPhoto_bot", "")
        self.assertIn("function autoResizeTextarea(el)", html_out)
        self.assertIn('id="uploadDesc" class="textarea auto-grow"', html_out)
        self.assertIn('id="editDescInput" class="textarea auto-grow"', html_out)
        self.assertIn(".textarea.auto-grow { overflow-y: hidden; resize: none; max-height: none;", html_out)



    async def test_v105_profile_comments_edit_and_profile_music(self) -> None:
        """v105: комментарии профиля (вкладка, редактирование, приватность, антиспам) и личная музыка профиля."""
        import tempfile
        from pathlib import Path
        from bot.services.storage import TelegramChannelStorage, UserProfile
        from bot.web.miniapp import render_miniapp_html

        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        for marker in [
            "Версия: v110",
            'id="myProfTabComments"',
            'id="myProfCommentsPane"',
            'id="myCommentForm"',
            'id="myProfileMusicBox"',
            'id="authorProfileMusicBox"',
            'id="peMusicEnabled"',
            'id="peTracksList"',
            'id="peUploadTrackBtn"',
            "renderProfileMusicPlayer",
            "renderMyProfileComments",
        ]:
            self.assertIn(marker, html)
        self.assertNotIn('id="myProfTabReposted"', html)

        async def _run() -> None:
            bot = _FakeBot(-1005767555918)
            st = TelegramChannelStorage(-1005767555918, b"secret")
            owner_p = UserProfile(id=101, display_name="Owner", username="owner_u")
            guest_p = UserProfile(id=202, display_name="Guest", username="guest_u")
            await st.upsert_profile(bot, owner_p)
            await st.upsert_profile(bot, guest_p)

            # 1. Комментарий + редактирование + антиспам-кулдаун
            c1 = await st.add_profile_comment(bot, 101, guest_p, "Привет, крутой профиль!")
            self.assertEqual(c1["author_username"], "guest_u")
            self.assertEqual(c1["edited_at"], "")

            with self.assertRaises(Exception):
                await st.add_profile_comment(bot, 101, guest_p, "Спам сразу следом")

            edited = await st.edit_profile_comment(bot, 101, c1["id"], 202, "Привет, очень крутой профиль!")
            self.assertEqual(edited["text"], "Привет, очень крутой профиль!")
            self.assertTrue(bool(edited["edited_at"]))

            # Чужой пользователь не может редактировать чужой комментарий
            with self.assertRaises(Exception):
                await st.edit_profile_comment(bot, 101, c1["id"], 101, "Подмена")

            # 2. Отключение комментариев запрещает чужим, но не удаляет существующие и позволяет владельцу писать
            await st.update_user_profile(bot, 101, {"profile_comments_enabled": False})
            with self.assertRaises(Exception):
                await st.add_profile_comment(bot, 101, guest_p, "Попытка при выкл")
            c_own = await st.add_profile_comment(bot, 101, owner_p, "Закреп от владельца")
            self.assertEqual(c_own["user_id"], 101)
            self.assertEqual(len(st._profiles["101"].profile_comments), 2)

            # 3. Музыка профиля: добавление, переименование, порядок, главный трек, удаление
            with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp1:
                tmp1.write(b"ID3" + b"\x00" * 2048)
                p1_path = Path(tmp1.name)
            try:
                prof = await st.add_profile_track(
                    bot, 101, "track1.mp3", p1_path, "audio/mpeg",
                    title="Night Drive", artist="Synthwave",
                    cover_tuple=("cover.png", b"\x89PNG\r\n\x1a\n" + b"\x00" * 100, "image/png"),
                )
            finally:
                p1_path.unlink(missing_ok=True)
            self.assertEqual(len(prof.profile_tracks), 1)
            tid1 = prof.profile_tracks[0]["id"]
            self.assertEqual(prof.primary_track_id, tid1)
            self.assertIsNotNone(await st.get_profile_track_media_item(bot, 101, tid1, is_cover=False))
            self.assertIsNotNone(await st.get_profile_track_media_item(bot, 101, tid1, is_cover=True))

            prof = await st.add_profile_track(
                bot, 101, "track2.ogg", b"OggS" + b"\x00" * 1024, "audio/ogg",
                title="Second Track", artist="Artist 2",
            )
            self.assertEqual(len(prof.profile_tracks), 2)
            tid2 = prof.profile_tracks[1]["id"]

            prof = await st.update_profile_track(bot, 101, tid2, title="Renamed 2", set_primary=True, move_dir="up")
            self.assertEqual(prof.primary_track_id, tid2)
            self.assertEqual(prof.profile_tracks[0]["id"], tid2)
            self.assertEqual(prof.profile_tracks[0]["title"], "Renamed 2")

            pub = prof.to_public_dict()
            self.assertTrue(pub["profile_music_enabled"])
            self.assertEqual(len(pub["profile_tracks"]), 2)
            self.assertIn(f"/media/profile/101/track/{tid2}", pub["profile_tracks"][0]["audio_url"])

            prof = await st.delete_profile_track(bot, 101, tid2)
            self.assertEqual(len(prof.profile_tracks), 1)
            self.assertEqual(prof.primary_track_id, tid1)

        await _run()



    async def test_v106_profile_music_end_to_end_persistence_and_public_playback(self) -> None:
        """v106: полный сценарий музыки профиля — загрузка аудио (.aac без MIME) -> добавление трека -> сохранение профиля -> перезапуск/новый инстанс -> просмотр и воспроизведение другим пользователем."""
        from bot.services.storage import TelegramChannelStorage, UserProfile
        from bot.web.miniapp import render_miniapp_html

        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        self.assertIn("Версия: v110", html)
        self.assertIn("Вы выбрали аудиофайл, но не нажали «Добавить трек»", html)

        bot = _FakeBot(-1005767555918)
        st = TelegramChannelStorage(-1005767555918, b"secret")
        owner = UserProfile(id=101, display_name="Owner", username="owner_u")
        other = UserProfile(id=202, display_name="Listener", username="listener_u")
        await st.upsert_profile(bot, owner)
        await st.upsert_profile(bot, other)

        # 1. Загружаем .aac файл с пустым MIME (частый кейс Android Telegram WebView)
        saved_p = await st.add_profile_track(
            bot,
            101,
            "my_song.aac",
            b"\xff\xf1\x50\x80" + b"\x00" * 2048,
            "",
            title="Cyber Track",
            artist="Frank",
        )
        self.assertEqual(len(saved_p.profile_tracks), 1)
        tid = saved_p.profile_tracks[0]["id"]
        self.assertEqual(saved_p.profile_tracks[0]["mime_type"], "audio/aac")
        self.assertEqual(saved_p.primary_track_id, tid)

        # 2. Сохраняем профиль (PATCH /api/profile) — треки не должны пропасть
        saved_p = await st.update_user_profile(bot, 101, {"bio": "Музыкальный профиль", "profile_music_enabled": True})
        self.assertEqual(len(saved_p.profile_tracks), 1)

        # 3. Имитируем перезагрузку сервера / открытие с другого устройства (новый TelegramChannelStorage из того же канала)
        st2 = TelegramChannelStorage(-1005767555918, b"secret")
        pub_view = await st2.get_author_profile(bot, 101, viewer_id=202)
        self.assertTrue(pub_view["profile_music_enabled"])
        self.assertEqual(len(pub_view["profile_tracks"]), 1)
        tr_pub = pub_view["profile_tracks"][0]
        self.assertEqual(tr_pub["id"], tid)
        self.assertEqual(tr_pub["title"], "Cyber Track")
        self.assertEqual(tr_pub["artist"], "Frank")
        self.assertEqual(tr_pub["audio_url"], f"/media/profile/101/track/{tid}")
        self.assertTrue(tr_pub["is_primary"])

        # 4. Проверяем, что другой пользователь может получить реальный медиафайл трека для воспроизведения
        media_item = await st2.get_profile_track_media_item(bot, 101, tid, is_cover=False)
        self.assertIsNotNone(media_item)
        assert media_item is not None
        self.assertTrue(bool(media_item.file_id))
        self.assertEqual(media_item.mime_type, "audio/aac")

        # 5. Выключение показа музыки скрывает флаг, но не удаляет треки из БД
        await st2.update_user_profile(bot, 101, {"profile_music_enabled": False})
        pub_hidden = await st2.get_author_profile(bot, 101, viewer_id=202)
        self.assertFalse(pub_hidden["profile_music_enabled"])
        self.assertEqual(len(pub_hidden["profile_tracks"]), 1)



    async def test_v108_premium_music_player_track_page_download_and_no_volume_control(self) -> None:
        """v108: единые векторные SVG-иконки, отсутствие громкости в профиле, страница композиции и скачивание оригинала."""
        from bot.services.storage import TelegramChannelStorage, UserProfile
        from bot.web.miniapp import render_miniapp_html

        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        for marker in [
            "Версия: v110",
            'id="trackDetailModal"',
            'id="tdDownloadBtn"',
            "openTrackDetailModal",
            "downloadProfileTrack",
            "FP_MUSIC_ICONS",
            "fp-eq-bars",
            "fp-play-morph",
        ]:
            self.assertIn(marker, html)
        # Убраны громкость и стандартные системные эмодзи из музыкального блока
        self.assertNotIn("prof-music-vol-row", html)
        self.assertNotIn('data-role="vol"', html)
        self.assertNotIn("<span>🔊</span>", html)

        bot = _FakeBot(-1005767555918)
        st = TelegramChannelStorage(-1005767555918, b"secret")
        await st.upsert_profile(bot, UserProfile(id=501, display_name="DJ", username="dj_frank"))
        prof = await st.add_profile_track(
            bot, 501, "theme.mp3", b"ID3" + b"\x00" * 1024, "audio/mpeg",
            title="Midnight City", artist="M83",
        )
        pub = prof.to_public_dict()
        tr = pub["profile_tracks"][0]
        self.assertEqual(tr["download_url"], f"/media/profile/501/track/{tr['id']}?download=1")
        item = await st.get_profile_track_media_item(bot, 501, tr["id"], is_cover=False)
        self.assertIsNotNone(item)
        assert item is not None
        self.assertEqual(item.filename, "M83 - Midnight City.mp3")



    async def test_v109_smart_media_prefetch_and_three_tier_cache(self) -> None:
        """v109: умная предзагрузка медиа (лента 3-5 постов, видео Range, профили, 3-уровневый кэш L1/L2/Telegram)."""
        from bot.web.miniapp import render_miniapp_html
        from api.webhook import _RUNTIME

        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        for marker in [
            "Версия: v110",
            "FrankPhotoPrefetch",
            "frankphoto-media-v109",
            "PREFETCH_AHEAD = 4",
            "prefetchFeedWindow",
            "prefetchVideoHead",
            "prefetchAlbumAround",
            "prefetchProfileAssets",
            "bytes=0-${rangeEnd}",
            "/api/prefetch",
            "pruneL2Cache",
            "clearL1",
            "isConstrainedNetwork",
        ]:
            self.assertIn(marker, html)

        # Проверяем наличие методов дедупликации и фонового прогрева в _BotRuntime (без дублирования оригиналов на диск)
        self.assertTrue(hasattr(_RUNTIME, "warm_prefetch_batch"))
        self.assertTrue(hasattr(_RUNTIME, "_fetch_telegram_chunk_bytes_locked"))
        rt = _RUNTIME
        # Пустой запрос не вызывает ошибок
        empty_res = rt.warm_prefetch_batch([], [])
        self.assertEqual(empty_res.get("queued_file_ids"), 0)



    def test_v110_github_actions_cicd_and_deploy_scripts(self) -> None:
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        workflow_path = root / ".github" / "workflows" / "deploy.yml"
        deploy_script = root / "deploy" / "deploy.sh"
        rollback_script = root / "deploy" / "rollback.sh"
        setup_script = root / "deploy" / "setup_vds_cicd.sh"
        gitignore_path = root / ".gitignore"

        for path in [workflow_path, deploy_script, rollback_script, setup_script, gitignore_path]:
            self.assertTrue(path.is_file(), f"Missing CI/CD file: {path}")

        wf = workflow_path.read_text(encoding="utf-8")
        for token in [
            "branches:",
            "- main",
            "workflow_dispatch:",
            "rollback_ref:",
            "concurrency:",
            "VPS_SSH_KEY",
            "VPS_HOST",
            "VPS_USER",
            "VPS_KNOWN_HOSTS",
            "StrictHostKeyChecking=yes",
            "/opt/frankphoto/deploy/deploy.sh",
            "/opt/frankphoto/deploy/rollback.sh",
            "GITHUB_STEP_SUMMARY",
        ]:
            self.assertIn(token, wf)

        dep = deploy_script.read_text(encoding="utf-8")
        for token in [
            "/opt/frankphoto",
            "frankphoto.service",
            "flock",
            "backup_state",
            "install_deps_if_needed",
            "verify_health",
            "check_single_bot_instance",
            "TelegramConflictError",
            "rollback_to_commit",
            "/health",
            "/app",
        ]:
            self.assertIn(token, dep)
        self.assertNotIn("git clean", dep)

        rb = rollback_script.read_text(encoding="utf-8")
        self.assertIn("prev_commit", rb)
        self.assertIn("systemctl restart", rb)

        setup = setup_script.read_text(encoding="utf-8")
        self.assertIn("fpdeploy", setup)
        self.assertIn("/etc/sudoers.d/", setup)
        self.assertIn("ed25519", setup)
        self.assertIn("visudo -cf", setup)

        gi = gitignore_path.read_text(encoding="utf-8")
        for entry in [".env", ".deploy_backups/", "*.db", "*.sqlite3", "run_vps.py"]:
            self.assertIn(entry, gi)


if __name__ == "__main__":
    unittest.main()



class TestMiniAppBackend(unittest.IsolatedAsyncioTestCase):
    def test_telegram_init_data_hmac_verification(self) -> None:
        import hashlib, hmac, json, time
        from urllib.parse import urlencode
        from bot.web.auth import AuthError, verify_telegram_init_data

        token = "9104402889:TEST_TOKEN_SECRET"
        user_json = json.dumps({"id": 8414054937, "first_name": "Иван", "username": "Inanich228"})
        params = {"auth_date": str(int(time.time())), "query_id": "AAE123", "user": user_json}
        check_str = "\n".join(f"{k}={v}" for k, v in sorted(params.items()))
        secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
        params["hash"] = hmac.new(secret, check_str.encode(), hashlib.sha256).hexdigest()

        user = verify_telegram_init_data(urlencode(params), token)
        self.assertEqual(user.id, 8414054937)
        self.assertEqual(user.display_name, "Иван")

        # Подделанный ID без пересчёта подписи должен отклоняться
        params["user"] = json.dumps({"id": 999999, "first_name": "Hacker"})
        with self.assertRaises(AuthError):
            verify_telegram_init_data(urlencode(params), token)

    async def test_miniapp_upload_reactions_comments_delete_photo_and_restart(self) -> None:
        from bot.services.storage import PermissionDeniedError, UserProfile
        from bot.web.miniapp import render_miniapp_html

        channel_id = -1005767555918
        secret = b"miniapp-secret"
        bot = _FakeBot(channel_id)
        storage = TelegramChannelStorage(channel_id, secret)

        owner = UserProfile(id=101, display_name="Иван", username="ivan")
        other = UserProfile(id=202, display_name="Алекс", username="alex")

        # 1. Загрузка альбома с названием, описанием и выбором обложки
        rec = await storage.publish_uploaded_files(
            bot,
            owner,
            files=[("1.jpg", b"img1", "image/jpeg"), ("2.png", b"img2", "image/png")],
            title="Мой альбом",
            description="Описание альбома",
            cover_index=1,
        )
        self.assertEqual(rec.title, "Мой альбом")
        self.assertEqual(rec.description, "Описание альбома")
        self.assertEqual(rec.cover_index, 1)
        self.assertEqual(rec.count, 2)

        # 2. Реакции (добавление, смена, снятие — без накрутки)
        counts, my_r, notify_uid, _ = await storage.toggle_reaction(bot, other.id, rec.code, "👍", actor_name="Алекс")
        self.assertEqual(notify_uid, owner.id)
        self.assertEqual(counts["👍"], 1)
        self.assertEqual(my_r, "👍")
        counts, my_r, _, _ = await storage.toggle_reaction(bot, other.id, rec.code, "👎", actor_name="Алекс")
        self.assertEqual(counts["👍"], 0)
        self.assertEqual(counts["👎"], 1)
        counts, my_r, _, _ = await storage.toggle_reaction(bot, other.id, rec.code, "👎", actor_name="Алекс")
        self.assertEqual(counts["👎"], 0)
        self.assertEqual(my_r, "")

        # 3. Комментарии и ответы + защита чужих комментариев
        c1, notify_c1, _ = await storage.add_comment(bot, other, rec.code, "Классные фото!")
        self.assertEqual(notify_c1, owner.id)
        c2, notify_c2, _ = await storage.add_comment(bot, owner, rec.code, "Спасибо!", reply_to_id=c1.id)
        self.assertEqual(notify_c2, other.id)
        self.assertEqual(c2.reply_to_author, "Алекс")
        cc, my_cr, notify_cr, _ = await storage.toggle_comment_reaction(bot, owner.id, rec.code, c1.id, "👎", actor_name="Иван")
        self.assertEqual(notify_cr, other.id)
        self.assertEqual(cc["👎"], 1)
        self.assertEqual(my_cr, "👎")
        with self.assertRaises(PermissionDeniedError):
            await storage.delete_comment(bot, other.id, rec.code, c2.id)

        # 4. Защита от удаления чужих публикаций и фото
        with self.assertRaises(PermissionDeniedError):
            await storage.delete_photo_from_publication(bot, other.id, rec.code, 0)
        with self.assertRaises(PermissionDeniedError):
            await storage.delete_user_publication(bot, other.id, rec.code)

        # 5. Удаление отдельной фотографии через крестик ×
        deleted_album, updated = await storage.delete_photo_from_publication(bot, owner.id, rec.code, 0)
        self.assertFalse(deleted_album)
        self.assertIsNotNone(updated)
        assert updated is not None
        self.assertEqual(updated.count, 1)

        # 6. Проверка сохранения после перезапуска сервера (холодный старт)
        cold = TelegramChannelStorage(channel_id, secret)
        restored = await cold.get_publication_by_code(bot, rec.code)
        self.assertIsNotNone(restored)
        assert restored is not None
        self.assertEqual(restored.title, "Мой альбом")
        self.assertEqual(len(restored.comments), 2)
        self.assertEqual(restored.count, 1)

        # 7. Проверка HTML Mini App
        html_app = render_miniapp_html()
        self.assertIn("X-Telegram-Init-Data", html_app)
        self.assertIn("/api/upload", html_app)
        self.assertIn("Опубликовать альбом", html_app)


class TestIconSystemAndMiniAppV4(unittest.TestCase):
    def test_icon_system_sprite_and_zero_ui_emojis(self) -> None:
        from bot.web.icon_system import ICONS_DIR, build_svg_sprite
        from bot.web.miniapp import render_miniapp_html

        svg_files = list(ICONS_DIR.glob("*.svg"))
        self.assertGreaterEqual(len(svg_files), 20)

        sprite = build_svg_sprite()
        for name in ("home", "gallery", "plus", "album", "search", "profile", "settings", "edit", "trash", "close", "comment", "heart", "thumb-up", "thumb-down", "poop", "share", "download", "fullscreen", "upload"):
            self.assertIn(f'id="ic-{name}"', sprite)

        html_doc = render_miniapp_html()
        self.assertIn('<svg xmlns="http://www.w3.org/2000/svg" style="display:none"', html_doc)
        self.assertIn("#ic-home", html_doc)
        self.assertIn("#ic-search", html_doc)
        self.assertIn("#ic-settings", html_doc)
        # Убеждаемся, что старые эмодзи-иконки не остались в нижней панели и карточках
        for old_emoji in ("🖼", "➕", "📁", "👤"):
            self.assertNotIn(old_emoji, html_doc)


class TestV8PrivacyRankingAndNotifications(unittest.IsolatedAsyncioTestCase):
    async def test_visibility_download_saves_and_ranking(self) -> None:
        from bot.services.storage import UserProfile

        bot = _FakeBot(-1005767555918)
        storage = TelegramChannelStorage(-1005767555918, b"v8-secret")
        u1 = UserProfile(id=1, display_name="Иван")
        u2 = UserProfile(id=2, display_name="Франк")

        pub_low = await storage.publish_uploaded_files(
            bot, u1, [("a.jpg", b"1", "image/jpeg")], title="Обычный", visibility="public", allow_download=False
        )
        pub_top = await storage.publish_uploaded_files(
            bot, u1, [("b.jpg", b"2", "image/jpeg")], title="Популярный", visibility="public", allow_download=True
        )
        hidden = await storage.publish_uploaded_files(
            bot, u1, [("c.jpg", b"3", "image/jpeg")], title="По ссылке", visibility="link_only", allow_download=False
        )

        # Лайк и сохранение поднимают pub_top на 1 место и создают уведомления для u1
        await storage.toggle_reaction(bot, u2.id, pub_top.code, "👍", actor_name="Франк")
        saves_cnt, is_saved, notify_uid, _ = await storage.toggle_save(bot, u2.id, pub_top.code, actor_name="Франк")
        self.assertEqual(saves_cnt, 1)
        self.assertTrue(is_saved)
        self.assertEqual(notify_uid, u1.id)

        # В общем меню только public и популярный первым
        feed = await storage.list_public_publications(bot)
        self.assertEqual([r.code for r in feed], [pub_top.code, pub_low.code])
        self.assertNotIn(hidden.code, [r.code for r in feed])

        # По прямой ссылке скрытый альбом доступен, а allow_download=False сохранён
        found_hidden = await storage.get_publication_by_code(bot, hidden.code)
        self.assertIsNotNone(found_hidden)
        assert found_hidden is not None
        self.assertFalse(found_hidden.allow_download)

        # Уведомления сохранились для u1
        notifs = await storage.list_notifications(bot, u1.id)
        self.assertGreaterEqual(len(notifs), 2)


class TestV9UnlimitedPhotosAndCoverUI(unittest.IsolatedAsyncioTestCase):
    async def test_unlimited_25_photos_album_and_append(self) -> None:
        from bot.services.storage import UserProfile
        from bot.web.miniapp import render_miniapp_html

        bot = _FakeBot(-1005767555918)
        storage = TelegramChannelStorage(-1005767555918, b"v9-secret")
        u1 = UserProfile(id=1, display_name="Иван")

        first = [(f"p{i}.jpg", b"img", "image/jpeg") for i in range(5)]
        rec = await storage.publish_uploaded_files(
            bot, u1, first, title="25 фото", custom_cover=("cover.jpg", b"cov", "image/jpeg")
        )
        for batch in range(4):
            more = [(f"m{batch}_{i}.jpg", b"img", "image/jpeg") for i in range(5)]
            rec = await storage.append_uploaded_files(bot, u1.id, rec.code, more)

        self.assertEqual(rec.count, 25)
        self.assertEqual(len(rec.items), 25)
        self.assertIsNotNone(rec.cover_item)

        html_doc = render_miniapp_html()
        self.assertIn("Поставить обложку", html_doc)
        self.assertIn("coverPreviewWrap", html_doc)
        self.assertNotIn("goMineFromProfile", html_doc)
        self.assertNotIn("move-left", html_doc)


class TestV11NotificationsToggleAndLandscape(unittest.IsolatedAsyncioTestCase):
    async def test_disable_notifications_and_no_fullscreen_btn(self) -> None:
        from bot.services.storage import UserProfile
        from bot.web.miniapp import render_miniapp_html

        bot = _FakeBot(-1005767555918)
        storage = TelegramChannelStorage(-1005767555918, b"v11-secret")
        u1 = UserProfile(id=1, display_name="Иван")
        u2 = UserProfile(id=2, display_name="Франк")

        rec = await storage.publish_uploaded_files(bot, u1, [("a.jpg", b"1", "image/jpeg")], title="Тест")
        await storage.set_notifications_enabled(bot, u1.id, False)

        # Когда уведомления выключены, notify_owner должен быть None и список уведомлений пуст
        _, _, notify_owner, _ = await storage.toggle_reaction(bot, u2.id, rec.code, "👍", actor_name="Франк")
        self.assertIsNone(notify_owner)
        self.assertEqual(await storage.list_notifications(bot, u1.id), [])

        html_doc = render_miniapp_html()
        self.assertNotIn("fullscreenBtn", html_doc)
        self.assertIn("notifToggleBtn", html_doc)


class TestV12VideoAndMusicUnlimited(unittest.IsolatedAsyncioTestCase):
    async def test_video_and_music_post_unlimited(self) -> None:
        from bot.services.storage import UserProfile
        from bot.web.miniapp import render_miniapp_html

        bot = _FakeBot(-1005767555918)
        storage = TelegramChannelStorage(-1005767555918, b"v12-secret")  # default max_publications_per_user=0 (unlimited)
        u1 = UserProfile(id=1, display_name="Иван")

        rec = await storage.publish_uploaded_files(
            bot,
            u1,
            files=[
                ("shot.jpg", b"jpgbytes", "image/jpeg"),
                ("clip.mp4", b"mp4bytes", "video/mp4"),
                ("track.mp3", b"mp3bytes", "audio/mpeg"),
            ],
            title="Медиа-пост",
        )
        self.assertEqual([it.media_type for it in rec.items], ["photo", "video", "audio"])
        self.assertEqual(rec.items[2].filename, "track.mp3")
        self.assertTrue(rec.items[1].file_id.startswith("vid_"), f"Empty/wrong video file_id: {rec.items[1].file_id!r}")
        self.assertTrue(rec.items[2].file_id.startswith("aud_"), f"Empty/wrong audio file_id: {rec.items[2].file_id!r}")

        # Холодный старт сохраняет типы видео и аудио
        cold = TelegramChannelStorage(-1005767555918, b"v12-secret")
        restored = await cold.get_publication_by_code(bot, rec.code)
        self.assertIsNotNone(restored)
        assert restored is not None
        self.assertEqual([it.media_type for it in restored.items], ["photo", "video", "audio"])

        html_doc = render_miniapp_html()
        self.assertIn('accept="image/*,video/*,audio/*"', html_doc)
        self.assertIn("stageTrack", html_doc)
        self.assertNotIn("scroll-snap-type: x mandatory", html_doc)
        self.assertIn("upload-video-preview", html_doc)
        self.assertIn("xhr.upload.onprogress", html_doc)
        self.assertIn("albumAudioList", html_doc)


class TestV17GlobalUpgrade(unittest.IsolatedAsyncioTestCase):
    async def test_game_sorting_photos_feed_and_move_between_albums(self) -> None:
        from bot.services.storage import TelegramChannelStorage, UserProfile, UserProfile
        from bot.web.miniapp import render_miniapp_html

        bot = _FakeBot(-10012345)
        storage = TelegramChannelStorage(channel_id=-10012345, link_secret=b"sec_v17")
        user = UserProfile(id=501, display_name="Gamer", username="gamer")

        rec1 = await storage.publish_uploaded_files(
            bot=bot,
            profile=user,
            files=[
                ("shot1.jpg", b"\xff\xd8\xff" + b"a" * 30, "image/jpeg"),
                ("shot2.jpg", b"\xff\xd8\xff" + b"b" * 30, "image/jpeg"),
            ],
            title="Пустошь",
            game="Fallout",
            description="Ночной скрин",
        )
        rec2 = await storage.publish_uploaded_files(
            bot=bot,
            profile=user,
            files=[("city.jpg", b"\xff\xd8\xff" + b"c" * 30, "image/jpeg")],
            title="Найт-Сити",
            game="Cyberpunk 2077",
        )
        self.assertEqual(rec1.game, "Fallout")
        self.assertEqual(rec2.game, "Cyberpunk 2077")

        # Like rec2 so popular puts rec2 first, while most_photos puts rec1 first
        await storage.toggle_reaction(bot, user.id, rec2.code, "👍", actor_name="Gamer")
        pop = await storage.list_public_publications(bot, sort="popular")
        most = await storage.list_public_publications(bot, sort="most_photos")
        self.assertEqual(pop[0].code, rec2.code)
        self.assertEqual(most[0].code, rec1.code)

        # Flat public photos feed for Gallery & Vertical Reel
        photos = await storage.list_public_photos(bot, sort="popular", viewer_id=user.id)
        self.assertEqual(len(photos), 3)
        self.assertEqual(photos[0]["game"], "Cyberpunk 2077")
        self.assertEqual(photos[0]["my_reaction"], "👍")

        # Move photo from rec1 to rec2 without duplicating Telegram messages
        src_del, src_rec, dst_rec = await storage.move_photo_between_publications(
            bot, user.id, rec1.code, 0, rec2.code
        )
        self.assertFalse(src_del)
        assert src_rec is not None
        self.assertEqual(src_rec.count, 1)
        self.assertEqual(dst_rec.count, 2)

        # Move last photo from rec1 -> source album deleted cleanly
        src_del2, src_rec2, dst_rec2 = await storage.move_photo_between_publications(
            bot, user.id, rec1.code, 0, rec2.code
        )
        self.assertTrue(src_del2)
        self.assertIsNone(src_rec2)
        self.assertEqual(dst_rec2.count, 3)

        # Verify v17 HTML features
        html_doc = render_miniapp_html("", bot_username="FrankPhoto_bot")
        for token in [
            "myProfSavedPane",
            "viewFeed",
            "movePhotoModal",
            "syncTelegramBackButton",
            "Версия: v110",
        ]:
            self.assertIn(token, html_doc)


class TestV25DirectMiniAppLinks(unittest.TestCase):
    def test_direct_startapp_link_and_server_initial_code(self) -> None:
        from bot.web.miniapp import render_miniapp_html

        html_main = render_miniapp_html("a_10_2_deadbeef", bot_username="FrankPhoto_bot")
        self.assertIn('const INITIAL_CODE = "a_10_2_deadbeef";', html_main)
        self.assertIn('const BOT_USERNAME = "FrankPhoto_bot";', html_main)
        self.assertIn('const MINIAPP_SHORT_NAME = "";', html_main)
        self.assertIn("?startapp=${encodeURIComponent(param)}", html_main)
        self.assertNotIn("?start=${encodeURIComponent(param)}", html_main)
        self.assertIn("syncUrlForAlbum", html_main)
        self.assertIn("albumErrorBox", html_main)
        self.assertIn("tgWebAppStartParam", html_main)

        html_short = render_miniapp_html("", bot_username="FrankPhoto_bot", miniapp_short_name="app")
        self.assertIn('const MINIAPP_SHORT_NAME = "app";', html_short)


class TestV26UnifiedFeedAndNoHorizontalSwipe(unittest.TestCase):
    def test_unified_feed_saved_tab_and_no_horizontal_swipe(self) -> None:
        from bot.web.miniapp import render_miniapp_html

        html_doc = render_miniapp_html("", bot_username="FrankPhoto_bot")
        self.assertIn('data-tab="feed"', html_doc)
        self.assertIn('id="myProfTabSaved"', html_doc)
        self.assertIn('data-tab="upload"', html_doc)
        self.assertIn('data-tab="profile"', html_doc)
        self.assertNotIn('data-tab="gallery"', html_doc)
        self.assertNotIn('id="viewGallery"', html_doc)
        self.assertIn('id="myProfSavedPane"', html_doc)
        self.assertIn("touch-action: pan-y;", html_doc)
        self.assertNotIn("scroll-snap-type: x mandatory", html_doc)
        self.assertIn("Версия: v110", html_doc)


class TestV27ViewsAndAnimations(unittest.IsolatedAsyncioTestCase):
    async def test_persistent_views_anti_inflation_and_smooth_animations(self) -> None:
        from bot.services.storage import TelegramChannelStorage, UserProfile, UserProfile
        from bot.web.miniapp import render_miniapp_html

        bot = _FakeBot(-10012345)
        storage = TelegramChannelStorage(channel_id=-10012345, link_secret=b"sec_v27")
        user = UserProfile(id=777, display_name="Player", username="player")

        rec = await storage.publish_uploaded_files(
            bot=bot,
            profile=user,
            files=[
                ("s1.jpg", b"\xff\xd8\xff" + b"a" * 30, "image/jpeg"),
                ("s2.jpg", b"\xff\xd8\xff" + b"b" * 30, "image/jpeg"),
                ("s3.jpg", b"\xff\xd8\xff" + b"c" * 30, "image/jpeg"),
            ],
            title="Мульти-альбом",
        )
        self.assertEqual(rec.views, 0)

        # First real view from user 1 -> increments once (even though album has 3 photos)
        cnt1, ok1 = await storage.record_view(bot, rec.code, "u:1001")
        self.assertEqual((cnt1, ok1), (1, True))

        # Immediate repeat from same viewer -> blocked by cooldown (anti-inflation)
        cnt2, ok2 = await storage.record_view(bot, rec.code, "u:1001")
        self.assertEqual((cnt2, ok2), (1, False))

        # Distinct viewer -> increments to 2
        cnt3, ok3 = await storage.record_view(bot, rec.code, "u:1002")
        self.assertEqual((cnt3, ok3), (2, True))

        # Reload storage from Telegram channel index -> views persist across restart!
        storage2 = TelegramChannelStorage(channel_id=-10012345, link_secret=b"sec_v27")
        loaded = await storage2.get_publication_by_code(bot, rec.code)
        assert loaded is not None
        self.assertEqual(loaded.views, 2)

        # Verify eye icon, views UI, and animation fixes in rendered HTML
        html_doc = render_miniapp_html("", bot_username="FrankPhoto_bot")
        for marker in [
            'id="ic-eye"',
            "scheduleViewCount",
            "albumViews",
            "scroll-snap-type: y mandatory",
            "overscroll-behavior-y: contain;",
            "Версия: v110",
        ]:
            self.assertIn(marker, html_doc)


class TestV28RecommendationEngine(unittest.IsolatedAsyncioTestCase):
    async def test_hashtags_signals_personalization_trending_diversity_moderation_and_analytics(self) -> None:
        from bot.services.recommender import normalize_tag, parse_hashtags
        from bot.services.storage import TelegramChannelStorage, UserProfile, UserProfile
        from bot.web.miniapp import render_miniapp_html

        # 1. Hashtag normalization, alias mapping, deduplication & spam limit (max 10)
        self.assertEqual(normalize_tag("#GTAV"), "gta5")
        self.assertEqual(normalize_tag("  Киберпанк "), "cyberpunk2077")
        tags = parse_hashtags("#GTA5 #gtav #Cars #машины #Mods #t1 #t2 #t3 #t4 #t5 #t6 #t7 #t8 #t9 #t10 #t11")
        self.assertEqual(len(tags), 10)
        self.assertEqual(tags[:3], ["gta5", "cars", "mods"])

        bot = _FakeBot(-10012345)
        storage = TelegramChannelStorage(channel_id=-10012345, link_secret=b"sec_v28")
        author_a = UserProfile(id=10, display_name="Racer", username="racer")
        author_b = UserProfile(id=20, display_name="Builder", username="builder")
        viewer = UserProfile(id=30, display_name="Viewer", username="viewer")

        p_gta = await storage.publish_uploaded_files(
            bot=bot, profile=author_a,
            files=[("car.jpg", b"\xff\xd8\xff" + b"a" * 30, "image/jpeg")],
            title="Ночной дрифт", game="GTA V", hashtags="#GTAV #Cars #Photomode",
        )
        p_mc = await storage.publish_uploaded_files(
            bot=bot, profile=author_b,
            files=[("house.jpg", b"\xff\xd8\xff" + b"b" * 30, "image/jpeg")],
            title="Замок", game="Minecraft", hashtags="#Minecraft #Nature",
        )
        p_gta2 = await storage.publish_uploaded_files(
            bot=bot, profile=author_a,
            files=[("car2.jpg", b"\xff\xd8\xff" + b"c" * 30, "image/jpeg")],
            title="Спорткар", game="GTA V", hashtags="#gta5 #cars",
        )

        # 2. Viewer engages positively with GTA/Cars & follows author_a
        await storage.record_signal(bot, viewer.id, "dwell", album_code=p_gta.code, dwell_seconds=18.0)
        await storage.record_signal(bot, viewer.id, "open_album", album_code=p_gta.code)
        await storage.toggle_reaction(bot, viewer.id, p_gta.code, "👍", actor_name="Viewer")
        is_f, f_cnt = await storage.toggle_follow(bot, viewer.id, author_a.id)
        self.assertTrue(is_f)
        self.assertEqual(f_cnt, 1)

        # Following tab shows only author_a's posts
        fol_items, fol_total, _ = await storage.list_recommended_feed(bot, tab="following", viewer_id=viewer.id)
        self.assertEqual(fol_total, 2)
        self.assertTrue(all(r.owner_id == author_a.id for r in fol_items))

        # Hashtag filter + related tags
        tag_items, tag_total, _ = await storage.list_recommended_feed(bot, tab="for_you", tag="gtav", viewer_id=viewer.id)
        self.assertEqual(tag_total, 2)
        hinfo = await storage.get_hashtags_info(bot, tag="gta5", prefix="car")
        self.assertTrue(any(x["tag"] == "cars" for x in hinfo["related"]))
        self.assertIn("cars", hinfo["suggestions"])

        # Similar posts for p_gta returns p_gta2 first
        sim = await storage.get_similar_publications(bot, p_gta.code, viewer_id=viewer.id)
        self.assertTrue(len(sim) >= 1 and sim[0].code == p_gta2.code)

        # Diversity: For You does not place two posts by author_a consecutively when author_b is available
        fy_items, _, _ = await storage.list_recommended_feed(bot, tab="for_you", viewer_id=viewer.id)
        self.assertEqual(len(fy_items), 3)
        self.assertNotEqual(fy_items[0].owner_id, fy_items[1].owner_id)

        # View source tracking & exact Author Analytics
        await storage.record_view(bot, p_gta.code, f"u:{viewer.id}", source="recommendations", viewer_id=viewer.id)
        analytics = await storage.get_author_analytics(bot, author_a.id)
        self.assertEqual(analytics["total_views"], 1)
        self.assertEqual(analytics["view_sources"]["recommendations"], 1)
        self.assertEqual(analytics["total_clicks"], 1)
        self.assertEqual(analytics["followers_count"], 1)

        # Hide & Report moderation excludes post from viewer's feed
        await storage.hide_publication(bot, viewer.id, p_mc.code)
        after_hide, _, _ = await storage.list_recommended_feed(bot, tab="fresh", viewer_id=viewer.id)
        self.assertNotIn(p_mc.code, [r.code for r in after_hide])

        # Verify v28 HTML markers & JS syntax
        html_doc = render_miniapp_html("", bot_username="FrankPhoto_bot")
        for marker in ["feedTabBar", "popularTagsBar", "viewAuthor", "authorAnalyticsCard", "similarSection", "uploadHashtags", "AbortController", "Версия: v110"]:
            self.assertIn(marker, html_doc)


class TestV29AdminModerationAndNoAutoBan(unittest.IsolatedAsyncioTestCase):
    async def test_mass_reports_do_not_autoban_and_admin_panel_controls_blocking(self) -> None:
        from bot.services.storage import TelegramChannelStorage, UserProfile, UserProfile
        from bot.web.miniapp import render_miniapp_html

        bot = _FakeBot(-10012345)
        storage = TelegramChannelStorage(channel_id=-10012345, link_secret=b"sec_v29")
        author = UserProfile(id=101, display_name="InnocentAuthor", username="innocent")

        rec = await storage.publish_uploaded_files(
            bot=bot, profile=author,
            files=[("pic.jpg", b"\xff\xd8\xff" + b"a" * 30, "image/jpeg")],
            title="Обычный скрин",
        )

        # 5 different users mass-report the post -> MUST NOT auto-ban author or auto-hide post globally!
        for uid in (201, 202, 203, 204, 205):
            await storage.report_publication(bot, uid, rec.code, "спам", reporter_name=f"User{uid}")

        self.assertFalse(await storage.is_user_blocked(bot, author.id))
        # Post is hidden for reporter 201, but STILL visible for neutral viewer 999!
        for_rep, _, _ = await storage.list_recommended_feed(bot, tab="fresh", viewer_id=201)
        for_neutral, _, _ = await storage.list_recommended_feed(bot, tab="fresh", viewer_id=999)
        self.assertNotIn(rec.code, [r.code for r in for_rep])
        self.assertIn(rec.code, [r.code for r in for_neutral])

        # Admin sees all 5 reports in overview
        overview = await storage.get_admin_overview(bot)
        self.assertEqual(len(overview["reports"]), 5)

        # Admin blocks author -> now author is blocked and posts hidden globally
        await storage.admin_block_user(bot, author.id)
        self.assertTrue(await storage.is_user_blocked(bot, author.id))
        after_ban, _, _ = await storage.list_recommended_feed(bot, tab="fresh", viewer_id=999)
        self.assertNotIn(rec.code, [r.code for r in after_ban])

        # Admin unblocks author -> restored!
        await storage.admin_unblock_user(bot, author.id)
        self.assertFalse(await storage.is_user_blocked(bot, author.id))
        after_unban, _, _ = await storage.list_recommended_feed(bot, tab="fresh", viewer_id=999)
        self.assertIn(rec.code, [r.code for r in after_unban])

        html_doc = render_miniapp_html("", bot_username="FrankPhoto_bot")
        self.assertNotIn("viewAdmin", html_doc)
        self.assertNotIn("openAdminBtn", html_doc)
        self.assertIn("Версия: v110", html_doc)


class TestV30VideoThumbsAndStats(unittest.IsolatedAsyncioTestCase):
    async def test_downloads_shares_cooldown_persistence_and_video_thumb(self) -> None:
        from bot.services.recommender import _engagement_quality
        from bot.services.storage import TelegramChannelStorage, UserProfile, UserProfile
        from bot.web.miniapp import render_miniapp_html

        bot = _FakeBot(-10012345)
        st = TelegramChannelStorage(channel_id=-10012345, link_secret=b"sec30")
        prof = UserProfile(id=501, display_name="Иван", username="ivan")
        rec = await st.publish_uploaded_files(
            bot,
            prof,
            files=[("clip.mp4", b"fake-mp4-bytes", "video/mp4")],
            thumbnails={0: ("thumb_0.jpg", b"fake-jpeg-thumb", "image/jpeg")},
        )
        self.assertEqual(rec.effective_title(), "Видео")
        self.assertEqual(rec.items[0].media_type, "video")
        self.assertTrue(bool(rec.items[0].thumb_file_id))

        # Verify serialized thumb & stats fields in webhook source and storage model
        self.assertEqual(rec.downloads, 0)
        self.assertEqual(rec.shares, 0)
        from pathlib import Path
        wh_text = Path("api/webhook.py").read_text(encoding="utf-8")
        self.assertIn('"cover_has_thumb": cover_has_thumb', wh_text)
        self.assertIn('"downloads_count": int(rec.downloads)', wh_text)
        self.assertIn('"shares_count": int(rec.shares)', wh_text)
        self.assertIn('?thumb=1', wh_text)
        self.assertIn('/share', wh_text)

        # Download counter + anti-inflation cooldown
        q_before = _engagement_quality(rec)
        dl1, counted1 = await st.record_download(bot, rec.code, "u:777", viewer_id=777)
        dl2, counted2 = await st.record_download(bot, rec.code, "u:777", viewer_id=777)
        dl3, counted3 = await st.record_download(bot, rec.code, "u:888", viewer_id=888)
        self.assertEqual((dl1, counted1), (1, True))
        self.assertEqual((dl2, counted2), (1, False))
        self.assertEqual((dl3, counted3), (2, True))

        # Share counter + anti-inflation cooldown
        sh1, sc1 = await st.record_share(bot, rec.code, "u:777", viewer_id=777)
        sh2, sc2 = await st.record_share(bot, rec.code, "u:777", viewer_id=777)
        self.assertEqual((sh1, sc1), (1, True))
        self.assertEqual((sh2, sc2), (1, False))

        # Shares & downloads positively impact recommender quality
        self.assertGreater(_engagement_quality(rec), q_before)

        # Persistence across reload
        st2 = TelegramChannelStorage(channel_id=-10012345, link_secret=b"sec30")
        reloaded = await st2.get_publication_by_code(bot, rec.code)
        self.assertIsNotNone(reloaded)
        assert reloaded is not None
        self.assertEqual(reloaded.downloads, 2)
        self.assertEqual(reloaded.shares, 1)
        self.assertEqual(reloaded.items[0].thumb_file_id, rec.items[0].thumb_file_id)

        # Mini App HTML checks
        html = render_miniapp_html("", "FrankPhoto_bot", "")
        self.assertNotIn("Листать", html)
        self.assertNotIn("openVerticalFeedBtn", html)
        self.assertNotIn("viewReel", html)
        self.assertNotIn("video-fs-btn", html)
        self.assertIn("fp-video-bar", html)
        self.assertIn("bindVerticalTrackScroll", html)
        self.assertIn("scroll-snap-type: y mandatory", html)
        self.assertIn("toggleFullscreenMode", html)
        self.assertIn("stageFsToggleBtn", html)
        self.assertIn("uploadBlobResumable", html)
        self.assertNotIn("swipeToPublication", html)
        self.assertNotIn("browseList", html)
        self.assertIn("def do_HEAD(", wh_text)
        self.assertIn("video-sound-btn-inline", html)
        self.assertNotIn("v.controls = true", html)
        self.assertIn("albumDownloads", html)
        self.assertIn("albumShares", html)
        self.assertIn("uploadVideoModal", html)
        self.assertIn("Версия: v", html)


class TestV35YouTubePlayerAndModes(unittest.TestCase):
    def test_media_item_quality_variants_and_subtitles_roundtrip(self) -> None:
        item = MediaItem(
            file_id="vid_orig",
            file_unique_id="u_vid_1",
            mime_type="video/mp4",
            media_type="video",
            width=1280,
            height=720,
            quality_variants=[
                {"label": "720p", "height": 720, "file_id": "vid_720", "mime_type": "video/mp4", "is_default": True},
                {"label": "360p", "height": 360, "file_id": "vid_360", "mime_type": "video/mp4", "is_default": False},
            ],
            subtitles=[
                {
                    "id": "orig_en",
                    "lang": "en",
                    "label": "English",
                    "source": "original",
                    "vtt_text": "WEBVTT\n\n00:00:00.500 --> 00:00:02.500\nHello world\n",
                }
            ],
        )
        restored = MediaItem.from_dict(item.to_dict())
        self.assertEqual(restored.width, 1280)
        self.assertEqual(restored.height, 720)
        self.assertEqual(len(restored.quality_variants), 2)
        self.assertEqual(restored.quality_variants[0]["label"], "720p")
        self.assertEqual(len(restored.subtitles), 1)
        self.assertEqual(restored.subtitles[0]["lang"], "en")

    def test_subtitle_service_vtt_cache_and_honest_unconfigured_state(self) -> None:
        import tempfile
        from bot.services.subtitles import SubtitleService, format_vtt, parse_vtt

        sample_vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:03.250\nWelcome to FrankPhoto\n\n00:00:04.000 --> 00:00:06.500\nEnjoy your video\n"
        cues = parse_vtt(sample_vtt)
        self.assertEqual(len(cues), 2)
        self.assertAlmostEqual(cues[0].start, 1.0)
        self.assertAlmostEqual(cues[0].end, 3.25)
        self.assertEqual(cues[0].text, "Welcome to FrankPhoto")
        rebuilt = format_vtt(cues)
        self.assertIn("00:00:01.000 --> 00:00:03.250", rebuilt)

        with tempfile.TemporaryDirectory() as tmpdir:
            svc_unconf = SubtitleService(cache_dir=tmpdir, builtin_translate_enabled=False, local_whisper_enabled=False)
            prov = svc_unconf.get_provider_status()
            self.assertFalse(prov["asr_configured"])
            self.assertFalse(prov["translate_configured"])
            self.assertTrue(prov["text_only"])
            self.assertFalse(prov["dubbing_enabled"])

            item_no_sub = MediaItem(file_id="f1", file_unique_id="u_nosub", mime_type="video/mp4", media_type="video")
            async def _run_unconf():
                async def _never_fetch():
                    return None
                return svc_unconf.request_subtitles(
                    album_code="ALB1",
                    media_idx=0,
                    media_item=item_no_sub,
                    fetch_media_coro_factory=_never_fetch,
                    mode="translate",
                    source_lang="auto",
                    target_lang="ru",
                )
            job_unconf = asyncio.run(_run_unconf())
            self.assertEqual(job_unconf.status, "provider_unconfigured")
            self.assertEqual(job_unconf.code, "asr_not_configured")

            # Now test real translation flow with mocked provider + disk cache hit
            svc = SubtitleService(openai_api_key="test-key", cache_dir=tmpdir)
            call_counter = {"count": 0}
            def _fake_openai_translate(texts, src_lang, tgt_lang):
                call_counter["count"] += 1
                return [f"RU:{t}" for t in texts]
            svc._translate_batch_openai = _fake_openai_translate  # type: ignore[method-assign]

            item_with_sub = MediaItem(
                file_id="f2",
                file_unique_id="u_withsub",
                mime_type="video/mp4",
                media_type="video",
                subtitles=[
                    {"id": "orig_en", "lang": "en", "label": "English", "source": "original", "vtt_text": sample_vtt}
                ],
            )
            async def _run_translate_twice():
                async def _never_fetch():
                    return None
                j1 = svc.request_subtitles(
                    album_code="ALB2",
                    media_idx=0,
                    media_item=item_with_sub,
                    fetch_media_coro_factory=_never_fetch,
                    mode="translate",
                    source_lang="en",
                    target_lang="ru",
                )
                await asyncio.sleep(0.05)
                j2 = svc.request_subtitles(
                    album_code="ALB2",
                    media_idx=0,
                    media_item=item_with_sub,
                    fetch_media_coro_factory=_never_fetch,
                    mode="translate",
                    source_lang="en",
                    target_lang="ru",
                )
                return j1, j2

            j1, j2 = asyncio.run(_run_translate_twice())
            self.assertEqual(j1.status, "ready")
            self.assertEqual(j2.status, "ready")
            self.assertEqual(call_counter["count"], 1)  # Second call hit cache!
            tr = svc.get_track_vtt("ALB2", 0, item_with_sub, j1.track_id)
            self.assertIsNotNone(tr)
            assert tr is not None
            self.assertIn("00:00:01.000 --> 00:00:03.250", tr.vtt_text)
            self.assertIn("RU:Welcome to FrankPhoto", tr.vtt_text)

    def test_v35_miniapp_modes_orientation_youtube_player_and_no_tts(self) -> None:
        from bot.web.miniapp import render_miniapp_html
        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        self.assertIn("Версия: v110", html)
        self.assertIn("landscape-video-fs", html)
        self.assertIn("handleOrientationChange", html)
        self.assertIn("attachVideoPlayersTo", html)
        self.assertIn("animateStageSlide", html)
        # Normal album track must NOT have vertical swipe scroll handler attached
        self.assertNotIn('bindVerticalTrackScroll($("stageTrack"))', html)
        self.assertIn('bindVerticalTrackScroll($("lightboxTrack"))', html)
        # YouTube-grade settings & text-only AI subtitle translation
        self.assertIn("videoSettingsSheet", html)
        self.assertIn("ИИ-перевод субтитров", html)
        self.assertIn("VIDEO_SPEEDS = [0.25, 0.5, 0.75, 1, 1.25, 1.5, 1.75, 2]", html)
        self.assertIn("parseWebVtt", html)
        # Strictly zero AI voice / TTS dubbing
        self.assertNotIn("speechSynthesis", html)

    def test_v36_own_subtitle_service_builtin_translator_and_srt_upload(self) -> None:
        import tempfile
        from bot.services.subtitles import SubtitleService
        from bot.web.miniapp import render_miniapp_html

        with tempfile.TemporaryDirectory() as tmpdir:
            svc = SubtitleService(cache_dir=tmpdir)
            prov = svc.get_provider_status()
            self.assertTrue(prov["translate_configured"])
            self.assertEqual(prov["translate_provider"], "frankphoto_builtin")
            self.assertTrue(prov["upload_supported"])
            self.assertTrue(prov["text_only"])
            self.assertFalse(prov["dubbing_enabled"])

            # Own Whisper microservice routing
            svc_own = SubtitleService(subtitle_service_url="https://subs.example.com", cache_dir=tmpdir)
            self.assertTrue(svc_own.get_provider_status()["asr_configured"])
            self.assertEqual(svc_own.get_provider_status()["asr_provider"], "frankphoto_service")

            # Upload SRT -> auto-normalized to WebVTT and cached
            srt_sample = "1\n00:00:00,500 --> 00:00:02,500\nHello from SRT\n\n2\n00:00:03,000 --> 00:00:05,000\nSecond line\n"
            item = MediaItem(file_id="f_srt", file_unique_id="u_srt", mime_type="video/mp4", media_type="video")
            tr = svc.save_uploaded_track(
                album_code="ALBSRT",
                media_idx=0,
                media_item=item,
                raw_text=srt_sample,
                lang="en",
                label="English SRT",
            )
            self.assertIn("WEBVTT", tr.vtt_text)
            self.assertIn("00:00:00.500 --> 00:00:02.500", tr.vtt_text)
            self.assertIn("Hello from SRT", tr.vtt_text)

            # Built-in translator preserves timestamps 1-to-1 (mocking network call)
            svc._translate_single_gtx = lambda text, sl, tl: text.replace("Hello from SRT", "Привет из SRT").replace("Second line", "Вторая строка")  # type: ignore[method-assign]
            async def _run_builtin():
                async def _never():
                    return None
                j = svc.request_subtitles(
                    album_code="ALBSRT",
                    media_idx=0,
                    media_item=item,
                    fetch_media_coro_factory=_never,
                    mode="translate",
                    source_lang="en",
                    target_lang="ru",
                )
                await asyncio.sleep(0.05)
                return j
            job = asyncio.run(_run_builtin())
            self.assertEqual(job.status, "ready")
            tr_ru = svc.get_track_vtt("ALBSRT", 0, item, job.track_id)
            self.assertIsNotNone(tr_ru)
            assert tr_ru is not None
            self.assertIn("Привет из SRT", tr_ru.vtt_text)
            self.assertIn("00:00:03.000 --> 00:00:05.000", tr_ru.vtt_text)

        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        self.assertIn("Версия: v110", html)
        self.assertIn("Загрузить субтитры (.vtt / .srt)", html)
        self.assertIn("/subtitles/upload", html)

    def test_v37_auto_subtitles_local_whisper_and_no_speech_cache(self) -> None:
        import tempfile
        from bot.services.subtitles import SubtitleService
        from bot.web.miniapp import render_miniapp_html

        with tempfile.TemporaryDirectory() as tmpdir:
            svc = SubtitleService(cache_dir=tmpdir, local_whisper_enabled=True)
            svc._is_local_whisper_available = lambda: True  # type: ignore[method-assign]
            prov = svc.get_provider_status()
            self.assertTrue(prov["asr_configured"])
            self.assertEqual(prov["asr_provider"], "local_whisper")
            self.assertTrue(prov["translate_configured"])
            self.assertEqual(prov["translate_provider"], "frankphoto_builtin")

            # Auto-subtitles generation via local_whisper
            item = MediaItem(file_id="f_auto", file_unique_id="u_auto_1", mime_type="video/mp4", media_type="video")
            svc._transcribe_via_local_whisper = lambda b, m, sl: ("WEBVTT\n\n00:00:00.200 --> 00:00:02.100\nAuto generated line\n", "en")  # type: ignore[method-assign]

            async def _run_auto():
                async def _fetch():
                    return (b"fake-mp4-bytes", "video/mp4")
                j = svc.ensure_auto_subtitles(
                    album_code="AUTO1",
                    media_idx=0,
                    media_item=item,
                    fetch_media_coro_factory=_fetch,
                )
                assert j is not None
                await asyncio.sleep(0.05)
                return j

            job = asyncio.run(_run_auto())
            self.assertEqual(job.status, "ready")
            tracks = svc.list_tracks("AUTO1", 0, item)
            self.assertEqual(len(tracks), 1)
            self.assertEqual(tracks[0]["lang"], "en")

            # Music/silent clip -> cached as no_speech so it never re-runs Whisper
            silent_item = MediaItem(file_id="f_sil", file_unique_id="u_sil_1", mime_type="video/mp4", media_type="video")
            calls = {"n": 0}
            def _silent_transcribe(b, m, sl):
                calls["n"] += 1
                return ("WEBVTT\n", "en")
            svc._transcribe_via_local_whisper = _silent_transcribe  # type: ignore[method-assign]

            async def _run_silent():
                async def _fetch():
                    return (b"fake-silent-mp4", "video/mp4")
                j1 = svc.ensure_auto_subtitles(album_code="SIL1", media_idx=0, media_item=silent_item, fetch_media_coro_factory=_fetch)
                await asyncio.sleep(0.05)
                j2 = svc.ensure_auto_subtitles(album_code="SIL1", media_idx=0, media_item=silent_item, fetch_media_coro_factory=_fetch)
                return j1, j2

            j1, j2 = asyncio.run(_run_silent())
            self.assertEqual(j1.status, "no_speech")
            self.assertEqual(j2.status, "no_speech")
            self.assertEqual(calls["n"], 1)

        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        self.assertIn("Версия: v110", html)
        self.assertIn("fetchSubtitlesMeta(true)", html)

    def test_v38_pinterest_masonry_aspect_detection_and_webgl_4k_enhancer(self) -> None:
        from bot.services.storage import detect_image_dimensions
        from bot.web.miniapp import render_miniapp_html

        # 1. Pure-Python PNG dimension detection (vertical 600x1000, horizontal 1920x1080, square 500x500)
        def _fake_png(w: int, h: int) -> bytes:
            return b"\x89PNG\r\n\x1a\n" + (13).to_bytes(4, "big") + b"IHDR" + w.to_bytes(4, "big") + h.to_bytes(4, "big") + b"\x08\x02\x00\x00\x00"

        self.assertEqual(detect_image_dimensions(_fake_png(600, 1000)), (600, 1000))
        self.assertEqual(detect_image_dimensions(_fake_png(1920, 1080)), (1920, 1080))
        self.assertEqual(detect_image_dimensions(_fake_png(500, 500)), (500, 500))
        # GIF detection
        gif_bytes = b"GIF89a" + (320).to_bytes(2, "little") + (480).to_bytes(2, "little") + b"\x00" * 10
        self.assertEqual(detect_image_dimensions(gif_bytes), (320, 480))

        # 2. Mini App HTML/JS v38 checks: Pinterest Masonry + local WebGL 4K GPU enhancer
        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        self.assertIn("Версия: v110", html)
        self.assertIn("masonry-grid", html)
        self.assertIn("masonry-col", html)
        self.assertIn("--card-aspect", html)
        self.assertIn("IntersectionObserver", html)
        self.assertIn("createVideoEnhancer", html)
        self.assertIn("Автоматическое улучшение качества", html)
        self.assertIn("VIDEO_ENHANCE_MODES", html)
        self.assertIn("fp-video-enhance-canvas", html)
        self.assertIn("Видео уже в 4K", html)

    def test_v39_standalone_app_platform_bridge_and_bot_launch(self) -> None:
        from pathlib import Path
        from bot.web.miniapp import render_miniapp_html

        start_src = Path("bot/handlers/start.py").read_text(encoding="utf-8")
        self.assertIn("Открыть FrankPhoto", start_src)
        self.assertIn("Открыть публикацию в FrankPhoto", start_src)
        self.assertIn("photo=", start_src)

        wh_src = Path("api/webhook.py").read_text(encoding="utf-8")
        self.assertIn('text="Открыть FrankPhoto"', wh_src)
        self.assertIn('path_lower == "/manifest.json"', wh_src)

        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        self.assertIn("Версия: v110", html)
        self.assertIn("PlatformBridge", html)
        self.assertIn("requestFullscreen", html)
        self.assertIn("contentSafeAreaInset", html)
        self.assertIn('rel="manifest" href="/manifest.json"', html)
        self.assertIn("tg-native-back", html)

    def test_v40_vertical_scroll_and_upload_panel_clearance(self) -> None:
        from bot.web.miniapp import render_miniapp_html

        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        self.assertIn("Версия: v110", html)
        # Must NOT have the double-scroll trap `overflow-x: hidden !important` on html/body
        self.assertNotIn("html, body {\n      overflow-x: hidden !important;", html)
        self.assertIn("html {\n      height: auto;\n      overflow-y: auto;\n      overflow-x: clip;", html)
        self.assertIn("overflow-y: visible;\n      overflow-x: clip;\n      touch-action: pan-y;", html)
        # Must NOT call disableVerticalSwipes() which blocks vertical touch scrolling on Android WebView
        self.assertNotIn("app.disableVerticalSwipes()", html)
        # Must use clean document scrolling + overflow-x: clip + bottom clearance
        self.assertIn("overflow-x: clip;", html)
        self.assertIn("overflow-y: visible;", html)
        self.assertIn("padding-bottom: calc(96px + var(--fp-safe-bottom, 0px));", html)

    def test_v43_glsl_pure_ascii_diagnostics_and_subtitle_completeness(self) -> None:
        import re
        from pathlib import Path
        from bot.services.subtitles import SubtitleCue, split_long_cue
        from bot.web.miniapp import render_miniapp_html

        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        self.assertIn("Версия: v110", html)
        self.assertIn("webglVersion", html)
        self.assertIn("avgDrawMs", html)
        self.assertIn("GL_FRAGMENT_PRECISION_HIGH", html)
        self.assertIn("line-height: 1.44", html)

        # Verify vsSrc and fsSrc are pure ASCII, joined with \n, and have zero // comments
        vs_m = re.search(r"const vsSrc = \[(.*?)\]\.join\((.*?)\);", html, re.S)
        fs_m = re.search(r"const fsSrc = \[(.*?)\]\.join\((.*?)\);", html, re.S)
        self.assertIsNotNone(vs_m)
        self.assertIsNotNone(fs_m)
        assert vs_m is not None and fs_m is not None
        for name, m in (("vsSrc", vs_m), ("fsSrc", fs_m)):
            body, sep = m.group(1), m.group(2)
            self.assertIn("\\n", sep, f"{name} must join with newline, not space")
            self.assertNotIn("//", body, f"{name} must not contain // comments")
            self.assertTrue(all(ord(ch) < 128 for ch in body), f"{name} must be pure ASCII")

        # Verify split_long_cue preserves full Russian/English text without truncation
        long_text = (
            "Привет друзья, сегодня мы подробно разберём как работает аппаратное улучшение видео "
            "на мобильных устройствах и почему раньше пропадали слова в субтитрах."
        )
        parts = split_long_cue(SubtitleCue(start=1.0, end=9.0, text=long_text), max_chars=70)
        self.assertGreaterEqual(len(parts), 2)
        rejoined = " ".join(c.text for c in parts)
        self.assertEqual(rejoined, long_text)
        self.assertAlmostEqual(parts[0].start, 1.0, places=2)
        self.assertAlmostEqual(parts[-1].end, 9.0, places=2)
        for i in range(len(parts) - 1):
            self.assertLessEqual(parts[i].end, parts[i + 1].start + 1e-6)

        # Verify subtitle_service also has PyAV metadata_errors bypass + av>=12.0.0
        srv_txt = Path("subtitle_service/server.py").read_text(encoding="utf-8")
        req_txt = Path("subtitle_service/requirements.txt").read_text(encoding="utf-8")
        self.assertIn("_decode_audio_to_float32_16k", srv_txt)
        self.assertIn("av>=12.0.0", req_txt)

    def test_v44_subtitles_video_covers_audio_and_tg_ui(self) -> None:
        import tempfile
        from pathlib import Path
        from bot.services.subtitles import SubtitleService
        from bot.web.miniapp import render_miniapp_html

        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        for marker in [
            "Версия: v110",
            "createAudioEnhancer",
            "Автоулучшение звука:",
            "scoreVideoFrameBrightness",
            "video-fallback-poster",
            "Улучшение активно",
            "Обработка недоступна",
            "SettingsButton",
            "retryFsOnce",
            "force_retry: Boolean(forceRetry)",
            'cache: "no-cache"',
        ]:
            self.assertIn(marker, html)
        # Ensure undefined `prefs.showMode` bug in subtitles branch is gone
        self.assertNotIn('ctrl.requestSubtitles(prefs.showMode === "original" ? "original" : "translate");', html)

        # Verify webhook server-side bright video thumbnail extractor + force_retry wiring
        wh = Path("api/webhook.py").read_text(encoding="utf-8")
        self.assertIn("def _extract_bright_video_thumb_jpeg", wh)
        self.assertIn("_auto_thumb_cache", wh)
        self.assertIn("force_retry=bool(payload.get", wh)

        # Verify SubtitleService force_retry clears no_speech cache + audio preprocessing works
        with tempfile.TemporaryDirectory() as tmpdir:
            svc = SubtitleService(cache_dir=tmpdir, local_whisper_enabled=True)
            svc._is_local_whisper_available = lambda: True  # type: ignore[method-assign]
            item = MediaItem(file_id="f_v44", file_unique_id="u_v44", mime_type="video/mp4", media_type="video")
            mkey = svc.media_key("V44", 0, item)
            svc._mark_no_speech(mkey)
            self.assertTrue(svc._is_no_speech_cached(mkey))
            svc._clear_no_speech(mkey)
            self.assertFalse(svc._is_no_speech_cached(mkey))

    def test_v45_clean_fullscreen_miniapp_and_safe_area(self) -> None:
        from bot.web.miniapp import render_miniapp_html

        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        for marker in [
            "Версия: v110",
            "#0B0B0D",
            "isVersionAtLeast",
            "fullscreenChanged",
            "fullscreenFailed",
            "--tg-safe-area-inset-top",
            "--tg-safe-area-inset-bottom",
            "--tg-content-safe-area-inset-top",
            "--tg-content-safe-area-inset-bottom",
            "syncVerticalSwipes",
            "requestTelegramFullscreen",
            "#lightbox.open .fp-enhance-badge",
            "#lightbox.open .fp-sub-overlay",
        ]:
            self.assertIn(marker, html)
        # Closing video lightbox must NOT kick the entire Mini App out of Telegram fullscreen
        self.assertNotIn("tgApp.exitFullscreen()", html)

    def test_v46_large_video_over_20mb_chunked_lossless_and_mixed_album(self) -> None:
        from pathlib import Path
        from bot.services.storage import TelegramChannelStorage, UserProfile, UserProfile
        from bot.web.miniapp import render_miniapp_html
        import api.webhook as wh_mod

        # 1. Verify UI removed artificial 20MB Telegram Bot API error & added resumable chunked upload
        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        self.assertIn("Версия: v110", html)
        self.assertNotIn("ограничение Telegram Bot API", html)
        self.assertNotIn("до 20 МБ на файл — лимит Telegram", html)
        self.assertIn("/api/uploads/init", html)
        self.assertIn("/api/uploads/publish", html)
        self.assertIn("Продолжить загрузку", html)

        # 2. Test real 25 MB video + photo mixed album stored losslessly in 16 MB + 9 MB chunks
        async def _run_large():
            bot = _FakeBot(-10012345)
            st = TelegramChannelStorage(channel_id=-10012345, link_secret=b"sec46")
            prof = UserProfile(id=901, display_name="Иван", username="ivan")

            # Build deterministic 25 MB video payload (25 * 1024 * 1024 bytes) with recognizable boundary bytes
            big_size = 25 * 1024 * 1024
            chunk_16 = 16 * 1024 * 1024
            big_video = (b"HDR0" + b"A" * (chunk_16 - 8) + b"MID1" + b"MID2" + b"B" * (big_size - chunk_16 - 8) + b"END9")
            self.assertEqual(len(big_video), big_size)

            photo_bytes = b"\x89PNG\r\n\x1a\n" + (13).to_bytes(4, "big") + b"IHDR" + (800).to_bytes(4, "big") + (600).to_bytes(4, "big") + b"\x08\x02\x00\x00\x00"

            rec = await st.publish_uploaded_files(
                bot,
                prof,
                files=[
                    ("photo.png", photo_bytes, "image/png"),
                    ("big_4k_clip.mp4", big_video, "video/mp4"),
                ],
                title="Смешанный альбом с большим видео",
            )
            self.assertEqual(len(rec.items), 2)
            # Photo stored as single item
            self.assertEqual(rec.items[0].media_type, "photo")
            self.assertEqual(rec.items[0].chunk_file_ids, [])
            # 25 MB video split losslessly into 2 chunks (16 MB + 9 MB)
            v_item = rec.items[1]
            self.assertEqual(v_item.media_type, "video")
            self.assertEqual(v_item.file_size, big_size)
            self.assertEqual(v_item.chunk_size, chunk_16)
            self.assertEqual(len(v_item.chunk_file_ids), 2)
            self.assertEqual(len(v_item.chunk_msg_ids), 2)

            # Persistence roundtrip in index
            st2 = TelegramChannelStorage(channel_id=-10012345, link_secret=b"sec46")
            reloaded = await st2.get_publication_by_code(bot, rec.code)
            self.assertIsNotNone(reloaded)
            assert reloaded is not None
            self.assertEqual(reloaded.items[1].file_size, big_size)
            self.assertEqual(reloaded.items[1].chunk_file_ids, v_item.chunk_file_ids)

            # Test resumable server-side upload session (init -> chunks -> ready -> drop)
            rt = wh_mod._AsyncRuntime()
            sess_info = rt.create_upload_session(901, "clip.mp4", "video/mp4", 6 * 1024 * 1024)
            self.assertEqual(sess_info["total_chunks"], 3)
            rt.write_upload_chunk(901, sess_info["upload_id"], 0, b"X" * (2 * 1024 * 1024))
            rt.write_upload_chunk(901, sess_info["upload_id"], 1, b"Y" * (2 * 1024 * 1024))
            rt.write_upload_chunk(901, sess_info["upload_id"], 2, b"Z" * (2 * 1024 * 1024))
            ready = rt.get_ready_upload_session(901, sess_info["upload_id"])
            self.assertEqual(ready["path"].stat().st_size, 6 * 1024 * 1024)
            rt.drop_upload_session(sess_info["upload_id"])
            self.assertFalse(ready["path"].exists())

            # Test cross-chunk byte-range read (reading across the 16 MB boundary: [16MB-4 .. 16MB+3] == b"MID1MID2")
            rt._chunk_bytes_cache[v_item.chunk_file_ids[0]] = big_video[:chunk_16]
            rt._chunk_bytes_cache[v_item.chunk_file_ids[1]] = big_video[chunk_16:]
            cross = rt.read_chunked_media_range(v_item, chunk_16 - 4, chunk_16 + 3)
            self.assertEqual(cross, b"MID1MID2")
            tail = rt.read_chunked_media_range(v_item, big_size - 4, big_size - 1)
            self.assertEqual(tail, b"END9")

        asyncio.run(_run_large())

    def test_v47_async_publish_job_no_timeout_and_session_preservation(self) -> None:
        from bot.services.storage import TelegramChannelStorage, UserProfile, UserProfile
        from bot.web.miniapp import render_miniapp_html
        import api.webhook as wh_mod

        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        self.assertIn("Версия: v110", html)
        self.assertIn("/api/uploads/jobs/", html)
        self.assertIn("session_expired", html)
        self.assertIn("Сервер временно занят", html)

        async def _run_job_test():
            rt = wh_mod._AsyncRuntime()
            bot = _FakeBot(-10012345)
            st = TelegramChannelStorage(channel_id=-10012345, link_secret=b"sec47")
            prof = UserProfile(id=902, display_name="Иван", username="ivan")

            # Stage a video file
            s1 = rt.create_upload_session(902, "v1.mp4", "video/mp4", 1024)
            rt.write_upload_chunk(902, s1["upload_id"], 0, b"V" * 1024)
            ready1 = rt.get_ready_upload_session(902, s1["upload_id"])

            # 1. On failure, staged file MUST stay on disk (not wiped by finally!)
            async def _fail_coro():
                raise RuntimeError("transient telegram error")

            loop = asyncio.get_running_loop()
            j_fail = rt.start_publish_job(
                user_id=902,
                coro_factory=_fail_coro,
                used_ids=[s1["upload_id"]],
                files_count=1,
                loop_override=loop,
            )
            self.assertEqual(j_fail["status"], "processing")
            await asyncio.sleep(0.05)
            st_fail = rt.get_publish_job(902, j_fail["job_id"])
            self.assertEqual(st_fail["status"], "error")
            self.assertTrue(ready1["path"].exists())

            # 2. Retry succeeds and cleans up temp file afterwards
            async def _ok_coro():
                return await st.publish_uploaded_files(
                    bot,
                    prof,
                    files=[(ready1["filename"], ready1["path"], ready1["mime_type"])],
                    title="Асинхронная публикация v47",
                )

            j_ok = rt.start_publish_job(
                user_id=902,
                coro_factory=_ok_coro,
                used_ids=[s1["upload_id"]],
                files_count=1,
                loop_override=loop,
            )
            await asyncio.sleep(0.05)
            st_ok = rt.get_publish_job(902, j_ok["job_id"])
            self.assertEqual(st_ok["status"], "ready")
            self.assertIsNotNone(st_ok["album"])
            self.assertEqual(st_ok["album"]["title"], "Асинхронная публикация v47")
            self.assertFalse(ready1["path"].exists())

        asyncio.run(_run_job_test())

    def test_v48_orientation_state_persistence_and_vertical_swipes(self) -> None:
        from bot.web.miniapp import render_miniapp_html

        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        for marker in [
            "Версия: v110",
            "currentMediaId",
            "getMediaStableId",
            "resolveActiveSlideIndex",
            "suppressTrackScroll",
            "alignLightboxScrollInstant",
            "bindVerticalSwipeGesture",
            'bindHorizontalStageSwipe',
            'bindHorizontalStageSwipe',
        ]:
            self.assertIn(marker, html)
        # Landscape fullscreen must NOT kill vertical swipes
        self.assertNotIn("if (document.body.classList.contains(\"landscape-video-fs\")) return;", html)

    def test_v49_telegram_fullscreen_direct_init_and_diagnostics(self) -> None:
        from bot.web.miniapp import render_miniapp_html
        from bot.web.gallery import render_album_page_html

        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        self.assertIn("Версия: v110", html)
        self.assertIn("if (app.requestFullscreen)", html)
        self.assertIn("[FrankPhoto Fullscreen] fullscreenChanged:", html)
        self.assertIn("[FrankPhoto Fullscreen] Telegram отклонил requestFullscreen", html)
        # Ensure we no longer block requestFullscreen behind hasApiVersion("8.0")
        self.assertNotIn('!hasApiVersion("8.0") || typeof app.requestFullscreen !== "function"', html)
        # Ensure event listeners are registered BEFORE calling requestFullscreen
        self.assertLess(html.index('app.onEvent("fullscreenFailed"'), html.index("if (app.requestFullscreen)"))

        gal = render_album_page_html("TEST49")
        self.assertIn('<script src="https://telegram.org/js/telegram-web-app.js"></script>', gal)
        self.assertIn("tg.requestFullscreen()", gal)

    def test_v50_video_virtualization_and_full_profile_system(self) -> None:
        from bot.services.storage import PermissionDeniedError, TelegramChannelStorage, UserProfile, ValidationError
        from bot.web.miniapp import render_miniapp_html

        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        for marker in [
            "Версия: v110",
            "virtualizeAlbumVideos",
            "recoverVideoNetwork",
            "profileEditorModal",
            "tiktok-grid",
            "PROFILE_FRAMES",
            "CUSTOM_EMOJIS",
            "renderProfileCommentsList",
            "/api/profile/media",
        ]:
            self.assertIn(marker, html)

        async def _run_v50():
            bot = _FakeBot(-10012345)
            st = TelegramChannelStorage(channel_id=-10012345, link_secret=b"sec50")
            p1 = UserProfile(id=501, display_name="Иван", username="ivan_tg")
            p2 = UserProfile(id=502, display_name="Гость", username="guest_tg")
            await st.upsert_profile(bot, p1)
            await st.upsert_profile(bot, p2)

            # 1. Update profile: custom name, unique username, bio, frame, emojis, links
            updated = await st.update_user_profile(bot, 501, {
                "display_name": "Иван Pro",
                "custom_username": "ivan_creator",
                "bio": "Фото и 4K видео :spark:\nНовая строка",
                "avatar_pos_x": 45,
                "avatar_pos_y": 35,
                "avatar_zoom": 1.35,
                "frame_id": "neon_cyan",
                "banner_preset": "cyber",
                "bg_preset": "aurora",
                "theme_accent": "#38BDF8",
                "name_emoji": ":crown:",
                "deco_emojis": [":spark:", ":fire:"],
                "links": [
                    {"title": "YouTube", "url": "https://youtube.com/@ivan", "icon": "youtube"},
                    {"title": "Site", "url": "example.com", "icon": "globe"},
                ],
                "profile_comments_enabled": True,
            })
            self.assertEqual(updated.effective_display_name(), "Иван Pro")
            self.assertEqual(updated.effective_username(), "ivan_creator")
            self.assertEqual(updated.frame_id, "neon_cyan")
            self.assertEqual(updated.name_emoji, ":crown:")
            self.assertEqual(len(updated.links), 2)
            self.assertEqual(updated.links[1]["url"], "https://example.com")

            # Unique username check
            with self.assertRaises(ValidationError):
                await st.update_user_profile(bot, 502, {"custom_username": "IVAN_CREATOR"})

            # XSS / dangerous URL rejection
            with self.assertRaises(ValidationError):
                await st.update_user_profile(bot, 501, {"links": [{"title": "Bad", "url": "javascript:alert(1)"}]})

            # Re-login upsert MUST preserve customized fields
            refreshed = await st.upsert_profile(bot, UserProfile(id=501, display_name="Иван", username="ivan_tg", photo_url="https://t.me/a.jpg"))
            self.assertEqual(refreshed.custom_display_name, "Иван Pro")
            self.assertEqual(refreshed.frame_id, "neon_cyan")

            # Upload custom avatar & custom frame
            png = b"\x89PNG\r\n\x1a\n" + b"0" * 64
            await st.upload_profile_media(bot, 501, "avatar", "av.png", png, "image/png")
            await st.upload_profile_media(bot, 501, "custom_frame", "fr.png", png, "image/png")
            ref_av = await st.get_profile_media_ref(bot, 501, "avatar")
            ref_fr = await st.get_profile_media_ref(bot, 501, "custom_frame")
            self.assertIsNotNone(ref_av)
            self.assertIsNotNone(ref_fr)

            # Profile comments: add, react, owner moderation delete, disable check
            c1 = await st.add_profile_comment(bot, 501, p2, "Крутой профиль!")
            self.assertEqual(c1["text"], "Крутой профиль!")
            c1_rx = await st.toggle_profile_comment_reaction(bot, 501, c1["id"], 501, "👍")
            self.assertEqual(c1_rx["reaction_counts"]["👍"], 1)
            # Owner moderates (deletes) guest's comment
            self.assertTrue(await st.delete_profile_comment(bot, 501, c1["id"], 501))
            # Disable profile comments -> guest blocked
            await st.update_user_profile(bot, 501, {"profile_comments_enabled": False})
            st._profile_comment_cooldowns.clear()
            with self.assertRaises(PermissionDeniedError):
                await st.add_profile_comment(bot, 501, p2, "Попытка при отключённых")

            # Author profile pagination
            for idx_p in range(3):
                await st.publish_uploaded_files(bot, p1, files=[(f"p{idx_p}.png", png, "image/png")], title=f"Post {idx_p}")
            page1 = await st.get_author_profile(bot, 501, viewer_id=502, offset=0, limit=2)
            self.assertEqual(len(page1["posts"]), 2)
            self.assertTrue(page1["has_more"])
            self.assertEqual(page1["next_offset"], 2)
            page2 = await st.get_author_profile(bot, 501, viewer_id=502, offset=2, limit=2)
            self.assertEqual(len(page2["posts"]), 1)
            self.assertFalse(page2["has_more"])

            # Regression check: _album_to_card MUST work with aiogram 3.x Dispatcher (only __getitem__, NOT iterable!)
            import api.webhook as wh_mod
            class _NonIterableDp:
                def __getitem__(self, k):
                    if k == "storage": return st
                    raise KeyError(k)
            old_dp = wh_mod._RUNTIME.dp
            wh_mod._RUNTIME.dp = _NonIterableDp()
            try:
                card = wh_mod._album_to_card(page1["posts"][0])
                self.assertEqual(card["author_name"], "Иван Pro")
                self.assertEqual(card["author_frame_id"], "custom")
                self.assertEqual(card["author_name_emoji"], ":crown:")
            finally:
                wh_mod._RUNTIME.dp = old_dp

        asyncio.run(_run_v50())

    def test_v52_media_pipeline_pregen_subtitles_and_animations(self) -> None:
        from bot.services.media_pipeline import MediaProcessingPipeline, probe_video_metadata
        from bot.services.storage import TelegramChannelStorage, UserProfile, UserProfile
        from bot.web.miniapp import render_miniapp_html

        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        for marker in [
            "Версия: v110",
            "--ease-spring",
            "reducedMotionBtn",
            "applyReducedMotion",
            "fp-zoomable",
            "effDuration",
        ]:
            self.assertIn(marker, html)

        # Test MP4 mvhd fallback duration probe (timescale=1000, duration=45000 -> 45.0s)
        fake_mp4 = b"\x00\x00\x00\x18ftypmp42" + b"mvhd" + b"\x00\x00\x00\x00" + (0).to_bytes(8, "big") + (1000).to_bytes(4, "big") + (45000).to_bytes(4, "big") + b"\x00" * 16
        probed = probe_video_metadata(fake_mp4)
        self.assertAlmostEqual(probed["duration_sec"], 45.0, places=1)

        # Test async MediaProcessingPipeline queue + dedup + storage persistence
        async def _run_pipe():
            pipe = MediaProcessingPipeline(max_workers=1)
            processed = []
            async def _worker(task):
                processed.append(task.dedup_key)
            pipe.ensure_workers(process_coro=_worker)
            self.assertTrue(pipe.enqueue(album_code="C52", media_idx=0, file_unique_id="u52"))
            # Duplicate enqueue must be rejected
            self.assertFalse(pipe.enqueue(album_code="C52", media_idx=0, file_unique_id="u52"))
            await asyncio.sleep(0.05)
            self.assertEqual(processed, ["C52:0:u52"])

            # Storage processing state & pre-generated multilingual subtitles persistence
            bot = _FakeBot(-10012345)
            st = TelegramChannelStorage(channel_id=-10012345, link_secret=b"sec52")
            prof = UserProfile(id=520, display_name="Иван", username="ivan")
            rec = await st.publish_uploaded_files(bot, prof, files=[("clip.mp4", fake_mp4, "video/mp4")], title="Видео v52")
            self.assertEqual(rec.items[0].processing_status, "uploaded")
            self.assertAlmostEqual(rec.items[0].duration_sec, 45.0, places=1)
            pending = await st.list_pending_processing_items(bot)
            self.assertEqual(len(pending), 1)
            await st.update_media_processing_state(
                bot,
                rec.code,
                0,
                status="ready",
                message="Готово",
                subtitles_add=[
                    {"id": "s_en", "lang": "en", "label": "English", "source": "auto", "source_lang": "en", "vtt_text": "WEBVTT\n\n00:00:00.000 --> 00:00:02.000\nHello"},
                    {"id": "s_ru", "lang": "ru", "label": "Русский", "source": "ai_translated", "source_lang": "en", "vtt_text": "WEBVTT\n\n00:00:00.000 --> 00:00:02.000\nПривет"},
                ],
            )
            reloaded = await st.get_publication_by_code(bot, rec.code)
            assert reloaded is not None
            self.assertEqual(reloaded.items[0].processing_status, "ready")
            self.assertEqual(len(reloaded.items[0].subtitles), 2)
            self.assertEqual(await st.list_pending_processing_items(bot), [])

        asyncio.run(_run_pipe())

    def test_v53_resilient_upload_init_retry_and_auto_subtitles_kick(self) -> None:
        from bot.web.miniapp import render_miniapp_html
        import api.webhook as wh_mod

        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        self.assertIn("Версия: v110", html)
        self.assertIn("for (let ia = 0; ia < 5; ia++)", html)
        self.assertIn("this._autoSubKicked = true;", html)

        # Verify 2 MB chunk size on server upload session
        rt = wh_mod._AsyncRuntime()
        sess = rt.create_upload_session(903, "big.mp4", "video/mp4", 5 * 1024 * 1024)
        self.assertEqual(sess["chunk_size"], 2 * 1024 * 1024)
        self.assertEqual(sess["total_chunks"], 3)
        self.assertGreater(rt._last_upload_activity_ts, 0.0)
        rt.drop_upload_session(sess["upload_id"])

    def test_v54_instant_pregenerated_subtitles_and_startup_backfill(self) -> None:
        from bot.services.storage import TelegramChannelStorage, UserProfile, UserProfile
        from bot.web.miniapp import render_miniapp_html

        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        self.assertIn("Версия: v110", html)
        self.assertIn("Готовый трек уже сохранён на сервере", html)

        async def _run_v54():
            bot = _FakeBot(-10012345)
            st = TelegramChannelStorage(channel_id=-10012345, link_secret=b"sec54")
            prof = UserProfile(id=540, display_name="Иван", username="ivan")
            rec = await st.publish_uploaded_files(bot, prof, files=[("clip.mp4", b"0" * 128, "video/mp4")], title="v54")
            need = await st.list_videos_needing_subtitles(bot)
            self.assertEqual(len(need), 1)
            # Mark no_speech -> must NOT be re-queued again
            await st.update_media_processing_state(bot, rec.code, 0, status="no_speech", message="Речь не обнаружена")
            self.assertEqual(await st.list_videos_needing_subtitles(bot), [])

        asyncio.run(_run_v54())

    def test_v55_no_stalled_reconnect_loop_seeking_and_smooth_transitions(self) -> None:
        from bot.web.miniapp import render_miniapp_html

        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        for marker in [
            "Версия: v110",
            "window.__FP_DIAG__",
            "wasPlayingBeforeSeek",
            "v.seekable",
            "stageAnimSeq",
        ]:
            self.assertIn(marker, html)
        # Must NOT reconnect on normal HTML5 `stalled` event!
        self.assertNotIn('v.addEventListener("stalled"', html)

    def test_v56_oom_safe_whisper_hallucination_filter_and_chunk_session_recovery(self) -> None:
        from pathlib import Path
        from bot.services.subtitles import SubtitleService, _is_hallucinated_segment
        from bot.web.miniapp import render_miniapp_html

        # 1. Антигаллюцинационный фильтр отсекает штампы, низкую уверенность и зацикливания
        self.assertTrue(_is_hallucinated_segment({"no_speech_prob": 0.78, "avg_logprob": -0.3}, "Привет мир"))
        self.assertTrue(_is_hallucinated_segment({"no_speech_prob": 0.1, "avg_logprob": -1.35}, "Неразборчивый шум"))
        self.assertTrue(_is_hallucinated_segment({"no_speech_prob": 0.1, "compression_ratio": 2.6}, "Повтор повтор"))
        self.assertTrue(_is_hallucinated_segment({}, "Субтитры создавал DimaTorzok"))
        self.assertTrue(_is_hallucinated_segment({}, "Thank you for watching!"))
        self.assertTrue(_is_hallucinated_segment({}, "да да да да"))
        self.assertFalse(_is_hallucinated_segment({"no_speech_prob": 0.12, "avg_logprob": -0.35, "compression_ratio": 1.1}, "Привет, добро пожаловать в FrankPhoto!"))

        # 2. Поддержка нулевого расхода RAM через Groq Whisper API
        svc = SubtitleService(groq_api_key="gsk_test_key", local_whisper_enabled=True)
        prov = svc.get_provider_status()
        self.assertEqual(prov["asr_provider"], "groq")
        self.assertTrue(prov["asr_configured"])

        # 3. Освобождение модели Whisper из RAM после транскрибации и настройки антигаллюцинаций
        sub_src = Path("bot/services/subtitles.py").read_text(encoding="utf-8")
        self.assertIn("self._whisper_model_instance = None", sub_src)
        self.assertIn('"condition_on_previous_text": False', sub_src)
        self.assertIn('"repetition_penalty": 1.15', sub_src)

        # 4. Серверный 410 session_expired на /chunk и автопереинициализация сессии на клиенте + тихая автоподготовка субтитров
        wh_src = Path("api/webhook.py").read_text(encoding="utf-8")
        self.assertIn("session_expired", wh_src)
        self.assertIn("await asyncio.sleep(25.0)", wh_src)
        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        self.assertIn("Версия: v110", html)
        self.assertIn("needSessionReset", html)
        self.assertIn("this.requestSubtitles(autoMode, false, !this.aiPrefs.enabled)", html)

    def test_v57_frank_2_0_comprehensive_overhaul(self) -> None:
        from pathlib import Path
        from bot.handlers import admin as admin_handler
        from bot.services.storage import UserProfile
        from bot.web.miniapp import render_miniapp_html

        # 1. Админ-панель только в боте (серверная проверка admin_ids), полностью удалена из Mini App UI и API
        self.assertTrue(hasattr(admin_handler, "router"))
        self.assertTrue(hasattr(admin_handler, "_is_admin"))
        wh_src = Path("api/webhook.py").read_text(encoding="utf-8")
        self.assertIn("Админ-панель отключена в Mini App", wh_src)
        self.assertIn('"is_admin": False', wh_src)
        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        self.assertIn("Версия: v110", html)
        self.assertNotIn('id="viewAdmin"', html)
        self.assertNotIn('id="openAdminBtn"', html)
        self.assertNotIn("/api/admin/", html)

        # 2. Нижняя навигация: «Профиль» вместо «Мои», перенос редактирования в Настройки
        self.assertIn('data-tab="profile"', html)
        self.assertNotIn('data-tab="mine"', html)
        self.assertIn('id="settingsEditProfileRow"', html)

        # 3. Галерея без стрелок в обычном режиме + тап-переключение + safe-area / z-index
        self.assertIn("#stagePrev,\n    #stageNext", html)
        self.assertIn("relX < 0.34", html)
        self.assertIn("z-index: 320 !important", html)

        # 4. Редактор аватара (TikTok), редактор обложки с безопасной областью, единый редактор палитры
        for marker in [
            'id="avatarCropModal"',
            "crop-circle-mask",
            "renderOrientedAvatarBlob",
            'id="bannerCropModal"',
            "banner-safe-zone",
            'id="pePalPicker"',
            'id="pePalHex"',
            "hexToRgbHsl",
            'id="pePalSaveComboBtn"',
            'id="pePalResetAllBtn"',
        ]:
            self.assertIn(marker, html)

        # 5. Расширенные поля UserProfile (banner_pos_x, banner_zoom, theme_palette, saved_palette)
        prof = UserProfile.from_dict({
            "id": 77,
            "display_name": "Tester",
            "banner_pos_x": 35,
            "banner_pos_y": 60,
            "banner_zoom": 1.4,
            "theme_palette": {"accent": "#38BDF8", "bg": "#111827", "text": "#F8FAFC"},
            "saved_palette": {"accent": "#A855F7"},
        })
        pub = prof.to_public_dict()
        self.assertEqual(pub["banner_pos_x"], 35)
        self.assertEqual(pub["banner_zoom"], 1.4)
        self.assertEqual(pub["theme_palette"]["accent"], "#38BDF8")
        self.assertEqual(pub["saved_palette"]["accent"], "#A855F7")

        # 6. Изоляция субтитров между видео в альбоме
        for marker in [
            "isCurrentActiveVideo()",
            "clearSubtitleOverlay(",
            "activeTrackMediaId",
            "subReqSeq",
        ]:
            self.assertIn(marker, html)

    def test_v58_adaptive_media_viewer_no_empty_bars(self) -> None:
        from bot.web.miniapp import render_miniapp_html
        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        self.assertIn("Версия: v110", html)
        self.assertIn("function fitAlbumStageToActiveSlide", html)
        self.assertNotIn("max-height: 60dvh", html)
        self.assertIn("max-height: min(78dvh, calc(var(--fp-vh, 100dvh) - 165px))", html)

    def test_v59_fullscreen_no_double_swipe_jitter(self) -> None:
        from bot.web.miniapp import render_miniapp_html
        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        self.assertIn("Версия: v110", html)
        self.assertIn("scroll-behavior: auto !important;", html)
        self.assertNotIn('bindVerticalSwipeGesture($("lightboxTrack"), "lightbox")', html)
        self.assertIn("commitSettledSlide", html)

    def test_v60_zoom_nsfw_system_local_moderation_and_profile_saved(self) -> None:
        import numpy as np
        from bot.services.content_moderation import ANALYZER_VERSION, LocalContentModerationService
        from bot.services.storage import PublicationRecord, UserProfile
        from bot.web.miniapp import render_miniapp_html

        # 1. Настройки контента 18+ и безопасная миграция существующих пользователей UserProfile
        legacy_user = UserProfile.from_dict({"id": 1, "display_name": "Legacy"})
        self.assertTrue(legacy_user.content_onboarding_done)  # старые пользователи не проходят повторную регистрацию
        self.assertFalse(legacy_user.effective_allow_nsfw())  # безопасный режим по умолчанию

        new_user = UserProfile(id=2, display_name="Newbie")
        self.assertFalse(new_user.content_onboarding_done)
        self.assertFalse(new_user.effective_allow_nsfw())

        opted_in = UserProfile.from_dict({"id": 3, "display_name": "OptIn", "allow_nsfw": True, "content_onboarding_done": True})
        self.assertTrue(opted_in.effective_allow_nsfw())
        self.assertTrue(opted_in.to_public_dict()["allow_nsfw"])

        # 2. Фильтрация публикаций по статусу 18+ / Требуется проверка
        rec_safe = PublicationRecord(code="s1", msg_ids=[1], owner_id=10, kind="photo", count=1, caption="", created_at="2026-01-01", content_rating="safe")
        rec_nsfw = PublicationRecord(code="n1", msg_ids=[2], owner_id=10, kind="photo", count=1, caption="", created_at="2026-01-01", content_rating="nsfw")
        rec_rev = PublicationRecord(code="r1", msg_ids=[3], owner_id=10, kind="photo", count=1, caption="", created_at="2026-01-01", content_rating="needs_review")
        self.assertTrue(rec_safe.is_visible_for_viewer(viewer_allow_nsfw=False, viewer_id=99))
        self.assertFalse(rec_nsfw.is_visible_for_viewer(viewer_allow_nsfw=False, viewer_id=99))
        self.assertTrue(rec_nsfw.is_visible_for_viewer(viewer_allow_nsfw=True, viewer_id=99))
        self.assertFalse(rec_rev.is_visible_for_viewer(viewer_allow_nsfw=False, viewer_id=99))
        self.assertTrue(rec_rev.is_visible_for_viewer(viewer_allow_nsfw=False, viewer_id=10))  # owner sees own post

        # 3. Локальный анализатор видеоконтента 18+ (без внешних API)
        mod = LocalContentModerationService()
        # Пустой список кадров -> Требуется проверка (никогда не помечается safe по умолчанию!)
        res_empty = mod.analyze_frames([])
        self.assertEqual(res_empty.rating, "needs_review")
        self.assertEqual(res_empty.label, "Требуется проверка")
        self.assertEqual(res_empty.version, ANALYZER_VERSION)
        # Обычные синие/пейзажные кадры -> Без возрастных ограничений
        cool_frames = [np.full((224, 224, 3), [40, 110, 180], dtype=np.uint8) for _ in range(4)]
        res_safe = mod.analyze_frames(cool_frames)
        self.assertEqual(res_safe.rating, "safe")
        self.assertEqual(res_safe.label, "Без возрастных ограничений")
        # Однотонный тёплый фон (защита от ложных срабатываний на свет/баннер) -> safe
        flat_warm = [np.full((224, 224, 3), [210, 160, 130], dtype=np.uint8) for _ in range(4)]
        res_warm = mod.analyze_frames(flat_warm)
        self.assertEqual(res_warm.rating, "safe")

        # 4. Фронтенд: зум фото, окно 18+, пункт в настройках и замена Комментариев в профиле на Сохранённые
        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        self.assertIn("Версия: v110", html)
        for marker in [
            "function attachPhotoZoom",
            "is-photo-zoomed",
            "item.original_url || item.url",
            'id="contentSettingsModal"',
            "В боте могут встречаться материалы для взрослых.",
            "Не показывать 18+",
            "Разрешить 18+",
            'id="nsfwSettingBtn"',
            'id="myProfTabSaved"',
            'id="myProfSavedPane"',
            "renderProfileSavedGrid",
        ]:
            self.assertIn(marker, html)
        self.assertNotIn('id="myProfTabReposted"', html)
        self.assertNotIn('id="myProfRepostedPane"', html)

    def test_v61_onboarding_once_no_birth_year_direct_links_and_immersive_fs(self) -> None:
        from pathlib import Path
        from bot.web.miniapp import render_miniapp_html

        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        self.assertIn("Версия: v110", html)
        # 1. Нет поля ввода года рождения
        self.assertNotIn("csBirthYearInput", html)
        self.assertNotIn("Год рождения", html)
        self.assertIn("Не показывать 18+", html)
        self.assertIn("Разрешить 18+", html)
        # 2. Окно регистрации показывается только при allowOnboarding (не при прямых ссылках)
        self.assertIn("allowOnboarding: true", html)
        self.assertIn("fp_content_onb_done_", html)
        # 3. Прямая ссылка /api/album/{code} не блокируется глобальным фильтром 18+
        wh_src = Path("api/webhook.py").read_text(encoding="utf-8")
        self.assertNotIn('"code": "nsfw_restricted"', wh_src)
        # 4. Настоящий immersive fullscreen + сохранение позиции прокрутки
        for marker in [
            "setImmersiveFullscreen",
            'navigationUI: "hide"',
            "setImmersiveMode",
            "body.lightbox-open .tabbar",
            "_preLightboxScrollY",
        ]:
            self.assertIn(marker, html)

    def test_v62_no_scroll_video_switch_hamburger_menu_and_saved_moved(self) -> None:
        from bot.web.miniapp import render_miniapp_html

        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        self.assertIn("Версия: v110", html)
        # 1. В обычном режиме альбома нет перехвата вертикального скролла на stageTrack
        self.assertNotIn('bindVerticalSwipeGesture($("stageTrack")', html)
        self.assertIn("bindHorizontalStageSwipe", html)
        # 2. В нижней навигации нет вкладки Сохранённое
        self.assertNotIn('data-tab="saved"', html)
        # 3. Шестерёнка настроек в шапке и модалки блокировок
        for marker in [
            'id="topSettingsBtn"',
            'id="viewSettings"',
            'id="settingsBlockedAuthorsBtn"',
            'id="settingsHiddenPostsBtn"',
            'id="blockedAuthorsModal"',
            'id="hiddenPostsModal"',
        ]:
            self.assertIn(marker, html)

    def test_v63_profile_four_icon_tabs_likes_stats_gear_settings_and_tabbar(self) -> None:
        from bot.web.miniapp import render_miniapp_html
        from bot.services.storage import TelegramChannelStorage, UserProfile, MediaItem

        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        self.assertIn("Версия: v110", html)
        # 1. Шестерёнка настроек в шапке вместо гамбургера; в настройках нет «Сохранённое»
        self.assertIn('id="topSettingsBtn"', html)
        self.assertNotIn('id="topMenuBtn"', html)
        self.assertNotIn('id="menuItemSaved"', html)
        self.assertNotIn('id="viewSaved"', html)
        settings_block = html.split('id="viewSettings"', 1)[1].split('</section>', 1)[0]
        self.assertNotIn("Сохранённое", settings_block)
        self.assertNotIn("Сохранённые", settings_block)
        # 2. В профиле 4 иконки-вкладки и нет текстовых кнопок «Сохранённые» / «Настройки»
        self.assertIn('class="prof-icon-tabs"', html)
        for marker in [
            'id="myProfTabPosts"',
            'id="myProfTabLiked"',
            'id="myProfTabSaved"',
            'id="myProfTabComments"',
            '#ic-grid',
            '#ic-heart',
            '#ic-bookmark',
            'id="myProfTabComments"',
            'id="myProfLikedPane"',
            'id="myProfCommentsPane"',
        ]:
            self.assertIn(marker, html)
        # 3. Нижняя навигация: 3 равномерные колонки, без Сохранённое
        self.assertIn("grid-template-columns: repeat(3, minmax(0, 1fr))", html)
        self.assertNotIn('data-tab="saved"', html)
        # 4. Статистика профиля показывает полученные лайки
        self.assertIn("computeTotalReceivedLikes", html)
        self.assertIn("myProfileLikesStatNum", html)
        # 5. Нет переключения видео при прокрутке
        self.assertNotIn('bindVerticalSwipeGesture($("stageTrack")', html)

        # 6. Бэкенд: реальные списки лайков, репостов и точный подсчёт полученных лайков
        async def _check_backend() -> None:
            from bot.services.storage import PublicationRecord
            bot = _FakeBot(-100123456)
            st = TelegramChannelStorage(-100123456, "test-secret")
            await st.ensure_loaded(bot)
            rec1 = PublicationRecord(
                code="p1",
                owner_id=101,
                author_name="Author1",
                kind="photo",
                title="Post 1",
                count=1,
                msg_ids=[1],
                caption="",
                created_at="2026-11-30T00:00:00+00:00",
                items=[MediaItem(file_id="f1", media_type="photo")],
            )
            rec2 = PublicationRecord(
                code="p2",
                owner_id=202,
                author_name="Author2",
                kind="photo",
                title="Post 2",
                count=1,
                msg_ids=[2],
                caption="",
                created_at="2026-11-30T00:00:01+00:00",
                items=[MediaItem(file_id="f2", media_type="photo")],
            )
            st._by_code["p1"] = rec1
            st._by_code["p2"] = rec2
            st._users["101"] = [rec1]
            st._users["202"] = [rec2]
            await st._persist_index_unlocked(bot)
            # Пользователь 202 ставит лайк посту 101; пользователь 101 лайкает и репостит пост 202
            await st.toggle_reaction(bot, 202, rec1.code, "👍", actor_name="Author2")
            await st.toggle_reaction(bot, 101, rec2.code, "👍", actor_name="Author1")
            await st.toggle_save(bot, 101, rec2.code, actor_name="Author1")
            await st.record_share(bot, rec2.code, "u:101", viewer_id=101)

            liked_101 = await st.list_liked_publications(bot, 101)
            self.assertEqual([r.code for r in liked_101], [rec2.code])
            reposted_101 = await st.list_reposted_publications(bot, 101)
            self.assertEqual([r.code for r in reposted_101], [rec2.code])
            mine_101 = await st.list_user_publications(bot, 101)
            total_likes_101 = sum(r.reaction_counts().get("👍", 0) for r in mine_101)
            self.assertEqual(total_likes_101, 1)

            # Снятие лайка убирает публикацию из списка лайкнутых
            await st.toggle_reaction(bot, 101, rec2.code, "👍", actor_name="Author1")
            liked_101_after = await st.list_liked_publications(bot, 101)
            self.assertEqual(liked_101_after, [])


        asyncio.run(_check_backend())

    def test_v64_gallery_stack_profile_card_actions_likes_card_and_immersive(self) -> None:
        from pathlib import Path
        from bot.web.miniapp import render_miniapp_html

        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        self.assertIn("Версия: v110", html)
        # 1. Вкладка «Загрузить» и классический экран загрузки сохранены, галерея из профиля удалена
        self.assertIn('data-tab="upload"', html)
        self.assertIn('id="uploadAddPlusBtn"', html)
        self.assertNotIn('id="profileGalleryDock"', html)
        # 2. Статистика профиля: карточка «Лайки» вместо «Публикации», без лишней строки profileStats
        self.assertNotIn('id="profileStats"', html)
        self.assertIn('id="myProfileLikesStatNum"', html)
        self.assertIn('<div class="prof-stat-lbl">Лайки</div>', html)
        # 3. Настройки и редактирование профиля перенесены в карточку профиля справа от аватара
        self.assertIn('id="topSettingsBtn"', html)
        self.assertIn('id="profileCardActions"', html)
        self.assertIn('id="profileEditIconBtn"', html)
        self.assertIn('id="topSettingsBtn"', html)
        # 4. Полноэкранный immersive-режим и нативный Android Kotlin-мост
        self.assertIn("setImmersiveFullscreen", html)
        self.assertIn("FrankPhotoAndroid", html)
        self.assertIn("exitFullscreen", html)
        bridge_kt = Path(__file__).resolve().parent.parent / "android" / "ImmersiveWebViewBridge.kt"
        self.assertTrue(bridge_kt.exists())
        kt_text = bridge_kt.read_text(encoding="utf-8")
        self.assertIn("WindowInsetsControllerCompat", kt_text)
        self.assertIn("fun setImmersiveMode(enable: Boolean)", kt_text)

    def test_v65_pro_photo_video_editor_and_media_replace(self) -> None:
        from pathlib import Path
        from bot.web.miniapp import render_miniapp_html
        from bot.services.storage import TelegramChannelStorage, UserProfile, PublicationRecord, MediaItem
        from bot.services.ai_retouch import get_ai_retouch_capabilities, process_ai_remove_background

        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        self.assertIn("Версия: v110", html)
        for marker in [
            ".upload-edit-media-btn",
            "FrankPhotoPhotoEditor",
            "FrankPhotoVideoEditor",
            "window.FrankPhotoEditor",
            'upload-edit-media-btn',
            'openUploadEntryEditor',
            "openMediaEditorForAlbum",
            "tiktok-tile-edit-btn",
        ]:
            self.assertIn(marker, html)

        editor_dir = Path(__file__).resolve().parent.parent / "bot" / "web" / "editor"
        for fname in ["editor.css", "photo_editor.js", "video_editor.js", "editor_shell.js"]:
            self.assertTrue((editor_dir / fname).is_file(), f"Missing {fname}")

        caps = get_ai_retouch_capabilities()
        self.assertIn("configured", caps)
        res_ai = process_ai_remove_background(b"pngbytes")
        self.assertTrue(res_ai["ok"])

        async def _check_replace() -> None:
            bot = _FakeBot(-100123456)
            st = TelegramChannelStorage(-100123456, "test-secret")
            await st.ensure_loaded(bot)
            rec = PublicationRecord(
                code="ed1",
                owner_id=101,
                author_name="Ivan",
                kind="photo",
                title="Edit Test",
                count=1,
                msg_ids=[11],
                caption="",
                created_at="2026-11-30T00:00:00+00:00",
                items=[MediaItem(file_id="orig_fid", msg_id=11, media_type="photo")],
            )
            st._by_code["ed1"] = rec
            st._users["101"] = [rec]
            await st._persist_index_unlocked(bot)

            updated = await st.replace_media_in_publication(
                bot,
                101,
                "ed1",
                0,
                filename="edited.png",
                data=b"\x89PNG\r\n\x1a\nfake",
                mime_type="image/png",
                width=800,
                height=600,
            )
            # Не создаётся дубликат публикации; обновляется тот же code и тот же индекс
            self.assertEqual(len(st._users["101"]), 1)
            self.assertEqual(updated.code, "ed1")
            self.assertNotEqual(updated.items[0].file_id, "orig_fid")
            self.assertEqual(updated.items[0].width, 800)

        asyncio.run(_check_replace())

    def test_v67_no_profile_gallery_and_upload_preview_pencil_editor(self) -> None:
        from pathlib import Path
        from bot.web.miniapp import render_miniapp_html

        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        self.assertIn("Версия: v110", html)
        # 1. Никакой отдельной «Галереи» в профиле
        self.assertNotIn('id="profileGalleryDock"', html)
        self.assertNotIn('id="profileMediaStack"', html)
        self.assertNotIn('id="galleryAddMediaBtn"', html)
        self.assertNotIn('id="stageEditMediaBtn"', html)
        # 2. Экран загрузки сохранён в исходном виде + иконка карандаша на превью
        self.assertIn('data-tab="upload"', html)
        self.assertIn('id="uploadAddPlusBtn"', html)
        self.assertIn('class="upload-edit-media-btn"', html)
        self.assertIn("openUploadEntryEditor", html)
        self.assertIn("localMode: true", html)
        # 3. Оболочка редактора поддерживает localMode без автопубликации
        shell_js = (Path(__file__).resolve().parent.parent / "bot" / "web" / "editor" / "editor_shell.js").read_text(encoding="utf-8")
        self.assertIn("if (activeCtx.localMode)", shell_js)
        self.assertIn("onLocalSaved", shell_js)

    def test_v68_subtitle_word_sync_abort_race_and_first_click_play(self) -> None:
        from pathlib import Path
        from bot.web.miniapp import render_miniapp_html

        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        self.assertIn("Версия: v110", html)
        # 1. Точное совпадение таймкодов без раннего опережения -0.04s
        self.assertIn("if (t >= c.start && t < c.end)", html)
        self.assertNotIn("t >= (c.start - 0.04)", html)
        # 2. AbortController и сброс субтитров при переключении видео
        self.assertIn("abortSubtitlesRequests", html)
        self.assertIn("subAbortCtrl", html)
        # 3. Единый автомат воспроизведения (loading/playing/paused/ended/error + wantPlay + _fpCancelWantPlay)
        for marker in [
            "applyPlayerState",
            "playerState",
            "wantPlay",
            "_fpCancelWantPlay",
            "fp-video-err-pill",
            "fp-spin",
        ]:
            self.assertIn(marker, html)
        # 4. Серверный Whisper использует word_timestamps=True и компактный speech_pad_ms=120
        sub_py = (Path(__file__).resolve().parent.parent / "bot" / "services" / "subtitles.py").read_text(encoding="utf-8")
        self.assertIn('"word_timestamps": True', sub_py)
        self.assertIn('"speech_pad_ms": 120', sub_py)


    def test_v111_media_disk_cache_before_telegram_and_retry_mime_sniff(self) -> None:
        import asyncio
        import tempfile
        from pathlib import Path
        from types import SimpleNamespace
        from api.webhook import _AsyncRuntime as BotRuntime, _mime_to_ext

        self.assertEqual(_mime_to_ext("image/jpeg"), "jpg")
        self.assertEqual(BotRuntime._sniff_media_mime(b"\xff\xd8\xff\xe0test", "application/octet-stream"), "image/jpeg")
        self.assertEqual(BotRuntime._sniff_media_mime(b"\x89PNG\r\n\x1a\ntest", ""), "image/png")
        self.assertEqual(BotRuntime._sniff_media_mime(b"RIFF1234WEBPtest", "application/octet-stream"), "image/webp")

        rt = BotRuntime()
        with tempfile.TemporaryDirectory() as td:
            rt._media_disk_cache_dir = Path(td)
            from PIL import Image
            import io
            image_buffer = io.BytesIO()
            Image.new("RGB", (8, 8), (120, 40, 200)).save(image_buffer, format="JPEG", quality=90)
            jpeg_bytes = image_buffer.getvalue()
            truncated_jpeg = jpeg_bytes[:24]
            self.assertTrue(BotRuntime._valid_photo_payload(jpeg_bytes, "image/jpeg"))
            self.assertFalse(BotRuntime._valid_photo_payload(truncated_jpeg, "image/jpeg"))
            self.assertFalse(BotRuntime._valid_photo_payload(b"<html>502 Bad Gateway</html>", "image/jpeg"))
            self.assertFalse(BotRuntime._valid_photo_payload(b'{"error":"unavailable"}', "image/jpeg"))
            rt._write_media_disk_cache("fid_cached_1", jpeg_bytes, "image/jpeg")
            rt._media_bytes_cache.clear()
            rt._file_path_cache.clear()

            # 1. Дисковый кэш должен читаться корректно без обращения к Telegram.
            disk_hit = rt._read_media_disk_cache("fid_cached_1")
            self.assertEqual(disk_hit, (jpeg_bytes, "image/jpeg"))

            # 2. _download_telegram_file_bytes сбрасывает протухший file_path и успешно повторяет загрузку.
            calls = {"get_file": 0, "download_file": 0}

            class _FlakyBot:
                async def get_file(self, file_id: str):
                    calls["get_file"] += 1
                    return SimpleNamespace(file_path=f"photos/{file_id}_v{calls['get_file']}.jpg")

                async def download_file(self, file_path: str, destination):
                    calls["download_file"] += 1
                    if calls["download_file"] == 1:
                        raise TimeoutError("simulated transient timeout")
                    destination.write(jpeg_bytes)

            rt._file_path_cache["fid_flaky"] = ("photos/stale.jpg", 9999999999.0)
            got = asyncio.run(rt._download_telegram_file_bytes(_FlakyBot(), "fid_flaky", attempts=3, photo_mime="image/jpeg"))
            self.assertEqual(got, jpeg_bytes)
            self.assertEqual(calls["download_file"], 2)
            self.assertEqual(calls["get_file"], 1)

            # 3. fetch_media_bytes сначала проверяет RAM и диск, не вызывая bot.get_file() при попадании в кэш.
            loop = asyncio.new_event_loop()
            try:
                pub_item = SimpleNamespace(
                    file_id="fid_cached_1",
                    mime_type="image/jpeg",
                    thumb_file_id="",
                    thumb_mime_type="",
                    media_type="photo",
                    chunk_file_ids=[],
                    quality_variants=[],
                )
                pub_rec = SimpleNamespace(
                    code="code123",
                    allow_download=True,
                    cover_item=pub_item,
                    cover_index=0,
                    items=[pub_item],
                )

                class _FakeStorage:
                    async def get_publication_by_code(self, _bot, _code):
                        return pub_rec

                class _OfflineBot:
                    async def get_file(self, _fid):
                        raise AssertionError("bot.get_file() must NOT be called when media is in disk cache")

                    async def download_file(self, _fp, destination):
                        raise AssertionError("bot.download_file() must NOT be called when media is in disk cache")

                fake_settings = SimpleNamespace(link_secret=b"secret")
                rt.ensure_started = lambda: (loop, fake_settings, _OfflineBot(), {"storage": _FakeStorage()})
                rt.run = lambda coro, timeout=30.0: loop.run_until_complete(coro)
                rt.fetch_media_item_meta = lambda *a, **kw: pub_item
                # Используем валидный подписанный код для decode_publication_code
                from bot.links import encode_publication_code
                valid_code = encode_publication_code([101], b"secret")
                res = rt.fetch_media_bytes(valid_code, "0")
                self.assertEqual(res, (jpeg_bytes, "image/jpeg"))

                # Invalid RAM + disk cache entries must be discarded and refreshed from Telegram.
                pub_item.file_id = "fid_corrupt_cache"
                rt._media_bytes_cache["fid_corrupt_cache"] = (truncated_jpeg, "image/jpeg")
                rt._write_media_disk_cache("fid_corrupt_cache", truncated_jpeg, "image/jpeg")
                refresh_calls = {"get_file": 0, "download_file": 0}

                class _RefreshingBot:
                    async def get_file(self, _fid):
                        refresh_calls["get_file"] += 1
                        return SimpleNamespace(file_path="photos/refreshed.jpg")

                    async def download_file(self, _path, destination):
                        refresh_calls["download_file"] += 1
                        destination.write(jpeg_bytes)

                rt.ensure_started = lambda: (loop, fake_settings, _RefreshingBot(), {"storage": _FakeStorage()})
                refreshed = rt.fetch_media_bytes(valid_code, "0")
                self.assertEqual(refreshed, (jpeg_bytes, "image/jpeg"))
                self.assertEqual(refresh_calls, {"get_file": 1, "download_file": 1})
            finally:
                loop.close()

    def test_v111_album_top_scroll_pin_and_resilient_photo_ui(self) -> None:
        from bot.web.miniapp import render_miniapp_html

        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        # Queue cancellation must settle discarded promises and never delete a newer inflight task.
        self.assertIn("run.cancel = () =>", html)
        self.assertIn("resolve(url);", html)
        self.assertIn("if (inflight.get(url) === taskPromise) inflight.delete(url);", html)
        # Задача №1: устойчивая загрузка и локальная кнопка повтора при ошибке отдельного фото
        for marker in [
            "fp-img-retry-box",
            "function invalidate(url)",
            "imgEl._fpResilientBound",
            "Не удалось загрузить фото",
            "Не удалось загрузить оригинал",
        ]:
            self.assertIn(marker, html)
        # Задача №2: надёжный сброс скролла при открытии публикации и сохранение позиции ленты
        for marker in [
            "html, body { overflow-anchor: none; }",
            'history.scrollRestoration = "manual"',
            "function resetAllScrollContainersToTop()",
            "function pinAlbumScrollTop(",
            "function cancelAlbumScrollPin()",
            'if (state.currentView !== "album" || state.currentAlbumCode !== code) return;',
            "state.feedScrollY = getPageScrollY();",
        ]:
            self.assertIn(marker, html)

    def test_guest_login_recovers_expired_token_and_returns_to_shared_post(self) -> None:
        from bot.handlers.start import _start_payload_to_code
        from bot.web.miniapp import render_miniapp_html

        self.assertEqual(_start_payload_to_code("login"), "")
        self.assertEqual(_start_payload_to_code("login_a_hu_2_33fe1871"), "a_hu_2_33fe1871")
        self.assertEqual(_start_payload_to_code("a_hu_2_33fe1871"), "a_hu_2_33fe1871")

        html = render_miniapp_html(bot_username="FrankPhoto_bot")
        self.assertIn('localStorage.removeItem("photobot_auth_token")', html)
        self.assertIn('const loginPayload = albumCode ? `login_${albumCode}` : "login";', html)
        self.assertIn('https://t.me/${BOT_USERNAME}?start=${encodeURIComponent(loginPayload)}', html)


class TestAnonymousAlbumComments(unittest.TestCase):
    def test_anonymous_comment_hides_public_identity_but_keeps_internal_owner(self) -> None:
        comment = CommentRecord(
            id="anon123",
            user_id=123456,
            author_name="Private Name",
            author_photo_url="https://example.com/avatar.jpg",
            text="Привет",
            created_at="2026-12-21T00:00:00+00:00",
            is_anonymous=True,
        )
        public = comment.to_public_dict(viewer_id=123456)
        self.assertEqual(comment.user_id, 123456)
        self.assertEqual(public["user_id"], 0)
        self.assertEqual(public["author_name"], "Анонимно")
        self.assertEqual(public["author_photo_url"], "")
        self.assertTrue(public["is_anonymous"])
        restored = CommentRecord.from_dict(comment.to_dict())
        self.assertTrue(restored.is_anonymous)
        self.assertEqual(restored.user_id, 123456)

    def test_comment_media_attachments_survive_storage_roundtrip(self) -> None:
        comment = CommentRecord(
            id="media123",
            user_id=42,
            author_name="Tester",
            author_photo_url="",
            text="Посмотри",
            created_at="2026-12-21T00:00:00+00:00",
            attachments=[
                MediaItem(
                    file_id="telegram-file-id",
                    mime_type="video/mp4",
                    media_type="video",
                    filename="clip.mp4",
                    file_size=12345,
                )
            ],
        )
        restored = CommentRecord.from_dict(comment.to_dict())
        self.assertEqual(len(restored.attachments), 1)
        self.assertEqual(restored.attachments[0].file_id, "telegram-file-id")
        public = restored.to_public_dict(viewer_id=42, album_code="album123")
        self.assertEqual(public["attachments"][0]["url"], "/media/comment/album123/media123/0")
        self.assertEqual(public["attachments"][0]["media_type"], "video")


class TestV64TrendingWindowBoundaries(unittest.TestCase):
    def test_trending_counts_only_views_inside_requested_window(self) -> None:
        from datetime import datetime, timezone
        from types import SimpleNamespace
        from bot.services.recommender import score_trending

        now = 1_800_000_000.0
        created_at = datetime.fromtimestamp(now - 3600, timezone.utc).isoformat()

        def record(events):
            item = SimpleNamespace(
                created_at=created_at,
                view_events=list(events),
                views=200,
                saves=set(),
                comments=[],
                shares=0,
                downloads=0,
                clicks=0,
                reaction_counts=lambda: {"👍": 4, "👎": 0},
            )
            item.owner_id = 1
            item.code = "test"
            return item

        baseline = score_trending(record([]), window="1h", now=now)
        old_event_score = score_trending(record([now - 2 * 86400]), window="1h", now=now)
        future_event_score = score_trending(record([now + 60]), window="1h", now=now)
        recent_event_score = score_trending(record([now - 120]), window="1h", now=now)

        self.assertAlmostEqual(old_event_score, baseline)
        self.assertAlmostEqual(future_event_score, baseline)
        self.assertGreater(recent_event_score, baseline)

        from bot.services.storage import PublicationRecord
        import time
        rank_now = time.time()
        rank_created = datetime.fromtimestamp(rank_now - 3600, timezone.utc).isoformat()
        stale_record = record([rank_now - 8 * 86400])
        active_record = record([rank_now - 120])
        stale_record.created_at = rank_created
        active_record.created_at = rank_created
        stale_popularity = PublicationRecord.popularity_score(stale_record)
        active_popularity = PublicationRecord.popularity_score(active_record)
        self.assertGreater(active_popularity, stale_popularity)
