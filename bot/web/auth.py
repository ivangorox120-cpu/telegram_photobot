"""Серверная проверка подлинности пользователя Telegram (WebApp `initData` + подписанный токен бота).

Поддерживает два криптографически защищённых способа (оба подписаны HMAC-SHA256 на базе BOT_TOKEN):
1. `verify_telegram_init_data` — стандартная проверка Telegram WebApp `initData`.
2. `create_signed_user_token` / `verify_signed_user_token` — подписанный токен, который
   сам бот выдаёт пользователю после `/start` или `/start login`. Это гарантирует вход
   даже если `telegram.org` недоступен без VPN или ссылка открыта во встроенном браузере.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from dataclasses import dataclass
from urllib.parse import parse_qsl

MAX_AUTH_AGE_SECONDS = 86400  # 24 часа для initData
MAX_TOKEN_AGE_SECONDS = 30 * 86400  # 30 дней для подписанной сессии Mini App


class AuthError(ValueError):
    """Ошибка проверки подлинности Telegram-пользователя."""


@dataclass(frozen=True, slots=True)
class TelegramWebAppUser:
    """Проверенный пользователь Telegram."""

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


def _session_key(bot_token: str) -> bytes:
    return hmac.new(b"MiniAppSessionV1", bot_token.encode("utf-8"), hashlib.sha256).digest()


def create_signed_user_token(user: TelegramWebAppUser, bot_token: str, *, now: float | None = None) -> str:
    """Создаёт криптографически подписанный токен пользователя (выдаётся только ботом/сервером)."""
    payload = {
        "id": user.id,
        "fn": user.first_name,
        "ln": user.last_name,
        "un": user.username,
        "pu": user.photo_url,
        "ts": int(time.time() if now is None else now),
    }
    raw_json = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    b64 = base64.urlsafe_b64encode(raw_json).decode("ascii").rstrip("=")
    sig = hmac.new(_session_key(bot_token), b64.encode("ascii"), hashlib.sha256).hexdigest()[:32]
    return f"{b64}.{sig}"


def verify_signed_user_token(
    token: str,
    bot_token: str,
    *,
    max_age_seconds: int = MAX_TOKEN_AGE_SECONDS,
    now: float | None = None,
) -> TelegramWebAppUser:
    """Проверяет подпись и срок действия серверного токена пользователя."""
    raw = (token or "").strip()
    if "." not in raw:
        raise AuthError("Недействительный токен авторизации.")

    b64, received_sig = raw.rsplit(".", 1)
    expected_sig = hmac.new(_session_key(bot_token), b64.encode("ascii"), hashlib.sha256).hexdigest()[:32]
    if not hmac.compare_digest(expected_sig, received_sig):
        raise AuthError("Подпись токена недействительна.")

    padded = b64 + "=" * (-len(b64) % 4)
    try:
        payload = json.loads(base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8"))
        uid = int(payload["id"])
        ts = int(payload["ts"])
    except Exception as exc:
        raise AuthError("Повреждённый токен авторизации.") from exc

    current_ts = time.time() if now is None else now
    if max_age_seconds > 0 and (current_ts - ts) > max_age_seconds:
        raise AuthError("Срок действия сессии истёк. Нажмите «Войти через Telegram».")

    return TelegramWebAppUser(
        id=uid,
        first_name=str(payload.get("fn", "")).strip(),
        last_name=str(payload.get("ln", "")).strip(),
        username=str(payload.get("un", "")).strip(),
        photo_url=str(payload.get("pu", "")).strip(),
    )
