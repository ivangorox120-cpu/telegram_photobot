"""Фабрика экземпляров Bot и Dispatcher (aiogram 3.x)."""

from __future__ import annotations

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from bot.config import Settings
from bot.handlers import errors, publications, start, upload
from bot.middlewares.album import AlbumMiddleware
from bot.middlewares.antispam import ThrottlingMiddleware
from bot.services.storage import TelegramChannelStorage


def create_bot(settings: Settings) -> Bot:
    """Создаёт экземпляр Bot с HTML-разметкой по умолчанию."""
    return Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )


def create_dispatcher(settings: Settings, *, enable_album_middleware: bool = True) -> Dispatcher:
    """Создаёт и настраивает Dispatcher со всеми middleware и роутерами."""
    dp = Dispatcher(storage=MemoryStorage())

    storage = TelegramChannelStorage(
        channel_id=settings.storage_channel_id,
        link_secret=settings.link_secret,
        max_publications_per_user=settings.max_publications_per_user,
    )

    # Внедрение зависимостей в хендлеры (aiogram 3 workflow_data)
    dp["settings"] = settings
    dp["storage"] = storage

    # Middleware
    throttling = ThrottlingMiddleware(rate_limit=settings.rate_limit_seconds)
    dp.message.middleware(throttling)
    dp.callback_query.middleware(throttling)

    if enable_album_middleware:
        dp.message.middleware(AlbumMiddleware(latency=0.6))

    # Порядок роутеров важен: start и publications до fallback-хендлера в upload
    dp.include_router(errors.router)
    dp.include_router(start.router)
    dp.include_router(publications.router)
    dp.include_router(upload.router)

    return dp
