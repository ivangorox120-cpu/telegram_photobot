"""Антиспам-защита (rate limiting) для сообщений и нажатий кнопок."""

from __future__ import annotations

import time
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject


class ThrottlingMiddleware(BaseMiddleware):
    """Ограничивает частоту запросов от одного пользователя.

    Сообщения, принадлежащие одному альбому (одинаковый media_group_id),
    не блокируются, чтобы загрузка альбома из 2–10 фото проходила без сбоев.
    """

    def __init__(self, rate_limit: float = 1.0, callback_limit: float = 0.5) -> None:
        self.rate_limit = rate_limit
        self.callback_limit = callback_limit
        self._last_event_at: dict[int, float] = {}
        self._seen_media_groups: dict[str, float] = {}
        self._last_warn_at: dict[int, float] = {}

    def is_allowed(
        self,
        user_id: int,
        *,
        is_callback: bool = False,
        media_group_id: str | None = None,
        now: float | None = None,
    ) -> bool:
        """Проверяет, разрешён ли запрос в текущий момент."""
        limit = self.callback_limit if is_callback else self.rate_limit
        if limit <= 0:
            return True

        current = time.monotonic() if now is None else now

        # Пропускаем все кадры уже начатого альбома
        if media_group_id:
            if media_group_id in self._seen_media_groups:
                return True
            self._seen_media_groups[media_group_id] = current
            # Периодическая очистка старых media_group_id
            if len(self._seen_media_groups) > 500:
                cutoff = current - 30.0
                self._seen_media_groups = {
                    k: v for k, v in self._seen_media_groups.items() if v >= cutoff
                }

        last_ts = self._last_event_at.get(user_id)
        if last_ts is not None and (current - last_ts) < limit:
            return False

        self._last_event_at[user_id] = current
        return True

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user = getattr(event, "from_user", None)
        if user is None:
            return await handler(event, data)

        is_callback = isinstance(event, CallbackQuery)
        media_group_id = event.media_group_id if isinstance(event, Message) else None
        now = time.monotonic()

        if not self.is_allowed(
            user.id,
            is_callback=is_callback,
            media_group_id=media_group_id,
            now=now,
        ):
            if is_callback:
                await event.answer("⏳ Не так быстро, подождите секунду.", show_alert=False)
            elif isinstance(event, Message):
                last_warn = self._last_warn_at.get(user.id, 0.0)
                if now - last_warn >= 5.0:
                    self._last_warn_at[user.id] = now
                    await event.answer("⏳ Слишком много запросов. Подождите пару секунд.")
            return None

        return await handler(event, data)
