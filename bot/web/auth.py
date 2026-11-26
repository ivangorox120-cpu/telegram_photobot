"""Серверная проверка подлинности Telegram WebApp `initData` (HMAC-SHA256).

Никогда не доверяет Telegram ID, переданному из фронтенда без подписи.
Алгоритм проверки строго по официальной спецификации Telegram Mini Apps:
1. secret_key = HMAC_SHA256(key=b"WebAppData", msg=bot_token)
2. data_check_string = отсортированные пары key=value (кроме hash), соединённые через '\\n'
3. calculated_hash = HMAC_SHA256(key=secret_key, msg=data_check_string).hexdigest()
4. Сравнение calculated_hash и hash через hmac.compare_digest + проверка auth_date.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from dataclasses import dataclass
from urllib.parse import parse_qsl

MAX_AUTH_AGE_SECONDS = 86400  # 24 часа


class AuthError(ValueError):
    """Ошибка проверки подлинности Telegram initData."""


@dataclass(frozen=True, slots=True)
class TelegramWebAppUser:
    """Проверенный пользователь из подписанного Telegram initData."""

    id: int
    first_name: str
    last_name: str = ""
    username: str = ""
    photo_url: str = ""

    @property
    def display_name(self) -> str:
        full = f"{self.first_name} {self.last_name}".strip()
        if full:
            return full
        if self.username:
            return f"@{self.username}"
        return f"User {self.id}"


def verify_telegram_init_data(
    init_data: str,
    bot_token: str,
    *,
    max_age_seconds: int = MAX_AUTH_AGE_SECONDS,
    now: float | None = None,
) -> TelegramWebAppUser:
    """Проверяет подпись Telegram WebApp `initData` и возвращает данные пользователя."""
    raw = (init_data or "").strip()
    if not raw:
        raise AuthError("Откройте приложение внутри Telegram для авторизации.")

    pairs = parse_qsl(raw, keep_blank_values=True)
    params = dict(pairs)

    received_hash = params.pop("hash", "")
    if not received_hash:
        raise AuthError("Отсутствует подпись Telegram (hash).")

    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(params.items()))
    secret_key = hmac.new(b"WebAppData", bot_token.encode("utf-8"), hashlib.sha256).digest()
    expected_hash = hmac.new(
        secret_key, data_check_string.encode("utf-8"), hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(expected_hash, received_hash):
        raise AuthError("Недействительная подпись Telegram initData.")

    auth_date_raw = params.get("auth_date", "")
    try:
        auth_date = int(auth_date_raw)
    except ValueError as exc:
        raise AuthError("Некорректный auth_date.") from exc

    current_ts = time.time() if now is None else now
    if max_age_seconds > 0 and (current_ts - auth_date) > max_age_seconds:
        raise AuthError("Сессия Telegram устарела. Переоткройте Mini App.")

    user_json = params.get("user", "")
    if not user_json:
        raise AuthError("В initData отсутствуют данные пользователя.")

    try:
        user_data = json.loads(user_json)
        uid = int(user_data["id"])
    except (json.JSONDecodeError, KeyError, ValueError, TypeError) as exc:
        raise AuthError("Некорректные данные пользователя в initData.") from exc

    return TelegramWebAppUser(
        id=uid,
        first_name=str(user_data.get("first_name", "")).strip(),
        last_name=str(user_data.get("last_name", "")).strip(),
        username=str(user_data.get("username", "")).strip(),
        photo_url=str(user_data.get("photo_url", "")).strip(),
    )
