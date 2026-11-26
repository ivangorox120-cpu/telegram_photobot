"""Serverless Webhook-обработчик для бесплатного запуска на Vercel (без VPS).

Как это работает:
- Telegram присылает каждый Update (сообщение/нажатие кнопки) HTTPS POST-запросом
  на https://<ваш-проект>.vercel.app/api/webhook.
- Vercel поднимает Python-функцию на ~200 мс, обрабатывает Update через aiogram 3.x
  и сразу «засыпает». Постоянный сервер не нужен.
- Все фото и JSON-индекс хранятся исключительно в приватном Telegram-канале.
"""

from __future__ import annotations

import asyncio
import json
import logging
from http.server import BaseHTTPRequestHandler

from aiogram.types import Update

from bot.app import create_bot, create_dispatcher
from bot.config import Settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def _process_update(payload: dict) -> None:
    settings = Settings.from_env()
    bot = create_bot(settings)
    # В stateless serverless каждый кадр альбома приходит отдельным HTTP-запросом,
    # поэтому AlbumMiddleware отключаем, чтобы не терять запросы между контейнерами.
    dp = create_dispatcher(settings, enable_album_middleware=False)
    try:
        update = Update.model_validate(payload, context={"bot": bot})
        await dp.feed_update(bot, update)
    finally:
        await bot.session.close()


class handler(BaseHTTPRequestHandler):
    """HTTP-обработчик Vercel Python Serverless Function."""

    def do_GET(self) -> None:  # noqa: N802
        body = json.dumps(
            {"status": "ok", "service": "telegram-photobot", "mode": "serverless-webhook"}
        ).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:  # noqa: N802
        try:
            settings = Settings.from_env()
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
            asyncio.run(_process_update(payload))
        except Exception as exc:
            logger.exception("Ошибка при обработке webhook update: %s", exc)
            # Возвращаем 200 OK, чтобы Telegram не зацикливал повторную отправку битого update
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
