"""Удаление Webhook в Telegram (нужно, если вы переходите обратно на Long Polling)."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bot.app import create_bot
from bot.config import Settings


async def main() -> None:
    settings = Settings.from_env()
    bot = create_bot(settings)
    try:
        ok = await bot.delete_webhook(drop_pending_updates=False)
        print(f"delete_webhook -> {ok}")
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
