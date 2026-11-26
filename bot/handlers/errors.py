"""Глобальный обработчик непредвиденных ошибок aiogram 3.x."""

from __future__ import annotations

import logging

from aiogram import Router
from aiogram.exceptions import TelegramAPIError
from aiogram.types import ErrorEvent

from bot.services.storage import StorageError

logger = logging.getLogger(__name__)
router = Router(name="errors")


@router.errors()
async def global_error_handler(event: ErrorEvent) -> bool:
    """Логирует ошибку и отправляет пользователю понятное сообщение без технических деталей."""
    exc = event.exception
    logger.exception("Необработанное исключение при обработке update: %s", exc)

    update = event.update
    if isinstance(exc, StorageError):
        user_text = f"⚠️ {exc}"
    elif isinstance(exc, TelegramAPIError):
        user_text = "⚠️ Временная ошибка Telegram API. Попробуйте повторить действие через пару секунд."
    else:
        user_text = "⚠️ Произошла непредвиденная ошибка. Попробуйте ещё раз."

    try:
        if update.message:
            await update.message.answer(user_text)
        elif update.callback_query:
            await update.callback_query.answer(user_text[:190], show_alert=True)
    except Exception:
        logger.debug("Не удалось отправить сообщение об ошибке пользователю", exc_info=True)

    return True
