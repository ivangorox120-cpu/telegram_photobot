"""Персистентное хранилище альбомов, профилей, лайков/дизлайков, сохранений, комментариев и уведомлений."""

from __future__ import annotations

import asyncio
import io
import json
import logging
import os
import re
import unicodedata
import secrets
from urllib.parse import urlparse
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Literal

from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
try:
    from aiogram.exceptions import TelegramRetryAfter
except ImportError:
    class TelegramRetryAfter(Exception):
        retry_after: float = 2.0
from aiogram.types import BufferedInputFile, InputMediaDocument, InputMediaPhoto

from bot.links import decode_publication_code, encode_publication_code
from bot.services.recommender import (
    UserInterestProfile,
    compute_popular_hashtags,
    compute_related_hashtags,
    diversify_feed,
    normalize_game,
    normalize_tag,
    parse_hashtags,
    score_for_you,
    score_similar,
    score_trending,
    suggest_hashtags,
)

logger = logging.getLogger(__name__)

INDEX_FILENAME = "photobot_index.json"
INDEX_CAPTION = (
    "🗂 Служебный индекс Telegram Photo Mini App.\n"
    "Не удаляйте и не открепляйте это сообщение."
)
ALLOWED_REACTIONS = ("👍", "👎")
COMMENT_COOLDOWN_SECONDS = 3.0
VIEW_COOLDOWN_SECONDS = 300.0
MAX_NOTIFICATIONS_PER_USER = 30


class StorageError(RuntimeError):
    """Ошибка работы с каналом-хранилищем Telegram."""


class PublicationLimitError(StorageError):
    """Превышен лимит публикаций для пользователя."""


class PermissionDeniedError(StorageError):
    """Попытка изменить или удалить чужую публикацию/комментарий."""


class ValidationError(StorageError):
    """Некорректный пользовательский ввод или антиспам."""


def _norm_search_text(text: str) -> str:
    """Нормализует текст для поиска (NFKC переводит декоративные Unicode-шрифты вроде 𝙵𝚛𝚊𝚗𝚔 𝟸.𝟶 в Frank 2.0)."""
    return unicodedata.normalize("NFKC", str(text or "")).strip().lower()


