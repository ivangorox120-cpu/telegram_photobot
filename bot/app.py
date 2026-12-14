"""Фабрика экземпляров Bot и Dispatcher (aiogram 3.x)."""

from __future__ import annotations

import os

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from bot.config import Settings
from bot.handlers import admin, errors, publications, start, upload
from bot.middlewares.album import AlbumMiddleware
from bot.middlewares.antispam import ThrottlingMiddleware
from bot.services.admin_suite import AdminSuite
from bot.services.storage import TelegramChannelStorage

DEFAULT_TELEGRAM_API_BASE = "https://tg-proxy.ivangorox120.workers.dev"


def create_bot(settings: Settings) -> Bot:
    """Создаёт экземпляр Bot с HTML-разметкой и поддержкой Cloudflare Worker прокси."""
    api_base = (
        os.getenv("TELEGRAM_API_BASE")
        or os.getenv("TELEGRAM_API_URL")
        or os.getenv("TG_API_BASE")
        or os.getenv("TG_PROXY_URL")
        or DEFAULT_TELEGRAM_API_BASE
    ).strip().rstrip("/")

    kwargs: dict = {
        "token": settings.bot_token,
        "default": DefaultBotProperties(parse_mode=ParseMode.HTML),
    }
    if api_base and api_base.lower() not in {"direct", "off", "none", "default"}:
        try:
            from aiogram.client.session.aiohttp import AiohttpSession
            from aiogram.client.telegram import TelegramAPIServer

            kwargs["session"] = AiohttpSession(api=TelegramAPIServer.from_base(api_base))
        except ImportError:
            pass

    return Bot(**kwargs)


def create_dispatcher(settings: Settings, *, enable_album_middleware: bool = True) -> Dispatcher:
    """Создаёт и настраивает Dispatcher со всеми middleware и роутерами."""
    dp = Dispatcher(storage=MemoryStorage())

    storage = TelegramChannelStorage(
        channel_id=settings.storage_channel_id,
        link_secret=settings.link_secret,
        max_publications_per_user=settings.max_publications_per_user,
    )

    dp["settings"] = settings
    dp["storage"] = storage
    dp["admin_suite"] = AdminSuite()

    throttling = ThrottlingMiddleware(rate_limit=settings.rate_limit_seconds)
    dp.message.middleware(throttling)
    dp.callback_query.middleware(throttling)

    if enable_album_middleware:
        dp.message.middleware(AlbumMiddleware(idle_latency=0.85, max_wait=3.5))

    dp.errors.register(errors.global_error_handler)

    dp.include_router(admin.router)
    dp.include_router(start.router)
    dp.include_router(publications.router)
    dp.include_router(upload.router)

    return dp
    
