"""FirstVDS entry point: keep HTTP available while Telegram connectivity recovers."""
from __future__ import annotations

import asyncio
import logging
import os
import sys
from http.server import ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# Enable a durable production cache; unit-test instances stay isolated unless configured.
os.environ.setdefault(
    "FRANKPHOTO_INDEX_CACHE",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "photobot_index.json"),
)

from aiogram.client.session.base import BaseSession
from aiogram.client.telegram import TelegramAPIServer

_worker_url = os.environ.get(
    "TG_WORKER_URL",
    "https://tg-proxy.ivangorox120.workers.dev",
).rstrip("/")
_api = TelegramAPIServer.from_base(_worker_url)
_original_session_init = BaseSession.__init__


def _session_init(self, api=None, *args, **kwargs):
    return _original_session_init(self, api=_api, *args, **kwargs)


BaseSession.__init__ = _session_init

from api.webhook import _RUNTIME, handler  # noqa: E402


async def poll_forever(bot, dp) -> None:
    """Retry transient Worker/Telegram failures without taking down HTTP."""
    delay = 3
    max_delay = 60
    while True:
        try:
            # A temporary Worker outage must not terminate the HTTP process.
            await asyncio.wait_for(
                bot.delete_webhook(drop_pending_updates=False),
                timeout=25,
            )
            logging.info("Telegram webhook state checked; starting long polling")
            await dp.start_polling(
                bot,
                allowed_updates=dp.resolve_used_update_types(),
                handle_signals=False,
                close_bot_session=False,
            )
            logging.warning("Telegram polling stopped normally; retrying shortly")
            delay = 3
        except asyncio.CancelledError:
            raise
        except Exception:
            logging.exception(
                "Telegram connection/polling failed; HTTP remains available. "
                "Retrying in %s seconds.",
                delay,
            )
            await asyncio.sleep(delay)
            delay = min(max_delay, delay * 2)


def main() -> None:
    logging.basicConfig(
        level=os.environ.get("LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    loop, _, bot, dp = _RUNTIME.ensure_started()
    port = int(os.environ.get("PORT", "8000"))
    server = ThreadingHTTPServer(("0.0.0.0", port), handler)
    server.daemon_threads = True
    server.timeout = 1

    poll_future = asyncio.run_coroutine_threadsafe(poll_forever(bot, dp), loop)
    logging.info("STARTING_HTTP: %s ON %s", handler.__name__, port)
    try:
        # HTTP lifetime is independent of Telegram polling/Worker availability.
        while True:
            server.handle_request()
            if poll_future.done():
                try:
                    poll_future.result()
                except Exception:
                    logging.exception("Telegram supervisor exited unexpectedly; HTTP stays up")
                    poll_future = asyncio.run_coroutine_threadsafe(
                        poll_forever(bot, dp), loop
                    )
    except KeyboardInterrupt:
        logging.info("Shutdown requested")
    finally:
        poll_future.cancel()
        server.server_close()


if __name__ == "__main__":
    main()