@dataclass(slots=True)
class UserProfile:
    id: int
    display_name: str
    username: str = ""
    photo_url: str = ""
    notifications_enabled: bool = True
    # v50: расширенная персонализация профиля (обратно совместимые дефолты)
    custom_display_name: str = ""
    custom_username: str = ""
    bio: str = ""
    avatar_file_id: str = ""
    avatar_mime_type: str = "image/jpeg"
    avatar_chunk_file_ids: list[str] = field(default_factory=list)
    avatar_file_size: int = 0
    avatar_pos_x: int = 50
    avatar_pos_y: int = 50
    avatar_zoom: float = 1.0
    frame_id: str = ""
    custom_frame_file_id: str = ""
    custom_frame_mime_type: str = "image/png"
    banner_file_id: str = ""
    banner_mime_type: str = "image/jpeg"
    banner_chunk_file_ids: list[str] = field(default_factory=list)
    banner_file_size: int = 0
    banner_preset: str = ""
    banner_pos_x: int = 50
    banner_pos_y: int = 50
    banner_zoom: float = 1.0
    bg_file_id: str = ""
    bg_mime_type: str = "image/jpeg"
    bg_chunk_file_ids: list[str] = field(default_factory=list)
    bg_file_size: int = 0
    bg_preset: str = ""
    theme_accent: str = ""
    theme_palette: dict[str, str] = field(default_factory=dict)
    saved_palette: dict[str, str] = field(default_factory=dict)
    name_emoji: str = ""
    deco_emojis: list[str] = field(default_factory=list)
    links: list[dict[str, str]] = field(default_factory=list)
    profile_comments_enabled: bool = True
    profile_comments: list[dict[str, Any]] = field(default_factory=list)
    profile_music_enabled: bool = True
    primary_track_id: str = ""
    profile_tracks: list[dict[str, Any]] = field(default_factory=list)
    birth_year: int = 0
    content_onboarding_done: bool = False
    allow_nsfw: bool = False
    saved_at: dict[str, str] = field(default_factory=dict)
    liked_at: dict[str, str] = field(default_factory=dict)
    reposted_at: dict[str, str] = field(default_factory=dict)
    muted_authors: list[int] = field(default_factory=list)
    is_test_account: bool = False
    created_at: str = ""
    last_active_at: str = ""

    def can_enable_nsfw(self, current_year: int | None = None) -> bool:
        return True

    def effective_allow_nsfw(self, current_year: int | None = None) -> bool:
        return bool(self.allow_nsfw)

    def effective_display_name(self) -> str:
        return (self.custom_display_name or self.display_name or "Пользователь").strip()

    def effective_username(self) -> str:
        return (self.custom_username or self.username or "").strip()

    def effective_avatar_url(self) -> str:
        if self.avatar_file_id:
            return f"/media/profile/{self.id}/avatar?v={self.avatar_file_id[-8:]}"
        return self.photo_url or ""

    def effective_banner_url(self) -> str:
        if self.banner_file_id:
            return f"/media/profile/{self.id}/banner?v={self.banner_file_id[-8:]}"
        return ""

    def effective_bg_url(self) -> str:
        if self.bg_file_id:
            return f"/media/profile/{self.id}/bg?v={self.bg_file_id[-8:]}"
        return ""

    def effective_custom_frame_url(self) -> str:
        if self.custom_frame_file_id:
            return f"/media/profile/{self.id}/custom_frame?v={self.custom_frame_file_id[-8:]}"
        return ""

    def to_public_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "display_name": self.effective_display_name(),
            "telegram_name": self.display_name,
            "username": self.effective_username(),
            "custom_username": self.custom_username,
            "photo_url": self.effective_avatar_url(),
            "avatar_media_type": "video" if (self.avatar_file_id and str(self.avatar_mime_type or "").lower().startswith("video/")) else "photo",
            "avatar_mime_type": self.avatar_mime_type or "image/jpeg",
            "telegram_photo_url": self.photo_url,
            "has_custom_avatar": bool(self.avatar_file_id),
            "avatar_pos_x": int(self.avatar_pos_x),
            "avatar_pos_y": int(self.avatar_pos_y),
            "avatar_zoom": round(float(self.avatar_zoom), 2),
            "frame_id": self.frame_id,
            "custom_frame_url": self.effective_custom_frame_url(),
            "banner_url": self.effective_banner_url(),
            "banner_media_type": "video" if (self.banner_file_id and str(self.banner_mime_type or "").lower().startswith("video/")) else "photo",
            "banner_mime_type": self.banner_mime_type or "image/jpeg",
            "banner_preset": self.banner_preset,
            "banner_pos_x": int(self.banner_pos_x),
            "banner_pos_y": int(self.banner_pos_y),
            "banner_zoom": round(float(self.banner_zoom), 2),
            "bg_url": self.effective_bg_url(),
            "bg_preset": self.bg_preset,
            "theme_accent": self.theme_accent,
            "theme_palette": dict(self.theme_palette),
            "saved_palette": dict(self.saved_palette),
            "name_emoji": self.name_emoji,
            "deco_emojis": list(self.deco_emojis[:6]),
            "bio": self.bio,
            "links": list(self.links[:8]),
            "profile_comments_enabled": bool(self.profile_comments_enabled),
            "profile_music_enabled": bool(self.profile_music_enabled),
            "primary_track_id": self.primary_track_id,
            "profile_tracks": [
                {
                    "id": str(tr.get("id", "")),
                    "title": str(tr.get("title", "") or "Без названия"),
                    "artist": str(tr.get("artist", "") or ""),
                    "mime_type": str(tr.get("mime_type", "audio/mpeg") or "audio/mpeg"),
                    "file_size": int(tr.get("file_size", 0) or 0),
                    "audio_url": f"/media/profile/{self.id}/track/{tr.get('id', '')}",
                    "download_url": f"/media/profile/{self.id}/track/{tr.get('id', '')}?download=1",
                    "cover_url": (f"/media/profile/{self.id}/track_cover/{tr.get('id', '')}" if tr.get("cover_file_id") else ""),
                    "is_primary": bool(tr.get("id") and tr.get("id") == self.primary_track_id),
                    "created_at": str(tr.get("created_at", "")),
                }
                for tr in (self.profile_tracks or [])
                if isinstance(tr, dict) and tr.get("id") and tr.get("file_id")
            ],
            "notifications_enabled": bool(self.notifications_enabled),
            "birth_year": int(self.birth_year or 0),
            "content_onboarding_done": bool(self.content_onboarding_done),
            "allow_nsfw": bool(self.effective_allow_nsfw()),
            "can_enable_nsfw": bool(self.can_enable_nsfw()),
        }

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> UserProfile:
        raw_links = data.get("links") if isinstance(data.get("links"), list) else []
        clean_links = [
            {
                "id": str(lk.get("id", ""))[:24],
                "title": str(lk.get("title", ""))[:40],
                "url": str(lk.get("url", ""))[:300],
                "icon": str(lk.get("icon", "globe"))[:24],
            }
            for lk in raw_links[:8]
            if isinstance(lk, dict) and lk.get("url")
        ]
        raw_decos = data.get("deco_emojis") if isinstance(data.get("deco_emojis"), list) else []
        raw_pcomments = data.get("profile_comments") if isinstance(data.get("profile_comments"), list) else []
        return cls(
            id=int(data["id"]),
            display_name=str(data.get("display_name", "Пользователь")),
            username=str(data.get("username", "")),
            photo_url=str(data.get("photo_url", "")),
            notifications_enabled=bool(data.get("notifications_enabled", True)),
            custom_display_name=str(data.get("custom_display_name", "")),
            custom_username=str(data.get("custom_username", "")),
            bio=str(data.get("bio", "")),
            avatar_file_id=str(data.get("avatar_file_id", "")),
            avatar_mime_type=str(data.get("avatar_mime_type", "image/jpeg")),
            avatar_chunk_file_ids=[str(x) for x in (data.get("avatar_chunk_file_ids") or []) if x],
            avatar_file_size=int(data.get("avatar_file_size", 0) or 0),
            avatar_pos_x=max(0, min(100, int(data.get("avatar_pos_x", 50) or 50))),
            avatar_pos_y=max(0, min(100, int(data.get("avatar_pos_y", 50) or 50))),
            avatar_zoom=max(1.0, min(3.0, float(data.get("avatar_zoom", 1.0) or 1.0))),
            frame_id=str(data.get("frame_id", "")),
            custom_frame_file_id=str(data.get("custom_frame_file_id", "")),
            custom_frame_mime_type=str(data.get("custom_frame_mime_type", "image/png")),
            banner_file_id=str(data.get("banner_file_id", "")),
            banner_mime_type=str(data.get("banner_mime_type", "image/jpeg")),
            banner_chunk_file_ids=[str(x) for x in (data.get("banner_chunk_file_ids") or []) if x],
            banner_file_size=int(data.get("banner_file_size", 0) or 0),
            banner_preset=str(data.get("banner_preset", "")),
            banner_pos_x=max(0, min(100, int(data.get("banner_pos_x", 50) or 50))),
            banner_pos_y=max(0, min(100, int(data.get("banner_pos_y", 50) or 50))),
            banner_zoom=max(1.0, min(2.5, float(data.get("banner_zoom", 1.0) or 1.0))),
            bg_file_id=str(data.get("bg_file_id", "")),
            bg_mime_type=str(data.get("bg_mime_type", "image/jpeg")),
            bg_chunk_file_ids=[str(x) for x in (data.get("bg_chunk_file_ids") or []) if x],
            bg_file_size=int(data.get("bg_file_size", 0) or 0),
            bg_preset=str(data.get("bg_preset", "")),
            theme_accent=str(data.get("theme_accent", "")),
            theme_palette={
                str(k): str(v)
                for k, v in (data.get("theme_palette") or {}).items()
                if isinstance(k, str) and isinstance(v, str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", v.strip())
            } if isinstance(data.get("theme_palette"), dict) else {},
            saved_palette={
                str(k): str(v)
                for k, v in (data.get("saved_palette") or {}).items()
                if isinstance(k, str) and isinstance(v, str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", v.strip())
            } if isinstance(data.get("saved_palette"), dict) else {},
            name_emoji=str(data.get("name_emoji", "")),
            deco_emojis=[str(e)[:32] for e in raw_decos[:6] if str(e).strip()],
            links=clean_links,
            profile_comments_enabled=bool(data.get("profile_comments_enabled", True)),
            profile_comments=[c for c in raw_pcomments if isinstance(c, dict)],
            profile_music_enabled=bool(data.get("profile_music_enabled", True)),
            primary_track_id=str(data.get("primary_track_id", "") or ""),
            profile_tracks=[t for t in (data.get("profile_tracks") or []) if isinstance(t, dict) and t.get("id")],
            birth_year=int(data.get("birth_year", 0) or 0),
            # Существующие профили из базы без поля content_onboarding_done считаются уже зарегистрированными
            content_onboarding_done=bool(data.get("content_onboarding_done", True)),
            allow_nsfw=bool(data.get("allow_nsfw", False)),
            saved_at={
                str(k): str(v)
                for k, v in (data.get("saved_at") or {}).items()
                if isinstance(k, str) and isinstance(v, str)
            } if isinstance(data.get("saved_at"), dict) else {},
            liked_at={
                str(k): str(v)
                for k, v in (data.get("liked_at") or {}).items()
                if isinstance(k, str) and isinstance(v, str)
            } if isinstance(data.get("liked_at"), dict) else {},
            reposted_at={
                str(k): str(v)
                for k, v in (data.get("reposted_at") or {}).items()
                if isinstance(k, str) and isinstance(v, str)
            } if isinstance(data.get("reposted_at"), dict) else {},
            muted_authors=[
                int(x) for x in (data.get("muted_authors") or [])
                if isinstance(x, (int, float)) or (isinstance(x, str) and x.isdigit())
            ] if isinstance(data.get("muted_authors"), list) else [],
            is_test_account=bool(data.get("is_test_account", False)),
            created_at=str(data.get("created_at", "")),
            last_active_at=str(data.get("last_active_at", "")),
        )


def _extract_sent_thumb_id(sent: Any) -> str:
    """Извлекает file_id встроенной миниатюры видео/документа из ответа Telegram, если она есть."""
    for attr in ("video", "document", "animation"):
        obj = getattr(sent, attr, None)
        if obj is not None:
            th = getattr(obj, "thumbnail", None) or getattr(obj, "thumb", None)
            if th is not None and getattr(th, "file_id", None):
                return str(th.file_id)
    return ""


def _extract_sent_file_ids(sent: Any) -> tuple[str, str]:
    """Извлекает (file_id, file_unique_id) из любого типа ответа Telegram (document/video/audio/sticker/animation/voice/photo)."""
    for attr in ("document", "video", "audio", "animation", "sticker", "voice", "video_note"):
        obj = getattr(sent, attr, None)
        if obj is not None:
            fid = getattr(obj, "file_id", "") or ""
            fuid = getattr(obj, "file_unique_id", "") or ""
            if fid:
                return fid, fuid
    photos = getattr(sent, "photo", None)
    if photos:
        best = photos[-1]
        fid = getattr(best, "file_id", "") or ""
        fuid = getattr(best, "file_unique_id", "") or ""
        if fid:
            return fid, fuid
    return "", ""


def detect_image_dimensions(raw: bytes) -> tuple[int, int]:
    """Определяет (width, height) для PNG, JPEG, GIF и WebP без внешних библиотек."""
    if not raw or len(raw) < 16:
        return 0, 0
    # PNG: 8-byte signature + IHDR
    if raw[:8] == b"\x89PNG\r\n\x1a\n" and len(raw) >= 24:
        w = int.from_bytes(raw[16:20], "big")
        h = int.from_bytes(raw[20:24], "big")
        return (w, h) if w > 0 and h > 0 else (0, 0)
    # GIF87a / GIF89a
    if raw[:6] in (b"GIF87a", b"GIF89a") and len(raw) >= 10:
        w = int.from_bytes(raw[6:8], "little")
        h = int.from_bytes(raw[8:10], "little")
        return (w, h) if w > 0 and h > 0 else (0, 0)
    # WebP (RIFF....WEBP)
    if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP" and len(raw) >= 30:
        chunk = raw[12:16]
        if chunk == b"VP8X" and len(raw) >= 30:
            w = 1 + int.from_bytes(raw[24:27], "little")
            h = 1 + int.from_bytes(raw[27:30], "little")
            return (w, h) if w > 0 and h > 0 else (0, 0)
        if chunk == b"VP8 " and len(raw) >= 30:
            w = int.from_bytes(raw[26:28], "little") & 0x3FFF
            h = int.from_bytes(raw[28:30], "little") & 0x3FFF
            return (w, h) if w > 0 and h > 0 else (0, 0)
        if chunk == b"VP8L" and len(raw) >= 25:
            b0, b1, b2, b3 = raw[21], raw[22], raw[23], raw[24]
            w = 1 + (((b1 & 0x3F) << 8) | b0)
            h = 1 + (((b3 & 0x0F) << 10) | (b2 << 2) | ((b1 & 0xC0) >> 6))
            return (w, h) if w > 0 and h > 0 else (0, 0)
    # JPEG (SOF0..SOF3, SOF5..SOF7, SOF9..SOF11, SOF13..SOF15)
    if raw[:2] == b"\xff\xd8":
        i = 2
        n = len(raw)
        while i + 4 < n:
            if raw[i] != 0xFF:
                i += 1
                continue
            while i < n and raw[i] == 0xFF:
                i += 1
            if i >= n:
                break
            marker = raw[i]
            i += 1
            if marker in (0xD8, 0xD9, 0x01) or (0xD0 <= marker <= 0xD7):
                continue
            if i + 2 > n:
                break
            seg_len = int.from_bytes(raw[i : i + 2], "big")
            if seg_len < 2 or i + seg_len > n:
                break
            if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                if i + 7 <= n:
                    h = int.from_bytes(raw[i + 3 : i + 5], "big")
                    w = int.from_bytes(raw[i + 5 : i + 7], "big")
                    return (w, h) if w > 0 and h > 0 else (0, 0)
                break
            i += seg_len
    return 0, 0


def infer_media_type(mime_type: str) -> Literal["photo", "video", "audio"]:
    m = (mime_type or "").lower()
    if m.startswith("video/"):
        return "video"
    if m.startswith("audio/"):
        return "audio"
    return "photo"


@dataclass(slots=True)
class MediaItem:
    file_id: str
    file_unique_id: str = ""
    is_document: bool = False
    mime_type: str = "image/jpeg"
    msg_id: int = 0
    media_type: Literal["photo", "video", "audio"] = "photo"
    filename: str = ""
    thumb_file_id: str = ""
    thumb_mime_type: str = "image/jpeg"
    width: int = 0
    height: int = 0
    quality_variants: list[dict[str, Any]] = field(default_factory=list)
    subtitles: list[dict[str, Any]] = field(default_factory=list)
    file_size: int = 0
    chunk_size: int = 0
    chunk_file_ids: list[str] = field(default_factory=list)
    chunk_msg_ids: list[int] = field(default_factory=list)
    # v52: серверные метаданные видео и статус фоновой обработки
    duration_sec: float = 0.0
    fps: float = 0.0
    codec: str = ""
    has_audio: bool = True
    orientation: str = ""
    processing_status: str = "ready"
    processing_message: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> MediaItem:
        mime = str(data.get("mime_type", "image/jpeg"))
        mt = str(data.get("media_type", ""))
        if mt not in {"photo", "video", "audio"}:
            mt = infer_media_type(mime)
        raw_qv = data.get("quality_variants")
        qv_list: list[dict[str, Any]] = []
        if isinstance(raw_qv, list):
            for entry in raw_qv:
                if isinstance(entry, dict) and entry.get("label") and entry.get("file_id"):
                    qv_list.append(
                        {
                            "label": str(entry["label"]),
                            "height": int(entry.get("height", 0) or 0),
                            "file_id": str(entry["file_id"]),
                            "mime_type": str(entry.get("mime_type", mime) or mime),
                            "bitrate": int(entry.get("bitrate", 0) or 0),
                            "is_default": bool(entry.get("is_default", False)),
                        }
                    )
        raw_subs = data.get("subtitles")
        subs_list: list[dict[str, Any]] = []
        if isinstance(raw_subs, list):
            for entry in raw_subs:
                if isinstance(entry, dict) and entry.get("id") and entry.get("vtt_text"):
                    subs_list.append(
                        {
                            "id": str(entry["id"]),
                            "lang": str(entry.get("lang", "en")),
                            "label": str(entry.get("label", "")),
                            "source": str(entry.get("source", "original")),
                            "source_lang": str(entry.get("source_lang", "")),
                            "vtt_text": str(entry["vtt_text"]),
                        }
                    )
        return cls(
            file_id=str(data["file_id"]),
            file_unique_id=str(data.get("file_unique_id", "")),
            is_document=bool(data.get("is_document", False)),
            mime_type=mime,
            msg_id=int(data.get("msg_id", 0)),
            media_type=mt,  # type: ignore[arg-type]
            filename=str(data.get("filename", "")),
            thumb_file_id=str(data.get("thumb_file_id", "")),
            thumb_mime_type=str(data.get("thumb_mime_type", "image/jpeg") or "image/jpeg"),
            width=int(data.get("width", 0) or 0),
            height=int(data.get("height", 0) or 0),
            quality_variants=qv_list,
            subtitles=subs_list,
            file_size=int(data.get("file_size", 0) or 0),
            chunk_size=int(data.get("chunk_size", 0) or 0),
            chunk_file_ids=[str(x) for x in (data.get("chunk_file_ids") or []) if x],
            chunk_msg_ids=[int(x) for x in (data.get("chunk_msg_ids") or []) if str(x).isdigit()],
            duration_sec=float(data.get("duration_sec", 0.0) or 0.0),
            fps=float(data.get("fps", 0.0) or 0.0),
            codec=str(data.get("codec", "") or ""),
            has_audio=bool(data.get("has_audio", True)),
            orientation=str(data.get("orientation", "") or ""),
            processing_status=str(data.get("processing_status", "ready") or "ready"),
            processing_message=str(data.get("processing_message", "") or ""),
        )


@dataclass(slots=True)
class NotificationRecord:
    """Уведомление пользователю о лайках, дизлайках, сохранениях, комментариях и ответах."""

    id: str
    kind: Literal["like", "dislike", "save", "comment", "reply"]
    actor_name: str
    album_code: str
    album_title: str
    text: str
    created_at: str
    read: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> NotificationRecord:
        kind = str(data.get("kind", "like"))
        if kind not in {"like", "dislike", "save", "comment", "reply"}:
            kind = "like"
        return cls(
            id=str(data["id"]),
            kind=kind,  # type: ignore[arg-type]
            actor_name=str(data.get("actor_name", "Пользователь")),
            album_code=str(data.get("album_code", "")),
            album_title=str(data.get("album_title", "Альбом")),
            text=str(data.get("text", "")),
            created_at=str(data.get("created_at", "")),
            read=bool(data.get("read", False)),
        )


@dataclass(slots=True)
class CommentRecord:
    id: str
    user_id: int
    author_name: str
    author_photo_url: str
    text: str
    created_at: str
    reply_to_id: str = ""
    reply_to_author: str = ""
    is_anonymous: bool = False
    reactions: dict[str, str] = field(default_factory=dict)
    attachments: list[MediaItem] = field(default_factory=list)

    def reaction_counts(self) -> dict[str, int]:
        counts = {emoji: 0 for emoji in ALLOWED_REACTIONS}
        for emoji in self.reactions.values():
            if emoji in counts:
                counts[emoji] += 1
        return counts

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def to_public_dict(self, viewer_id: int | None = None, album_code: str = "") -> dict[str, Any]:
        return {
            "id": self.id,
            "user_id": 0 if self.is_anonymous else self.user_id,
            "author_name": "Анонимно" if self.is_anonymous else self.author_name,
            "author_photo_url": "" if self.is_anonymous else self.author_photo_url,
            "is_anonymous": self.is_anonymous,
            "text": self.text,
            "created_at": self.created_at,
            "reply_to_id": self.reply_to_id,
            "reply_to_author": self.reply_to_author,
            "reaction_counts": self.reaction_counts(),
            "my_reaction": self.reactions.get(str(viewer_id), "") if viewer_id else "",
            "attachments": [
                {
                    "url": f"/media/comment/{album_code}/{self.id}/{idx}",
                    "mime_type": item.mime_type,
                    "media_type": item.media_type,
                    "filename": item.filename,
                    "file_size": int(item.file_size or 0),
                    "duration_sec": float(item.duration_sec or 0.0),
                }
                for idx, item in enumerate(self.attachments)
            ] if album_code else [],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> CommentRecord:
        raw_r = data.get("reactions", {})
        reactions = (
            {str(k): str(v) for k, v in raw_r.items() if str(v) in ALLOWED_REACTIONS}
            if isinstance(raw_r, dict)
            else {}
        )
        return cls(
            id=str(data["id"]),
            user_id=int(data["user_id"]),
            author_name=str(data.get("author_name", "Пользователь")),
            author_photo_url=str(data.get("author_photo_url", "")),
            text=str(data.get("text", "")),
            created_at=str(data.get("created_at", "")),
            reply_to_id=str(data.get("reply_to_id", "")),
            reply_to_author=str(data.get("reply_to_author", "")),
            is_anonymous=bool(data.get("is_anonymous", False)),
            reactions=reactions,
            attachments=[
                MediaItem.from_dict(x) for x in (data.get("attachments") or [])
                if isinstance(x, dict) and x.get("file_id")
            ],
        )


@dataclass(slots=True)
class PublicationRecord:
    code: str
    msg_ids: list[int]
    owner_id: int
    kind: Literal["photo", "album"]
    count: int
    caption: str
    created_at: str
    items: list[MediaItem] = field(default_factory=list)
    title: str = ""
    description: str = ""
    game: str = ""
    author_name: str = ""
    cover_index: int = 0
    cover_item: MediaItem | None = None
    allow_download: bool = True
    visibility: Literal["public", "link_only"] = "public"
    reactions: dict[str, str] = field(default_factory=dict)  # user_id(str) -> "👍" | "👎"
    saves: list[int] = field(default_factory=list)  # user_ids who saved/bookmarked
    views: int = 0
    hashtags: list[str] = field(default_factory=list)
    view_sources: dict[str, int] = field(default_factory=dict)
    view_events: list[int] = field(default_factory=list)
    clicks: int = 0
    shares: int = 0
    downloads: int = 0
    reports: list[dict[str, Any]] = field(default_factory=list)
    moderated_hidden: bool = False
    content_rating: str = "safe"  # "safe" | "nsfw" | "needs_review"
    content_rating_label: str = "Без возрастных ограничений"
    content_rating_score: float = 0.0
    content_rating_version: str = ""
    content_rating_frames: int = 0
    comments: list[CommentRecord] = field(default_factory=list)

    def is_visible_for_viewer(self, *, viewer_allow_nsfw: bool = False, viewer_id: int | None = None) -> bool:
        if viewer_id and int(viewer_id) == int(self.owner_id):
            return True
        if self.content_rating == "nsfw":
            return bool(viewer_allow_nsfw)
        if self.content_rating == "needs_review":
            return False
        return True

    def effective_title(self) -> str:
        if self.title or self.caption:
            return self.title or self.caption
        if self.count > 1:
            return "Альбом"
        if self.items and self.items[0].media_type == "video":
            return "Видео"
        if self.items and self.items[0].media_type == "audio":
            return "Аудио"
        return "Фотография"

    def reaction_counts(self) -> dict[str, int]:
        counts = {emoji: 0 for emoji in ALLOWED_REACTIONS}
        for emoji in self.reactions.values():
            if emoji in counts:
                counts[emoji] += 1
        return counts

    def popularity_score(self) -> float:
        """Сбалансированная популярность за 7 дней: свежая вовлечённость важнее старых накопленных реакций."""
        return round(score_trending(self, window="7d"), 4)

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "msg_ids": self.msg_ids,
            "owner_id": self.owner_id,
            "kind": self.kind,
            "count": self.count,
            "caption": self.caption,
            "title": self.title,
            "description": self.description,
            "game": self.game,
            "author_name": self.author_name,
            "cover_index": self.cover_index,
            "cover_item": self.cover_item.to_dict() if self.cover_item else None,
            "allow_download": self.allow_download,
            "visibility": self.visibility,
            "created_at": self.created_at,
            "items": [item.to_dict() for item in self.items],
            "reactions": dict(self.reactions),
            "saves": list(self.saves),
            "views": int(self.views),
            "hashtags": list(self.hashtags),
            "view_sources": dict(self.view_sources),
            "view_events": list(self.view_events[-200:]),
            "clicks": int(self.clicks),
            "shares": int(self.shares),
            "downloads": int(self.downloads),
            "reports": list(self.reports[-30:]),
            "moderated_hidden": bool(self.moderated_hidden),
            "content_rating": self.content_rating if self.content_rating in {"safe", "nsfw", "needs_review"} else "safe",
            "content_rating_label": self.content_rating_label or "Без возрастных ограничений",
            "content_rating_score": round(float(self.content_rating_score or 0.0), 4),
            "content_rating_version": str(self.content_rating_version or ""),
            "content_rating_frames": int(self.content_rating_frames or 0),
            "comments": [c.to_dict() for c in self.comments],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PublicationRecord:
        raw_items = data.get("items", [])
        items = [MediaItem.from_dict(x) for x in raw_items if isinstance(x, dict) and "file_id" in x]
        raw_cover = data.get("cover_item")
        cover_item = MediaItem.from_dict(raw_cover) if isinstance(raw_cover, dict) and "file_id" in raw_cover else None
        raw_reactions = data.get("reactions", {})
        reactions = (
            {str(k): str(v) for k, v in raw_reactions.items() if str(v) in ALLOWED_REACTIONS}
            if isinstance(raw_reactions, dict)
            else {}
        )
        raw_saves = data.get("saves", [])
        saves = [int(x) for x in raw_saves] if isinstance(raw_saves, list) else []
        raw_comments = data.get("comments", [])
        comments = [CommentRecord.from_dict(c) for c in raw_comments if isinstance(c, dict) and "id" in c]
        vis = "link_only" if data.get("visibility") == "link_only" else "public"
        return cls(
            code=str(data["code"]),
            msg_ids=[int(x) for x in data["msg_ids"]],
            owner_id=int(data["owner_id"]),
            kind="album" if data.get("kind") == "album" else "photo",
            count=int(data.get("count", len(items) or len(data["msg_ids"]))),
            caption=str(data.get("caption", "")),
            title=str(data.get("title", data.get("caption", ""))),
            description=str(data.get("description", "")),
            game=str(data.get("game", "")),
            author_name=str(data.get("author_name", "")),
            cover_index=int(data.get("cover_index", 0)),
            cover_item=cover_item,
            allow_download=bool(data.get("allow_download", True)),
            visibility=vis,
            created_at=str(data.get("created_at", "")),
            items=items,
            reactions=reactions,
            saves=saves,
            views=max(0, int(data.get("views", 0) or 0)),
            hashtags=parse_hashtags(data.get("hashtags", []), extra_text=str(data.get("description", "")) if not data.get("hashtags") else ""),
            view_sources={str(k): int(v) for k, v in (data.get("view_sources") or {}).items() if isinstance(v, (int, float))},
            view_events=[int(x) for x in (data.get("view_events") or []) if isinstance(x, (int, float))][-200:],
            clicks=max(0, int(data.get("clicks", 0) or 0)),
            shares=max(0, int(data.get("shares", 0) or 0)),
            downloads=max(0, int(data.get("downloads", 0) or 0)),
            reports=[r for r in (data.get("reports") or []) if isinstance(r, dict)][-30:],
            moderated_hidden=bool(data.get("moderated_hidden", False)),
            content_rating=(
                "safe"
                if (str(data.get("content_rating", "safe")) == "needs_review" and (int(data.get("content_rating_frames", 0) or 0) == 0 or str(data.get("content_rating_version", "")) in {"local_cv_v1", "local-cv-v1"}))
                else (
                    str(data.get("content_rating", "safe"))
                    if str(data.get("content_rating", "safe")) in {"safe", "nsfw", "needs_review"}
                    else "safe"
                )
            ),
            content_rating_label=str(data.get("content_rating_label", "") or (
                "18+" if data.get("content_rating") == "nsfw"
                else ("Требуется проверка" if data.get("content_rating") == "needs_review" else "Без возрастных ограничений")
            )),
            content_rating_score=float(data.get("content_rating_score", 0.0) or 0.0),
            content_rating_version=str(data.get("content_rating_version", "") or ""),
            content_rating_frames=int(data.get("content_rating_frames", 0) or 0),
            comments=comments,
        )


def _deduplicate_items(items: list[MediaItem]) -> list[MediaItem]:
    seen: set[str] = set()
    unique: list[MediaItem] = []
    for item in items:
        key = item.file_unique_id or item.file_id
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)
    return unique


class TelegramChannelStorage:
    """Управляет публикациями, профилями, реакциями, сохранениями, комментариями и уведомлениями."""

    def __init__(
        self,
        channel_id: int,
        link_secret: bytes,
        max_publications_per_user: int = 0,
    ) -> None:
        self.channel_id = channel_id
        self.link_secret = link_secret
        self.max_publications_per_user = max_publications_per_user

        self._lock = asyncio.Lock()
        self._load_lock = asyncio.Lock()
        self._persist_lock = asyncio.Lock()
        # Локальный атомарный снимок позволяет читать ленту даже при временной
        # недоступности Telegram/Worker. Каталог сохраняется между git-деплоями.
        cache_path = os.environ.get("FRANKPHOTO_INDEX_CACHE", "").strip()
        self._local_cache_path = Path(cache_path).expanduser() if cache_path else None
        self._persist_seq: int = 0
        self._last_persisted_seq: int = 0
        self._loaded = False
        self._pinned_message_id: int | None = None
        self._users: dict[str, list[PublicationRecord]] = {}
        self._by_code: dict[str, PublicationRecord] = {}
        self._profiles: dict[str, UserProfile] = {}
        self._notifications: dict[str, list[NotificationRecord]] = {}
        self._last_comment_at: dict[int, float] = {}
        self._view_cooldown: dict[tuple[str, str], float] = {}
        self._download_cooldown: dict[tuple[str, str], float] = {}
        self._share_cooldown: dict[tuple[str, str], float] = {}
        self._following: dict[str, list[int]] = {}
        self._interests: dict[str, UserInterestProfile] = {}
        self._hidden_posts: dict[str, list[str]] = {}
        self._blocked_authors: set[int] = set()
        self._admin_reports: list[dict[str, Any]] = []
        self._tag_index: dict[str, set[str]] = {}
        self._game_index: dict[str, set[str]] = {}
        self._username_index: dict[str, str] = {}
        self._signal_dirty_count: int = 0
        self._last_auto_backup_ts: float = 0.0
        self._last_auto_backup_pubs: int = 0
        self._bg_flush_task: asyncio.Task[None] | None = None

    async def ensure_loaded(self, bot: Bot, force_reload: bool = False) -> None:
        if self._loaded and not force_reload:
            return
        # Сетевые операции загрузки индекса не должны держать общий lock:
        # иначе один Telegram timeout блокирует все запросы Mini App.
        async with self._load_lock:
            if self._loaded and not force_reload:
                return
            await self._load_index_unlocked(bot, prefer_local_cache=not force_reload)

    def _read_local_index_cache(self) -> bool:
        path = self._local_cache_path
        if path is None:
            return False
        try:
            raw = path.read_bytes()
            if not raw:
                return False
            self._deserialize_index(raw)
            self._loaded = True
            logger.info("Загружен локальный снимок индекса FrankPhoto: %s публикаций", len(self._by_code))
            return True
        except FileNotFoundError:
            return False
        except Exception:
            logger.exception("Не удалось прочитать локальный снимок индекса FrankPhoto")
            return False

    def _write_local_index_cache(self, data: bytes) -> None:
        path = self._local_cache_path
        if path is None:
            return
        tmp = path.with_name(path.name + ".tmp")
        try:
            path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            try:
                os.chmod(path.parent, 0o700)
            except OSError:
                pass
            with tmp.open("wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            os.chmod(tmp, 0o600)
            os.replace(tmp, path)
        except Exception:
            logger.exception("Не удалось сохранить локальный снимок индекса FrankPhoto")
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass

    async def _load_index_unlocked(self, bot: Bot, *, prefer_local_cache: bool = True) -> None:
        if prefer_local_cache and self._read_local_index_cache():
            return
        try:
            chat = await asyncio.wait_for(bot.get_chat(self.channel_id), timeout=12)
        except (TelegramBadRequest, TelegramForbiddenError) as exc:
            raise StorageError(
                "Нет доступа к каналу-хранилищу. Проверьте, что бот — администратор приватного канала."
            ) from exc
        except (asyncio.TimeoutError, OSError) as exc:
            raise StorageError(
                "Telegram временно недоступен, а локальный снимок индекса ещё не создан."
            ) from exc

        pinned = chat.pinned_message
        if pinned and pinned.document and pinned.document.file_name == INDEX_FILENAME:
            self._pinned_message_id = pinned.message_id
            buffer = io.BytesIO()
            await asyncio.wait_for(bot.download(pinned.document, destination=buffer), timeout=25)
            raw_index = buffer.getvalue()
            self._deserialize_index(raw_index)
            self._write_local_index_cache(raw_index)
        else:
            self._pinned_message_id = None
            self._users = {}
            self._by_code = {}
            self._profiles = {}
            self._notifications = {}
            self._write_local_index_cache(self._serialize_index())

        self._loaded = True
        if self._last_auto_backup_ts == 0.0:
            self._last_auto_backup_ts = time.monotonic()
            self._last_auto_backup_pubs = len(self._by_code)

    def _deserialize_index(self, raw_bytes: bytes) -> None:
        self._users = {}
        self._by_code = {}
        self._profiles = {}
        self._notifications = {}
        self._following = {}
        self._interests = {}
        self._hidden_posts = {}
        self._blocked_authors = set()
        self._admin_reports = []
        self._tag_index = {}
        self._game_index = {}
        if not raw_bytes:
            return
        try:
            payload = json.loads(raw_bytes.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            logger.warning("Повреждённый JSON индекса в канале, инициализируется пустой индекс.")
            return

        for uid, items in payload.get("users", {}).items():
            if not isinstance(items, list):
                continue
            parsed = [PublicationRecord.from_dict(item) for item in items]
            self._users[str(uid)] = parsed
            for rec in parsed:
                self._by_code[rec.code] = rec

        for uid, prof in payload.get("profiles", {}).items():
            if isinstance(prof, dict) and "id" in prof:
                self._profiles[str(uid)] = UserProfile.from_dict(prof)

        for uid, notifs in payload.get("notifications", {}).items():
            if isinstance(notifs, list):
                self._notifications[str(uid)] = [
                    NotificationRecord.from_dict(n) for n in notifs if isinstance(n, dict) and "id" in n
                ][:MAX_NOTIFICATIONS_PER_USER]

        for uid, flist in payload.get("following", {}).items():
            if isinstance(flist, list):
                self._following[str(uid)] = [int(x) for x in flist if isinstance(x, (int, float))]

        for uid, prof_data in payload.get("interests", {}).items():
            if isinstance(prof_data, dict):
                self._interests[str(uid)] = UserInterestProfile.from_dict(prof_data)

        for uid, hlist in payload.get("hidden_posts", {}).items():
            if isinstance(hlist, list):
                self._hidden_posts[str(uid)] = [str(x) for x in hlist if isinstance(x, str)][-300:]

        raw_blocked = payload.get("blocked_authors", [])
        if isinstance(raw_blocked, list):
            self._blocked_authors = {int(x) for x in raw_blocked if isinstance(x, (int, float))}
        raw_reports = payload.get("admin_reports", [])
        if isinstance(raw_reports, list):
            self._admin_reports = [r for r in raw_reports if isinstance(r, dict) and r.get("id")][-200:]

        self._rebuild_indexes_unlocked()

    def _rebuild_indexes_unlocked(self) -> None:
        tag_idx: dict[str, set[str]] = {}
        game_idx: dict[str, set[str]] = {}
        for code, rec in self._by_code.items():
            for t in rec.hashtags:
                tag_idx.setdefault(t, set()).add(code)
            ng = normalize_game(rec.game)
            if ng:
                game_idx.setdefault(ng, set()).add(code)
        self._tag_index = tag_idx
        self._game_index = game_idx
        u_idx: dict[str, str] = {}
        for uid_k, p_obj in self._profiles.items():
            eff_u = p_obj.effective_username().lower()
            if eff_u and eff_u not in u_idx:
                u_idx[eff_u] = str(uid_k)
            base_u = (p_obj.username or "").strip().lstrip("@").lower()
            if base_u and base_u not in u_idx:
                u_idx[base_u] = str(uid_k)
        self._username_index = u_idx

    def _serialize_index(self) -> bytes:
        payload = {
            "version": 5,
            "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "profiles": {uid: p.to_dict() for uid, p in self._profiles.items()},
            "following": {uid: list(fl) for uid, fl in self._following.items() if fl},
            "interests": {uid: ip.to_dict() for uid, ip in self._interests.items() if ip.tags or ip.games or ip.authors or ip.seen_at},
            "hidden_posts": {uid: list(hl[-300:]) for uid, hl in self._hidden_posts.items() if hl},
            "blocked_authors": sorted(self._blocked_authors),
            "admin_reports": list(self._admin_reports[-200:]),
            "notifications": {
                uid: [n.to_dict() for n in items[:MAX_NOTIFICATIONS_PER_USER]]
                for uid, items in self._notifications.items()
                if items
            },
            "users": {
                uid: [rec.to_dict() for rec in records]
                for uid, records in self._users.items()
                if records
            },
        }
        return json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

    def _prepare_persist_snapshot_unlocked(self) -> tuple[bytes, int]:
        self._rebuild_indexes_unlocked()
        self._persist_seq += 1
        return self._serialize_index(), self._persist_seq

    async def _flush_index_bytes(self, bot: Bot, data: bytes, seq: int) -> None:
        """Отправляет сериализованный снимок индекса в Telegram под отдельной сетевой блокировкой _persist_lock,
        не блокируя _lock и чтение постов/ленты/комментариев."""
        async with self._persist_lock:
            if seq < self._last_persisted_seq:
                return
            if seq < self._persist_seq:
                self._rebuild_indexes_unlocked()
                data = self._serialize_index()
                seq = self._persist_seq
            # Сохраняем именно самый свежий снимок до сетевого вызова Telegram.
            # Mini App продолжает читать последние данные при сбоях Worker.
            self._write_local_index_cache(data)
            input_file = BufferedInputFile(data, filename=INDEX_FILENAME)

            if self._pinned_message_id is not None:
                try:
                    await bot.edit_message_media(
                        chat_id=self.channel_id,
                        message_id=self._pinned_message_id,
                        media=InputMediaDocument(media=input_file, caption=INDEX_CAPTION),
                    )
                    self._last_persisted_seq = max(self._last_persisted_seq, seq)
                    await self._maybe_save_rolling_backup(bot, data)
                    return
                except TelegramRetryAfter as exc:
                    wait_s = min(float(getattr(exc, "retry_after", 1.5) or 1.5), 4.0)
                    logger.warning("Telegram FloodWait при сохранении индекса (%.1fs)", wait_s)
                    await asyncio.sleep(wait_s)
                    try:
                        await bot.edit_message_media(
                            chat_id=self.channel_id,
                            message_id=self._pinned_message_id,
                            media=InputMediaDocument(media=BufferedInputFile(data, filename=INDEX_FILENAME), caption=INDEX_CAPTION),
                        )
                        self._last_persisted_seq = max(self._last_persisted_seq, seq)
                        return
                    except Exception as retry_exc:
                        logger.warning("Повторное сохранение индекса после FloodWait не удалось: %s", retry_exc)
                except TelegramBadRequest as exc:
                    if "message is not modified" in str(exc).lower():
                        self._last_persisted_seq = max(self._last_persisted_seq, seq)
                        return
                    logger.warning("Не удалось обновить закреплённый индекс in-place: %s", exc)

            sent = await bot.send_document(
                chat_id=self.channel_id,
                document=BufferedInputFile(data, filename=INDEX_FILENAME),
                caption=INDEX_CAPTION,
                disable_notification=True,
            )
            self._pinned_message_id = sent.message_id
            self._last_persisted_seq = max(self._last_persisted_seq, seq)
            try:
                await bot.pin_chat_message(
                    chat_id=self.channel_id,
                    message_id=sent.message_id,
                    disable_notification=True,
                )
            except TelegramBadRequest as exc:
                logger.warning("Не удалось закрепить индекс в канале: %s", exc)


    async def _maybe_save_rolling_backup(self, bot: Bot, data: bytes) -> None:
        """Автоматически сохраняет резервную копию photobot_index_backup_*.json в канал
        при росте числа публикаций или раз в 6 часов, чтобы при любом сбое авторы, ссылки,
        комментарии и статистика восстанавливались автоматически."""
        pub_count = len(self._by_code)
        if pub_count <= 0 or not data:
            return
        now_ts = time.monotonic()
        need_backup = (
            (self._last_auto_backup_ts == 0.0 and pub_count >= 1)
            or (pub_count > self._last_auto_backup_pubs and (now_ts - self._last_auto_backup_ts) >= 300.0)
            or ((now_ts - self._last_auto_backup_ts) >= 21600.0)
        )
        if not need_backup:
            return
        self._last_auto_backup_ts = now_ts
        self._last_auto_backup_pubs = pub_count
        try:
            ts_str = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            await bot.send_document(
                chat_id=self.channel_id,
                document=BufferedInputFile(data, filename=f"photobot_index_backup_{ts_str}.json"),
                caption=f"Автобэкап FrankPhoto ({pub_count} публ., {ts_str} UTC)",
                disable_notification=True,
            )
        except Exception as exc:
            logger.debug("Не удалось сохранить автобэкап индекса: %s", exc)

    async def _persist_index_unlocked(self, bot: Bot) -> None:
        data, seq = self._prepare_persist_snapshot_unlocked()
        await self._flush_index_bytes(bot, data, seq)

    def _schedule_background_flush(self, bot: Bot) -> None:
        """Гарантированно досохраняет последний снимок индекса в Telegram в фоне при временной перегрузке/FloodWait."""
        if self._bg_flush_task is not None and not self._bg_flush_task.done():
            return

        async def _bg() -> None:
            for delay in (1.5, 4.0, 10.0):
                await asyncio.sleep(delay)
                async with self._lock:
                    if self._last_persisted_seq >= self._persist_seq:
                        return
                    self._rebuild_indexes_unlocked()
                    d = self._serialize_index()
                    s = self._persist_seq
                try:
                    await asyncio.wait_for(self._flush_index_bytes(bot, d, s), timeout=20.0)
                    return
                except Exception as exc:
                    logger.warning("Фоновая дозапись индекса отложена (повтор через паузу): %s", exc)

        try:
            self._bg_flush_task = asyncio.create_task(_bg())
        except RuntimeError:
            pass

    async def _flush_index_safe(self, bot: Bot, data: bytes, seq: int, *, timeout: float = 12.0) -> bool:
        """Сохраняет снимок индекса вне self._lock с таймаутом. Если Telegram временно тормозит —
        изменения уже применены в памяти и дозапишутся в фоне без 504-ошибки для пользователя."""
        try:
            await asyncio.wait_for(self._flush_index_bytes(bot, data, seq), timeout=timeout)
            return True
        except Exception as exc:
            logger.warning("Задержка записи индекса в Telegram (%s), запланирована фоновая дозапись", exc)
            self._schedule_background_flush(bot)
            return False

    def _push_notification_unlocked(
        self,
        *,
        recipient_id: int,
        actor_id: int,
        kind: Literal["like", "dislike", "save", "comment", "reply"],
        actor_name: str,
        album_code: str,
        album_title: str,
        text: str,
    ) -> NotificationRecord | None:
        if recipient_id == actor_id or recipient_id <= 0:
            return None
        recipient_profile = self._profiles.get(str(recipient_id))
        if recipient_profile is not None and not recipient_profile.notifications_enabled:
            return None
        notif = NotificationRecord(
            id=secrets.token_hex(6),
            kind=kind,
            actor_name=actor_name,
            album_code=album_code,
            album_title=album_title,
            text=text,
            created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            read=False,
        )
        bucket = self._notifications.setdefault(str(recipient_id), [])
        bucket.insert(0, notif)
        del bucket[MAX_NOTIFICATIONS_PER_USER:]
        return notif

    async def list_notifications(self, bot: Bot, user_id: int) -> list[NotificationRecord]:
        await self.ensure_loaded(bot)
        async with self._lock:
            return list(self._notifications.get(str(user_id), []))

    async def mark_notifications_read(self, bot: Bot, user_id: int) -> None:
        await self.ensure_loaded(bot)
        async with self._lock:
            items = self._notifications.get(str(user_id), [])
            changed = False
            for item in items:
                if not item.read:
                    item.read = True
                    changed = True
            if changed:
                await self._persist_index_unlocked(bot)

    async def upsert_profile(self, bot: Bot, profile: UserProfile) -> UserProfile:
        await self.ensure_loaded(bot)
        async with self._lock:
            now_iso = datetime.now(timezone.utc).isoformat(timespec="seconds")
            existing = self._profiles.get(str(profile.id))
            if existing is not None:
                existing.last_active_at = now_iso
                changed = (
                    existing.display_name != profile.display_name
                    or existing.username != profile.username
                    or existing.photo_url != profile.photo_url
                    or (profile.is_test_account and not existing.is_test_account)
                )
                if not changed:
                    return existing
                existing.display_name = profile.display_name
                existing.username = profile.username
                existing.photo_url = profile.photo_url
                if profile.is_test_account:
                    existing.is_test_account = True
                await self._persist_index_unlocked(bot)
                return existing
            if not profile.created_at:
                profile.created_at = now_iso
            profile.last_active_at = now_iso
            self._profiles[str(profile.id)] = profile
            await self._persist_index_unlocked(bot)
            return profile

    def get_cached_profile(self, user_id: int) -> UserProfile | None:
        return self._profiles.get(str(user_id))

    @staticmethod
    def _sanitize_profile_url(raw_url: str) -> str:
        u = str(raw_url or "").strip()
        if not u:
            return ""
        if not re.match(r"^https?://", u, flags=re.IGNORECASE):
            if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", u):
                raise ValidationError("Разрешены только безопасные ссылки (https://).")
            u = "https://" + u
        parsed = urlparse(u)
        if parsed.scheme.lower() not in ("https", "http") or not parsed.netloc or "." not in parsed.netloc:
            raise ValidationError(f"Некорректный URL ссылки: {raw_url}")
        if parsed.scheme.lower() == "http":
            u = "https://" + u[len("http://"):]
        return u[:300]

    async def update_user_profile(self, bot: Bot, user_id: int, updates: dict[str, Any]) -> UserProfile:
        await self.ensure_loaded(bot)
        async with self._lock:
            prof = self._profiles.get(str(user_id))
            if prof is None:
                prof = UserProfile(id=user_id, display_name="Пользователь")
                self._profiles[str(user_id)] = prof

            if "display_name" in updates:
                dn = str(updates.get("display_name") or "").strip()[:60]
                if not dn:
                    raise ValidationError("Имя профиля не может быть пустым.")
                prof.custom_display_name = dn
                eff_dn = prof.effective_display_name()
                for pub in self._users.get(str(user_id), []):
                    pub.author_name = eff_dn

            if "custom_username" in updates:
                raw_in = str(updates.get("custom_username") or "")
                raw_u = raw_in.lstrip("@")
                if raw_u:
                    if any(ch.isspace() for ch in raw_u):
                        raise ValidationError("Юзернейм не должен содержать пробелы.")
                    if len(raw_u) < 1 or len(raw_u) > 32:
                        raise ValidationError("Длина юзернейма должна быть от 1 до 32 символов.")
                    if not re.fullmatch(r"[\x21-\x7E]+", raw_u):
                        raise ValidationError("Юзернейм может содержать только английские буквы (A–Z, a–z) и символы без пробелов.")
                    low = raw_u.lower()
                    self._rebuild_indexes_unlocked()
                    owner_uid = self._username_index.get(low)
                    if owner_uid is not None and str(owner_uid) != str(user_id):
                        raise ValidationError("Этот юзернейм уже занят")
                    for oid, op in self._profiles.items():
                        if str(oid) == str(user_id):
                            continue
                        if op.effective_username().lower() == low or (op.username or "").strip().lstrip("@").lower() == low:
                            raise ValidationError("Этот юзернейм уже занят")
                    prof.custom_username = raw_u
                else:
                    prof.custom_username = ""

            if "bio" in updates:
                prof.bio = str(updates.get("bio") or "").replace("\r\n", "\n").strip()[:400]

            if "avatar_pos_x" in updates:
                prof.avatar_pos_x = max(0, min(100, int(updates.get("avatar_pos_x") or 50)))
            if "avatar_pos_y" in updates:
                prof.avatar_pos_y = max(0, min(100, int(updates.get("avatar_pos_y") or 50)))
            if "avatar_zoom" in updates:
                prof.avatar_zoom = round(max(1.0, min(3.0, float(updates.get("avatar_zoom") or 1.0))), 2)
            if updates.get("reset_avatar"):
                prof.avatar_file_id = ""
                prof.avatar_mime_type = "image/jpeg"
                prof.avatar_chunk_file_ids = []
                prof.avatar_file_size = 0
                prof.avatar_pos_x = 50
                prof.avatar_pos_y = 50
                prof.avatar_zoom = 1.0

            if "frame_id" in updates:
                fid = str(updates.get("frame_id") or "").strip()[:32]
                if fid == "none":
                    fid = ""
                if fid != "custom" and updates.get("clear_custom_frame"):
                    prof.custom_frame_file_id = ""
                prof.frame_id = fid

            if "banner_preset" in updates:
                prof.banner_preset = str(updates.get("banner_preset") or "").strip()[:32]
                if updates.get("clear_banner_image"):
                    prof.banner_file_id = ""
                prof.banner_mime_type = "image/jpeg"
                prof.banner_chunk_file_ids = []
                prof.banner_file_size = 0
            if "banner_pos_x" in updates:
                prof.banner_pos_x = max(0, min(100, int(updates.get("banner_pos_x") or 50)))
            if "banner_pos_y" in updates:
                prof.banner_pos_y = max(0, min(100, int(updates.get("banner_pos_y") or 50)))
            if "banner_zoom" in updates:
                prof.banner_zoom = round(max(1.0, min(2.5, float(updates.get("banner_zoom") or 1.0))), 2)
            if updates.get("clear_banner"):
                prof.banner_file_id = ""
                prof.banner_mime_type = "image/jpeg"
                prof.banner_chunk_file_ids = []
                prof.banner_file_size = 0
                prof.banner_preset = ""
                prof.banner_pos_x = 50
                prof.banner_pos_y = 50
                prof.banner_zoom = 1.0

            if "bg_preset" in updates:
                prof.bg_preset = str(updates.get("bg_preset") or "").strip()[:32]
                if updates.get("clear_bg_image"):
                    prof.bg_file_id = ""
            if updates.get("clear_bg"):
                prof.bg_file_id = ""
                prof.bg_preset = ""

            if "theme_accent" in updates:
                acc = str(updates.get("theme_accent") or "").strip()
                if acc and not re.fullmatch(r"#[0-9A-Fa-f]{6}", acc):
                    raise ValidationError("Некорректный цвет темы профиля.")
                prof.theme_accent = acc

            _palette_keys = {"cover", "bg", "avatar", "frame", "accent", "text", "card"}
            if updates.get("reset_palette"):
                prof.theme_palette = {}
                prof.theme_accent = ""
            if "theme_palette" in updates and isinstance(updates.get("theme_palette"), dict):
                clean_pal: dict[str, str] = {}
                for pk, pv in updates["theme_palette"].items():
                    if pk not in _palette_keys:
                        continue
                    sv = str(pv or "").strip()
                    if not sv:
                        continue
                    if not re.fullmatch(r"#[0-9A-Fa-f]{6}", sv):
                        raise ValidationError(f"Некорректный HEX-цвет для элемента «{pk}».")
                    clean_pal[pk] = sv.upper()
                prof.theme_palette = clean_pal
                if clean_pal.get("accent"):
                    prof.theme_accent = clean_pal["accent"]
            if "saved_palette" in updates and isinstance(updates.get("saved_palette"), dict):
                clean_saved: dict[str, str] = {}
                for pk, pv in updates["saved_palette"].items():
                    if pk not in _palette_keys:
                        continue
                    sv = str(pv or "").strip()
                    if sv and re.fullmatch(r"#[0-9A-Fa-f]{6}", sv):
                        clean_saved[pk] = sv.upper()
                prof.saved_palette = clean_saved

            if "name_emoji" in updates:
                prof.name_emoji = str(updates.get("name_emoji") or "").strip()[:32]

            if "deco_emojis" in updates:
                raw_d = updates.get("deco_emojis")
                if isinstance(raw_d, list):
                    prof.deco_emojis = [str(x).strip()[:32] for x in raw_d if str(x).strip()][:6]

            if "links" in updates:
                raw_l = updates.get("links")
                if not isinstance(raw_l, list):
                    raise ValidationError("Некорректный список ссылок.")
                clean_links: list[dict[str, str]] = []
                for idx_l, item in enumerate(raw_l[:8]):
                    if not isinstance(item, dict):
                        continue
                    safe_u = self._sanitize_profile_url(str(item.get("url") or ""))
                    if not safe_u:
                        continue
                    title = str(item.get("title") or "").strip()[:40] or urlparse(safe_u).netloc
                    icon = re.sub(r"[^a-z0-9_-]", "", str(item.get("icon") or "globe").lower())[:24] or "globe"
                    lid = re.sub(r"[^a-zA-Z0-9_-]", "", str(item.get("id") or f"lnk_{idx_l}_{secrets.token_hex(3)}"))[:24]
                    clean_links.append({"id": lid, "title": title, "url": safe_u, "icon": icon})
                prof.links = clean_links

            if "profile_comments_enabled" in updates:
                prof.profile_comments_enabled = bool(updates.get("profile_comments_enabled"))
            if "profile_music_enabled" in updates:
                prof.profile_music_enabled = bool(updates.get("profile_music_enabled"))
            if "primary_track_id" in updates:
                ptid = str(updates.get("primary_track_id") or "").strip()
                if not ptid or any(str(t.get("id", "")) == ptid for t in prof.profile_tracks):
                    prof.primary_track_id = ptid

            # Сохраняем изменения локально под блокировкой, а сетевую запись
            # индекса в Telegram выполняем отдельно: медленный Telegram не должен
            # блокировать остальные операции и приводить к потере сохранения профиля.
            snap_data, snap_seq = self._prepare_persist_snapshot_unlocked()
            self._write_local_index_cache(snap_data)

        await self._flush_index_safe(bot, snap_data, snap_seq, timeout=12.0)
        return prof

    async def upload_profile_media(
        self, bot: Bot, user_id: int, slot: str, filename: str, data: bytes | Path, mime_type: str
    ) -> UserProfile:
        """Сохраняет фото или видео для профиля любого размера без сжатия и потери качества:
        файлы > 18 МБ автоматически режутся на 16 МБ lossless-части для Telegram и стримятся через HTTP 206 Range."""
        if slot not in {"avatar", "banner", "bg", "custom_frame"}:
            raise ValidationError("Неизвестный тип медиафайла профиля.")
        is_path = isinstance(data, Path)
        total_size = data.stat().st_size if (is_path and data.exists()) else (0 if is_path else len(data))
        if total_size <= 0:
            raise ValidationError("Передан пустой файл.")
        safe_mime = (mime_type or "").strip().lower()
        ext_l = Path(filename or "").suffix.lower()
        if not safe_mime or safe_mime == "application/octet-stream":
            safe_mime = {
                ".mp4": "video/mp4",
                ".m4v": "video/mp4",
                ".webm": "video/webm",
                ".mov": "video/quicktime",
                ".mkv": "video/x-matroska",
                ".png": "image/png",
                ".webp": "image/webp",
                ".gif": "image/gif",
                ".jpg": "image/jpeg",
                ".jpeg": "image/jpeg",
            }.get(ext_l, "image/jpeg")
        allow_video = slot in {"avatar", "banner", "bg"}
        if not (safe_mime.startswith("image/") or (allow_video and safe_mime.startswith("video/"))):
            if allow_video:
                raise ValidationError("Поддерживаются изображения (JPG, PNG, WebP, GIF) и видео (MP4, WebM, MOV).")
            raise ValidationError("Для рамки профиля поддерживаются только изображения (PNG, WebP, GIF).")
        await self.ensure_loaded(bot)
        default_ext = "mp4" if safe_mime.startswith("video/") else "png"
        _, stored_item = await self._store_single_or_chunked_file(
            bot,
            0,
            filename or f"{slot}.{default_ext}",
            data,
            safe_mime,
            caption=None,
        )
        fid = stored_item.file_id
        if not fid:
            raise StorageError("Не удалось сохранить медиафайл профиля.")
        async with self._lock:
            prof = self._profiles.get(str(user_id))
            if prof is None:
                prof = UserProfile(id=user_id, display_name="Пользователь")
                self._profiles[str(user_id)] = prof
            if slot == "avatar":
                prof.avatar_file_id = fid
                prof.avatar_mime_type = safe_mime
                prof.avatar_chunk_file_ids = list(stored_item.chunk_file_ids or [])
                prof.avatar_file_size = int(stored_item.file_size or total_size)
            elif slot == "banner":
                prof.banner_file_id = fid
                prof.banner_mime_type = safe_mime
                prof.banner_chunk_file_ids = list(stored_item.chunk_file_ids or [])
                prof.banner_file_size = int(stored_item.file_size or total_size)
            elif slot == "bg":
                prof.bg_file_id = fid
                prof.bg_mime_type = safe_mime
                prof.bg_chunk_file_ids = list(stored_item.chunk_file_ids or [])
                prof.bg_file_size = int(stored_item.file_size or total_size)
            elif slot == "custom_frame":
                prof.custom_frame_file_id = fid
                prof.custom_frame_mime_type = safe_mime
                prof.frame_id = "custom"
            snap_data, snap_seq = self._prepare_persist_snapshot_unlocked()
        await self._flush_index_safe(bot, snap_data, snap_seq, timeout=15.0)
        return prof

    async def get_profile_media_item(self, bot: Bot, user_id: int, slot: str) -> MediaItem | None:
        """Возвращает MediaItem для слота профиля (включая chunk_file_ids для крупных видео > 18 МБ)."""
        await self.ensure_loaded(bot)
        async with self._lock:
            prof = self._profiles.get(str(user_id))
            if prof is None:
                return None
            if slot == "avatar" and prof.avatar_file_id:
                return MediaItem(
                    file_id=prof.avatar_file_id,
                    file_unique_id=prof.avatar_file_id,
                    mime_type=prof.avatar_mime_type or "image/jpeg",
                    file_size=int(prof.avatar_file_size or 0),
                    chunk_file_ids=list(prof.avatar_chunk_file_ids or []),
                    chunk_size=self.TELEGRAM_CHUNK_BYTES,
                )
            if slot == "banner" and prof.banner_file_id:
                return MediaItem(
                    file_id=prof.banner_file_id,
                    file_unique_id=prof.banner_file_id,
                    mime_type=prof.banner_mime_type or "image/jpeg",
                    file_size=int(prof.banner_file_size or 0),
                    chunk_file_ids=list(prof.banner_chunk_file_ids or []),
                    chunk_size=self.TELEGRAM_CHUNK_BYTES,
                )
            if slot == "bg" and prof.bg_file_id:
                return MediaItem(
                    file_id=prof.bg_file_id,
                    file_unique_id=prof.bg_file_id,
                    mime_type=prof.bg_mime_type or "image/jpeg",
                    file_size=int(prof.bg_file_size or 0),
                    chunk_file_ids=list(prof.bg_chunk_file_ids or []),
                    chunk_size=self.TELEGRAM_CHUNK_BYTES,
                )
            if slot == "custom_frame" and prof.custom_frame_file_id:
                return MediaItem(
                    file_id=prof.custom_frame_file_id,
                    file_unique_id=prof.custom_frame_file_id,
                    mime_type=prof.custom_frame_mime_type or "image/png",
                )
            return None

    async def get_profile_media_ref(self, bot: Bot, user_id: int, slot: str) -> tuple[str, str] | None:
        await self.ensure_loaded(bot)
        async with self._lock:
            prof = self._profiles.get(str(user_id))
            if prof is None:
                return None
            if slot == "avatar" and prof.avatar_file_id:
                return prof.avatar_file_id, prof.avatar_mime_type or "image/jpeg"
            if slot == "banner" and prof.banner_file_id:
                return prof.banner_file_id, prof.banner_mime_type or "image/jpeg"
            if slot == "bg" and prof.bg_file_id:
                return prof.bg_file_id, prof.bg_mime_type or "image/jpeg"
            if slot == "custom_frame" and prof.custom_frame_file_id:
                return prof.custom_frame_file_id, prof.custom_frame_mime_type or "image/png"
            return None

    def _hydrate_profile_comment(self, raw: dict[str, Any], viewer_id: int | None = None) -> dict[str, Any]:
        uid = int(raw.get("user_id", 0) or 0)
        p = self._profiles.get(str(uid))
        reactions = raw.get("reactions") if isinstance(raw.get("reactions"), dict) else {}
        counts = {e: 0 for e in ALLOWED_REACTIONS}
        for e in reactions.values():
            if e in counts:
                counts[e] += 1
        return {
            "id": str(raw.get("id", "")),
            "user_id": uid,
            "author_name": p.effective_display_name() if p else str(raw.get("author_name", "Пользователь")),
            "author_username": p.effective_username() if p else str(raw.get("author_username", "")),
            "author_photo_url": p.effective_avatar_url() if p else str(raw.get("author_photo_url", "")),
            "author_avatar_media_type": ("video" if (p and p.avatar_file_id and str(p.avatar_mime_type or "").lower().startswith("video/")) else "photo"),
            "edited_at": str(raw.get("edited_at", "")),
            "author_frame_id": p.frame_id if p else "",
            "author_custom_frame_url": p.effective_custom_frame_url() if p else "",
            "author_name_emoji": p.name_emoji if p else "",
            "text": str(raw.get("text", "")),
            "created_at": str(raw.get("created_at", "")),
            "reply_to_id": str(raw.get("reply_to_id", "")),
            "reply_to_author": str(raw.get("reply_to_author", "")),
            "reaction_counts": counts,
            "my_reaction": str(reactions.get(str(viewer_id), "")) if viewer_id else "",
        }

    async def add_profile_comment(
        self, bot: Bot, target_user_id: int, author: UserProfile, text: str, reply_to_id: str = ""
    ) -> dict[str, Any]:
        clean_text = str(text or "").strip()
        if not clean_text:
            raise ValidationError("Комментарий не может быть пустым.")
        if len(clean_text) > 500:
            raise ValidationError("Комментарий слишком длинный (максимум 500 символов).")
        await self.ensure_loaded(bot)
        now = time.monotonic()
        if not hasattr(self, '_profile_comment_cooldowns'): self._profile_comment_cooldowns = {}
        last_ts = self._profile_comment_cooldowns.get(author.id, 0.0)
        if now - last_ts < COMMENT_COOLDOWN_SECONDS:
            raise ValidationError("Подождите пару секунд перед следующим комментарием.")
        async with self._lock:
            target = self._profiles.get(str(target_user_id))
            if target is None:
                target = UserProfile(id=target_user_id, display_name=f"Пользователь #{target_user_id}")
                self._profiles[str(target_user_id)] = target
            if not target.profile_comments_enabled and author.id != target_user_id:
                raise PermissionDeniedError("Владелец профиля отключил комментарии.")
            if target.profile_comments:
                last_c = target.profile_comments[-1]
                if int(last_c.get("user_id", 0) or 0) == author.id and str(last_c.get("text", "")) == clean_text:
                    raise ValidationError("Такой комментарий уже отправлен.")
            reply_author = ""
            if reply_to_id:
                for c in target.profile_comments:
                    if c.get("id") == reply_to_id:
                        reply_author = str(c.get("author_name", ""))
                        break
            real_author = self._profiles.get(str(author.id)) or author
            rec = {
                "id": secrets.token_hex(6),
                "user_id": real_author.id,
                "author_name": real_author.effective_display_name(),
                "author_photo_url": real_author.effective_avatar_url(),
                "text": clean_text,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "reply_to_id": reply_to_id,
                "reply_to_author": reply_author,
                "reactions": {},
            }
            target.profile_comments.append(rec)
            if len(target.profile_comments) > 200:
                target.profile_comments = target.profile_comments[-200:]
            self._profile_comment_cooldowns[author.id] = now
            if target_user_id != real_author.id:
                self._push_notification_unlocked(
                    recipient_id=target_user_id,
                    actor_id=real_author.id,
                    kind="reply" if reply_to_id else "comment",
                    actor_name=real_author.effective_display_name(),
                    album_code="",
                    album_title="ваш профиль",
                    text=f"{real_author.effective_display_name()} оставил комментарий в вашем профиле: {clean_text[:60]}",
                )
            await self._persist_index_unlocked(bot)
            return self._hydrate_profile_comment(rec, viewer_id=real_author.id)

    async def edit_profile_comment(
        self, bot: Bot, target_user_id: int, comment_id: str, requester_id: int, new_text: str
    ) -> dict[str, Any]:
        """Позволяет автору редактировать собственный комментарий в профиле."""
        clean_text = (new_text or "").strip()
        if not clean_text:
            raise ValidationError("Комментарий не может быть пустым.")
        if len(clean_text) > 500:
            raise ValidationError("Комментарий слишком длинный (максимум 500 символов).")
        await self.ensure_loaded(bot)
        async with self._lock:
            target = self._profiles.get(str(target_user_id))
            if target is None:
                raise StorageError("Профиль не найден.")
            for c in target.profile_comments:
                if c.get("id") == comment_id:
                    if int(c.get("user_id", 0) or 0) != requester_id:
                        raise PermissionDeniedError("Можно редактировать только собственные комментарии.")
                    c["text"] = clean_text
                    c["edited_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
                    hydrated = self._hydrate_profile_comment(c, requester_id)
                    snap_data, snap_seq = self._prepare_persist_snapshot_unlocked()
                    break
            else:
                raise StorageError("Комментарий не найден.")
        await self._flush_index_safe(bot, snap_data, snap_seq, timeout=12.0)
        return hydrated

    async def add_profile_track(
        self,
        bot: Bot,
        user_id: int,
        filename: str,
        data: bytes | Path,
        mime_type: str,
        *,
        title: str = "",
        artist: str = "",
        cover_tuple: tuple[str, bytes, str] | None = None,
    ) -> UserProfile:
        """Загружает музыкальный трек (MP3, AAC, M4A, OGG, WAV, FLAC, WebM) в профиль без искусственного лимита размера."""
        is_path = isinstance(data, Path)
        total_size = data.stat().st_size if (is_path and data.exists()) else (0 if is_path else len(data))
        if total_size <= 0:
            raise ValidationError("Передан пустой аудиофайл.")
        safe_mime = (mime_type or "").strip().lower()
        ext_l = Path(filename or "").suffix.lower()
        audio_ext_map = {
            ".mp3": "audio/mpeg",
            ".mpga": "audio/mpeg",
            ".m4a": "audio/mp4",
            ".m4b": "audio/mp4",
            ".mp4": "audio/mp4",
            ".aac": "audio/aac",
            ".ogg": "audio/ogg",
            ".oga": "audio/ogg",
            ".opus": "audio/ogg",
            ".wav": "audio/wav",
            ".flac": "audio/flac",
            ".webm": "audio/webm",
            ".amr": "audio/amr",
            ".wma": "audio/x-ms-wma",
            ".aiff": "audio/aiff",
            ".3gp": "audio/3gpp",
        }
        if not safe_mime or safe_mime in ("application/octet-stream", "application/ogg", "video/webm", "video/mp4"):
            safe_mime = audio_ext_map.get(ext_l, "audio/webm" if safe_mime == "video/webm" else ("audio/ogg" if safe_mime == "application/ogg" else "audio/mpeg"))
        elif safe_mime == "audio/x-m4a":
            safe_mime = "audio/mp4"
        if not safe_mime.startswith("audio/"):
            raise ValidationError("Поддерживаются аудиофайлы (MP3, AAC, M4A, OGG, WAV, FLAC, WebM).")

        await self.ensure_loaded(bot)
        msg_ids, stored_audio = await self._store_single_or_chunked_file(
            bot, 0, filename or "track.mp3", data, safe_mime, caption=None
        )
        if not stored_audio.file_id:
            raise StorageError("Не удалось сохранить аудиофайл в хранилище.")

        cov_fid = ""
        cov_mime = "image/jpeg"
        cov_mid = 0
        if cover_tuple is not None:
            c_fn, c_bytes, c_mime = cover_tuple
            if c_bytes and (c_mime or "image/jpeg").lower().startswith("image/"):
                sent_c = await self._send_doc_with_retry(bot, c_bytes, c_fn or "track_cover.jpg", None)
                cfid, _ = _extract_sent_file_ids(sent_c)
                if cfid:
                    cov_fid = cfid
                    cov_mime = (c_mime or "image/jpeg").lower()
                    cov_mid = int(sent_c.message_id)

        clean_title = (title or "").strip()[:80] or Path(filename or "Трек").stem[:80] or "Трек"
        clean_artist = (artist or "").strip()[:60]
        track_id = f"tr_{secrets.token_hex(6)}"
        track_entry = {
            "id": track_id,
            "title": clean_title,
            "artist": clean_artist,
            "file_id": stored_audio.file_id,
            "mime_type": safe_mime,
            "chunk_file_ids": list(stored_audio.chunk_file_ids or []),
            "file_size": int(stored_audio.file_size or total_size),
            "msg_ids": [int(m) for m in msg_ids],
            "cover_file_id": cov_fid,
            "cover_mime_type": cov_mime,
            "cover_msg_id": cov_mid,
            "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }

        async with self._lock:
            prof = self._profiles.get(str(user_id))
            if prof is None:
                prof = UserProfile(id=user_id, display_name="Пользователь")
                self._profiles[str(user_id)] = prof
            prof.profile_tracks.append(track_entry)
            if not prof.primary_track_id:
                prof.primary_track_id = track_id
            snap_data, snap_seq = self._prepare_persist_snapshot_unlocked()
        await self._flush_index_safe(bot, snap_data, snap_seq, timeout=15.0)
        return prof

    async def update_profile_track(
        self,
        bot: Bot,
        user_id: int,
        track_id: str,
        *,
        title: str | None = None,
        artist: str | None = None,
        set_primary: bool = False,
        move_dir: str | None = None,
        cover_tuple: tuple[str, bytes, str] | None = None,
    ) -> UserProfile:
        """Обновляет название, исполнителя, обложку, порядок или выбор основного трека в профиле."""
        await self.ensure_loaded(bot)
        new_cov_fid = ""
        new_cov_mime = "image/jpeg"
        new_cov_mid = 0
        if cover_tuple is not None:
            c_fn, c_bytes, c_mime = cover_tuple
            if c_bytes and (c_mime or "image/jpeg").lower().startswith("image/"):
                sent_c = await self._send_doc_with_retry(bot, c_bytes, c_fn or "track_cover.jpg", None)
                cfid, _ = _extract_sent_file_ids(sent_c)
                if cfid:
                    new_cov_fid = cfid
                    new_cov_mime = (c_mime or "image/jpeg").lower()
                    new_cov_mid = int(sent_c.message_id)

        old_cov_mid = 0
        async with self._lock:
            prof = self._profiles.get(str(user_id))
            if prof is None:
                raise StorageError("Профиль не найден.")
            idx = next((i for i, t in enumerate(prof.profile_tracks) if str(t.get("id", "")) == track_id), -1)
            if idx < 0:
                raise StorageError("Трек не найден.")
            tr = prof.profile_tracks[idx]
            if title is not None:
                tr["title"] = str(title).strip()[:80] or tr.get("title", "Трек")
            if artist is not None:
                tr["artist"] = str(artist).strip()[:60]
            if set_primary:
                prof.primary_track_id = track_id
            if new_cov_fid:
                old_cov_mid = int(tr.get("cover_msg_id", 0) or 0)
                tr["cover_file_id"] = new_cov_fid
                tr["cover_mime_type"] = new_cov_mime
                tr["cover_msg_id"] = new_cov_mid
            if move_dir == "up" and idx > 0:
                prof.profile_tracks[idx - 1], prof.profile_tracks[idx] = prof.profile_tracks[idx], prof.profile_tracks[idx - 1]
            elif move_dir == "down" and idx < len(prof.profile_tracks) - 1:
                prof.profile_tracks[idx + 1], prof.profile_tracks[idx] = prof.profile_tracks[idx], prof.profile_tracks[idx + 1]
            snap_data, snap_seq = self._prepare_persist_snapshot_unlocked()

        await self._flush_index_safe(bot, snap_data, snap_seq, timeout=12.0)
        if old_cov_mid:
            try:
                await bot.delete_message(chat_id=self.channel_id, message_id=old_cov_mid)
            except Exception:
                pass
        return prof

    async def delete_profile_track(self, bot: Bot, user_id: int, track_id: str) -> UserProfile:
        """Удаляет трек из профиля и очищает его файлы в канале-хранилище."""
        await self.ensure_loaded(bot)
        mids_to_delete: list[int] = []
        async with self._lock:
            prof = self._profiles.get(str(user_id))
            if prof is None:
                raise StorageError("Профиль не найден.")
            idx = next((i for i, t in enumerate(prof.profile_tracks) if str(t.get("id", "")) == track_id), -1)
            if idx < 0:
                raise StorageError("Трек не найден.")
            removed = prof.profile_tracks.pop(idx)
            mids_to_delete.extend(int(m) for m in (removed.get("msg_ids") or []) if m)
            if removed.get("cover_msg_id"):
                mids_to_delete.append(int(removed["cover_msg_id"]))
            if prof.primary_track_id == track_id:
                prof.primary_track_id = str(prof.profile_tracks[0]["id"]) if prof.profile_tracks else ""
            snap_data, snap_seq = self._prepare_persist_snapshot_unlocked()

        await self._flush_index_safe(bot, snap_data, snap_seq, timeout=12.0)
        if mids_to_delete:
            try:
                if len(mids_to_delete) == 1:
                    await bot.delete_message(chat_id=self.channel_id, message_id=mids_to_delete[0])
                else:
                    await bot.delete_messages(chat_id=self.channel_id, message_ids=mids_to_delete)
            except Exception:
                pass
        return prof

    async def get_profile_track_media_item(
        self, bot: Bot, user_id: int, track_id: str, *, is_cover: bool = False
    ) -> MediaItem | None:
        await self.ensure_loaded(bot)
        async with self._lock:
            prof = self._profiles.get(str(user_id))
            if prof is None:
                return None
            tr = next((t for t in (prof.profile_tracks or []) if str(t.get("id", "")) == track_id), None)
            if tr is None:
                return None
            if is_cover:
                cfid = str(tr.get("cover_file_id", "") or "")
                if not cfid:
                    return None
                return MediaItem(
                    file_id=cfid,
                    file_unique_id=cfid,
                    mime_type=str(tr.get("cover_mime_type", "image/jpeg") or "image/jpeg"),
                )
            fid = str(tr.get("file_id", "") or "")
            if not fid:
                return None
            t_mime = str(tr.get("mime_type", "audio/mpeg") or "audio/mpeg")
            t_ext = {
                "audio/mpeg": ".mp3", "audio/mp4": ".m4a", "audio/aac": ".aac",
                "audio/ogg": ".ogg", "audio/wav": ".wav", "audio/flac": ".flac",
                "audio/webm": ".webm", "audio/amr": ".amr", "audio/x-ms-wma": ".wma",
                "audio/aiff": ".aiff",
            }.get(t_mime.lower(), ".mp3")
            t_label = " - ".join(p for p in [str(tr.get("artist", "") or "").strip(), str(tr.get("title", "") or "").strip()] if p) or "track"
            safe_stem = re.sub(r'[\\/:*?"<>|]+', "_", t_label).strip(" .")[:80] or "track"
            return MediaItem(
                file_id=fid,
                file_unique_id=fid,
                mime_type=t_mime,
                media_type="audio",
                filename=f"{safe_stem}{t_ext}",
                file_size=int(tr.get("file_size", 0) or 0),
                chunk_file_ids=[str(x) for x in (tr.get("chunk_file_ids") or []) if x],
                chunk_size=self.TELEGRAM_CHUNK_BYTES,
            )

    async def delete_profile_comment(
        self, bot: Bot, target_user_id: int, comment_id: str, requester_id: int
    ) -> bool:
        await self.ensure_loaded(bot)
        async with self._lock:
            target = self._profiles.get(str(target_user_id))
            if target is None:
                raise ValidationError("Профиль не найден.")
            for idx, c in enumerate(target.profile_comments):
                if c.get("id") == comment_id:
                    if int(c.get("user_id", 0) or 0) != requester_id and target_user_id != requester_id:
                        raise PermissionDeniedError("Вы не можете удалить этот комментарий.")
                    target.profile_comments.pop(idx)
                    await self._persist_index_unlocked(bot)
                    return True
            raise ValidationError("Комментарий не найден.")

    async def toggle_profile_comment_reaction(
        self, bot: Bot, target_user_id: int, comment_id: str, user_id: int, emoji: str
    ) -> dict[str, Any]:
        if emoji not in ALLOWED_REACTIONS:
            raise ValidationError("Неподдерживаемая реакция.")
        await self.ensure_loaded(bot)
        async with self._lock:
            target = self._profiles.get(str(target_user_id))
            if target is None:
                raise ValidationError("Профиль не найден.")
            for c in target.profile_comments:
                if c.get("id") == comment_id:
                    rx = c.setdefault("reactions", {})
                    key = str(user_id)
                    if rx.get(key) == emoji:
                        rx.pop(key, None)
                    else:
                        rx[key] = emoji
                    result = self._hydrate_profile_comment(c, viewer_id=user_id)
                    data, seq = self._prepare_persist_snapshot_unlocked()
                    self._write_local_index_cache(data)
                    break
            else:
                raise ValidationError("Комментарий не найден.")

        self._schedule_background_flush(bot)
        return result

    async def set_notifications_enabled(self, bot: Bot, user_id: int, enabled: bool) -> bool:
        await self.ensure_loaded(bot)
        async with self._lock:
            prof = self._profiles.get(str(user_id))
            if prof is None:
                prof = UserProfile(id=user_id, display_name="Пользователь", notifications_enabled=bool(enabled))
                self._profiles[str(user_id)] = prof
            else:
                prof.notifications_enabled = bool(enabled)
            await self._persist_index_unlocked(bot)
            return prof.notifications_enabled

    async def publish_media(
        self,
        bot: Bot,
        user_id: int,
        items: list[MediaItem],
        caption: str = "",
        *,
        title: str = "",
        description: str = "",
        author_name: str = "",
        cover_index: int = 0,
        allow_download: bool = True,
        visibility: Literal["public", "link_only"] = "public",
    ) -> PublicationRecord:
        unique_items = _deduplicate_items(items)
        if not unique_items:
            raise ValueError("Нет фотографий для публикации")

        await self.ensure_loaded(bot)
        async with self._lock:
            _ = self._users.get(str(user_id), [])

        clean_caption = (title or caption).strip() or None
        saved_items: list[MediaItem] = []

        try:
            if len(unique_items) == 1:
                one = unique_items[0]
                if one.is_document:
                    sent = await bot.send_document(
                        chat_id=self.channel_id, document=one.file_id, caption=clean_caption, disable_notification=True
                    )
                    stored_fid = sent.document.file_id if getattr(sent, "document", None) else one.file_id
                else:
                    sent = await bot.send_photo(
                        chat_id=self.channel_id, photo=one.file_id, caption=clean_caption, disable_notification=True
                    )
                    stored_fid = sent.photo[-1].file_id if getattr(sent, "photo", None) else one.file_id
                msg_ids = [sent.message_id]
                saved_items.append(
                    MediaItem(
                        file_id=stored_fid,
                        file_unique_id=one.file_unique_id,
                        is_document=one.is_document,
                        mime_type=one.mime_type,
                        msg_id=sent.message_id,
                    )
                )
                kind: Literal["photo", "album"] = "photo"
            else:
                all_docs = all(item.is_document for item in unique_items)
                all_photos = all(not item.is_document for item in unique_items)
                if all_docs:
                    media = [
                        InputMediaDocument(media=it.file_id, caption=clean_caption if idx == 0 else None)
                        for idx, it in enumerate(unique_items)
                    ]
                    sent_messages = await bot.send_media_group(
                        chat_id=self.channel_id, media=media, disable_notification=True
                    )
                elif all_photos:
                    media = [
                        InputMediaPhoto(media=it.file_id, caption=clean_caption if idx == 0 else None)
                        for idx, it in enumerate(unique_items)
                    ]
                    sent_messages = await bot.send_media_group(
                        chat_id=self.channel_id, media=media, disable_notification=True
                    )
                else:
                    sent_messages = []
                    for idx, it in enumerate(unique_items):
                        cap = clean_caption if idx == 0 else None
                        m = (
                            await bot.send_document(
                                chat_id=self.channel_id, document=it.file_id, caption=cap, disable_notification=True
                            )
                            if it.is_document
                            else await bot.send_photo(
                                chat_id=self.channel_id, photo=it.file_id, caption=cap, disable_notification=True
                            )
                        )
                        sent_messages.append(m)

                msg_ids = [m.message_id for m in sent_messages]
                for orig, sent_msg in zip(unique_items, sent_messages):
                    if orig.is_document and getattr(sent_msg, "document", None):
                        stored_fid = sent_msg.document.file_id
                    elif not orig.is_document and getattr(sent_msg, "photo", None):
                        stored_fid = sent_msg.photo[-1].file_id
                    else:
                        stored_fid = orig.file_id
                    saved_items.append(
                        MediaItem(
                            file_id=stored_fid,
                            file_unique_id=orig.file_unique_id,
                            is_document=orig.is_document,
                            mime_type=orig.mime_type,
                            msg_id=sent_msg.message_id,
                        )
                    )
                kind = "album"
        except (TelegramBadRequest, TelegramForbiddenError) as exc:
            raise StorageError("Не удалось сохранить фотографии в канале-хранилище.") from exc

        code = encode_publication_code(msg_ids, self.link_secret)
        safe_title = (title or caption).strip()[:120]
        record = PublicationRecord(
            code=code,
            msg_ids=msg_ids,
            owner_id=user_id,
            kind=kind,
            count=len(saved_items),
            caption=safe_title,
            title=safe_title,
            description=description.strip()[:900],
            author_name=author_name or self._profiles.get(str(user_id), UserProfile(user_id, "Автор")).display_name,
            cover_index=max(0, min(cover_index, len(saved_items) - 1)),
            allow_download=allow_download,
            visibility="link_only" if visibility == "link_only" else "public",
            created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            items=saved_items,
        )

        async with self._lock:
            self._users.setdefault(str(user_id), []).insert(0, record)
            self._by_code[record.code] = record
            self._rebuild_indexes_unlocked()
            await self._persist_index_unlocked(bot)

        return record

    TELEGRAM_SINGLE_LIMIT_BYTES = 18 * 1024 * 1024
    TELEGRAM_CHUNK_BYTES = 16 * 1024 * 1024
    MAX_FILE_BYTES = 500 * 1024 * 1024

    async def _send_doc_with_retry(
        self,
        bot: Bot,
        raw_chunk: bytes,
        filename: str,
        caption: str | None = None,
    ) -> Any:
        last_exc: Exception | None = None
        for attempt in range(3):
            try:
                return await bot.send_document(
                    chat_id=self.channel_id,
                    document=BufferedInputFile(raw_chunk, filename=filename),
                    caption=caption,
                    disable_notification=True,
                )
            except (TelegramBadRequest, TelegramForbiddenError):
                raise
            except Exception as exc:
                last_exc = exc
                retry_after = getattr(exc, "retry_after", None)
                if attempt < 2 and retry_after is not None:
                    await asyncio.sleep(min(float(retry_after) + 0.5, 12.0))
                    continue
                if attempt < 2:
                    await asyncio.sleep(0.8 * (attempt + 1))
                    continue
                raise StorageError(f"Не удалось сохранить файл {filename}: {exc}") from exc
        raise StorageError(f"Не удалось сохранить файл {filename}: {last_exc}")

    async def _store_single_or_chunked_file(
        self,
        bot: Bot,
        idx: int,
        filename: str,
        payload: bytes | Path,
        mime_type: str,
        *,
        caption: str | None = None,
        thumb_tuple: tuple[str, bytes, str] | None = None,
    ) -> tuple[list[int], MediaItem]:
        """Сохраняет файл в канал-хранилище без перекодирования и потери качества.

        Файлы <= 18 МБ отправляются одним сообщением.
        Файлы > 18 МБ (до 500 МБ) прозрачно режутся побайтово на части по 16 МБ,
        чтобы уложиться в лимит getFile (20 МБ) стандартного Telegram Bot API
        и отдаваться через HTTP 206 Range без загрузки всего видео в RAM.
        """
        is_path = isinstance(payload, Path)
        total_size = payload.stat().st_size if is_path else len(payload)
        if total_size <= 0:
            raise ValidationError(f"Файл «{filename}» пустой.")
        # Искусственного ограничения размера нет: крупные файлы прозрачно режутся на 16 МБ lossless-части

        safe_mime = mime_type or "image/jpeg"
        mtype = infer_media_type(safe_mime)
        base_name = filename or f"media_{idx + 1}.bin"
        vid_meta: dict[str, Any] = {}
        if mtype == "video":
            try:
                from bot.services.media_pipeline import probe_video_metadata
                vid_meta = probe_video_metadata(payload)
            except Exception:
                vid_meta = {}

        # Сохраняем превью (если передано)
        thumb_fid = ""
        thumb_mime = "image/jpeg"
        w_px, h_px = 0, 0
        if thumb_tuple is not None:
            t_name, t_bytes, t_mime = thumb_tuple
            if t_bytes and len(t_bytes) <= 5 * 1024 * 1024:
                try:
                    sent_th = await self._send_doc_with_retry(
                        bot, t_bytes, t_name or f"thumb_{idx + 1}.jpg", None
                    )
                    tf, _ = _extract_sent_file_ids(sent_th)
                    if tf:
                        thumb_fid = tf
                        thumb_mime = t_mime or "image/jpeg"
                except Exception:
                    pass
                w_px, h_px = detect_image_dimensions(t_bytes)

        if total_size <= self.TELEGRAM_SINGLE_LIMIT_BYTES:
            raw_bytes = payload.read_bytes() if is_path else payload
            sent = await self._send_doc_with_retry(bot, raw_bytes, base_name, caption)
            fid, fuid = _extract_sent_file_ids(sent)
            if not fid:
                raise StorageError(f"Не удалось получить идентификатор файла {base_name}.")
            if not thumb_fid:
                thumb_fid = _extract_sent_thumb_id(sent)
            if mtype == "photo":
                pw, ph = detect_image_dimensions(raw_bytes)
                if pw and ph:
                    w_px, h_px = pw, ph
            return [sent.message_id], MediaItem(
                file_id=fid,
                file_unique_id=fuid,
                is_document=True,
                mime_type=safe_mime,
                msg_id=sent.message_id,
                media_type=mtype,
                filename=base_name,
                thumb_file_id=thumb_fid,
                thumb_mime_type=thumb_mime,
                width=int(vid_meta.get("width") or w_px or 0),
                height=int(vid_meta.get("height") or h_px or 0),
                file_size=total_size,
                duration_sec=float(vid_meta.get("duration_sec", 0.0) or 0.0),
                fps=float(vid_meta.get("fps", 0.0) or 0.0),
                codec=str(vid_meta.get("codec", "") or ""),
                has_audio=bool(vid_meta.get("has_audio", True)),
                orientation=str(vid_meta.get("orientation", "") or ""),
                processing_status="uploaded" if mtype == "video" else "ready",
                processing_message="Ожидает обработки" if mtype == "video" else "",
            )

        # Крупный файл (> 18 МБ): побайтовая нарезка на части по 16 МБ без сжатия и потери качества
        chunk_size = self.TELEGRAM_CHUNK_BYTES
        chunk_fids: list[str] = []
        chunk_mids: list[int] = []
        first_fuid = ""
        part_idx = 0
        if is_path:
            with payload.open("rb") as fh:
                while True:
                    part = fh.read(chunk_size)
                    if not part:
                        break
                    sent_p = await self._send_doc_with_retry(
                        bot,
                        part,
                        f"{base_name}.part{part_idx:03d}",
                        caption if part_idx == 0 else None,
                    )
                    pfid, pfuid = _extract_sent_file_ids(sent_p)
                    if not pfid:
                        raise StorageError(f"Не удалось сохранить часть {part_idx + 1} файла {base_name}.")
                    if part_idx == 0:
                        first_fuid = pfuid
                    chunk_fids.append(pfid)
                    chunk_mids.append(sent_p.message_id)
                    part_idx += 1
        else:
            for offset in range(0, total_size, chunk_size):
                part = payload[offset : offset + chunk_size]
                sent_p = await self._send_doc_with_retry(
                    bot,
                    part,
                    f"{base_name}.part{part_idx:03d}",
                    caption if part_idx == 0 else None,
                )
                pfid, pfuid = _extract_sent_file_ids(sent_p)
                if not pfid:
                    raise StorageError(f"Не удалось сохранить часть {part_idx + 1} файла {base_name}.")
                if part_idx == 0:
                    first_fuid = pfuid
                chunk_fids.append(pfid)
                chunk_mids.append(sent_p.message_id)
                part_idx += 1

        return chunk_mids, MediaItem(
            file_id=chunk_fids[0],
            file_unique_id=first_fuid or f"chunked_{chunk_mids[0]}",
            is_document=True,
            mime_type=safe_mime,
            msg_id=chunk_mids[0],
            media_type=mtype,
            filename=base_name,
            thumb_file_id=thumb_fid,
            thumb_mime_type=thumb_mime,
            width=w_px,
            height=h_px,
            file_size=total_size,
            chunk_size=chunk_size,
            chunk_file_ids=chunk_fids,
            chunk_msg_ids=chunk_mids,
            duration_sec=float(vid_meta.get("duration_sec", 0.0) or 0.0),
            fps=float(vid_meta.get("fps", 0.0) or 0.0),
            codec=str(vid_meta.get("codec", "") or ""),
            has_audio=bool(vid_meta.get("has_audio", True)),
            orientation=str(vid_meta.get("orientation", "") or ""),
            processing_status="uploaded" if mtype == "video" else "ready",
            processing_message="Ожидает обработки" if mtype == "video" else "",
        )

    async def publish_uploaded_files(
        self,
        bot: Bot,
        profile: UserProfile,
        files: list[tuple[str, bytes | Path, str]],
        *,
        title: str = "",
        description: str = "",
        game: str = "",
        hashtags: str | list[str] | None = None,
        cover_index: int = 0,
        custom_cover: tuple[str, bytes, str] | None = None,
        thumbnails: dict[int, tuple[str, bytes, str]] | None = None,
        allow_download: bool = True,
        visibility: Literal["public", "link_only"] = "public",
    ) -> PublicationRecord:
        if not files:
            raise ValidationError("Выберите хотя бы одну фотографию.")


        await self.ensure_loaded(bot)
        async with self._lock:
            self._profiles[str(profile.id)] = profile
            _ = self._users.get(str(profile.id), [])

        saved_items: list[MediaItem] = []
        msg_ids: list[int] = []
        clean_title = title.strip()[:120]

        sem = asyncio.Semaphore(2)

        async def _send_one(idx: int, filename: str, payload: bytes | Path, mime_type: str) -> tuple[list[int], MediaItem]:
            async with sem:
                return await self._store_single_or_chunked_file(
                    bot,
                    idx,
                    filename,
                    payload,
                    mime_type,
                    caption=(f"{clean_title}\n#fp_meta uid={profile.id} author={profile.display_name[:60]}" if idx == 0 else None),
                    thumb_tuple=thumbnails.get(idx) if thumbnails else None,
                )

        try:
            results = await asyncio.gather(
                *[_send_one(idx, fn, rb, mt) for idx, (fn, rb, mt) in enumerate(files)]
            )
            for mids, item in results:
                msg_ids.extend(mids)
                saved_items.append(item)

            cover_item: MediaItem | None = None
            if custom_cover is not None:
                c_name, c_bytes, c_mime = custom_cover
                sent_cov = await bot.send_document(
                    chat_id=self.channel_id,
                    document=BufferedInputFile(c_bytes, filename=c_name or "cover.jpg"),
                    disable_notification=True,
                )
                c_fid, c_fuid = _extract_sent_file_ids(sent_cov)
                cw_px, ch_px = detect_image_dimensions(c_bytes)
                cover_item = MediaItem(
                    file_id=c_fid,
                    file_unique_id=c_fuid,
                    is_document=True,
                    mime_type=c_mime or "image/jpeg",
                    msg_id=sent_cov.message_id,
                    width=cw_px,
                    height=ch_px,
                )
        except ValidationError:
            raise
        except (TelegramBadRequest, TelegramForbiddenError) as exc:
            raise StorageError("Не удалось загрузить фотографии в канал-хранилище Telegram.") from exc

        code = encode_publication_code(msg_ids, self.link_secret)
        record = PublicationRecord(
            code=code,
            msg_ids=msg_ids,
            owner_id=profile.id,
            kind="album" if len(saved_items) > 1 else "photo",
            count=len(saved_items),
            caption=clean_title,
            title=clean_title,
            description=description.strip()[:900],
            game=game.strip()[:80],
            hashtags=parse_hashtags(hashtags, extra_text=f"{clean_title} {description}"),
            author_name=profile.display_name,
            cover_index=max(0, min(cover_index, len(saved_items) - 1)),
            cover_item=cover_item,
            allow_download=allow_download,
            visibility="link_only" if visibility == "link_only" else "public",
            created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            items=saved_items,
        )

        async with self._lock:
            self._users.setdefault(str(profile.id), []).insert(0, record)
            self._by_code[record.code] = record
            snap_data, snap_seq = self._prepare_persist_snapshot_unlocked()

        await self._flush_index_safe(bot, snap_data, snap_seq, timeout=15.0)
        return record

    async def append_uploaded_files(
        self,
        bot: Bot,
        user_id: int,
        code: str,
        files: list[tuple[str, bytes | Path, str]],
        *,
        thumbnails: dict[int, tuple[str, bytes, str]] | None = None,
    ) -> PublicationRecord:
        """Добавляет следующую порцию фото к существующему альбому (для безлимитной загрузки)."""
        if not files:
            raise ValidationError("Нет файлов для добавления.")

        await self.ensure_loaded(bot)
        async with self._lock:
            rec = self._resolve_record_unlocked(code)
            if rec is None:
                raise StorageError("Альбом не найден.")
            if rec.owner_id != user_id:
                raise PermissionDeniedError("Вы можете дополнять только свои альбомы.")

        added_items: list[MediaItem] = []
        added_mids: list[int] = []
        try:
            for idx, (filename, payload, mime_type) in enumerate(files):
                mids, item = await self._store_single_or_chunked_file(
                    bot,
                    idx,
                    filename,
                    payload,
                    mime_type,
                    thumb_tuple=thumbnails.get(idx) if thumbnails else None,
                )
                added_mids.extend(mids)
                added_items.append(item)
        except (ValidationError, StorageError):
            raise
        except Exception as exc:
            raise StorageError(f"Не удалось загрузить часть файлов в Telegram: {exc}") from exc

        async with self._lock:
            rec = self._resolve_record_unlocked(code)
            if rec is None:
                raise StorageError("Альбом не найден.")
            rec.items.extend(added_items)
            rec.msg_ids.extend(added_mids)
            rec.count = len(rec.items)
            rec.kind = "album" if rec.count > 1 else "photo"
            snap_data, snap_seq = self._prepare_persist_snapshot_unlocked()

        await self._flush_index_safe(bot, snap_data, snap_seq, timeout=15.0)
        return rec

    async def list_public_publications(self, bot: Bot, *, sort: str = "popular") -> list[PublicationRecord]:
        """Возвращает публичные альбомы с сортировкой (popular | newest | most_photos)."""
        await self.ensure_loaded(bot)
        async with self._lock:
            records = [r for r in self._by_code.values() if r.visibility == "public"]
        if sort == "newest":
            records.sort(key=lambda r: r.created_at, reverse=True)
        elif sort == "most_photos":
            records.sort(key=lambda r: (len(r.items), r.created_at), reverse=True)
        else:
            records.sort(key=lambda r: (r.popularity_score(), r.created_at), reverse=True)
        return records

    async def list_public_photos(
        self, bot: Bot, *, sort: str = "popular", viewer_id: int | None = None
    ) -> list[dict[str, Any]]:
        """Возвращает плоскую ленту визуальных скриншотов/видео для режимов Галерея и вертикальной Ленты."""
        records = await self.list_public_publications(bot, sort=sort)
        flat: list[dict[str, Any]] = []
        for rec in records:
            counts = rec.reaction_counts()
            my_reaction = rec.reactions.get(str(viewer_id), "") if viewer_id else ""
            is_saved = bool(viewer_id and viewer_id in rec.saves)
            visual_total = sum(1 for it in rec.items if it.media_type in {"photo", "video"})
            for idx, item in enumerate(rec.items):
                if item.media_type not in {"photo", "video"}:
                    continue
                flat.append(
                    {
                        "id": f"{rec.code}:{idx}",
                        "album_code": rec.code,
                        "photo_index": idx,
                        "album_title": rec.effective_title(),
                        "game": rec.game,
                        "description": rec.description,
                        "author_name": rec.author_name or "Автор",
                        "owner_id": rec.owner_id,
                        "created_at": rec.created_at,
                        "url": f"/media/{rec.code}/{idx}",
                        "original_url": f"/media/{rec.code}/{idx}?download=1" if rec.allow_download else "",
                        "media_type": item.media_type,
                        "mime_type": item.mime_type,
                        "allow_download": rec.allow_download,
                        "album_count": visual_total or len(rec.items),
                        "likes_count": counts.get("👍", 0),
                        "dislikes_count": counts.get("👎", 0),
                        "saves_count": len(rec.saves),
                        "views_count": int(rec.views),
                        "comments_count": len(rec.comments),
                        "my_reaction": my_reaction,
                        "is_saved": is_saved,
                        "score": rec.popularity_score(),
                    }
                )
        return flat

    async def list_all_publications(self, bot: Bot) -> list[PublicationRecord]:
        return await self.list_public_publications(bot)

    def _viewer_allows_nsfw_unlocked(self, viewer_id: int | None) -> bool:
        if not viewer_id:
            return False
        prof = self._profiles.get(str(viewer_id))
        return bool(prof and prof.effective_allow_nsfw())

    async def viewer_allows_nsfw(self, bot: Bot, viewer_id: int | None) -> bool:
        if not viewer_id:
            return False
        await self.ensure_loaded(bot)
        async with self._lock:
            return self._viewer_allows_nsfw_unlocked(viewer_id)

    async def update_content_preferences(
        self,
        bot: Bot,
        user_id: int,
        *,
        allow_nsfw: bool | None = None,
        birth_year: int | None = None,
        onboarding_done: bool = True,
    ) -> UserProfile:
        await self.ensure_loaded(bot)
        async with self._lock:
            prof = self._profiles.get(str(user_id))
            if prof is None:
                prof = UserProfile(id=user_id, display_name="Пользователь")
                self._profiles[str(user_id)] = prof

            if onboarding_done:
                prof.content_onboarding_done = True

            if allow_nsfw is not None:
                prof.allow_nsfw = bool(allow_nsfw)

            await self._persist_index_unlocked(bot)
            return prof

    async def update_publication_content_rating(
        self,
        bot: Bot,
        code: str,
        *,
        rating: str,
        label: str,
        score: float,
        version: str,
        frames: int,
    ) -> bool:
        await self.ensure_loaded(bot)
        safe_rating = rating if rating in {"safe", "nsfw", "needs_review"} else "needs_review"
        async with self._lock:
            rec = self._resolve_record_unlocked(code)
            if rec is None:
                return False
            rec.content_rating = safe_rating
            rec.content_rating_label = label or ("18+" if safe_rating == "nsfw" else ("Требуется проверка" if safe_rating == "needs_review" else "Без возрастных ограничений"))
            rec.content_rating_score = round(float(score or 0.0), 4)
            rec.content_rating_version = str(version or "")
            rec.content_rating_frames = int(frames or 0)
            await self._persist_index_unlocked(bot)
            return True

    async def list_saved_publications(self, bot: Bot, user_id: int) -> list[PublicationRecord]:
        await self.ensure_loaded(bot)
        async with self._lock:
            prof = self._profiles.get(str(user_id))
            allow_nsfw = self._viewer_allows_nsfw_unlocked(user_id)
            saved_map = dict(prof.saved_at) if prof else {}
            seen: set[str] = set()
            records: list[PublicationRecord] = []
            # Безопасно фильтруем удалённые/недоступные публикации и дедуплицируем по коду
            for r in self._by_code.values():
                if user_id not in r.saves or r.code in seen or not r.items or r.moderated_hidden:
                    continue
                if not r.is_visible_for_viewer(viewer_allow_nsfw=allow_nsfw, viewer_id=user_id):
                    continue
                seen.add(r.code)
                records.append(r)
        records.sort(key=lambda r: saved_map.get(r.code, r.created_at), reverse=True)
        return records

    async def list_liked_publications(self, bot: Bot, user_id: int) -> list[PublicationRecord]:
        """Возвращает публикации, которым пользователь поставил лайк (👍), от новых к старым."""
        await self.ensure_loaded(bot)
        uid_key = str(user_id)
        async with self._lock:
            prof = self._profiles.get(uid_key)
            allow_nsfw = self._viewer_allows_nsfw_unlocked(user_id)
            liked_map = dict(prof.liked_at) if prof else {}
            seen: set[str] = set()
            records: list[PublicationRecord] = []
            for r in self._by_code.values():
                if r.reactions.get(uid_key) != "👍" or r.code in seen or not r.items or r.moderated_hidden:
                    continue
                if not r.is_visible_for_viewer(viewer_allow_nsfw=allow_nsfw, viewer_id=user_id):
                    continue
                seen.add(r.code)
                records.append(r)
        records.sort(key=lambda r: liked_map.get(r.code, r.created_at), reverse=True)
        return records

    async def list_reposted_publications(self, bot: Bot, user_id: int) -> list[PublicationRecord]:
        """Возвращает публикации, которыми пользователь поделился/репостнул, от новых к старым."""
        await self.ensure_loaded(bot)
        uid_key = str(user_id)
        async with self._lock:
            prof = self._profiles.get(uid_key)
            if prof is None or not prof.reposted_at:
                return []
            allow_nsfw = self._viewer_allows_nsfw_unlocked(user_id)
            repost_map = dict(prof.reposted_at)
            seen: set[str] = set()
            records: list[PublicationRecord] = []
            for code in list(repost_map.keys()):
                r = self._by_code.get(code)
                if r is None or r.code in seen or not r.items or r.moderated_hidden:
                    continue
                if not r.is_visible_for_viewer(viewer_allow_nsfw=allow_nsfw, viewer_id=user_id):
                    continue
                seen.add(r.code)
                records.append(r)
        records.sort(key=lambda r: repost_map.get(r.code, r.created_at), reverse=True)
        return records

    def _resolve_record_unlocked(self, code: str) -> PublicationRecord | None:
        """Ищет публикацию по точному code, а если не найдено (например, старая ссылка после восстановления канала) —
        расшифровывает message_id из подписанного code и находит публикацию с наибольшим пересечением msg_ids."""
        if not code:
            return None
        rec = self._by_code.get(code)
        if rec is not None:
            return rec
        decoded = decode_publication_code(code, self.link_secret)
        if decoded is None or not decoded.message_ids:
            return None
        target_ids = set(decoded.message_ids)
        best_rec: PublicationRecord | None = None
        best_overlap = 0
        for cand in self._by_code.values():
            cand_ids = set(int(x) for x in cand.msg_ids)
            if cand.cover_item and cand.cover_item.msg_id:
                cand_ids.add(int(cand.cover_item.msg_id))
            overlap = len(target_ids & cand_ids)
            if overlap > best_overlap:
                best_overlap = overlap
                best_rec = cand
        return best_rec

    async def get_publication_by_code(self, bot: Bot, code: str) -> PublicationRecord | None:
        await self.ensure_loaded(bot)
        rec = self._resolve_record_unlocked(code)
        if rec is None:
            await self.ensure_loaded(bot, force_reload=True)
            rec = self._resolve_record_unlocked(code)
        return rec

    async def get_comment_media_item(
        self, bot: Bot, code: str, comment_id: str, media_index: int
    ) -> MediaItem | None:
        await self.ensure_loaded(bot)
        rec = self._resolve_record_unlocked(code)
        if rec is None:
            return None
        comment = next((item for item in rec.comments if item.id == comment_id), None)
        if comment is None or media_index < 0 or media_index >= len(comment.attachments):
            return None
        return comment.attachments[media_index]

    async def admin_reassign_publication_author(
        self,
        bot: Bot,
        post_query: str,
        author_query: str,
    ) -> dict[str, Any]:
        """Переназначает автора публикации (по коду или названию поста) на указанного пользователя (по ID, @username или имени)."""
        await self.ensure_loaded(bot)
        pq = (post_query or "").strip()
        aq = (author_query or "").strip()
        if not pq or not aq:
            raise ValidationError("Укажите пост и нового автора.")

        async with self._lock:
            # 1) Находим публикацию по коду (включая старые ссылки) или по названию
            rec = self._resolve_record_unlocked(pq)
            if rec is None:
                pq_low = pq.lower()
                matches = [
                    r for r in self._by_code.values()
                    if (r.title or "").strip().lower() == pq_low
                ]
                if not matches:
                    matches = [
                        r for r in self._by_code.values()
                        if pq_low in (r.title or "").strip().lower()
                    ]
                if not matches:
                    raise StorageError(f"Публикация «{pq}» не найдена.")
                rec = matches[0]

            # 2) Находим целевого автора по ID, @username или display_name
            target_prof: UserProfile | None = None
            aq_clean = aq.lstrip("@").strip()
            if aq_clean.isdigit():
                target_prof = self._profiles.get(aq_clean)
                if target_prof is None:
                    target_prof = UserProfile(id=int(aq_clean), display_name=f"Пользователь {aq_clean}")
                    self._profiles[aq_clean] = target_prof
            else:
                aq_low = _norm_search_text(aq_clean)
                def _names_of(p: UserProfile) -> list[str]:
                    return [
                        _norm_search_text(x)
                        for x in (
                            p.effective_display_name(),
                            p.custom_display_name,
                            p.display_name,
                            p.effective_username().lstrip("@"),
                            p.custom_username.lstrip("@"),
                            p.username.lstrip("@"),
                        )
                        if x and x.strip()
                    ]

                for prof in self._profiles.values():
                    if aq_low in _names_of(prof):
                        target_prof = prof
                        break
                if target_prof is None:
                    aq_compact = re.sub(r"\s+", "", aq_low)
                    for prof in self._profiles.values():
                        nms = _names_of(prof)
                        if any(aq_low in nm or (aq_compact and aq_compact in re.sub(r"\s+", "", nm)) for nm in nms):
                            target_prof = prof
                            break
                if target_prof is None:
                    known = [
                        (
                            f"{p.effective_display_name()}"
                            + (f" / @{p.effective_username()}" if p.effective_username() else "")
                            + f" (ID: {p.id})"
                        )
                        for p in reversed(list(self._profiles.values()))
                        if not bool(p.is_test_account)
                    ][:20]
                    known_str = (", ".join(known)) if known else "база профилей пуста"
                    raise StorageError(
                        f"Пользователь «{aq}» не найден в базе. Сейчас в базе: {known_str}. "
                        "Укажите имя из списка или числовой Telegram ID."
                    )

            old_uid = str(rec.owner_id)
            new_uid = str(target_prof.id)
            if old_uid in self._users:
                self._users[old_uid] = [x for x in self._users[old_uid] if x.code != rec.code]
            rec.owner_id = int(target_prof.id)
            rec.author_name = target_prof.effective_display_name() or target_prof.effective_username() or "Автор"
            new_list = self._users.setdefault(new_uid, [])
            if not any(x.code == rec.code for x in new_list):
                new_list.insert(0, rec)

            snap_data, snap_seq = self._prepare_persist_snapshot_unlocked()
            result = {
                "code": rec.code,
                "title": rec.title or "Без названия",
                "new_author_id": target_prof.id,
                "new_author_name": rec.author_name,
            }
        await self._flush_index_bytes(bot, snap_data, snap_seq)
        return result


    async def search_profiles_by_query(self, bot: Bot, query: str, *, limit: int = 20) -> list[dict[str, Any]]:
        """Ищет профили по кастомному имени, имени Telegram, @username или числовому ID."""
        await self.ensure_loaded(bot)
        q = _norm_search_text((query or "").strip().lstrip("@"))
        q_compact = re.sub(r"\s+", "", q)
        out: list[dict[str, Any]] = []
        async with self._lock:
            for p in reversed(list(self._profiles.values())):
                if bool(p.is_test_account):
                    continue
                fields = [
                    p.effective_display_name(),
                    p.custom_display_name,
                    p.display_name,
                    p.effective_username().lstrip("@"),
                    p.custom_username.lstrip("@"),
                    p.username.lstrip("@"),
                    str(p.id),
                ]
                matched = not q or any(
                    f and (q in _norm_search_text(f) or (q_compact and q_compact in re.sub(r"\s+", "", _norm_search_text(f))))
                    for f in fields
                )
                if matched:
                    out.append({
                        "id": p.id,
                        "display_name": p.effective_display_name(),
                        "tg_name": p.display_name,
                        "custom_name": p.custom_display_name,
                        "username": p.effective_username(),
                        "posts": len(self._users.get(str(p.id), [])),
                    })
                    if len(out) >= limit:
                        break
        return out

    async def list_user_publications(self, bot: Bot, user_id: int) -> list[PublicationRecord]:
        await self.ensure_loaded(bot)
        async with self._lock:
            return list(self._users.get(str(user_id), []))

    async def get_user_publication(self, bot: Bot, user_id: int, code: str) -> PublicationRecord | None:
        await self.ensure_loaded(bot)
        async with self._lock:
            for rec in self._users.get(str(user_id), []):
                if rec.code == code:
                    return rec
        return None

    async def update_publication(
        self,
        bot: Bot,
        user_id: int,
        code: str,
        *,
        title: str | None = None,
        description: str | None = None,
        game: str | None = None,
        hashtags: str | list[str] | None = None,
        cover_index: int | None = None,
        allow_download: bool | None = None,
        visibility: str | None = None,
    ) -> PublicationRecord:
        await self.ensure_loaded(bot)
        async with self._lock:
            rec = self._resolve_record_unlocked(code)
            if rec is None:
                raise StorageError("Альбом не найден.")
            if rec.owner_id != user_id:
                raise PermissionDeniedError("Вы можете редактировать только свои публикации.")

            if title is not None:
                rec.title = title.strip()[:120]
                rec.caption = rec.title
            if description is not None:
                rec.description = description.strip()[:900]
            if game is not None:
                rec.game = game.strip()[:80]
            if hashtags is not None:
                rec.hashtags = parse_hashtags(hashtags, extra_text=f"{rec.title} {rec.description}")
            self._rebuild_indexes_unlocked()
            if cover_index is not None and rec.items:
                rec.cover_index = max(0, min(cover_index, len(rec.items) - 1))
                rec.cover_item = None
            if allow_download is not None:
                rec.allow_download = bool(allow_download)
            if visibility in {"public", "link_only"}:
                rec.visibility = visibility  # type: ignore[assignment]

            snap_data, snap_seq = self._prepare_persist_snapshot_unlocked()

        await self._flush_index_safe(bot, snap_data, snap_seq, timeout=12.0)
        return rec


    async def update_publication_cover(
        self,
        bot: Bot,
        user_id: int,
        code: str,
        filename: str,
        data: bytes,
        mime_type: str = "image/jpeg",
    ) -> PublicationRecord:
        """Устанавливает отдельное кастомное превью (обложку) для существующего поста без изменения ссылки и медиа."""
        if not data:
            raise ValidationError("Передан пустой файл обложки.")
        safe_mime = (mime_type or "image/jpeg").strip().lower()
        if not safe_mime.startswith("image/"):
            raise ValidationError("Для превью поста выберите изображение (JPG, PNG, WebP, GIF).")
        await self.ensure_loaded(bot)
        async with self._lock:
            rec = self._resolve_record_unlocked(code)
            if rec is None:
                raise StorageError("Альбом не найден.")
            if rec.owner_id != user_id:
                raise PermissionDeniedError("Вы можете редактировать только свои публикации.")

        sent_cov = await self._send_doc_with_retry(bot, data, filename or "cover.jpg", None)
        c_fid, c_fuid = _extract_sent_file_ids(sent_cov)
        if not c_fid:
            raise StorageError("Не удалось сохранить обложку в хранилище Telegram.")
        cw_px, ch_px = detect_image_dimensions(data)
        new_cover = MediaItem(
            file_id=c_fid,
            file_unique_id=c_fuid,
            is_document=True,
            mime_type=safe_mime,
            msg_id=sent_cov.message_id,
            media_type="photo",
            filename=filename or "cover.jpg",
            width=cw_px,
            height=ch_px,
            file_size=len(data),
        )
        async with self._lock:
            rec = self._resolve_record_unlocked(code)
            if rec is None:
                raise StorageError("Альбом не найден.")
            rec.cover_item = new_cover
            snap_data, snap_seq = self._prepare_persist_snapshot_unlocked()
        await self._flush_index_safe(bot, snap_data, snap_seq, timeout=12.0)
        return rec

    async def attach_subtitle_track(
        self,
        bot: Bot,
        code: str,
        media_idx: int,
        track_dict: dict[str, Any],
    ) -> PublicationRecord:
        await self.ensure_loaded(bot)
        async with self._lock:
            rec = self._resolve_record_unlocked(code)
            if rec is None:
                raise StorageError("Альбом не найден.")
            if media_idx < 0 or media_idx >= len(rec.items):
                raise StorageError("Медиафайл не найден.")
            item = rec.items[media_idx]
            tid = str(track_dict.get("id", "")).strip()
            item.subtitles = [s for s in (item.subtitles or []) if isinstance(s, dict) and s.get("id") != tid]
            item.subtitles.append(track_dict)
            await self._persist_index_unlocked(bot)
            return rec

    async def replace_media_in_publication(
        self,
        bot: Bot,
        user_id: int,
        code: str,
        media_index: int,
        *,
        filename: str,
        data: bytes,
        mime_type: str = "",
        thumb_bytes: bytes | None = None,
        width: int = 0,
        height: int = 0,
        duration_sec: float = 0.0,
    ) -> PublicationRecord:
        """Безопасно заменяет медиафайл в существующей публикации без создания дубликатов.
        Если загрузка нового файла не удалась — исходный файл остаётся нетронутым.
        """
        if not data:
            raise ValidationError("Пустой файл для сохранения.")
        await self.ensure_loaded(bot)
        async with self._lock:
            rec = self._resolve_record_unlocked(code)
            if rec is None:
                raise StorageError("Альбом не найден.")
            if rec.owner_id != user_id:
                raise PermissionDeniedError("Можно редактировать только собственные публикации.")
            if media_index < 0 or media_index >= len(rec.items):
                raise ValidationError("Некорректный индекс медиафайла.")
            old_item = rec.items[media_index]

        # Загружаем новый файл в канал ДО изменения записи (при ошибке исходник не пострадает)
        safe_name = (filename or "edited.png").strip() or "edited.png"
        low_mime = (mime_type or "").lower()
        is_video = low_mime.startswith("video/") or safe_name.lower().endswith((".mp4", ".webm", ".mov", ".m4v", ".mkv"))
        is_audio = low_mime.startswith("audio/") or safe_name.lower().endswith((".mp3", ".ogg", ".wav", ".m4a"))
        media_type: Literal["photo", "video", "audio"] = "video" if is_video else ("audio" if is_audio else "photo")

        inp = BufferedInputFile(data, filename=safe_name)
        new_thumb_id = ""
        if is_video and thumb_bytes:
            try:
                th_sent = await bot.send_photo(
                    chat_id=self.channel_id,
                    photo=BufferedInputFile(thumb_bytes, filename="thumb.jpg"),
                )
                if th_sent.photo:
                    new_thumb_id = th_sent.photo[-1].file_id
            except Exception:
                new_thumb_id = ""

        sent = await bot.send_document(
            chat_id=self.channel_id,
            document=inp,
            caption=f"#edit {code}[{media_index}]",
        )
        doc = getattr(sent, "document", None)
        vid = getattr(sent, "video", None)
        ph = getattr(sent, "photo", None)
        if doc is not None:
            new_file_id = doc.file_id
            new_mime = doc.mime_type or low_mime or ("video/mp4" if is_video else "image/png")
            new_size = int(doc.file_size or len(data))
        elif vid is not None:
            new_file_id = vid.file_id
            new_mime = vid.mime_type or low_mime or "video/mp4"
            new_size = int(vid.file_size or len(data))
            width = width or int(getattr(vid, "width", 0) or 0)
            height = height or int(getattr(vid, "height", 0) or 0)
            duration_sec = duration_sec or float(getattr(vid, "duration", 0) or 0)
        elif ph:
            new_file_id = ph[-1].file_id
            new_mime = low_mime or "image/jpeg"
            new_size = int(getattr(ph[-1], "file_size", 0) or len(data))
            width = width or int(getattr(ph[-1], "width", 0) or 0)
            height = height or int(getattr(ph[-1], "height", 0) or 0)
        else:
            raise StorageError("Не удалось сохранить отредактированный файл в хранилище.")

        if not new_thumb_id:
            new_thumb_id = _extract_sent_thumb_id(sent)

        new_item = MediaItem(
            file_id=new_file_id,
            media_type=media_type,
            msg_id=int(getattr(sent, "message_id", 0) or 0),
            filename=safe_name,
            mime_type=new_mime,
            file_size=new_size,
            thumb_file_id=new_thumb_id,
            width=int(width or old_item.width or 0),
            height=int(height or old_item.height or 0),
            duration_sec=float(duration_sec or old_item.duration_sec or 0.0),
        )

        async with self._lock:
            rec = self._resolve_record_unlocked(code)
            if rec is None or media_index >= len(rec.items):
                raise StorageError("Альбом был удалён во время сохранения.")
            prev = rec.items[media_index]
            old_mid = prev.msg_id or (rec.msg_ids[media_index] if media_index < len(rec.msg_ids) else 0)
            rec.items[media_index] = new_item
            if media_index < len(rec.msg_ids) and new_item.msg_id:
                rec.msg_ids[media_index] = new_item.msg_id
            elif new_item.msg_id:
                rec.msg_ids.append(new_item.msg_id)
            if old_mid and old_mid != new_item.msg_id:
                try:
                    await bot.delete_message(chat_id=self.channel_id, message_id=old_mid)
                except Exception:
                    pass
            await self._persist_index_unlocked(bot)
            return rec

    async def delete_photo_from_publication(
        self, bot: Bot, user_id: int, code: str, photo_index: int
    ) -> tuple[bool, PublicationRecord | None]:
        await self.ensure_loaded(bot)
        async with self._lock:
            rec = self._resolve_record_unlocked(code)
            if rec is None:
                raise StorageError("Альбом не найден.")
            if rec.owner_id != user_id:
                raise PermissionDeniedError("Нельзя удалять чужие фотографии.")
            if photo_index < 0 or photo_index >= len(rec.items):
                raise ValidationError("Некорректный индекс фотографии.")

            deleted_msg_ids: list[int] = []
            if len(rec.items) == 1:
                deleted_msg_ids = list(rec.msg_ids)
                if rec.cover_item and rec.cover_item.msg_id:
                    deleted_msg_ids.append(rec.cover_item.msg_id)
                real_code = rec.code
                self._users[str(user_id)] = [r for r in self._users.get(str(user_id), []) if r.code != real_code]
                self._by_code.pop(real_code, None)
                snap_data, snap_seq = self._prepare_persist_snapshot_unlocked()
                deleted_whole = True
                result_rec = None
            else:
                removed = rec.items.pop(photo_index)
                target_mid = removed.msg_id or (rec.msg_ids[photo_index] if photo_index < len(rec.msg_ids) else 0)
                if target_mid:
                    deleted_msg_ids = [target_mid]
                    rec.msg_ids = [m for m in rec.msg_ids if m != target_mid]
                rec.count = len(rec.items)
                rec.kind = "album" if rec.count > 1 else "photo"
                if rec.cover_index >= rec.count:
                    rec.cover_index = 0
                snap_data, snap_seq = self._prepare_persist_snapshot_unlocked()
                deleted_whole = False
                result_rec = rec

        await self._flush_index_safe(bot, snap_data, snap_seq, timeout=12.0)
        if deleted_msg_ids:
            try:
                if len(deleted_msg_ids) == 1:
                    await bot.delete_message(chat_id=self.channel_id, message_id=deleted_msg_ids[0])
                else:
                    await bot.delete_messages(chat_id=self.channel_id, message_ids=deleted_msg_ids)
            except Exception:
                pass
        return deleted_whole, result_rec

    async def move_photo_between_publications(
        self,
        bot: Bot,
        user_id: int,
        source_code: str,
        photo_index: int,
        target_code: str,
    ) -> tuple[bool, PublicationRecord | None, PublicationRecord]:
        """Перемещает фото/видео из одного альбома пользователя в другой без дублирования сообщений в Telegram."""
        if source_code == target_code:
            raise ValidationError("Выберите другой альбом для перемещения.")
        await self.ensure_loaded(bot)
        async with self._lock:
            src = self._resolve_record_unlocked(source_code)
            dst = self._resolve_record_unlocked(target_code)
            if src is None or dst is None:
                raise StorageError("Альбом не найден.")
            if src.owner_id != user_id or dst.owner_id != user_id:
                raise PermissionDeniedError("Можно перемещать фотографии только между своими альбомами.")
            if photo_index < 0 or photo_index >= len(src.items):
                raise ValidationError("Некорректный индекс фотографии.")

            moved_item = src.items.pop(photo_index)
            moved_mid = moved_item.msg_id or (src.msg_ids[photo_index] if photo_index < len(src.msg_ids) else 0)
            if moved_mid and moved_mid in src.msg_ids:
                src.msg_ids.remove(moved_mid)

            dst.items.append(moved_item)
            if moved_mid and moved_mid not in dst.msg_ids:
                dst.msg_ids.append(moved_mid)
            dst.count = len(dst.items)
            dst.kind = "album" if dst.count > 1 else "photo"

            source_deleted = False
            if not src.items:
                self._users[str(user_id)] = [r for r in self._users.get(str(user_id), []) if r.code != source_code]
                self._by_code.pop(source_code, None)
                source_deleted = True
                src_out: PublicationRecord | None = None
            else:
                src.count = len(src.items)
                src.kind = "album" if src.count > 1 else "photo"
                if src.cover_index >= src.count:
                    src.cover_index = 0
                src_out = src

            await self._persist_index_unlocked(bot)
            return source_deleted, src_out, dst

    async def delete_user_publication(self, bot: Bot, user_id: int, code: str) -> bool:
        await self.ensure_loaded(bot)
        async with self._lock:
            rec = self._resolve_record_unlocked(code)
            if rec is None:
                return False
            if rec.owner_id != user_id:
                raise PermissionDeniedError("Вы можете удалять только свои публикации.")

            all_mids = list(rec.msg_ids)
            if rec.cover_item and rec.cover_item.msg_id:
                all_mids.append(rec.cover_item.msg_id)
            try:
                if len(all_mids) == 1:
                    await bot.delete_message(chat_id=self.channel_id, message_id=all_mids[0])
                elif all_mids:
                    await bot.delete_messages(chat_id=self.channel_id, message_ids=all_mids)
            except TelegramBadRequest:
                pass

            self._users[str(user_id)] = [r for r in self._users.get(str(user_id), []) if r.code != code]
            self._by_code.pop(code, None)
            await self._persist_index_unlocked(bot)
            return True

    async def toggle_reaction(
        self, bot: Bot, user_id: int, code: str, emoji: str, *, actor_name: str = "Пользователь"
    ) -> tuple[dict[str, int], str, int | None, str]:
        """Ставит/снимает лайк или дизлайк. Возвращает (counts, my_reaction, notify_owner_id, album_title)."""
        if emoji not in ALLOWED_REACTIONS:
            raise ValidationError("Доступны только лайк и дизлайк.")

        await self.ensure_loaded(bot)
        async with self._lock:
            rec = self._resolve_record_unlocked(code)
            if rec is None:
                raise StorageError("Альбом не найден.")

            uid_key = str(user_id)
            notify_owner: int | None = None
            if rec.reactions.get(uid_key) == emoji:
                rec.reactions.pop(uid_key, None)
                my_reaction = ""
            else:
                rec.reactions[uid_key] = emoji
                my_reaction = emoji
                kind: Literal["like", "dislike"] = "like" if emoji == "👍" else "dislike"
                action_text = "поставил(а) лайк" if emoji == "👍" else "поставил(а) дизлайк"
                notif = self._push_notification_unlocked(
                    recipient_id=rec.owner_id,
                    actor_id=user_id,
                    kind=kind,
                    actor_name=actor_name,
                    album_code=rec.code,
                    album_title=rec.effective_title(),
                    text=f"{actor_name} {action_text} вашему альбому «{rec.effective_title()}»",
                )
                if notif:
                    notify_owner = rec.owner_id

            prof = self._profiles.get(uid_key)
            if prof is None:
                prof = UserProfile(id=user_id, display_name=actor_name or "Пользователь")
                self._profiles[uid_key] = prof
            if my_reaction == "👍":
                prof.liked_at[code] = datetime.now(timezone.utc).isoformat()
            else:
                prof.liked_at.pop(code, None)

            ip = self._interests.setdefault(str(user_id), UserInterestProfile())
            if my_reaction == '👍':
                ip.record_signal('like', tags=rec.hashtags, game=rec.game, author_id=rec.owner_id, album_code=rec.code)
            elif my_reaction == '👎':
                ip.record_signal('dislike', tags=rec.hashtags, game=rec.game, author_id=rec.owner_id, album_code=rec.code)
            result = (rec.reaction_counts(), my_reaction, notify_owner, rec.effective_title())
            # Реакции должны отвечать без ожидания сетевого редактирования Telegram-индекса.
            # Снимок сразу попадает в локальный durable cache, а синхронизация с Telegram
            # выполняется coalesced-фоновым flush после освобождения общей блокировки.
            data, seq = self._prepare_persist_snapshot_unlocked()
            self._write_local_index_cache(data)

        self._schedule_background_flush(bot)
        return result

    async def record_view(
        self, bot: Bot, code: str, viewer_key: str, *, source: str = "feed", viewer_id: int | None = None
    ) -> tuple[int, bool]:
        """Учитывает просмотр публикации (1 раз за окно анти-накрутки) + источник и временную метку тренда."""
        await self.ensure_loaded(bot)
        clean_key = (viewer_key or "anon").strip()[:80] or "anon"
        valid_sources = {"recommendations", "search", "profile", "direct", "feed"}
        clean_src = source if source in valid_sources else "feed"
        now = time.monotonic()
        unix_now = int(time.time())
        async with self._lock:
            rec = self._resolve_record_unlocked(code)
            if rec is None:
                raise StorageError("Альбом не найден.")
            cd_key = (clean_key, code)
            last_ts = self._view_cooldown.get(cd_key, 0.0)
            if last_ts and (now - last_ts) < VIEW_COOLDOWN_SECONDS:
                return int(rec.views), False
            self._view_cooldown[cd_key] = now
            if len(self._view_cooldown) > 4000:
                cutoff = now - VIEW_COOLDOWN_SECONDS
                self._view_cooldown = {k: v for k, v in self._view_cooldown.items() if v >= cutoff}
            rec.views = int(rec.views) + 1
            rec.view_sources[clean_src] = int(rec.view_sources.get(clean_src, 0)) + 1
            rec.view_events.append(unix_now)
            if len(rec.view_events) > 200:
                rec.view_events = rec.view_events[-200:]
            if viewer_id is not None and viewer_id > 0:
                prof = self._interests.setdefault(str(viewer_id), UserInterestProfile())
                prof.seen_at[code] = float(unix_now)
            snap_data, snap_seq = self._prepare_persist_snapshot_unlocked()
            views_now = int(rec.views)
        await self._flush_index_bytes(bot, snap_data, snap_seq)
        return views_now, True

    async def record_download(
        self, bot: Bot, code: str, viewer_key: str, *, viewer_id: int | None = None
    ) -> tuple[int, bool]:
        """Учитывает реальное скачивание оригинала публикации (с защитой от повторных кликов за 60с)."""
        await self.ensure_loaded(bot)
        clean_key = (viewer_key or "anon").strip()[:80] or "anon"
        now = time.monotonic()
        cooldown = 60.0
        async with self._lock:
            rec = self._resolve_record_unlocked(code)
            if rec is None:
                raise StorageError("Альбом не найден.")
            cd_key = (clean_key, code)
            last_ts = self._download_cooldown.get(cd_key, 0.0)
            if last_ts and (now - last_ts) < cooldown:
                return int(rec.downloads), False
            self._download_cooldown[cd_key] = now
            if len(self._download_cooldown) > 4000:
                cutoff = now - cooldown
                self._download_cooldown = {k: v for k, v in self._download_cooldown.items() if v >= cutoff}
            rec.downloads = int(rec.downloads) + 1
            if viewer_id is not None and viewer_id > 0:
                ip = self._interests.setdefault(str(viewer_id), UserInterestProfile())
                ip.record_signal("download", tags=rec.hashtags, game=rec.game, author_id=rec.owner_id, album_code=rec.code)
            await self._persist_index_unlocked(bot)
            return int(rec.downloads), True

    async def record_share(
        self, bot: Bot, code: str, viewer_key: str, *, viewer_id: int | None = None
    ) -> tuple[int, bool]:
        """Учитывает нажатие «Поделиться» и получение ссылки (с защитой от накрутки за 60с)."""
        await self.ensure_loaded(bot)
        clean_key = (viewer_key or "anon").strip()[:80] or "anon"
        now = time.monotonic()
        cooldown = 60.0
        async with self._lock:
            rec = self._resolve_record_unlocked(code)
            if rec is None:
                raise StorageError("Альбом не найден.")
            repost_added = False
            if viewer_id is not None and viewer_id > 0:
                uid_s = str(viewer_id)
                prof = self._profiles.get(uid_s)
                if prof is None:
                    prof = UserProfile(id=viewer_id, display_name="Пользователь")
                    self._profiles[uid_s] = prof
                if code not in prof.reposted_at:
                    repost_added = True
                prof.reposted_at[code] = datetime.now(timezone.utc).isoformat()
            cd_key = (clean_key, code)
            last_ts = self._share_cooldown.get(cd_key, 0.0)
            if last_ts and (now - last_ts) < cooldown:
                if repost_added:
                    await self._persist_index_unlocked(bot)
                return int(rec.shares), False
            self._share_cooldown[cd_key] = now
            if len(self._share_cooldown) > 4000:
                cutoff = now - cooldown
                self._share_cooldown = {k: v for k, v in self._share_cooldown.items() if v >= cutoff}
            rec.shares = int(rec.shares) + 1
            if viewer_id is not None and viewer_id > 0:
                ip = self._interests.setdefault(str(viewer_id), UserInterestProfile())
                ip.record_signal("share", tags=rec.hashtags, game=rec.game, author_id=rec.owner_id, album_code=rec.code)
            await self._persist_index_unlocked(bot)
            return int(rec.shares), True

    async def toggle_save(
        self, bot: Bot, user_id: int, code: str, *, actor_name: str = "Пользователь"
    ) -> tuple[int, bool, int | None, str]:
        """Сохраняет/убирает альбом из закладок. Возвращает (saves_count, is_saved, notify_owner_id, title)."""
        await self.ensure_loaded(bot)
        async with self._lock:
            rec = self._resolve_record_unlocked(code)
            if rec is None:
                raise StorageError("Альбом не найден.")

            notify_owner: int | None = None
            prof = self._profiles.get(str(user_id))
            if prof is None:
                prof = UserProfile(id=user_id, display_name=actor_name or "Пользователь")
                self._profiles[str(user_id)] = prof
            if user_id in rec.saves:
                rec.saves = [u for u in rec.saves if u != user_id]
                prof.saved_at.pop(code, None)
                is_saved = False
            else:
                if user_id not in rec.saves:
                    rec.saves.append(user_id)
                prof.saved_at[code] = datetime.now(timezone.utc).isoformat()
                is_saved = True
                notif = self._push_notification_unlocked(
                    recipient_id=rec.owner_id,
                    actor_id=user_id,
                    kind="save",
                    actor_name=actor_name,
                    album_code=rec.code,
                    album_title=rec.effective_title(),
                    text=f"{actor_name} сохранил(а) ваш альбом «{rec.effective_title()}»",
                )
                if notif:
                    notify_owner = rec.owner_id

            if is_saved:
                ip = self._interests.setdefault(str(user_id), UserInterestProfile())
                ip.record_signal('save', tags=rec.hashtags, game=rec.game, author_id=rec.owner_id, album_code=rec.code)
            await self._persist_index_unlocked(bot)
            return len(rec.saves), is_saved, notify_owner, rec.effective_title()

    async def add_comment(
        self,
        bot: Bot,
        profile: UserProfile,
        code: str,
        text: str,
        *,
        reply_to_id: str = "",
        is_anonymous: bool = False,
        attachments: list[MediaItem] | None = None,
    ) -> tuple[CommentRecord, int | None, str]:
        cleaned = text.strip()
        if not cleaned and not attachments:
            raise ValidationError("Добавьте текст или вложение к комментарию.")
        if len(cleaned) > 500:
            raise ValidationError("Комментарий слишком длинный (максимум 500 символов).")

        now = time.monotonic()
        if now - self._last_comment_at.get(profile.id, 0.0) < COMMENT_COOLDOWN_SECONDS:
            raise ValidationError("Подождите пару секунд перед следующим комментарием.")

        await self.ensure_loaded(bot)
        async with self._lock:
            rec = self._resolve_record_unlocked(code)
            if rec is None:
                raise StorageError("Альбом не найден.")

            reply_author = ""
            valid_reply_id = ""
            reply_user_id = 0
            if reply_to_id:
                for existing in rec.comments:
                    if existing.id == reply_to_id:
                        valid_reply_id = existing.id
                        reply_author = "Анонимно" if existing.is_anonymous else existing.author_name
                        reply_user_id = existing.user_id
                        break

            author_display_name = "Анонимно" if is_anonymous else profile.effective_display_name()
            comment = CommentRecord(
                id=secrets.token_hex(6),
                user_id=profile.id,
                author_name=author_display_name,
                author_photo_url="" if is_anonymous else profile.effective_avatar_url(),
                text=cleaned,
                created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                reply_to_id=valid_reply_id,
                reply_to_author=reply_author,
                is_anonymous=is_anonymous,
                attachments=list(attachments or [])[:5],
            )
            rec.comments.append(comment)
            self._profiles[str(profile.id)] = profile
            self._last_comment_at[profile.id] = now

            notify_target: int | None = None
            snippet = cleaned[:80] + ("…" if len(cleaned) > 80 else "") if cleaned else "отправил(а) вложение"
            if reply_user_id and reply_user_id != profile.id:
                notif = self._push_notification_unlocked(
                    recipient_id=reply_user_id,
                    actor_id=profile.id,
                    kind="reply",
                    actor_name=author_display_name,
                    album_code=rec.code,
                    album_title=rec.effective_title(),
                    text=f"{author_display_name} ответил(а) вам в «{rec.effective_title()}»: {snippet}",
                )
                if notif:
                    notify_target = reply_user_id
            elif rec.owner_id != profile.id:
                notif = self._push_notification_unlocked(
                    recipient_id=rec.owner_id,
                    actor_id=profile.id,
                    kind="comment",
                    actor_name=author_display_name,
                    album_code=rec.code,
                    album_title=rec.effective_title(),
                    text=f"{author_display_name} прокомментировал(а) «{rec.effective_title()}»: {snippet}",
                )
                if notif:
                    notify_target = rec.owner_id

            await self._persist_index_unlocked(bot)
            return comment, notify_target, rec.effective_title()

    async def delete_comment(self, bot: Bot, user_id: int, code: str, comment_id: str) -> bool:
        await self.ensure_loaded(bot)
        async with self._lock:
            rec = self._resolve_record_unlocked(code)
            if rec is None:
                raise StorageError("Альбом не найден.")
            target = next((c for c in rec.comments if c.id == comment_id), None)
            if target is None:
                return False
            if target.user_id != user_id and rec.owner_id != user_id:
                raise PermissionDeniedError("Вы можете удалять только собственные комментарии.")
            rec.comments = [c for c in rec.comments if c.id != comment_id]
            await self._persist_index_unlocked(bot)
            return True

    async def toggle_comment_reaction(
        self, bot: Bot, user_id: int, code: str, comment_id: str, emoji: str, *, actor_name: str = "Пользователь"
    ) -> tuple[dict[str, int], str, int | None, str]:
        if emoji not in ALLOWED_REACTIONS:
            raise ValidationError("Доступны только лайк и дизлайк.")

        await self.ensure_loaded(bot)
        async with self._lock:
            rec = self._resolve_record_unlocked(code)
            if rec is None:
                raise StorageError("Альбом не найден.")
            target = next((c for c in rec.comments if c.id == comment_id), None)
            if target is None:
                raise StorageError("Комментарий не найден.")

            uid_key = str(user_id)
            notify_target: int | None = None
            if target.reactions.get(uid_key) == emoji:
                target.reactions.pop(uid_key, None)
                my_reaction = ""
            else:
                target.reactions[uid_key] = emoji
                my_reaction = emoji
                kind: Literal["like", "dislike"] = "like" if emoji == "👍" else "dislike"
                act = "лайкнул(а)" if emoji == "👍" else "дизлайкнул(а)"
                notif = self._push_notification_unlocked(
                    recipient_id=target.user_id,
                    actor_id=user_id,
                    kind=kind,
                    actor_name=actor_name,
                    album_code=rec.code,
                    album_title=rec.effective_title(),
                    text=f"{actor_name} {act} ваш комментарий в «{rec.effective_title()}»",
                )
                if notif:
                    notify_target = target.user_id

            result = (target.reaction_counts(), my_reaction, notify_target, rec.effective_title())
            data, seq = self._prepare_persist_snapshot_unlocked()
            self._write_local_index_cache(data)

        self._schedule_background_flush(bot)
        return result

    async def copy_publication_to_chat(
        self, bot: Bot, target_chat_id: int, message_ids: tuple[int, ...] | list[int], reply_markup: Any = None
    ) -> bool:
        ids = list(message_ids)
        try:
            if len(ids) == 1:
                await bot.copy_message(
                    chat_id=target_chat_id, from_chat_id=self.channel_id, message_id=ids[0], reply_markup=reply_markup
                )
            else:
                await bot.copy_messages(chat_id=target_chat_id, from_chat_id=self.channel_id, message_ids=ids)
            return True
        except TelegramBadRequest:
            return False

    def _eligible_public_records_unlocked(self, viewer_id: int | None = None) -> list[PublicationRecord]:
        hidden_set = set(self._hidden_posts.get(str(viewer_id), [])) if viewer_id else set()
        viewer_prof = self._profiles.get(str(viewer_id)) if viewer_id else None
        muted_set = set(viewer_prof.muted_authors) if viewer_prof else set()
        allow_nsfw = self._viewer_allows_nsfw_unlocked(viewer_id)
        out: list[PublicationRecord] = []
        for r in self._by_code.values():
            if (
                r.visibility != "public"
                or r.moderated_hidden
                or r.owner_id in self._blocked_authors
                or r.owner_id in muted_set
                or r.code in hidden_set
                or not r.items
            ):
                continue
            if not r.is_visible_for_viewer(viewer_allow_nsfw=allow_nsfw, viewer_id=viewer_id):
                continue
            out.append(r)
        return out

    async def list_recommended_feed(
        self,
        bot: Bot,
        *,
        tab: str = "for_you",
        window: str = "24h",
        tag: str = "",
        game: str = "",
        author_id: int | None = None,
        query: str = "",
        viewer_id: int | None = None,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[list[PublicationRecord], int, bool]:
        await self.ensure_loaded(bot)
        safe_offset = max(0, int(offset))
        safe_limit = max(1, min(int(limit), 60))
        norm_tag = normalize_tag(tag) if tag else ""
        norm_game = normalize_game(game) if game else ""
        q = _norm_search_text(query)

        async with self._lock:
            records = self._eligible_public_records_unlocked(viewer_id)
            if norm_tag:
                allowed_codes = self._tag_index.get(norm_tag, set())
                records = [r for r in records if r.code in allowed_codes]
            if norm_game:
                allowed_game_codes = self._game_index.get(norm_game, set())
                records = [r for r in records if r.code in allowed_game_codes]
            if author_id is not None and author_id > 0:
                records = [r for r in records if r.owner_id == author_id]
            if q:
                q_tag = normalize_tag(q)
                q_clean = q.lstrip("@")
                def _matches_author_prof(rec_obj: PublicationRecord) -> bool:
                    ap = self._profiles.get(str(rec_obj.owner_id))
                    if ap is None:
                        return False
                    for fld in (
                        ap.effective_display_name(),
                        ap.custom_display_name,
                        ap.display_name,
                        ap.effective_username().lstrip("@"),
                        ap.custom_username.lstrip("@"),
                        ap.username.lstrip("@"),
                    ):
                        if fld and q_clean in _norm_search_text(fld):
                            return True
                    return False

                records = [
                    r for r in records
                    if q in (r.title or "").lower()
                    or q in (r.description or "").lower()
                    or q in (r.game or "").lower()
                    or q in (r.author_name or "").lower()
                    or _matches_author_prof(r)
                    or (q_tag and q_tag in r.hashtags)
                ]
            followed = set(self._following.get(str(viewer_id), [])) if viewer_id else set()
            interest_prof = self._interests.get(str(viewer_id)) if viewer_id else None

        if tab == "following":
            records = [r for r in records if r.owner_id in followed]
            records.sort(key=lambda r: r.created_at, reverse=True)
            ordered = records
        elif tab == "fresh":
            records.sort(key=lambda r: r.created_at, reverse=True)
            ordered = records
        elif tab == "trending":
            scored = [(r, score_trending(r, window=window)) for r in records]
            scored.sort(key=lambda pair: (pair[1], pair[0].created_at), reverse=True)
            ordered = diversify_feed(scored)
        else:
            scored = [(r, score_for_you(r, interest_prof, followed_authors=followed, viewer_id=viewer_id)) for r in records]
            scored.sort(key=lambda pair: (pair[1], pair[0].created_at), reverse=True)
            ordered = diversify_feed(scored)

        total = len(ordered)
        page = ordered[safe_offset : safe_offset + safe_limit]
        return page, total, (safe_offset + safe_limit) < total

    async def get_similar_publications(self, bot: Bot, code: str, *, viewer_id: int | None = None, limit: int = 8) -> list[PublicationRecord]:
        await self.ensure_loaded(bot)
        src = self._resolve_record_unlocked(code)
        if src is None:
            return []
        candidates = self._eligible_public_records_unlocked(viewer_id)
        scored = [(c, score_similar(src, c)) for c in candidates if c.code != code]
        scored = [pair for pair in scored if pair[1] > 0.2]
        scored.sort(key=lambda pair: pair[1], reverse=True)
        return [r for r, _ in scored[:limit]]

    async def get_hashtags_info(self, bot: Bot, *, tag: str = "", prefix: str = "", limit: int = 16) -> dict[str, Any]:
        await self.ensure_loaded(bot)
        async with self._lock:
            records = self._eligible_public_records_unlocked(None)
        return {
            "popular": compute_popular_hashtags(records, limit=limit),
            "related": compute_related_hashtags(records, tag, limit=10) if tag else [],
            "suggestions": suggest_hashtags(records, prefix, limit=8),
        }

    async def toggle_follow(self, bot: Bot, user_id: int, author_id: int) -> tuple[bool, int]:
        if user_id == author_id:
            raise ValidationError("Нельзя подписаться на самого себя.")
        await self.ensure_loaded(bot)
        async with self._lock:
            flist = self._following.setdefault(str(user_id), [])
            if author_id in flist:
                flist.remove(author_id)
                is_following = False
            else:
                flist.append(author_id)
                is_following = True
                ip = self._interests.setdefault(str(user_id), UserInterestProfile())
                ip.record_signal("follow", author_id=author_id)
            followers_count = sum(1 for lst in self._following.values() if author_id in lst)
            await self._persist_index_unlocked(bot)
            return is_following, followers_count

    async def get_author_profile(
        self,
        bot: Bot,
        author_id: int,
        *,
        viewer_id: int | None = None,
        offset: int = 0,
        limit: int = 18,
    ) -> dict[str, Any]:
        await self.ensure_loaded(bot)
        async with self._lock:
            prof = self._profiles.get(str(author_id))
            is_self = bool(viewer_id and viewer_id == author_id)
            allow_nsfw = self._viewer_allows_nsfw_unlocked(viewer_id)
            pubs = [
                r for r in self._users.get(str(author_id), [])
                if (is_self or r.visibility == "public")
                and not r.moderated_hidden
                and r.items
                and r.is_visible_for_viewer(viewer_allow_nsfw=allow_nsfw, viewer_id=viewer_id)
            ]
            pubs.sort(key=lambda r: r.created_at, reverse=True)
            followers_count = sum(1 for lst in self._following.values() if author_id in lst)
            following_count = len(self._following.get(str(author_id), []))
            is_following = bool(viewer_id and author_id in self._following.get(str(viewer_id), []))
            total_views = sum(int(r.views) for r in pubs)
            total_likes = sum(r.reaction_counts().get("👍", 0) for r in pubs)
            if viewer_id and viewer_id != author_id:
                ip = self._interests.setdefault(str(viewer_id), UserInterestProfile())
                ip.record_signal("profile_open", author_id=author_id)
            hydrated_comments = [
                self._hydrate_profile_comment(c, viewer_id=viewer_id)
                for c in (prof.profile_comments if prof else [])
            ]
        pub_data = prof.to_public_dict() if prof else UserProfile(
            id=author_id,
            display_name=(pubs[0].author_name if pubs else f"Автор #{author_id}"),
        ).to_public_dict()
        safe_off = max(0, int(offset))
        safe_lim = max(1, min(60, int(limit)))
        page_pubs = pubs[safe_off : safe_off + safe_lim]
        return {
            **pub_data,
            "followers_count": followers_count,
            "following_count": following_count,
            "is_following": is_following,
            "posts_count": len(pubs),
            "total_views": total_views,
            "total_likes": total_likes,
            "posts": page_pubs,
            "next_offset": safe_off + len(page_pubs),
            "has_more": (safe_off + len(page_pubs)) < len(pubs),
            "profile_comments": hydrated_comments,
        }

    async def record_signal(
        self, bot: Bot, user_id: int, signal: str, *, album_code: str = "", tag: str = "", author_id: int | None = None, dwell_seconds: float = 0.0
    ) -> None:
        await self.ensure_loaded(bot)
        async with self._lock:
            rec = self._resolve_record_unlocked(album_code) if album_code else None
            tags = list(rec.hashtags) if rec else ([tag] if tag else [])
            game = rec.game if rec else ""
            target_author = rec.owner_id if rec else author_id
            if rec is not None:
                if signal == "open_album":
                    rec.clicks = int(rec.clicks) + 1
                elif signal == "share":
                    rec.shares = int(rec.shares) + 1
            ip = self._interests.setdefault(str(user_id), UserInterestProfile())
            ip.record_signal(signal, tags=tags, game=game, author_id=target_author, album_code=album_code, dwell_seconds=dwell_seconds)
            self._signal_dirty_count += 1
            need_flush = signal in {"share", "hide", "report", "follow"} or self._signal_dirty_count >= 5
            snap = None
            if need_flush:
                self._signal_dirty_count = 0
                snap = self._prepare_persist_snapshot_unlocked()
        if snap is not None:
            await self._flush_index_bytes(bot, snap[0], snap[1])

    async def unhide_publication(self, bot: Bot, user_id: int, code: str) -> bool:
        await self.ensure_loaded(bot)
        async with self._lock:
            hlist = self._hidden_posts.get(str(user_id), [])
            if code in hlist:
                self._hidden_posts[str(user_id)] = [c for c in hlist if c != code]
                await self._persist_index_unlocked(bot)
                return True
            return False

    async def toggle_mute_author(self, bot: Bot, user_id: int, author_id: int) -> bool:
        if int(user_id) == int(author_id):
            raise ValidationError("Нельзя заблокировать самого себя.")
        await self.ensure_loaded(bot)
        async with self._lock:
            prof = self._profiles.get(str(user_id))
            if prof is None:
                prof = UserProfile(id=user_id, display_name="Пользователь")
                self._profiles[str(user_id)] = prof
            aid = int(author_id)
            if aid in prof.muted_authors:
                prof.muted_authors = [x for x in prof.muted_authors if x != aid]
                is_blocked = False
            else:
                prof.muted_authors.append(aid)
                is_blocked = True
            await self._persist_index_unlocked(bot)
            return is_blocked

    async def get_user_blocks(self, bot: Bot, user_id: int) -> dict[str, Any]:
        await self.ensure_loaded(bot)
        async with self._lock:
            prof = self._profiles.get(str(user_id))
            muted_ids = list(prof.muted_authors) if prof else []
            blocked_authors = []
            for aid in muted_ids:
                ap = self._profiles.get(str(aid))
                blocked_authors.append({
                    "id": aid,
                    "display_name": ap.effective_display_name() if ap else f"Автор #{aid}",
                    "username": ap.effective_username() if ap else "",
                    "photo_url": ap.effective_avatar_url() if ap else "",
                })
            hidden_codes = list(self._hidden_posts.get(str(user_id), []))
            hidden_posts = []
            for code in hidden_codes:
                rec = self._resolve_record_unlocked(code)
                if rec is None:
                    continue
                hidden_posts.append({
                    "code": rec.code,
                    "title": rec.effective_title(),
                    "author_name": rec.author_name or "Автор",
                    "owner_id": rec.owner_id,
                    "count": len(rec.items),
                })
        return {"blocked_authors": blocked_authors, "hidden_posts": hidden_posts}

    async def hide_publication(self, bot: Bot, user_id: int, code: str) -> bool:
        await self.ensure_loaded(bot)
        async with self._lock:
            rec = self._resolve_record_unlocked(code)
            hlist = self._hidden_posts.setdefault(str(user_id), [])
            if code not in hlist:
                hlist.append(code)
            if rec is not None:
                ip = self._interests.setdefault(str(user_id), UserInterestProfile())
                ip.record_signal("hide", tags=rec.hashtags, game=rec.game, author_id=rec.owner_id, album_code=code)
            await self._persist_index_unlocked(bot)
            return True

    async def report_publication(
        self, bot: Bot, user_id: int, code: str, reason: str = "", *, reporter_name: str = ""
    ) -> dict[str, Any]:
        """Сохраняет жалобу для администратора и скрывает пост только в ленте отправителя (без автобана!)."""
        await self.ensure_loaded(bot)
        clean_reason = (reason or "Жалоба пользователя").strip()[:200]
        now_iso = datetime.now(timezone.utc).isoformat(timespec="seconds")
        async with self._lock:
            rec = self._resolve_record_unlocked(code)
            if rec is None:
                raise StorageError("Альбом не найден.")
            rep_entry = {
                "id": secrets.token_hex(6),
                "album_code": rec.code,
                "album_title": rec.effective_title(),
                "author_id": rec.owner_id,
                "author_name": rec.author_name or f"ID {rec.owner_id}",
                "reporter_id": user_id,
                "reporter_name": reporter_name or f"ID {user_id}",
                "reason": clean_reason,
                "created_at": now_iso,
            }
            # Не допускаем дублирования жалоб от одного пользователя на один и тот же пост
            already = any(r.get("album_code") == rec.code and int(r.get("reporter_id", 0)) == user_id for r in self._admin_reports)
            if not already:
                self._admin_reports.insert(0, rep_entry)
                self._admin_reports = self._admin_reports[:200]
            # Скрываем ТОЛЬКО из личной ленты отправителя — никогда не баним и не скрываем пост у других автоматически!
            hlist = self._hidden_posts.setdefault(str(user_id), [])
            if code not in hlist:
                hlist.append(code)
            ip = self._interests.setdefault(str(user_id), UserInterestProfile())
            ip.record_signal("report", tags=rec.hashtags, game=rec.game, author_id=rec.owner_id, album_code=code)
            await self._persist_index_unlocked(bot)
            return rep_entry

    async def is_user_blocked(self, bot: Bot, user_id: int) -> bool:
        await self.ensure_loaded(bot)
        async with self._lock:
            return int(user_id) in self._blocked_authors

    async def get_admin_overview(self, bot: Bot) -> dict[str, Any]:
        await self.ensure_loaded(bot)
        async with self._lock:
            reports = list(self._admin_reports)
            blocked = []
            for uid in sorted(self._blocked_authors):
                prof = self._profiles.get(str(uid))
                blocked.append({
                    "id": uid,
                    "display_name": prof.display_name if prof else f"Пользователь #{uid}",
                    "username": prof.username if prof else "",
                })
        return {"reports": reports, "blocked_users": blocked}

    async def dismiss_report(self, bot: Bot, report_id: str) -> bool:
        await self.ensure_loaded(bot)
        async with self._lock:
            before = len(self._admin_reports)
            self._admin_reports = [r for r in self._admin_reports if r.get("id") != report_id]
            changed = len(self._admin_reports) != before
            if changed:
                await self._persist_index_unlocked(bot)
            return changed

    async def admin_block_user(self, bot: Bot, target_user_id: int) -> bool:
        await self.ensure_loaded(bot)
        async with self._lock:
            self._blocked_authors.add(int(target_user_id))
            self._admin_reports = [r for r in self._admin_reports if int(r.get("author_id", 0)) != int(target_user_id)]
            await self._persist_index_unlocked(bot)
            return True

    async def admin_unblock_user(self, bot: Bot, target_user_id: int) -> bool:
        await self.ensure_loaded(bot)
        async with self._lock:
            self._blocked_authors.discard(int(target_user_id))
            await self._persist_index_unlocked(bot)
            return True

    async def admin_delete_publication(self, bot: Bot, code: str) -> bool:
        await self.ensure_loaded(bot)
        async with self._lock:
            rec = self._by_code.pop(code, None)
            if rec is None:
                self._admin_reports = [r for r in self._admin_reports if r.get("album_code") != code]
                await self._persist_index_unlocked(bot)
                return False
            self._users[str(rec.owner_id)] = [r for r in self._users.get(str(rec.owner_id), []) if r.code != code]
            self._admin_reports = [r for r in self._admin_reports if r.get("album_code") != code]
            await self._persist_index_unlocked(bot)
            return True

    async def get_author_analytics(self, bot: Bot, user_id: int) -> dict[str, Any]:
        await self.ensure_loaded(bot)
        async with self._lock:
            pubs = list(self._users.get(str(user_id), []))
            followers_count = sum(1 for lst in self._following.values() if user_id in lst)
        total_views = total_likes = total_saves = total_comments = total_clicks = total_shares = 0
        sources: dict[str, int] = {"recommendations": 0, "search": 0, "profile": 0, "direct": 0, "feed": 0}
        tag_counts: dict[str, int] = {}
        posts_stats: list[dict[str, Any]] = []
        for r in pubs:
            likes = r.reaction_counts().get("👍", 0)
            saves = len(r.saves)
            comments = len(r.comments)
            views = int(r.views)
            clicks = int(r.clicks)
            shares = int(r.shares)
            total_views += views; total_likes += likes; total_saves += saves
            total_comments += comments; total_clicks += clicks; total_shares += shares
            for sk, sv in r.view_sources.items():
                if sk in sources:
                    sources[sk] += int(sv)
            for t in r.hashtags:
                tag_counts[t] = tag_counts.get(t, 0) + max(1, views)
            posts_stats.append({"code": r.code, "title": r.effective_title(), "views": views, "likes": likes, "saves": saves, "clicks": clicks, "shares": shares, "comments": comments, "hashtags": list(r.hashtags), "view_sources": dict(r.view_sources)})
        top_tags = [{"tag": t, "weight": w} for t, w in sorted(tag_counts.items(), key=lambda kv: kv[1], reverse=True)[:10]]
        posts_stats.sort(key=lambda p: p["views"], reverse=True)
        return {
            "followers_count": followers_count,
            "posts_count": len(pubs),
            "total_views": total_views,
            "total_likes": total_likes,
            "total_saves": total_saves,
            "total_comments": total_comments,
            "total_clicks": total_clicks,
            "total_shares": total_shares,
            "view_sources": sources,
            "top_hashtags": top_tags,
            "posts": posts_stats[:20],
        }

    async def update_media_processing_state(
        self,
        bot: Bot,
        code: str,
        media_idx: int,
        *,
        status: str,
        message: str = "",
        meta: dict[str, Any] | None = None,
        subtitles_add: list[dict[str, Any]] | None = None,
    ) -> MediaItem | None:
        await self.ensure_loaded(bot)
        async with self._lock:
            rec = self._resolve_record_unlocked(code)
            if rec is None or media_idx < 0 or media_idx >= len(rec.items):
                return None
            item = rec.items[media_idx]
            item.processing_status = status
            item.processing_message = message
            if meta:
                if int(meta.get("width") or 0) > 0:
                    item.width = int(meta["width"])
                if int(meta.get("height") or 0) > 0:
                    item.height = int(meta["height"])
                if float(meta.get("duration_sec") or 0.0) > 0:
                    item.duration_sec = float(meta["duration_sec"])
                if float(meta.get("fps") or 0.0) > 0:
                    item.fps = float(meta["fps"])
                if meta.get("codec"):
                    item.codec = str(meta["codec"])
                if "has_audio" in meta:
                    item.has_audio = bool(meta["has_audio"])
                if meta.get("orientation"):
                    item.orientation = str(meta["orientation"])
            if subtitles_add:
                existing_ids = {str(s.get("id", "")) for s in item.subtitles}
                for tr in subtitles_add:
                    tid = str(tr.get("id", ""))
                    if tid and tr.get("vtt_text") and tid not in existing_ids:
                        item.subtitles.append(tr)
                        existing_ids.add(tid)
            await self._persist_index_unlocked(bot)
            return item

    async def list_pending_processing_items(self, bot: Bot) -> list[tuple[str, int, str]]:
        await self.ensure_loaded(bot)
        pending: list[tuple[str, int, str]] = []
        async with self._lock:
            for rec in self._by_code.values():
                for idx, it in enumerate(rec.items):
                    if it.media_type == "video" and it.processing_status in {"uploaded", "queued", "processing", "analyzing", "subtitles", "subtitles_ready", "translating"}:
                        pending.append((rec.code, idx, it.file_unique_id or it.file_id))
        return pending

    async def list_videos_needing_subtitles(self, bot: Bot, *, limit: int = 30) -> list[tuple[str, int, str]]:
        """Возвращает видео без сохранённых субтитров (и не помеченные как no_speech) для фоновой подготовки."""
        await self.ensure_loaded(bot)
        result: list[tuple[str, int, str]] = []
        async with self._lock:
            pubs = sorted(self._by_code.values(), key=lambda r: r.created_at, reverse=True)
            for rec in pubs:
                for idx, it in enumerate(rec.items):
                    if it.media_type != "video":
                        continue
                    if it.processing_status == "no_speech":
                        continue
                    if not it.subtitles or it.processing_status in {"uploaded", "queued", "processing", "analyzing", "subtitles", "subtitles_ready", "translating"}:
                        result.append((rec.code, idx, it.file_unique_id or it.file_id))
                        if len(result) >= limit:
                            return result
        return result

    async def get_admin_statistics(self, bot: Bot, period: str = "all") -> dict[str, Any]:
        """Реальная статистика бота из базы данных с разделением настоящих пользователей и тестовых аккаунтов."""
        await self.ensure_loaded(bot)
        now = datetime.now(timezone.utc)
        p_norm = period if period in {"day", "week", "month", "all"} else "all"
        cutoff_days = {"day": 1, "week": 7, "month": 30, "all": 36500}[p_norm]

        def _parse_dt(raw: str) -> datetime | None:
            if not raw:
                return None
            try:
                dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
                return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
            except Exception:
                return None

        test_ids: set[int] = set()
        real_users = 0
        test_users = 0
        new_day = new_week = new_month = active_in_period = 0

        for prof in self._profiles.values():
            if bool(prof.is_test_account):
                test_users += 1
                test_ids.add(int(prof.id))
                continue
            real_users += 1
            cdt = _parse_dt(prof.created_at)
            if cdt is not None:
                age_days = (now - cdt).total_seconds() / 86400.0
                if age_days <= 1.0:
                    new_day += 1
                if age_days <= 7.0:
                    new_week += 1
                if age_days <= 30.0:
                    new_month += 1
            adt = _parse_dt(prof.last_active_at) or cdt
            if adt is not None and ((now - adt).total_seconds() / 86400.0) <= cutoff_days:
                active_in_period += 1

        pubs_count = photos_count = videos_count = audios_count = comments_count = reactions_count = 0
        test_pubs_count = 0
        daily_buckets: dict[str, int] = {}
        for i in range(6, -1, -1):
            day_key = (now - timedelta(days=i)).strftime("%d.%m")
            daily_buckets[day_key] = 0

        for rec in self._by_code.values():
            if int(rec.owner_id) in test_ids:
                test_pubs_count += 1
                continue
            rdt = _parse_dt(rec.created_at)
            if rdt is not None:
                dk = rdt.strftime("%d.%m")
                if dk in daily_buckets:
                    daily_buckets[dk] += 1
                if p_norm != "all" and ((now - rdt).total_seconds() / 86400.0) > cutoff_days:
                    continue
            pubs_count += 1
            for it in rec.items:
                if it.media_type == "video":
                    videos_count += 1
                elif it.media_type == "audio":
                    audios_count += 1
                else:
                    photos_count += 1
            for c in rec.comments:
                if int(c.user_id) not in test_ids:
                    comments_count += 1
            for uid_s in rec.reactions.keys():
                if not str(uid_s).lstrip("-").isdigit() or int(uid_s) not in test_ids:
                    reactions_count += 1

        return {
            "period": p_norm,
            "real_users": real_users,
            "test_users": test_users,
            "new_day": new_day,
            "new_week": new_week,
            "new_month": new_month,
            "active_users": active_in_period,
            "publications": pubs_count,
            "test_publications": test_pubs_count,
            "photos": photos_count,
            "videos": videos_count,
            "audios": audios_count,
            "comments": comments_count,
            "reactions": reactions_count,
            "daily_activity": list(daily_buckets.items()),
        }

    async def export_index_bytes(self, bot: Bot) -> bytes:
        """Возвращает актуальный сериализованный JSON индекса для резервной копии."""
        await self.ensure_loaded(bot)
        async with self._lock:
            self._rebuild_indexes_unlocked()
            return self._serialize_index()

    async def restore_index_bytes(self, bot: Bot, raw_bytes: bytes) -> dict[str, int]:
        """Восстанавливает индекс из переданного JSON-файла резервной копии и сохраняет его в канале."""
        if not raw_bytes:
            raise StorageError("Файл резервной копии пуст")
        try:
            payload = json.loads(raw_bytes.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise StorageError("Некорректный JSON в файле резервной копии") from exc
        if not isinstance(payload, dict) or ("users" not in payload and "profiles" not in payload):
            raise StorageError("Файл не похож на резервную копию индекса FrankPhoto")
        await self.ensure_loaded(bot)
        async with self._lock:
            self._deserialize_index(raw_bytes)
            self._loaded = True
            snap_data, snap_seq = self._prepare_persist_snapshot_unlocked()
            counts = {
                "profiles": len(self._profiles),
                "publications": len(self._by_code),
            }
        await self._flush_index_bytes(bot, snap_data, snap_seq)
        return counts


    async def merge_index_bytes(self, bot: Bot, raw_bytes: bytes, *, save_rollback_backup: bool = True) -> dict[str, int]:
        """Безопасное неразрушающее слияние резервной копии с текущей базой:
        - Сохраняет точку отката текущей базы в канал.
        - Не удаляет существующих пользователей (любой длины Telegram ID) и публикации.
        - Восстанавливает отсутствующие профили, публикации, связи, лайки, комменты и просмотры без дубликатов.
        """
        if not raw_bytes:
            raise StorageError("Файл резервной копии пуст")
        try:
            payload = json.loads(raw_bytes.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise StorageError("Некорректный JSON в файле резервной копии") from exc
        if not isinstance(payload, dict) or ("users" not in payload and "profiles" not in payload):
            raise StorageError("Файл не похож на резервную копию индекса FrankPhoto")

        await self.ensure_loaded(bot)
        rollback_bytes: bytes | None = None
        added_profiles = updated_profiles = added_pubs = enriched_pubs = 0

        async with self._lock:
            if save_rollback_backup and (self._by_code or self._profiles):
                rollback_bytes = self._serialize_index()

            # 1) Слияние профилей (сохраняем все существующие и восстанавливаем потерянные)
            for uid_k, raw_p in (payload.get("profiles") or {}).items():
                if not isinstance(raw_p, dict) or "id" not in raw_p:
                    continue
                b_prof = UserProfile.from_dict(raw_p)
                if bool(b_prof.is_test_account):
                    continue
                k = str(b_prof.id)
                cur_p = self._profiles.get(k)
                if cur_p is None:
                    self._profiles[k] = b_prof
                    added_profiles += 1
                else:
                    changed = False
                    if not cur_p.custom_display_name and b_prof.custom_display_name:
                        cur_p.custom_display_name = b_prof.custom_display_name
                        changed = True
                    if not cur_p.custom_username and b_prof.custom_username:
                        cur_p.custom_username = b_prof.custom_username
                        changed = True
                    if not cur_p.bio and b_prof.bio:
                        cur_p.bio = b_prof.bio
                        changed = True
                    if not cur_p.photo_url and b_prof.photo_url:
                        cur_p.photo_url = b_prof.photo_url
                        changed = True
                    if not cur_p.avatar_file_id and b_prof.avatar_file_id:
                        cur_p.avatar_file_id = b_prof.avatar_file_id
                        cur_p.avatar_mime_type = b_prof.avatar_mime_type
                        changed = True
                    if not cur_p.banner_file_id and b_prof.banner_file_id:
                        cur_p.banner_file_id = b_prof.banner_file_id
                        cur_p.banner_mime_type = b_prof.banner_mime_type
                        changed = True
                    if changed:
                        updated_profiles += 1

            # 2) Слияние публикаций (дедупликация по code и пересечению msg_ids; приоритет более полным метаданным)
            for uid_k, raw_items in (payload.get("users") or {}).items():
                if not isinstance(raw_items, list):
                    continue
                for raw_rec in raw_items:
                    if not isinstance(raw_rec, dict) or "code" not in raw_rec:
                        continue
                    b_rec = PublicationRecord.from_dict(raw_rec)
                    b_prof = self._profiles.get(str(b_rec.owner_id))
                    if b_prof is not None and bool(b_prof.is_test_account):
                        continue
                    if str(b_rec.owner_id) not in self._profiles:
                        self._profiles[str(b_rec.owner_id)] = UserProfile(
                            id=int(b_rec.owner_id),
                            display_name=b_rec.author_name or f"Пользователь {b_rec.owner_id}",
                        )
                        added_profiles += 1

                    # Ищем совпадение по точному code или пересечению msg_ids
                    existing = self._by_code.get(b_rec.code)
                    if existing is None and b_rec.msg_ids:
                        b_mids = set(int(x) for x in b_rec.msg_ids)
                        for cand in self._by_code.values():
                            if b_mids & set(int(x) for x in cand.msg_ids):
                                existing = cand
                                break

                    if existing is None:
                        self._by_code[b_rec.code] = b_rec
                        u_list = self._users.setdefault(str(b_rec.owner_id), [])
                        if not any(x.code == b_rec.code for x in u_list):
                            u_list.insert(0, b_rec)
                        added_pubs += 1
                    else:
                        # Обогащаем существующую запись, если в бэкапе сохранились более полные данные
                        did_enrich = False
                        b_richness = (
                            (1 if b_rec.description else 0)
                            + (1 if b_rec.hashtags else 0)
                            + len(b_rec.comments)
                            + len(b_rec.reactions)
                        )
                        e_richness = (
                            (1 if existing.description else 0)
                            + (1 if existing.hashtags else 0)
                            + len(existing.comments)
                            + len(existing.reactions)
                        )
                        if b_richness > e_richness and b_rec.owner_id != existing.owner_id:
                            old_u = str(existing.owner_id)
                            if old_u in self._users:
                                self._users[old_u] = [x for x in self._users[old_u] if x.code != existing.code]
                            existing.owner_id = b_rec.owner_id
                            existing.author_name = b_rec.author_name or existing.author_name
                            u_new = self._users.setdefault(str(existing.owner_id), [])
                            if not any(x.code == existing.code for x in u_new):
                                u_new.insert(0, existing)
                            did_enrich = True
                        if not existing.description and b_rec.description:
                            existing.description = b_rec.description
                            did_enrich = True
                        if not existing.game and b_rec.game:
                            existing.game = b_rec.game
                            did_enrich = True
                        if not existing.hashtags and b_rec.hashtags:
                            existing.hashtags = list(b_rec.hashtags)
                            did_enrich = True
                        if b_rec.views > existing.views:
                            existing.views = b_rec.views
                            did_enrich = True
                        if b_rec.downloads > existing.downloads:
                            existing.downloads = b_rec.downloads
                            did_enrich = True
                        if b_rec.shares > existing.shares:
                            existing.shares = b_rec.shares
                            did_enrich = True
                        for r_uid, r_val in b_rec.reactions.items():
                            if r_uid not in existing.reactions:
                                existing.reactions[r_uid] = r_val
                                did_enrich = True
                        existing_cids = {c.id for c in existing.comments}
                        for c_obj in b_rec.comments:
                            if c_obj.id not in existing_cids:
                                existing.comments.append(c_obj)
                                existing_cids.add(c_obj.id)
                                did_enrich = True
                        for sv in b_rec.saves:
                            if sv not in existing.saves:
                                existing.saves.append(sv)
                                did_enrich = True
                        if did_enrich:
                            enriched_pubs += 1

            # 3) Слияние подписок
            for uid_k, flist in (payload.get("following") or {}).items():
                if isinstance(flist, list):
                    cur_f = self._following.setdefault(str(uid_k), [])
                    for fid in flist:
                        if isinstance(fid, (int, float)) and int(fid) not in cur_f:
                            cur_f.append(int(fid))

            snap_data, snap_seq = self._prepare_persist_snapshot_unlocked()
            summary = {
                "profiles": len(self._profiles),
                "publications": len(self._by_code),
                "added_profiles": added_profiles,
                "updated_profiles": updated_profiles,
                "added_publications": added_pubs,
                "enriched_publications": enriched_pubs,
            }

        if rollback_bytes:
            try:
                ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
                await bot.send_document(
                    chat_id=self.channel_id,
                    document=BufferedInputFile(rollback_bytes, filename=f"photobot_index_pre_merge_{ts}.json"),
                    caption=f"Точка отката перед слиянием ({ts} UTC)",
                    disable_notification=True,
                )
            except Exception as exc:
                logger.warning("Не удалось сохранить точку отката перед слиянием: %s", exc)

        await self._flush_index_bytes(bot, snap_data, snap_seq)
        return summary

    async def audit_database(self, bot: Bot) -> dict[str, Any]:
        """Полный аудит целостности текущей базы данных (профили, ID, авторы, медиа, дубликаты, видимость)."""
        await self.ensure_loaded(bot)
        async with self._lock:
            real_profiles = [p for p in self._profiles.values() if not bool(p.is_test_account)]
            test_profiles = [p for p in self._profiles.values() if bool(p.is_test_account)]
            ids_9_or_less = sum(1 for p in real_profiles if int(p.id) < 1_000_000_000)
            ids_10_or_more = sum(1 for p in real_profiles if int(p.id) >= 1_000_000_000)

            all_pubs = list(self._by_code.values())
            distinct_authors = len({int(r.owner_id) for r in all_pubs})
            missing_author_profile = sum(1 for r in all_pubs if str(r.owner_id) not in self._profiles)
            missing_media = sum(1 for r in all_pubs if not r.items or any(not it.file_id for it in r.items))
            restricted_visibility = sum(
                1 for r in all_pubs
                if r.visibility != "public" or r.moderated_hidden or int(r.owner_id) in self._blocked_authors
            )
            valid_links = sum(1 for r in all_pubs if decode_publication_code(r.code, self.link_secret) is not None)

            seen_mids: dict[int, str] = {}
            duplicate_pubs = 0
            for r in all_pubs:
                if any(int(m) in seen_mids for m in r.msg_ids):
                    duplicate_pubs += 1
                for m in r.msg_ids:
                    seen_mids[int(m)] = r.code

            return {
                "total_profiles": len(real_profiles),
                "test_profiles": len(test_profiles),
                "ids_9_or_less": ids_9_or_less,
                "ids_10_or_more": ids_10_or_more,
                "total_publications": len(all_pubs),
                "distinct_authors": distinct_authors,
                "missing_author_profile": missing_author_profile,
                "missing_media": missing_media,
                "restricted_visibility": restricted_visibility,
                "valid_links": valid_links,
                "duplicate_publications": duplicate_pubs,
            }

    async def recover_from_channel(
        self,
        bot: Bot,
        *,
        owner_profile: UserProfile,
        max_scan: int = 5000,
        progress_cb: Any | None = None,
        replace_overlapping: bool = True,
        stop_event: asyncio.Event | None = None,
    ) -> dict[str, Any]:
        """Сканирует приватный канал-хранилище через forward_message+delete_message в личку админа
        (лимит Telegram ~25-30 msg/s вместо 20 msg/min в канале):
        1) Сначала ищет старую копию photobot_index*.json с непустыми публикациями и восстанавливает её.
        2) Если старого индекса нет — собирает все сохранённые фото/видео/альбомы из канала и восстанавливает публикации в ленте.
        """
        await self.ensure_loaded(bot)
        probe = await bot.send_message(
            chat_id=self.channel_id,
            text="🔄 Проверка канала-хранилища…",
            disable_notification=True,
        )
        max_mid = int(probe.message_id)
        try:
            await bot.delete_message(chat_id=self.channel_id, message_id=max_mid)
        except Exception:
            pass

        start_mid = max(1, max_mid - max(20, int(max_scan)))
        total_to_scan = max(1, max_mid - start_mid)
        # Пересылаем в ЛС админа (высокий лимит API) и сразу удаляем копию; если нельзя — fallback в канал
        fwd_target = int(owner_profile.id) if int(owner_profile.id) > 0 else self.channel_id
        scanned = 0
        best_backup_bytes: bytes | None = None
        best_backup_pubs = 0
        best_backup_score: tuple[int, int, int] = (0, 0, 0)
        backups_checked = 0
        raw_media: list[dict[str, Any]] = []

        skip_names = {
            "test_small.png", "test_med.jpg", "test_clip.mp4", "test_hd.mp4",
            "par_1.png", "par_2.png", "par_3.png", "bot_post.png",
        }

        temp_fwd_ids: list[int] = []
        last_prog_ts = 0.0

        async def _notify_prog(note: str = "") -> None:
            nonlocal last_prog_ts
            if not progress_cb:
                return
            now_m = time.monotonic()
            if not note and scanned != 1 and scanned != total_to_scan and (scanned % 10 != 0) and (now_m - last_prog_ts < 4.0):
                return
            last_prog_ts = now_m
            try:
                await asyncio.wait_for(progress_cb(scanned, total_to_scan, len(raw_media), max_mid, note), timeout=6.0)
            except Exception:
                pass

        async def _cleanup_temp_fwds() -> None:
            if not temp_fwd_ids:
                return
            ids_copy = list(temp_fwd_ids)
            temp_fwd_ids.clear()
            for chunk_start in range(0, len(ids_copy), 90):
                chunk = ids_copy[chunk_start:chunk_start + 90]
                try:
                    if hasattr(bot, "delete_messages"):
                        await asyncio.wait_for(bot.delete_messages(chat_id=fwd_target, message_ids=chunk), timeout=10.0)
                        continue
                except Exception:
                    pass
                for fid_del in chunk:
                    try:
                        await asyncio.wait_for(bot.delete_message(chat_id=fwd_target, message_id=fid_del), timeout=6.0)
                    except Exception:
                        pass

        try:
            for mid in range(max_mid - 1, start_mid - 1, -1):
                if stop_event is not None and stop_event.is_set():
                    break
                if mid == self._pinned_message_id:
                    continue
                scanned += 1
                await _notify_prog()

                fwd = None
                for attempt in range(2):
                    if stop_event is not None and stop_event.is_set():
                        break
                    try:
                        fwd = await asyncio.wait_for(
                            bot.forward_message(
                                chat_id=fwd_target,
                                from_chat_id=self.channel_id,
                                message_id=mid,
                                disable_notification=True,
                            ),
                            timeout=12.0,
                        )
                        break
                    except TelegramRetryAfter as exc:
                        wait_s = min(float(getattr(exc, "retry_after", 5.0) or 5.0) + 1.0, 30.0)
                        await _cleanup_temp_fwds()
                        await _notify_prog(f"⏳ Пауза Telegram {int(wait_s)} сек…")
                        await asyncio.sleep(wait_s)
                    except TelegramForbiddenError:
                        if fwd_target != self.channel_id:
                            await _cleanup_temp_fwds()
                            fwd_target = self.channel_id
                            continue
                        break
                    except (TelegramBadRequest, asyncio.TimeoutError):
                        break
                    except Exception:
                        break

                if fwd is None:
                    await asyncio.sleep(0.02)
                    continue

                temp_fwd_ids.append(int(fwd.message_id))
                if len(temp_fwd_ids) >= 8:
                    await _cleanup_temp_fwds()

                cap = (getattr(fwd, "caption", None) or "").strip()
                if cap.startswith("[TEST]") or cap.startswith("[BOT]"):
                    await asyncio.sleep(0.25)
                    continue

                doc = getattr(fwd, "document", None)
                photo = getattr(fwd, "photo", None)
                video = getattr(fwd, "video", None)
                origin = getattr(fwd, "forward_origin", None)
                msg_date = (
                    (getattr(origin, "date", None) if origin is not None else None)
                    or getattr(fwd, "forward_date", None)
                    or getattr(fwd, "date", None)
                )
                if isinstance(msg_date, datetime):
                    ts_val = msg_date.timestamp()
                    iso_date = msg_date.astimezone(timezone.utc).isoformat(timespec="seconds")
                elif isinstance(msg_date, (int, float)):
                    ts_val = float(msg_date)
                    iso_date = datetime.fromtimestamp(ts_val, tz=timezone.utc).isoformat(timespec="seconds")
                else:
                    ts_val = float(mid) * 5.0
                    iso_date = datetime.now(timezone.utc).isoformat(timespec="seconds")

                if doc is not None:
                    fn = (getattr(doc, "file_name", None) or "").strip()
                    fn_low = fn.lower()
                    if fn_low.startswith("photobot_index") and fn_low.endswith(".json"):
                        try:
                            buf = io.BytesIO()
                            await asyncio.wait_for(bot.download(doc, destination=buf), timeout=12.0)
                            b_bytes = buf.getvalue()
                            payload = json.loads(b_bytes.decode("utf-8"))
                            if isinstance(payload, dict) and isinstance(payload.get("users"), dict):
                                backups_checked += 1
                                users_map = payload["users"]
                                distinct_authors = sum(
                                    1 for uid_k, plist in users_map.items()
                                    if isinstance(plist, list) and len(plist) > 0
                                )
                                engagement = 0
                                for plist in users_map.values():
                                    if not isinstance(plist, list):
                                        continue
                                    for it_p in plist:
                                        if isinstance(it_p, dict):
                                            engagement += int(it_p.get("views", 0) or 0)
                                            engagement += len(it_p.get("comments", []) or []) * 5
                                            engagement += len(it_p.get("reactions", {}) or {}) * 5
                                pub_cnt = sum(len(v) for v in users_map.values() if isinstance(v, list))
                                score = (distinct_authors, engagement, pub_cnt)
                                if pub_cnt > 0 and score > best_backup_score:
                                    best_backup_score = score
                                    best_backup_pubs = pub_cnt
                                    best_backup_bytes = b_bytes
                                    if distinct_authors >= 2:
                                        buf.close()
                                        break
                            buf.close()
                        except Exception:
                            pass
                        await asyncio.sleep(0.25)
                        continue
                    if fn_low in skip_names or fn_low.startswith("avatar_") or fn_low.startswith("banner_"):
                        await asyncio.sleep(0.25)
                        continue
                    mime = (getattr(doc, "mime_type", None) or "").strip() or "application/octet-stream"
                    raw_media.append({
                        "mid": mid,
                        "file_id": doc.file_id,
                        "file_unique_id": getattr(doc, "file_unique_id", "") or "",
                        "filename": fn or f"media_{mid}",
                        "mime": mime,
                        "file_size": int(getattr(doc, "file_size", 0) or 0),
                        "is_document": True,
                        "caption": cap,
                        "ts": ts_val,
                        "iso": iso_date,
                        "thumb_id": getattr(getattr(doc, "thumbnail", None), "file_id", "") or "",
                    })
                elif video is not None:
                    raw_media.append({
                        "mid": mid,
                        "file_id": video.file_id,
                        "file_unique_id": getattr(video, "file_unique_id", "") or "",
                        "filename": getattr(video, "file_name", None) or f"video_{mid}.mp4",
                        "mime": getattr(video, "mime_type", None) or "video/mp4",
                        "file_size": int(getattr(video, "file_size", 0) or 0),
                        "is_document": False,
                        "caption": cap,
                        "ts": ts_val,
                        "iso": iso_date,
                        "thumb_id": getattr(getattr(video, "thumbnail", None), "file_id", "") or "",
                        "width": int(getattr(video, "width", 0) or 0),
                        "height": int(getattr(video, "height", 0) or 0),
                        "duration_sec": float(getattr(video, "duration", 0.0) or 0.0),
                    })
                elif photo:
                    best_p = photo[-1] if isinstance(photo, list) else photo
                    raw_media.append({
                        "mid": mid,
                        "file_id": best_p.file_id,
                        "file_unique_id": getattr(best_p, "file_unique_id", "") or "",
                        "filename": f"photo_{mid}.jpg",
                        "mime": "image/jpeg",
                        "file_size": int(getattr(best_p, "file_size", 0) or 0),
                        "is_document": False,
                        "caption": cap,
                        "ts": ts_val,
                        "iso": iso_date,
                        "thumb_id": "",
                        "width": int(getattr(best_p, "width", 0) or 0),
                        "height": int(getattr(best_p, "height", 0) or 0),
                    })

                await asyncio.sleep(0.25)
        finally:
            await _cleanup_temp_fwds()

        if best_backup_bytes and best_backup_pubs >= 1:
            restored = await self.merge_index_bytes(bot, best_backup_bytes, save_rollback_backup=True)
            return {
                "mode": "backup_json",
                "scanned": scanned,
                "max_mid": max_mid,
                "backups_checked": backups_checked,
                "distinct_authors": best_backup_score[0],
                "restored_publications": restored["publications"],
                "restored_profiles": restored["profiles"],
                "restored_files": sum(len(r.items) for r in self._by_code.values()),
            }

        # Сортируем найденные медиа по возрастанию message_id для правильной склейки чанков и альбомов
        raw_media.sort(key=lambda x: x["mid"])

        pending_thumb: dict[str, Any] | None = None
        items_seq: list[dict[str, Any]] = []
        i = 0
        while i < len(raw_media):
            cur = raw_media[i]
            fn_low = cur["filename"].lower()
            if fn_low.startswith("thumb_") and not cur["caption"]:
                pending_thumb = cur
                i += 1
                continue

            part_m = re.match(r"^(.*)\.part(\d{3})$", cur["filename"])
            if part_m:
                base_fn = part_m.group(1)
                chunk_fids = [cur["file_id"]]
                chunk_mids = [cur["mid"]]
                total_sz = cur["file_size"]
                cap0 = cur["caption"]
                j = i + 1
                while j < len(raw_media):
                    pm2 = re.match(r"^(.*)\.part(\d{3})$", raw_media[j]["filename"])
                    if pm2 and pm2.group(1) == base_fn:
                        chunk_fids.append(raw_media[j]["file_id"])
                        chunk_mids.append(raw_media[j]["mid"])
                        total_sz += raw_media[j]["file_size"]
                        if not cap0 and raw_media[j]["caption"]:
                            cap0 = raw_media[j]["caption"]
                        j += 1
                    else:
                        break
                mime_guess = "video/mp4" if base_fn.lower().endswith((".mp4", ".mov", ".webm", ".mkv")) else (cur["mime"] or "video/mp4")
                mtype = infer_media_type(mime_guess)
                t_fid = pending_thumb["file_id"] if pending_thumb else cur["thumb_id"]
                pending_thumb = None
                items_seq.append({
                    "mids": chunk_mids,
                    "caption": cap0,
                    "ts": cur["ts"],
                    "iso": cur["iso"],
                    "item": MediaItem(
                        file_id=chunk_fids[0],
                        file_unique_id=cur["file_unique_id"],
                        is_document=True,
                        mime_type=mime_guess,
                        msg_id=chunk_mids[0],
                        media_type=mtype,
                        filename=base_fn,
                        thumb_file_id=t_fid,
                        file_size=total_sz,
                        chunk_file_ids=chunk_fids,
                        chunk_msg_ids=chunk_mids,
                        processing_status="ready",
                    ),
                })
                i = j
                continue

            mime = cur["mime"]
            if mime == "application/octet-stream":
                if fn_low.endswith((".mp4", ".mov", ".webm", ".mkv")):
                    mime = "video/mp4"
                elif fn_low.endswith(".png"):
                    mime = "image/png"
                elif fn_low.endswith(".webp"):
                    mime = "image/webp"
                else:
                    mime = "image/jpeg"
            mtype = infer_media_type(mime)
            t_fid = cur["thumb_id"]
            if mtype == "video" and pending_thumb is not None:
                t_fid = pending_thumb["file_id"]
                pending_thumb = None
            elif pending_thumb is not None and not fn_low.startswith("thumb_"):
                pending_thumb = None

            items_seq.append({
                "mids": [cur["mid"]],
                "caption": cur["caption"],
                "ts": cur["ts"],
                "iso": cur["iso"],
                "item": MediaItem(
                    file_id=cur["file_id"],
                    file_unique_id=cur["file_unique_id"],
                    is_document=cur["is_document"],
                    mime_type=mime,
                    msg_id=cur["mid"],
                    media_type=mtype,
                    filename=cur["filename"],
                    thumb_file_id=t_fid,
                    width=int(cur.get("width", 0) or 0),
                    height=int(cur.get("height", 0) or 0),
                    file_size=cur["file_size"],
                    duration_sec=float(cur.get("duration_sec", 0.0) or 0.0),
                    processing_status="ready",
                ),
            })
            i += 1

        groups: list[list[dict[str, Any]]] = []
        for entry in items_seq:
            if not groups:
                groups.append([entry])
                continue
            prev_group = groups[-1]
            prev_last = prev_group[-1]
            same_window = abs(entry["ts"] - prev_last["ts"]) <= 45.0
            has_new_caption = bool(entry["caption"]) and any(e["caption"] for e in prev_group)
            if same_window and not has_new_caption and len(prev_group) < 20:
                prev_group.append(entry)
            else:
                groups.append([entry])

        restored_pubs = 0
        restored_files = 0
        async with self._lock:
            all_recovered_mids: set[int] = set()
            for grp in groups:
                for e in grp:
                    all_recovered_mids.update(int(x) for x in e["mids"])

            preserved_by_mid: dict[int, PublicationRecord] = {}
            if replace_overlapping and all_recovered_mids:
                # Сохраняем известные метаданные (автора, описание, лайки, комменты) и убираем криво склеенные дубли
                stale_codes = [
                    c for c, r in self._by_code.items()
                    if any(int(m) in all_recovered_mids for m in r.msg_ids)
                ]
                for sc in stale_codes:
                    old_r = self._by_code.pop(sc, None)
                    if old_r is not None:
                        for om in old_r.msg_ids:
                            preserved_by_mid[int(om)] = old_r
                        uid_k = str(old_r.owner_id)
                        if uid_k in self._users:
                            self._users[uid_k] = [x for x in self._users[uid_k] if x.code != sc]

            existing_mids: set[int] = set()
            for r in self._by_code.values():
                existing_mids.update(int(x) for x in r.msg_ids)

            if str(owner_profile.id) not in self._profiles:
                self._profiles[str(owner_profile.id)] = owner_profile

            for grp in groups:
                grp_mids: list[int] = []
                grp_items: list[MediaItem] = []
                grp_cover: MediaItem | None = None
                grp_title = ""
                rec_owner_id = owner_profile.id
                rec_author_name = owner_profile.display_name
                for e_idx, e in enumerate(grp):
                    fn_l = (e["item"].filename or "").lower()
                    # Отдельная обложка (cover.jpg/png/webp в конце группы без подписи) не должна менять msg_ids/код ссылки
                    if (
                        e_idx == len(grp) - 1
                        and len(grp) > 1
                        and not e["caption"]
                        and fn_l in {"cover.jpg", "cover.jpeg", "cover.png", "cover.webp"}
                    ):
                        grp_cover = e["item"]
                        continue
                    grp_mids.extend(e["mids"])
                    grp_items.append(e["item"])
                    if not grp_title and e["caption"]:
                        raw_cap = e["caption"]
                        meta_m = re.search(r"#fp_meta\s+uid=(\d+)\s+author=(.+)$", raw_cap, re.M)
                        if meta_m:
                            parsed_uid = int(meta_m.group(1))
                            parsed_author = meta_m.group(2).strip()[:64]
                            rec_owner_id = parsed_uid
                            prof_ex = self._profiles.get(str(parsed_uid))
                            if prof_ex is not None:
                                rec_author_name = prof_ex.display_name or parsed_author or rec_author_name
                            else:
                                rec_author_name = parsed_author or f"Пользователь {parsed_uid}"
                                self._profiles[str(parsed_uid)] = UserProfile(
                                    id=parsed_uid, display_name=rec_author_name
                                )
                            raw_cap = re.sub(r"\n?#fp_meta\s+uid=\d+\s+author=.+$", "", raw_cap, flags=re.M).strip()
                        grp_title = raw_cap
                if not grp_items or any(m in existing_mids for m in grp_mids):
                    continue
                code = encode_publication_code(grp_mids, self.link_secret)
                if code in self._by_code:
                    continue
                title_clean = grp_title[:120] if grp_title else (
                    "Видео" if any(it.media_type == "video" for it in grp_items) else "Фотография"
                )
                prev_r = next((preserved_by_mid[int(m)] for m in grp_mids if int(m) in preserved_by_mid), None)
                if prev_r is not None and rec_owner_id == owner_profile.id and prev_r.owner_id != owner_profile.id:
                    rec_owner_id = prev_r.owner_id
                    rec_author_name = prev_r.author_name or rec_author_name
                rec = PublicationRecord(
                    code=code,
                    msg_ids=grp_mids,
                    owner_id=rec_owner_id,
                    kind="album" if len(grp_items) > 1 else "photo",
                    count=len(grp_items),
                    caption=title_clean,
                    title=title_clean,
                    description=prev_r.description if prev_r else "",
                    game=prev_r.game if prev_r else "",
                    hashtags=list(prev_r.hashtags) if prev_r else [],
                    author_name=rec_author_name,
                    cover_item=grp_cover or (prev_r.cover_item if prev_r else None),
                    allow_download=prev_r.allow_download if prev_r else True,
                    views=prev_r.views if prev_r else 0,
                    downloads=prev_r.downloads if prev_r else 0,
                    shares=prev_r.shares if prev_r else 0,
                    reactions=dict(prev_r.reactions) if prev_r else {},
                    saves=list(prev_r.saves) if prev_r else [],
                    comments=list(prev_r.comments) if prev_r else [],
                    created_at=grp[0]["iso"],
                    items=grp_items,
                    visibility=prev_r.visibility if prev_r else "public",
                )
                self._users.setdefault(str(rec_owner_id), []).insert(0, rec)
                self._by_code[rec.code] = rec
                restored_pubs += 1
                restored_files += len(grp_items)

            if restored_pubs > 0:
                snap_data, snap_seq = self._prepare_persist_snapshot_unlocked()
            else:
                snap_data, snap_seq = None, 0

        if snap_data is not None:
            await self._flush_index_bytes(bot, snap_data, snap_seq)

        return {
            "mode": "channel_media",
            "scanned": scanned,
            "max_mid": max_mid,
            "restored_publications": restored_pubs,
            "restored_profiles": len(self._profiles),
            "restored_files": restored_files,
        }

    async def purge_test_accounts(
        self,
        bot: Bot,
        *,
        protected_ids: set[int] | None = None,
    ) -> dict[str, int]:
        """Полностью удаляет ТОЛЬКО тестовые аккаунты (is_test_account=True) и их данные, не затрагивая реальных пользователей."""
        await self.ensure_loaded(bot)
        protected = {str(int(x)) for x in (protected_ids or set())}
        removed_profiles = removed_pubs = removed_comments = removed_reactions = 0
        backup_bytes: bytes | None = None
        async with self._lock:
            test_ids = {
                str(uid)
                for uid, p in self._profiles.items()
                if bool(p.is_test_account) and str(uid) not in protected
            }
            if not test_ids:
                return {"profiles": 0, "publications": 0, "comments": 0, "reactions": 0}
            if self._by_code or (len(self._profiles) > len(test_ids)):
                backup_bytes = self._serialize_index()
            for tid in list(test_ids):
                if tid in self._profiles:
                    del self._profiles[tid]
                    removed_profiles += 1
                user_recs = self._users.pop(tid, [])
                for rec in user_recs:
                    self._by_code.pop(rec.code, None)
                    removed_pubs += 1
                self._following.pop(tid, None)
                self._interests.pop(tid, None)
                self._hidden_posts.pop(tid, None)
                self._notifications.pop(tid, None)
            test_int_ids = {int(t) for t in test_ids if t.lstrip("-").isdigit()}
            for rec in self._by_code.values():
                before_c = len(rec.comments)
                rec.comments = [c for c in rec.comments if int(c.user_id) not in test_int_ids]
                removed_comments += before_c - len(rec.comments)
                for tid in test_ids:
                    if tid in rec.reactions:
                        del rec.reactions[tid]
                        removed_reactions += 1
                rec.saves = [uid for uid in rec.saves if int(uid) not in test_int_ids]
            snap_data, snap_seq = self._prepare_persist_snapshot_unlocked()
        if backup_bytes:
            try:
                ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
                await bot.send_document(
                    chat_id=self.channel_id,
                    document=BufferedInputFile(backup_bytes, filename=f"photobot_index_backup_{ts}.json"),
                    caption=f"Автобэкап индекса перед очисткой тест-ботов ({ts} UTC)",
                    disable_notification=True,
                )
            except Exception as exc:
                logger.warning("Не удалось сохранить автобэкап индекса перед очисткой: %s", exc)
        await self._flush_index_bytes(bot, snap_data, snap_seq)
        return {
            "profiles": removed_profiles,
            "publications": removed_pubs,
            "comments": removed_comments,
            "reactions": removed_reactions,
        }
