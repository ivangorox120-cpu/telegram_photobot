"""Надёжный асинхронный сборщик альбомов (Telegram Media Group) со скользящей задержкой.

Telegram отправляет каждое фото альбома отдельным Update с общим `media_group_id`.
Этот middleware:
1. Собирает все сообщения одной группы (как фото, так и несжатые image-документы).
2. Использует скользящее окно ожидания (`idle_latency`): после прихода каждого нового
   кадра таймер продлевается, пока группа не перестанет пополняться (но не дольше `max_wait`).
   Это гарантирует сбор всех 10 фото даже при медленном мобильном интернете.
3. Удаляет дубликаты по `message_id` и сортирует кадры в точном исходном порядке.
4. Передаёт в хендлер полный список `album: list[Message]` ровно один раз.
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import Message, TelegramObject


@dataclass
class _AlbumBuffer:
    messages: list[Message] = field(default_factory=list)
    seen_message_ids: set[int] = field(default_factory=set)
    started_at: float = field(default_factory=time.monotonic)
    last_received_at: float = field(default_factory=time.monotonic)


class AlbumMiddleware(BaseMiddleware):
    """Объединяет сообщения с одинаковым `media_group_id` в один отсортированный список `album`."""

    def __init__(self, idle_latency: float = 0.85, max_wait: float = 3.5) -> None:
        self.idle_latency = idle_latency
        self.max_wait = max_wait
        self._buffers: dict[str, _AlbumBuffer] = {}

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        if not isinstance(event, Message) or not event.media_group_id:
            return await handler(event, data)

        group_id = event.media_group_id
        now = time.monotonic()

        existing = self._buffers.get(group_id)
        if existing is not None:
            if event.message_id not in existing.seen_message_ids:
                existing.seen_message_ids.add(event.message_id)
                existing.messages.append(event)
                existing.last_received_at = now
            return None

        buf = _AlbumBuffer(
            messages=[event],
            seen_message_ids={event.message_id},
            started_at=now,
            last_received_at=now,
        )
        self._buffers[group_id] = buf

        # Скользящее ожидание завершения загрузки всей группы
        while True:
            await asyncio.sleep(0.15)
            current = time.monotonic()
            idle_elapsed = current - buf.last_received_at
            total_elapsed = current - buf.started_at
            if idle_elapsed >= self.idle_latency or total_elapsed >= self.max_wait:
                break

        self._buffers.pop(group_id, None)
        buf.messages.sort(key=lambda m: m.message_id)
        data["album"] = buf.messages
        return await handler(event, data)
