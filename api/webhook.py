"""Единый HTTP-сервер Webhook + веб-галерея в стиле Skrini + прокси оригиналов Telegram.

Архитектура (работает на бесплатном Render без VPS и без внешних БД):
1. Один постоянный фоновый asyncio event loop (`_AsyncRuntime`) обрабатывает все
   Telegram Webhook-обновления параллельно — благодаря этому `AlbumMiddleware`
   надёжно собирает альбомы из 2–10 фотографий (Media Group) в одну публикацию
   и отвечает ровно одним компактным сообщением.
2. `GET /a/<code>` — минималистичная тёмная веб-галерея в стиле Skrini (адаптация
   под Android, iPhone, ПК и Telegram WebApp).
3. `GET /api/album/<code>` — JSON-метаданные альбома из `photobot_index.json`
   (закреплённого в приватном Telegram-канале).
4. `GET /media/<code>/<index>` — потоковая отдача оригинального изображения с CDN
   Telegram по постоянному `file_id` без сохранения на диск и без раскрытия `BOT_TOKEN`.
"""

from __future__ import annotations

import asyncio
import io
import json
import logging
import threading
import time
from http.server import BaseHTTPRequestHandler
from typing import Any
from urllib.parse import parse_qs, urlparse

from aiogram import Bot, Dispatcher
from aiogram.types import Update

from bot.app import create_bot, create_dispatcher
from bot.config import Settings
from bot.links import decode_publication_code
from bot.services.storage import TelegramChannelStorage
from bot.web.gallery import render_album_page_html

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

FILE_PATH_CACHE_TTL = 1800.0  # 30 минут (ссылки Telegram file_path живут ~1 час)


class _AsyncRuntime:
    """Единый фоновый asyncio loop для конкурентного приёма Media Group и веб-запросов."""

    def __init__(self) -> None:
        self._init_lock = threading.Lock()
        self._started = False
        self.loop: asyncio.AbstractEventLoop | None = None
        self.settings: Settings | None = None
        self.bot: Bot | None = None
        self.dp: Dispatcher | None = None
        self._file_path_cache: dict[str, tuple[str, float]] = {}

    def ensure_started(self) -> tuple[asyncio.AbstractEventLoop, Settings, Bot, Dispatcher]:
        if not self._started:
            with self._init_lock:
                if not self._started:
                    loop = asyncio.new_event_loop()
                    ready = threading.Event()

                    def _runner() -> None:
                        asyncio.set_event_loop(loop)
                        ready.set()
                        loop.run_forever()

                    thread = threading.Thread(target=_runner, name="photobot-loop", daemon=True)
                    thread.start()
                    ready.wait()

                    settings = Settings.from_env()

                    async def _init_bot() -> tuple[Bot, Dispatcher]:
                        bot = create_bot(settings)
                        dp = create_dispatcher(settings, enable_album_middleware=True)
                        return bot, dp

                    bot, dp = asyncio.run_coroutine_threadsafe(_init_bot(), loop).result(timeout=15)
                    self.loop = loop
                    self.settings = settings
                    self.bot = bot
                    self.dp = dp
                    self._started = True

        assert self.loop and self.settings and self.bot and self.dp
        return self.loop, self.settings, self.bot, self.dp

    def schedule_update(self, payload: dict[str, Any]) -> None:
        """Планирует обработку Telegram Update в общем event loop без блокировки HTTP-потока."""
        loop, _, bot, dp = self.ensure_started()

        async def _feed() -> None:
            update = Update.model_validate(payload, context={"bot": bot})
            await dp.feed_update(bot, update)

        future = asyncio.run_coroutine_threadsafe(_feed(), loop)

        def _on_done(fut: Any) -> None:
            exc = fut.exception()
            if exc:
                logger.exception("Ошибка при обработке webhook update: %s", exc)

        future.add_done_callback(_on_done)

    def fetch_album_json(self, code: str) -> dict[str, Any] | None:
        """Возвращает JSON-описание альбома для фронтенда галереи."""
        loop, settings, bot, dp = self.ensure_started()
        if decode_publication_code(code, settings.link_secret) is None:
            return None

        storage: TelegramChannelStorage = dp["storage"]

        async def _load() -> dict[str, Any] | None:
            record = await storage.get_publication_by_code(bot, code)
            if record is None or not record.items:
                return None
            return {
                "code": record.code,
                "caption": record.caption,
                "count": len(record.items),
                "created_at": record.created_at,
                "photos": [
                    {
                        "index": idx,
                        "url": f"/media/{record.code}/{idx}",
                        "original_url": f"/media/{record.code}/{idx}?download=1",
                        "mime_type": item.mime_type,
                    }
                    for idx, item in enumerate(record.items)
                ],
            }

        return asyncio.run_coroutine_threadsafe(_load(), loop).result(timeout=20)

    def fetch_media_bytes(self, code: str, index: int) -> tuple[bytes, str] | None:
        """Загружает байты оригинального фото из Telegram CDN по file_id без записи на диск."""
        loop, settings, bot, dp = self.ensure_started()
        if index < 0 or decode_publication_code(code, settings.link_secret) is None:
            return None

        storage: TelegramChannelStorage = dp["storage"]

        async def _download() -> tuple[bytes, str] | None:
            record = await storage.get_publication_by_code(bot, code)
            if record is None or index >= len(record.items):
                return None

            item = record.items[index]
            now = time.monotonic()
            cached = self._file_path_cache.get(item.file_id)
            file_path = cached[0] if cached and cached[1] > now else None

            if not file_path:
                tg_file = await bot.get_file(item.file_id)
                if not tg_file.file_path:
                    return None
                file_path = tg_file.file_path
                self._file_path_cache[item.file_id] = (file_path, now + FILE_PATH_CACHE_TTL)

            buf = io.BytesIO()
            await bot.download_file(file_path, destination=buf)
            return buf.getvalue(), item.mime_type or "image/jpeg"

        return asyncio.run_coroutine_threadsafe(_download(), loop).result(timeout=25)


