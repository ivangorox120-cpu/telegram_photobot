"""Serverless / Render Webhook-обработчик для Telegram-фотобота."""

from __future__ import annotations

import asyncio
import json
import logging
import threading
from http.server import BaseHTTPRequestHandler

from aiogram import Dispatcher
from aiogram.types import Update

from bot.app import create_bot, create_dispatcher
from bot.config import Settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

_SETTINGS: Settings | None = None
_DP: Dispatcher | None = None
_REQUEST_LOCK = threading.Lock()


def _get_runtime() -> tuple[Settings, Dispatcher]:
    """Создаёт Settings и Dispatcher один раз на процесс."""
    global _SETTINGS, _DP
    if _SETTINGS is None or _DP is None:
        _SETTINGS = Settings.from_env()
        _DP = create_dispatcher(_SETTINGS, enable_album_middleware=False)
    return _SETTINGS, _DP


async def _process_update(payload: dict) -> None:
    settings, dp = _get_runtime()
    bot = create_bot(settings)
    try:
        update = Update.model_validate(payload, context={"bot": bot})
        await dp.feed_update(bot, update)
    finally:
        await bot.session.close()


class handler(BaseHTTPRequestHandler):
    """HTTP-обработчик Webhook."""

    def do_GET(self) -> None:  # noqa: N802
        body = json.dumps(
            {"status": "ok", "service": "telegram-photobot", "mode": "webhook"}
        ).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:  # noqa: N802
        try:
            settings, _ = _get_runtime()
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

        try:
            with _REQUEST_LOCK:
                asyncio.run(_process_update(payload))
        except Exception as exc:
            logger.exception("Ошибка при обработке webhook update: %s", exc)
            self._send_json(200, {"ok": False, "handled": False})
            return

        self._send_json(200, {"ok": True})

    def _send_json(self, status_code: int, data: dict) -> None:
        body = json.dumps(data).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        logger.info("%s - %s", self.address_string(), format % args)
  
