"""Однократная регистрация Webhook в Telegram (для Vercel или другого serverless URL).

Использование:
    python scripts/set_webhook.py https://your-project.vercel.app/api/webhook
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bot.app import create_bot
from bot.config import Settings


async def main() -> None:
    if len(sys.argv) < 2:
        print("Использование: python scripts/set_webhook.py https://<ваш-домен>/api/webhook")
        sys.exit(1)

    webhook_url = sys.argv[1].strip()
    if not webhook_url.startswith("https://"):
        print("Ошибка: Telegram требует HTTPS-адрес для Webhook (https://...).")
        sys.exit(1)

    settings = Settings.from_env()
    bot = create_bot(settings)
    try:
        kwargs = {
            "url": webhook_url,
            "allowed_updates": ["message", "callback_query"],
            "drop_pending_updates": False,
        }
        if settings.webhook_secret:
            kwargs["secret_token"] = settings.webhook_secret

        ok = await bot.set_webhook(**kwargs)
        info = await bot.get_webhook_info()
        print(f"set_webhook -> {ok}")
        print(f"Текущий URL: {info.url}")
        print(f"Ожидающих обновлений: {info.pending_update_count}")
        if info.last_error_message:
            print(f"Последняя ошибка Telegram: {info.last_error_message}")
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