_RUNTIME = _AsyncRuntime()


def _mime_to_ext(mime_type: str) -> str:
    return {
        "image/png": "png",
        "image/webp": "webp",
        "image/gif": "gif",
    }.get(mime_type.lower(), "jpg")


class handler(BaseHTTPRequestHandler):
    """HTTP-обработчик Webhook, веб-галереи и прокси медиа."""

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        query = parse_qs(parsed.query)

        # 1. Healthcheck
        if path in {"/", "/api/webhook", "/health"}:
            self._send_json(
                200,
                {"status": "ok", "service": "telegram-photobot", "mode": "webhook+gallery"},
            )
            return

        # 2. Страница веб-галереи в стиле Skrini: /a/<code> или /album/<code>
        if path.startswith("/a/") or path.startswith("/album/"):
            code = path.split("/", 2)[-1].strip()
            if not code:
                self._send_json(404, {"ok": False, "error": "not_found"})
                return
            html_bytes = render_album_page_html(code).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html_bytes)))
            self.end_headers()
            self.wfile.write(html_bytes)
            return

        # 3. JSON API альбома: /api/album/<code>
        if path.startswith("/api/album/"):
            code = path.removeprefix("/api/album/").strip()
            try:
                album_data = _RUNTIME.fetch_album_json(code)
            except Exception as exc:
                logger.exception("Ошибка загрузки альбома %s: %s", code, exc)
                self._send_json(500, {"ok": False, "error": "internal_error"})
                return
            if album_data is None:
                self._send_json(404, {"ok": False, "error": "album_not_found"})
                return
            self._send_json(200, album_data)
            return

        # 4. Потоковая отдача оригинала фото: /media/<code>/<index>
        if path.startswith("/media/"):
            parts = path.removeprefix("/media/").split("/")
            if len(parts) != 2 or not parts[1].isdigit():
                self._send_json(400, {"ok": False, "error": "bad_media_path"})
                return
            code, idx = parts[0], int(parts[1])
            try:
                media = _RUNTIME.fetch_media_bytes(code, idx)
            except Exception as exc:
                logger.exception("Ошибка проксирования медиа %s/%s: %s", code, idx, exc)
                self._send_json(502, {"ok": False, "error": "telegram_fetch_failed"})
                return

            if media is None:
                self._send_json(404, {"ok": False, "error": "media_not_found"})
                return

            data, mime_type = media
            download = query.get("download", ["0"])[0] == "1"
            ext = _mime_to_ext(mime_type)
            disposition = (
                f'attachment; filename="photo_{idx + 1}.{ext}"'
                if download
                else f'inline; filename="photo_{idx + 1}.{ext}"'
            )

            self.send_response(200)
            self.send_header("Content-Type", mime_type)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "public, max-age=86400")
            self.send_header("Content-Disposition", disposition)
            self.end_headers()
            self.wfile.write(data)
            return

        self._send_json(404, {"ok": False, "error": "not_found"})

    def do_POST(self) -> None:  # noqa: N802
        try:
            _, settings, _, _ = _RUNTIME.ensure_started()
        except Exception as exc:
            logger.error("Ошибка конфигурации: %s", exc)
            self._send_json(500, {"ok": False, "error": "configuration_error"})
            return

        if settings.webhook_secret:
            incoming_secret = self.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
            if incoming_secret != settings.webhook_secret:
                self._send_json(403, {"ok": False, "error": "forbidden"})
                return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(content_length)
            payload = json.loads(raw_body.decode("utf-8"))
        except Exception:
            self._send_json(400, {"ok": False, "error": "invalid_json"})
            return

        # Немедленно ставим update в общий event loop, чтобы кадры альбома собирались параллельно
        _RUNTIME.schedule_update(payload)
        self._send_json(200, {"ok": True})

    def _send_json(self, status_code: int, data: dict[str, Any]) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        logger.info("%s - %s", self.address_string(), format % args)
