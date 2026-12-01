"""Конфигурация бота из переменных окружения."""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


class ConfigError(ValueError):
    """Ошибка конфигурации при отсутствии или некорректности обязательных параметров."""


def _parse_int(name: str, raw: str | None, default: int | None = None) -> int:
    if raw is None or raw.strip() == "":
        if default is not None:
            return default
        raise ConfigError(f"Не задана обязательная переменная окружения: {name}")
    try:
        return int(raw.strip())
    except ValueError as exc:
        raise ConfigError(f"Переменная {name} должна быть целым числом, получено: {raw!r}") from exc


def _parse_float(name: str, raw: str | None, default: float) -> float:
    if raw is None or raw.strip() == "":
        return default
    try:
        return float(raw.strip())
    except ValueError as exc:
        raise ConfigError(f"Переменная {name} должна быть числом, получено: {raw!r}") from exc


@dataclass(frozen=True, slots=True)
class Settings:
    """Настройки Telegram-фотобота."""

    bot_token: str
    storage_channel_id: int
    link_secret: bytes
    public_base_url: str = ""
    miniapp_short_name: str = ""
    max_publications_per_user: int = 0
    max_caption_length: int = 900
    max_album_photos: int = 10
    rate_limit_seconds: float = 1.0
    webhook_secret: str = ""
    admin_ids: tuple[int, ...] = ()
    subtitle_service_url: str = ""
    subtitle_service_token: str = ""
    hf_api_token: str = ""
    hf_asr_model: str = "openai/whisper-large-v3-turbo"
    builtin_translate_enabled: bool = True
    local_whisper_enabled: bool = True
    local_whisper_model: str = "tiny"
    groq_api_key: str = ""
    groq_asr_model: str = "whisper-large-v3-turbo"
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    asr_model: str = "whisper-1"
    translate_model: str = "gpt-4o-mini"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"
    libretranslate_url: str = ""
    libretranslate_api_key: str = ""
    subtitle_cache_dir: str = ""

    @classmethod
    def from_env(cls) -> Settings:
        bot_token = os.getenv("BOT_TOKEN", "").strip()
        if not bot_token or ":" not in bot_token:
            raise ConfigError(
                "Не задан корректный BOT_TOKEN. Получите токен у @BotFather и укажите его в .env."
            )

        storage_channel_id = _parse_int("STORAGE_CHANNEL_ID", os.getenv("STORAGE_CHANNEL_ID"))
        if storage_channel_id >= 0:
            raise ConfigError(
                "STORAGE_CHANNEL_ID для приватного канала Telegram должен быть отрицательным "
                "числом (обычно начинается с -100...)."
            )

        raw_secret = os.getenv("LINK_SECRET", "").strip()
        if raw_secret:
            link_secret = raw_secret.encode("utf-8")
        else:
            link_secret = hashlib.sha256(f"tg-photobot-link:{bot_token}".encode("utf-8")).digest()

        # Render автоматически подставляет RENDER_EXTERNAL_URL (например, https://xxx.onrender.com)
        public_base_url = (
            os.getenv("PUBLIC_BASE_URL", "").strip()
            or os.getenv("RENDER_EXTERNAL_URL", "").strip()
        ).rstrip("/")

        max_publications = _parse_int(
            "MAX_PUBLICATIONS_PER_USER",
            os.getenv("MAX_PUBLICATIONS_PER_USER"),
            default=0,
        )
        if max_publications < 0:
            raise ConfigError("MAX_PUBLICATIONS_PER_USER не может быть меньше 0 (0 = без лимита).")

        max_caption = _parse_int(
            "MAX_CAPTION_LENGTH",
            os.getenv("MAX_CAPTION_LENGTH"),
            default=900,
        )
        max_caption = max(100, min(max_caption, 1024))

        rate_limit = _parse_float(
            "RATE_LIMIT_SECONDS",
            os.getenv("RATE_LIMIT_SECONDS"),
            default=1.0,
        )
        rate_limit = max(0.0, rate_limit)

        webhook_secret = os.getenv("WEBHOOK_SECRET", "").strip()

        return cls(
            bot_token=bot_token,
            storage_channel_id=storage_channel_id,
            link_secret=link_secret,
            public_base_url=public_base_url,
            miniapp_short_name=os.getenv("MINIAPP_SHORT_NAME", "").strip().strip("/"),
            max_publications_per_user=max_publications,
            max_caption_length=max_caption,
            rate_limit_seconds=rate_limit,
            webhook_secret=webhook_secret,
            admin_ids=tuple(
                dict.fromkeys(
                    [
                        int(x)
                        for raw_env in (os.getenv("ADMIN_IDS", ""), os.getenv("ADMIN_USER_IDS", ""), os.getenv("OWNER_ID", ""))
                        for x in raw_env.replace(";", ",").replace(" ", ",").split(",")
                        if x.strip().lstrip("-").isdigit()
                    ]
                    or [8414054937]
                )
            ),
            subtitle_service_url=os.getenv("FRANKPHOTO_SUBTITLE_SERVICE_URL", "").strip().rstrip("/"),
            subtitle_service_token=os.getenv("FRANKPHOTO_SUBTITLE_SERVICE_TOKEN", "").strip(),
            hf_api_token=os.getenv("HF_API_TOKEN", "").strip(),
            hf_asr_model=os.getenv("HF_ASR_MODEL", "").strip() or "openai/whisper-large-v3-turbo",
            builtin_translate_enabled=os.getenv("BUILTIN_TRANSLATE_ENABLED", "1").strip().lower() not in {"0", "false", "no"},
            local_whisper_enabled=os.getenv("LOCAL_WHISPER_ENABLED", "1").strip().lower() not in {"0", "false", "no"},
            local_whisper_model=os.getenv("LOCAL_WHISPER_MODEL", "").strip() or "tiny",
            groq_api_key=os.getenv("GROQ_API_KEY", "").strip(),
            groq_asr_model=os.getenv("GROQ_ASR_MODEL", "").strip() or "whisper-large-v3-turbo",
            openai_api_key=os.getenv("OPENAI_API_KEY", "").strip(),
            openai_base_url=(os.getenv("OPENAI_BASE_URL", "").strip() or "https://api.openai.com/v1").rstrip("/"),
            asr_model=os.getenv("ASR_MODEL", "").strip() or "whisper-1",
            translate_model=os.getenv("TRANSLATE_MODEL", "").strip() or "gpt-4o-mini",
            gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
            gemini_model=os.getenv("GEMINI_MODEL", "").strip() or "gemini-2.0-flash",
            libretranslate_url=os.getenv("LIBRETRANSLATE_URL", "").strip().rstrip("/"),
            libretranslate_api_key=os.getenv("LIBRETRANSLATE_API_KEY", "").strip(),
            subtitle_cache_dir=os.getenv("SUBTITLE_CACHE_DIR", "").strip(),
        )
