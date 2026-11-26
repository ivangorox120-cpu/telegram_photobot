"""Сборщик альбомов (Media Group) для aiogram 3.x.

Telegram отправляет каждое фото из альбома отдельным Update с общим `media_group_id`.
Этот middleware буферизует сообщения одного альбома в течение короткого окна (latency)
и передаёт в хендлер полный список `album: list[Message]` ровно один раз.
"""

from __future__ import annotations

import asyncio
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import Message, TelegramObject


class AlbumMiddleware(BaseMiddleware):
    """Объединяет сообщения с одинаковым `media_group_id` в один список `album`."""

    def __init__(self, latency: float = 0.6) -> None:
        self.latency = latency
        self._albums: dict[str, list[Message]] = {}

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        if not isinstance(event, Message) or not event.media_group_id:
            return await handler(event, data)

        group_id = event.media_group_id
        if group_id in self._albums:
            self._albums[group_id].append(event)
            return None

        self._albums[group_id] = [event]
        await asyncio.sleep(self.latency)

        messages = self._albums.pop(group_id, [event])
        messages.sort(key=lambda m: m.message_id)
        data["album"] = messages
        return await handler(event, data)
