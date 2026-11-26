"""Запуск Telegram-фотобота в режиме Long Polling.

Подходит для запуска:
- на бесплатном облачном тарифе (например, PythonAnywhere, Koyeb, Render);
- на Android через Termux;
- локально для тестирования (поддерживает альбомы из 2–10 фото полностью).
"""

from __future__ import annotations

import asyncio
import logging
import sys

from bot.app import create_bot, create_dispatcher
from bot.config import ConfigError, Settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


async def main() -> None:
    try:
        settings = Settings.from_env()
    except ConfigError as exc:
        logger.error("Ошибка конфигурации: %s", exc)
        sys.exit(1)

    bot = create_bot(settings)
    dp = create_dispatcher(settings, enable_album_middleware=True)

    try:
        # Убеждаемся, что webhook сброшен, иначе polling не получит обновления
        await bot.delete_webhook(drop_pending_updates=False)
        me = await bot.get_me()
        logger.info("Бот @%s запущен в режиме Long Polling.", me.username)

        # Проверяем доступ к каналу-хранилищу сразу при старте
        storage = dp["storage"]
        await storage.ensure_loaded(bot)
        logger.info("Канал-хранилище %s подключён успешно.", settings.storage_channel_id)

        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Бот остановлен пользователем.")
