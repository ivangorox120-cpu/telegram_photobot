"""Генерация и проверка коротких подписанных ссылок (Deep-Link и веб-галерея)."""

from __future__ import annotations

import hashlib
import hmac
import re
from dataclasses import dataclass
from typing import Literal
from urllib.parse import quote

MAX_START_PAYLOAD_LENGTH = 64
MAX_ALBUM_SIZE = 10000
SIGNATURE_HEX_LENGTH = 8

_BASE36_ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyz"
_PAYLOAD_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


@dataclass(frozen=True, slots=True)
class DecodedLink:
    """Результат расшифровки и проверки deep-link payload."""

    kind: Literal["photo", "album"]
    message_ids: tuple[int, ...]
    code: str


def _to_base36(value: int) -> str:
    if value < 0:
        raise ValueError("message_id должен быть положительным целым числом")
    if value == 0:
        return "0"
    digits: list[str] = []
    n = value
    while n:
        n, rem = divmod(n, 36)
        digits.append(_BASE36_ALPHABET[rem])
    return "".join(reversed(digits))


def _from_base36(text: str) -> int:
    if not text:
        raise ValueError("Пустое base36 значение")
    return int(text, 36)


def _sign(body: str, secret: bytes) -> str:
    digest = hmac.new(secret, body.encode("ascii"), hashlib.sha256).hexdigest()
    return digest[:SIGNATURE_HEX_LENGTH]


def encode_publication_code(message_ids: list[int] | tuple[int, ...], secret: bytes) -> str:
    """Кодирует один или несколько message_id канала в короткий подписанный payload."""
    if not message_ids:
        raise ValueError("Список message_ids не может быть пустым")

    unique_sorted = sorted(set(message_ids))
    if any(mid <= 0 for mid in unique_sorted):
        raise ValueError("Все message_id должны быть больше 0")
    if len(unique_sorted) > MAX_ALBUM_SIZE:
        raise ValueError(f"В альбоме может быть не более {MAX_ALBUM_SIZE} фото")

    if len(unique_sorted) == 1:
        body = f"p_{_to_base36(unique_sorted[0])}"
    else:
        first_id = unique_sorted[0]
        is_contiguous = all(
            unique_sorted[i] == first_id + i for i in range(len(unique_sorted))
        )
        if is_contiguous:
            body = f"a_{_to_base36(first_id)}_{len(unique_sorted)}"
        else:
            deltas = [
                _to_base36(unique_sorted[i] - unique_sorted[i - 1])
                for i in range(1, len(unique_sorted))
            ]
            candidate = f"g_{_to_base36(first_id)}_{'-'.join(deltas)}"
            if len(candidate) + 1 + SIGNATURE_HEX_LENGTH <= MAX_START_PAYLOAD_LENGTH:
                body = candidate
            else:
                body = f"m_{_to_base36(first_id)}_{len(unique_sorted)}"

    sig = _sign(body, secret)
    code = f"{body}_{sig}"
    if len(code) > MAX_START_PAYLOAD_LENGTH or not _PAYLOAD_RE.match(code):
        raise ValueError(
            f"Сформированный код превышает ограничения Telegram Deep Linking: {code!r}"
        )
    return code


def decode_publication_code(code: str, secret: bytes) -> DecodedLink | None:
    """Проверяет формат и HMAC-подпись payload и возвращает список message_id."""
    if not code or not _PAYLOAD_RE.match(code):
        return None

    parts = code.split("_")
    if len(parts) < 3:
        return None

    sig = parts[-1]
    if len(sig) != SIGNATURE_HEX_LENGTH:
        return None

    body = "_".join(parts[:-1])
    expected_sig = _sign(body, secret)
    if not hmac.compare_digest(sig, expected_sig):
        return None

    prefix = parts[0]
    try:
        if prefix == "p" and len(parts) == 3:
            msg_id = _from_base36(parts[1])
            if msg_id <= 0:
                return None
            return DecodedLink(kind="photo", message_ids=(msg_id,), code=code)

        if prefix in {"a", "m"} and len(parts) == 4:
            first_id = _from_base36(parts[1])
            count = int(parts[2])
            if first_id <= 0 or not (2 <= count <= MAX_ALBUM_SIZE):
                return None
            ids = tuple(first_id + i for i in range(count))
            return DecodedLink(kind="album", message_ids=ids, code=code)

        if prefix == "g" and len(parts) == 4:
            first_id = _from_base36(parts[1])
            if first_id <= 0:
                return None
            delta_tokens = parts[2].split("-")
            if not (1 <= len(delta_tokens) <= MAX_ALBUM_SIZE - 1):
                return None
            ids_list = [first_id]
            for token in delta_tokens:
                delta = _from_base36(token)
                if delta <= 0:
                    return None
                ids_list.append(ids_list[-1] + delta)
            return DecodedLink(kind="album", message_ids=tuple(ids_list), code=code)
    except ValueError:
        return None

    return None


def build_deep_link(bot_username: str, code: str) -> str:
    """Формирует deep-link ссылку на публикацию внутри Telegram."""
    clean_username = bot_username.lstrip("@").strip()
    return f"https://t.me/{clean_username}?start={code}"


def build_gallery_url(public_base_url: str, code: str, bot_username: str = "") -> str:
    """Формирует публичную ссылку на веб-галерею Skrini (или fallback на deep-link)."""
    base = public_base_url.strip().rstrip("/")
    if base.startswith("https://") or base.startswith("http://"):
        return f"{base}/a/{code}"
    return build_deep_link(bot_username, code)


def build_share_url(link: str, caption: str = "") -> str:
    """Формирует нативную ссылку Telegram для кнопки «Поделиться»."""
    share_text = caption.strip() if caption.strip() else "Открой альбом по ссылке"
    if len(share_text) > 120:
        share_text = share_text[:117].rstrip() + "..."
    return f"https://t.me/share/url?url={quote(link, safe='')}&text={quote(share_text, safe='')}"
