"""Единый HTTP-сервер: Telegram Webhook + Photo Mini App + REST API + уведомления + медиа-прокси."""

from __future__ import annotations

import asyncio
import email
import gc
import html
import io
import json
import logging
import hashlib
import os
from pathlib import Path
import threading
import shutil
import tempfile
import time
import uuid
from email.policy import default as email_policy
from http.server import BaseHTTPRequestHandler
from collections import OrderedDict
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

from aiogram import Bot, Dispatcher
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, MenuButtonWebApp, Update, WebAppInfo

from bot.app import create_bot, create_dispatcher
from bot.config import Settings
from bot.links import decode_publication_code
from bot.services.subtitles import SubtitleService
from bot.services.content_moderation import ANALYZER_VERSION, LocalContentModerationService
from bot.services.media_pipeline import MediaPipelineTask, MediaProcessingPipeline, probe_video_metadata
from bot.services.storage import (
    PermissionDeniedError,
    PublicationLimitError,
    PublicationRecord,
    MediaItem,
    StorageError,
    TelegramChannelStorage,
    UserProfile,
    ValidationError,
)
from bot.web.auth import (
    AuthError,
    TelegramWebAppUser,
    create_signed_user_token,
    verify_signed_user_token,
    verify_telegram_init_data,
)
from bot.web.miniapp import render_miniapp_html

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

FILE_PATH_CACHE_TTL = 1800.0
ALLOWED_UPLOAD_MIMES = frozenset({
    "image/jpeg", "image/png", "image/webp", "image/gif",
    "video/mp4", "video/webm", "video/quicktime", "video/x-m4v", "video/ogg",
    "audio/mpeg", "audio/mp3", "audio/mp4", "audio/x-m4a", "audio/aac",
    "audio/ogg", "audio/wav", "audio/x-wav", "audio/flac", "audio/webm",
})


def _parse_multipart(content_type: str, body: bytes) -> tuple[dict[str, str], list[tuple[str, str, bytes, str]]]:
    header_block = f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n".encode("utf-8")
    msg = email.message_from_bytes(header_block + body, policy=email_policy)
    fields: dict[str, str] = {}
    files: list[tuple[str, str, bytes, str]] = []

    if not msg.is_multipart():
        return fields, files

    for part in msg.iter_parts():
        name = part.get_param("name", header="content-disposition")
        if not name:
            continue
        filename = part.get_filename()
        payload = part.get_payload(decode=True) or b""
        if filename is not None:
            mime = part.get_content_type() or "application/octet-stream"
            files.append((str(name), str(filename), payload, mime))
        else:
            fields[str(name)] = payload.decode("utf-8", errors="replace")

    return fields, files



def _extract_bright_video_thumb_jpeg(video_bytes: bytes, mime_type: str = "video/mp4") -> bytes | None:
    """Извлекает яркий нечёрный кадр из видео (PyAV -> ffmpeg) в JPEG для обложки."""
    import subprocess
    import tempfile

    ext = "mp4"
    mt = (mime_type or "").lower()
    if "webm" in mt:
        ext = "webm"
    elif "quicktime" in mt or "mov" in mt:
        ext = "mov"

    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=f".{ext}") as tf:
            tf.write(video_bytes)
            tmp_path = Path(tf.name)

        # Попытка 1: PyAV + Pillow (если установлены)
        try:
            import av  # type: ignore[import-not-found]
            import numpy as np  # type: ignore[import-not-found]
            from PIL import Image  # type: ignore[import-not-found]

            best_img = None
            best_score = -1.0
            with av.open(str(tmp_path), mode="r") as container:
                v_streams = [s for s in container.streams if s.type == "video"]
                if v_streams:
                    vs = v_streams[0]
                    dur = float(container.duration / 1_000_000.0) if container.duration else 0.0
                    targets = [0.2, 0.8, 1.8] if dur <= 0 else [
                        max(0.15, dur * 0.15),
                        max(0.35, dur * 0.35),
                        max(0.55, dur * 0.55),
                    ]
                    seen = 0
                    for t_sec in targets:
                        try:
                            if vs.time_base:
                                container.seek(int(t_sec / float(vs.time_base)), stream=vs, backward=True)
                        except Exception:
                            pass
                        for frame in container.decode(vs):
                            img = frame.to_image()
                            small = np.asarray(img.resize((48, 48)).convert("L"), dtype=np.float32)
                            mean_l = float(np.mean(small))
                            std_l = float(np.std(small))
                            # Штрафуем тёмные и однотонные чёрные кадры
                            score = (std_l * 1.6 + mean_l * 0.6) if mean_l >= 18.0 else (mean_l * 0.2)
                            if score > best_score:
                                best_score = score
                                best_img = img
                            seen += 1
                            break
                    if best_img is None:
                        container.seek(0)
                        for frame in container.decode(vs):
                            best_img = frame.to_image()
                            break
            if best_img is not None:
                w, h = best_img.size
                scale = min(1.0, 720.0 / max(1, max(w, h)))
                if scale < 1.0:
                    best_img = best_img.resize((max(1, int(w * scale)), max(1, int(h * scale))))
                out = io.BytesIO()
                best_img.convert("RGB").save(out, format="JPEG", quality=84, optimize=True)
                data = out.getvalue()
                if data:
                    return data
        except Exception:
            pass

        # Попытка 2: ffmpeg thumbnail filter (автоматически выбирает наиболее информативный нечёрный кадр)
        try:
            proc = subprocess.run(
                [
                    "ffmpeg", "-nostdin", "-v", "error",
                    "-i", str(tmp_path),
                    "-vf", "thumbnail,scale='min(720,iw)':-2",
                    "-frames:v", "1",
                    "-f", "image2pipe", "-vcodec", "mjpeg", "-q:v", "4", "-",
                ],
                capture_output=True,
                timeout=20,
                check=False,
            )
            if proc.returncode == 0 and proc.stdout and len(proc.stdout) > 512:
                return proc.stdout
        except Exception:
            pass
        return None
    finally:
        if tmp_path and tmp_path.exists():
            try:
                tmp_path.unlink()
            except Exception:
                pass


def _safe_cached_profile(user_id: int) -> UserProfile | None:
    try:
        dp = _RUNTIME.dp
        if dp is None:
            return None
        st = dp["storage"]
        return st.get_cached_profile(user_id) if st is not None else None
    except Exception:
        return None


def _album_to_card(rec: PublicationRecord) -> dict[str, Any]:
    cover_type = "photo"
    cover_has_thumb = False
    cover_src_item: MediaItem | None = None
    if rec.cover_item:
        cov_v = (rec.cover_item.file_id or "")[-8:]
        cover_url = f"/media/{rec.code}/cover" + (f"?v={cov_v}" if cov_v else "")
        cover_src_item = rec.cover_item
    elif rec.items:
        sel_idx = int(rec.cover_index) if 0 <= int(rec.cover_index) < len(rec.items) else 0
        sel_item = rec.items[sel_idx]
        # Если выбранный слот — аудио, ищем первое фото/видео; иначе уважаем выбранный пользователем cover_index
        if sel_item.media_type == "audio":
            alt_idx = next((i for i, it in enumerate(rec.items) if it.media_type != "audio"), sel_idx)
            sel_idx = alt_idx
            sel_item = rec.items[sel_idx]
        cover_src_item = sel_item
        cover_type = sel_item.media_type
        if cover_type == "video":
            cover_url = f"/media/{rec.code}/{sel_idx}?thumb=1"
            cover_has_thumb = True
        else:
            cover_url = f"/media/{rec.code}/{sel_idx}"
    else:
        cover_url = f"/media/{rec.code}/0"
    cov_w = int(getattr(cover_src_item, "width", 0) or 0) if cover_src_item else 0
    cov_h = int(getattr(cover_src_item, "height", 0) or 0) if cover_src_item else 0
    cov_aspect = round(max(0.45, min(2.2, cov_w / cov_h)), 4) if (cov_w > 0 and cov_h > 0) else 0.0
    counts = rec.reaction_counts()
    return {
        "code": rec.code,
        "owner_id": rec.owner_id,
        "title": rec.effective_title(),
        "description": rec.description,
        "game": rec.game,
        "hashtags": list(rec.hashtags),
        "author_name": (_p_card.effective_display_name() if (_p_card := _safe_cached_profile(rec.owner_id)) else (rec.author_name or "Автор")),
        "author_photo_url": _p_card.effective_avatar_url() if _p_card else "",
        "author_avatar_media_type": ("video" if (_p_card and _p_card.avatar_file_id and str(_p_card.avatar_mime_type or "").lower().startswith("video/")) else "photo"),
        "author_frame_id": _p_card.frame_id if _p_card else "",
        "author_custom_frame_url": _p_card.effective_custom_frame_url() if _p_card else "",
        "author_name_emoji": _p_card.name_emoji if _p_card else "",
        "count": len(rec.items) or rec.count,
        "cover_url": cover_url,
        "cover_type": cover_type,
        "cover_has_thumb": cover_has_thumb,
        "cover_width": cov_w,
        "cover_height": cov_h,
        "cover_aspect": cov_aspect,
        "has_video": any(it.media_type == "video" for it in rec.items),
        "video_url": next((f"/media/{rec.code}/{i}" for i, it in enumerate(rec.items) if it.media_type == "video"), ""),
        "processing_status": next((str(getattr(it, "processing_status", "ready") or "ready") for it in rec.items if it.media_type == "video"), "ready"),
        "content_rating": getattr(rec, "content_rating", "safe"),
        "content_rating_label": getattr(rec, "content_rating_label", "Без возрастных ограничений"),
        "created_at": rec.created_at,
        "visibility": rec.visibility,
        "allow_download": rec.allow_download,
        "likes_count": counts.get("👍", 0),
        "dislikes_count": counts.get("👎", 0),
        "saves_count": len(rec.saves),
        "views_count": int(rec.views),
        "downloads_count": int(rec.downloads),
        "shares_count": int(rec.shares),
        "comments_count": len(rec.comments),
        "score": rec.popularity_score(),
    }


def _album_to_detail(rec: PublicationRecord, viewer_id: int | None = None) -> dict[str, Any]:
    my_reaction = rec.reactions.get(str(viewer_id), "") if viewer_id else ""
    is_saved = bool(viewer_id and viewer_id in rec.saves)
    return {
        "code": rec.code,
        "owner_id": rec.owner_id,
        "title": rec.effective_title(),
        "description": rec.description,
        "game": rec.game,
        "hashtags": list(rec.hashtags),
        "author_name": (_p_det.effective_display_name() if (_p_det := _safe_cached_profile(rec.owner_id)) else (rec.author_name or "Автор")),
        "count": len(rec.items),
        "cover_index": rec.cover_index,
        "has_custom_cover": bool(rec.cover_item),
        "cover_url": (f"/media/{rec.code}/cover?v={(rec.cover_item.file_id or '')[-8:]}" if rec.cover_item else ""),
        "allow_download": rec.allow_download,
        "visibility": rec.visibility,
        "created_at": rec.created_at,
        "reaction_counts": rec.reaction_counts(),
        "my_reaction": my_reaction,
        "saves_count": len(rec.saves),
        "views_count": int(rec.views),
        "downloads_count": int(rec.downloads),
        "shares_count": int(rec.shares),
        "is_saved": is_saved,
        "comments": [c.to_public_dict(viewer_id, rec.code) for c in rec.comments],
        "photos": [
            {
                "index": idx,
                "url": f"/media/{rec.code}/{idx}",
                "thumb_url": f"/media/{rec.code}/{idx}?thumb=1" if (item.thumb_file_id or item.media_type == "video") else "",
                "original_url": f"/media/{rec.code}/{idx}?download=1" if rec.allow_download else "",
                "mime_type": item.mime_type,
                "media_type": item.media_type,
                "filename": item.filename,
                "width": int(getattr(item, "width", 0) or 0),
                "height": int(getattr(item, "height", 0) or 0),
                "duration_sec": float(getattr(item, "duration_sec", 0.0) or 0.0),
                "fps": float(getattr(item, "fps", 0.0) or 0.0),
                "codec": str(getattr(item, "codec", "") or ""),
                "has_audio": bool(getattr(item, "has_audio", True)),
                "orientation": str(getattr(item, "orientation", "") or ""),
                "processing_status": str(getattr(item, "processing_status", "ready") or "ready"),
                "processing_message": str(getattr(item, "processing_message", "") or ""),
                "quality_variants": [
                    {
                        "label": str(qv["label"]),
                        "height": int(qv.get("height", 0) or 0),
                        "url": f"/media/{rec.code}/{idx}?quality={qv['label']}",
                        "mime_type": str(qv.get("mime_type", item.mime_type) or item.mime_type),
                        "is_default": bool(qv.get("is_default", False)),
                    }
                    for qv in (getattr(item, "quality_variants", None) or [])
                    if isinstance(qv, dict) and qv.get("label") and qv.get("file_id")
                ],
                "subtitles": [
                    {
                        "id": str(st["id"]),
                        "lang": str(st.get("lang", "en")),
                        "label": str(st.get("label", st.get("lang", "en"))),
                        "source": str(st.get("source", "original")),
                        "source_lang": str(st.get("source_lang", "")),
                        "url": f"/api/albums/{rec.code}/media/{idx}/subtitles/{st['id']}.vtt",
                    }
                    for st in (getattr(item, "subtitles", None) or [])
                    if isinstance(st, dict) and st.get("id") and st.get("vtt_text")
                ],
            }
            for idx, item in enumerate(rec.items)
        ],
    }


class _AsyncRuntime:
    """Единый фоновый asyncio loop для Media Group, REST API и Telegram-уведомлений."""

    def __init__(self) -> None:
        self._init_lock = threading.Lock()
        self._started = False
        self.loop: asyncio.AbstractEventLoop | None = None
        self.settings: Settings | None = None
        self.bot: Bot | None = None
        self.dp: Dispatcher | None = None
        self._file_path_cache: dict[str, tuple[str, float]] = {}
        self._media_bytes_cache: OrderedDict[str, tuple[bytes, str]] = OrderedDict()
        self._media_disk_cache_dir = Path(
            os.environ.get("FRANKPHOTO_MEDIA_CACHE_DIR", "/opt/frankphoto/data/media-cache")
        ).expanduser()
        self._media_disk_cache_limit = 512 * 1024 * 1024
        self._inflight_chunk_locks: dict[str, threading.Lock] = {}
        self._inflight_chunk_guard = threading.Lock()
        self._inflight_media_async_locks: dict[str, asyncio.Lock] = {}
        self._auto_thumb_cache: OrderedDict[str, tuple[bytes, str]] = OrderedDict()
        self._chunk_bytes_cache: OrderedDict[str, bytes] = OrderedDict()
        self._upload_sessions: dict[str, dict[str, Any]] = {}
        self._publish_jobs: dict[str, dict[str, Any]] = {}
        self._last_upload_activity_ts: float = 0.0
        self._upload_dir = Path(tempfile.gettempdir()) / "frankphoto_chunked_uploads"
        self._upload_dir.mkdir(parents=True, exist_ok=True)
        self.bot_username: str = ""
        self.subtitle_service: SubtitleService | None = None
        self.media_pipeline = MediaProcessingPipeline(max_workers=1)
        self.content_moderator = LocalContentModerationService()

    @staticmethod
    def _sniff_media_mime(data: bytes, fallback: str = "") -> str:
        clean_fallback = (fallback or "").split(";", 1)[0].strip().lower()
        if clean_fallback == "image/jpg":
            clean_fallback = "image/jpeg"
        head = data[:16] if data else b""
        detected = ""
        if head.startswith(b"\xff\xd8\xff"):
            detected = "image/jpeg"
        elif head.startswith(b"\x89PNG\r\n\x1a\n"):
            detected = "image/png"
        elif head.startswith((b"GIF87a", b"GIF89a")):
            detected = "image/gif"
        elif len(head) >= 12 and head[:4] == b"RIFF" and head[8:12] == b"WEBP":
            detected = "image/webp"
        elif head.startswith(b"BM"):
            detected = "image/bmp"
        elif len(head) >= 12 and head[4:8] == b"ftyp":
            brand = head[8:12]
            if brand in (b"avif", b"avis"):
                detected = "image/avif"
            elif brand in (b"heic", b"heix", b"hevc", b"mif1"):
                detected = "image/heic"
            elif clean_fallback.startswith("audio/"):
                detected = clean_fallback
            else:
                detected = "video/mp4"
        if detected and (not clean_fallback or clean_fallback == "application/octet-stream" or (detected.startswith("image/") and clean_fallback.startswith("image/"))):
            return detected
        if clean_fallback and clean_fallback != "application/octet-stream":
            return clean_fallback
        return detected or "application/octet-stream"

    def _store_media_bytes_cache(self, file_id: str, data: bytes, mime_type: str) -> None:
        if not file_id or not data or len(data) > 20 * 1024 * 1024:
            return
        self._media_bytes_cache[file_id] = (data, mime_type)
        self._media_bytes_cache.move_to_end(file_id)
        while len(self._media_bytes_cache) > 64 or sum(len(v[0]) for v in self._media_bytes_cache.values()) > 48 * 1024 * 1024:
            if len(self._media_bytes_cache) <= 1:
                break
            self._media_bytes_cache.popitem(last=False)

    @classmethod
    def _valid_photo_payload(cls, data: bytes, expected_mime: str) -> bool:
        """Accept only decodable raster images; reject truncated files and HTTP error bodies."""
        if not data:
            return False
        detected = cls._sniff_media_mime(data, "")
        if not detected.startswith("image/"):
            return False

        # AVIF/HEIC decoding is not available in every Pillow build.
        if detected in {"image/avif", "image/heic"}:
            if len(data) < 32 or data[4:8] != b"ftyp":
                return False
            return data[8:12] in {b"avif", b"avis", b"heic", b"heix", b"hevc", b"mif1"}

        try:
            from PIL import Image

            with Image.open(io.BytesIO(data)) as probe:
                if (probe.format or "").upper() not in {"JPEG", "PNG", "GIF", "WEBP", "BMP"}:
                    return False
                if probe.width <= 0 or probe.height <= 0:
                    return False
                probe.verify()
            # verify() checks the container; load() forces actual pixel decoding.
            with Image.open(io.BytesIO(data)) as decoded:
                decoded.load()
            return True
        except (ImportError, OSError, ValueError, SyntaxError):
            return False

    async def _download_telegram_file_bytes(self, bot: Bot, file_id: str, *, attempts: int = 3, photo_mime: str = "") -> bytes | None:
        last_exc: Exception | None = None
        for attempt in range(max(1, attempts)):
            now = time.monotonic()
            cached = self._file_path_cache.get(file_id)
            file_path = cached[0] if cached and cached[1] > now else None
            try:
                if not file_path:
                    tg_file = await bot.get_file(file_id)
                    if not tg_file or not tg_file.file_path:
                        return None
                    file_path = tg_file.file_path
                    self._file_path_cache[file_id] = (file_path, time.monotonic() + FILE_PATH_CACHE_TTL)
                buf = io.BytesIO()
                await bot.download_file(file_path, destination=buf)
                raw = buf.getvalue()
                if raw and (not photo_mime or self._valid_photo_payload(raw, photo_mime)):
                    return raw
                # Пустой или невалидный ответ — сбрасываем file_path и повторяем.
                self._file_path_cache.pop(file_id, None)
                last_exc = RuntimeError("Invalid media payload from Telegram")
            except Exception as exc:
                # При сбое сбрасываем возможный протухший file_path перед следующей попыткой
                self._file_path_cache.pop(file_id, None)
                last_exc = exc
            if attempt + 1 < attempts:
                await asyncio.sleep(0.35 * (attempt + 1))
        if last_exc is not None:
            raise last_exc
        return None

    def _media_disk_cache_path(self, file_id: str) -> Path:
        key = hashlib.sha256(str(file_id).encode("utf-8")).hexdigest()
        return self._media_disk_cache_dir / (key + ".cache")

    def _read_media_disk_cache(self, file_id: str) -> tuple[bytes, str] | None:
        try:
            path = self._media_disk_cache_path(file_id)
            with path.open("rb") as stream:
                header = stream.readline(128).decode("ascii", errors="ignore").strip()
                raw = stream.read()
            if not raw or not header.startswith(("image/", "video/", "audio/")):
                return None
            try:
                os.utime(path, None)
            except OSError:
                pass
            return raw, header
        except (OSError, ValueError):
            return None

    def _write_media_disk_cache(self, file_id: str, data: bytes, mime_type: str) -> None:
        if not file_id or not data or len(data) > 20 * 1024 * 1024:
            return
        mime = (mime_type or "application/octet-stream").split(";", 1)[0].strip().lower()
        if not mime.startswith(("image/", "video/", "audio/")):
            return
        path = self._media_disk_cache_path(file_id)
        tmp = path.with_name(path.name + f".{os.getpid()}.{threading.get_ident()}.tmp")
        try:
            path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            with tmp.open("wb") as stream:
                stream.write(mime.encode("ascii", errors="ignore") + b"\n")
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            try:
                os.chmod(tmp, 0o600)
            except OSError:
                pass
            os.replace(tmp, path)
            entries = sorted(
                (p for p in path.parent.glob("*.cache") if p.is_file()),
                key=lambda p: p.stat().st_mtime,
            )
            total = sum(p.stat().st_size for p in entries)
            for old_path in entries:
                if total <= self._media_disk_cache_limit:
                    break
                if old_path == path:
                    continue
                size = old_path.stat().st_size
                old_path.unlink(missing_ok=True)
                total -= size
        except OSError:
            logger.debug("Не удалось записать локальный кэш медиа", exc_info=True)
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass

    def ensure_started(self) -> tuple[asyncio.AbstractEventLoop, Settings, Bot, Dispatcher]:
        if not self._started:
            with self._init_lock:
                if not self._started:
                    loop = asyncio.new_event_loop()
                    ready = threading.Event()

                    runner_errors: list[BaseException] = []

                    def _runner() -> None:
                        try:
                            asyncio.set_event_loop(loop)
                            # Signal readiness from inside the running loop, not before run_forever().
                            loop.call_soon(ready.set)
                            loop.run_forever()
                        except BaseException as exc:
                            runner_errors.append(exc)
                            logger.exception("Поток event loop FrankPhoto аварийно завершился")
                            ready.set()

                    loop_thread = threading.Thread(target=_runner, name="photobot-loop", daemon=True)
                    loop_thread.start()
                    if not ready.wait(timeout=10):
                        raise RuntimeError("Event loop FrankPhoto не запустился за 10 секунд")
                    if runner_errors:
                        raise RuntimeError("Поток event loop FrankPhoto завершился с ошибкой") from runner_errors[0]

                    settings = Settings.from_env()

                    async def _init_bot() -> tuple[Bot, Dispatcher]:
                        bot = create_bot(settings)
                        dp = create_dispatcher(settings, enable_album_middleware=True)

                        async def _post_init_bot() -> None:
                            try:
                                me = await asyncio.wait_for(bot.get_me(), timeout=15)
                                self.bot_username = me.username or ""
                            except Exception as exc:
                                logger.warning("Фоновый get_me() не завершился вовремя: %s", exc)
                            if settings.public_base_url.startswith("https://"):
                                try:
                                    await asyncio.wait_for(
                                        bot.set_chat_menu_button(
                                            menu_button=MenuButtonWebApp(
                                                text="Открыть FrankPhoto",
                                                web_app=WebAppInfo(url=f"{settings.public_base_url}/app"),
                                            )
                                        ),
                                        timeout=15,
                                    )
                                except Exception as exc:
                                    logger.warning("Не удалось обновить Menu Button: %s", exc)

                        asyncio.create_task(_post_init_bot())
                        return bot, dp

                    init_future = asyncio.run_coroutine_threadsafe(_init_bot(), loop)
                    try:
                        # Dispatcher construction is synchronous and may take longer on a cold VDS.
                        bot, dp = init_future.result(timeout=60)
                    except TimeoutError as exc:
                        init_future.cancel()
                        raise RuntimeError(
                            "Инициализация Bot/Dispatcher не завершилась за 60 секунд; "
                            "проверьте импорты и блокирующий код при создании Dispatcher."
                        ) from exc
                    self.loop = loop
                    self.settings = settings
                    self.bot = bot
                    self.dp = dp
                    self.subtitle_service = SubtitleService(
                        subtitle_service_url=settings.subtitle_service_url,
                        subtitle_service_token=settings.subtitle_service_token,
                        hf_api_token=settings.hf_api_token,
                        hf_asr_model=settings.hf_asr_model,
                        builtin_translate_enabled=settings.builtin_translate_enabled,
                        local_whisper_enabled=settings.local_whisper_enabled,
                        local_whisper_model=settings.local_whisper_model,
                        groq_api_key=settings.groq_api_key,
                        groq_asr_model=settings.groq_asr_model,
                        openai_api_key=settings.openai_api_key,
                        openai_base_url=settings.openai_base_url,
                        asr_model=settings.asr_model,
                        translate_model=settings.translate_model,
                        gemini_api_key=settings.gemini_api_key,
                        gemini_model=settings.gemini_model,
                        libretranslate_url=settings.libretranslate_url,
                        libretranslate_api_key=settings.libretranslate_api_key,
                        cache_dir=settings.subtitle_cache_dir,
                    )
                    self._started = True

                    async def _startup_backfill() -> None:
                        await asyncio.sleep(25.0)
                        while getattr(dp.get("admin_suite"), "_recovery_running", False):
                            await asyncio.sleep(5.0)
                        try:
                            storage_bf: TelegramChannelStorage = dp["storage"]
                            self.media_pipeline.ensure_workers(process_coro=self._run_media_pipeline_task)
                            pending_list = await storage_bf.list_videos_needing_subtitles(bot, limit=10)
                            for p_code, p_idx, p_uid in pending_list:
                                self.media_pipeline.enqueue(album_code=p_code, media_idx=p_idx, file_unique_id=p_uid)
                            if pending_list:
                                logger.info("Запущена фоновая подготовка субтитров для %s видео.", len(pending_list))
                        except Exception as exc:
                            logger.warning("Ошибка фонового дозаполнения субтитров: %s", exc)

                    asyncio.run_coroutine_threadsafe(_startup_backfill(), loop)

        assert self.loop and self.settings and self.bot and self.dp
        return self.loop, self.settings, self.bot, self.dp

    def run(self, coro: Any, timeout: float = 25.0) -> Any:
        loop, _, _, _ = self.ensure_started()
        return asyncio.run_coroutine_threadsafe(coro, loop).result(timeout=timeout)

    def schedule_update(self, payload: dict[str, Any]) -> None:
        loop, _, bot, dp = self.ensure_started()

        async def _feed() -> None:
            update = Update.model_validate(payload, context={"bot": bot})
            await dp.feed_update(bot, update)

        fut = asyncio.run_coroutine_threadsafe(_feed(), loop)
        fut.add_done_callback(
            lambda f: logger.exception("Ошибка webhook update: %s", f.exception()) if f.exception() else None
        )

    def notify_telegram_async(self, recipient_id: int | None, text: str, album_code: str) -> None:
        """Отправляет пользователю уведомление в Telegram в фоне (не замедляя ответ Mini App)."""
        if not recipient_id:
            return
        loop, settings, bot, _ = self.ensure_started()

        async def _send() -> None:
            kb = None
            if settings.public_base_url.startswith("https://"):
                url = f"{settings.public_base_url}/app?startapp={album_code}"
                kb = InlineKeyboardMarkup(
                    inline_keyboard=[
                        [InlineKeyboardButton(text="Открыть альбом", web_app=WebAppInfo(url=url))]
                    ]
                )
            try:
                await bot.send_message(
                    chat_id=recipient_id,
                    text=f"🔔 {html.escape(text)}",
                    reply_markup=kb,
                )
            except Exception as exc:
                logger.debug("Не удалось отправить уведомление пользователю %s: %s", recipient_id, exc)

        asyncio.run_coroutine_threadsafe(_send(), loop)

    def warm_media_cache(self, items: list[Any], files: list[tuple[str, bytes, str]]) -> None:
        """Сразу кладёт только что загруженные файлы в LRU-кэш, чтобы не качать их обратно из Telegram."""
        for item, (_, raw_bytes, mime_type) in zip(items, files):
            if item.file_id and len(raw_bytes) <= 20 * 1024 * 1024:
                self._media_bytes_cache[item.file_id] = (raw_bytes, mime_type or item.mime_type or "image/jpeg")
                self._media_bytes_cache.move_to_end(item.file_id)
                while len(self._media_bytes_cache) > 24 or sum(len(v[0]) for v in self._media_bytes_cache.values()) > 48 * 1024 * 1024:
                    if len(self._media_bytes_cache) <= 1:
                        break
                    self._media_bytes_cache.popitem(last=False)

    async def _run_media_pipeline_task(self, task: MediaPipelineTask) -> None:
        """Фоновый воркер: метаданные -> распознавание речи -> автоперевод субтитров (ru, en) -> сохранение в индекс."""
        if not self.bot or not self.dp or not self.subtitle_service:
            return
        bot = self.bot
        storage: TelegramChannelStorage = self.dp["storage"]
        sub_svc = self.subtitle_service
        rec = await storage.get_publication_by_code(bot, task.album_code)
        if rec is None or task.media_idx < 0 or task.media_idx >= len(rec.items):
            return
        item = rec.items[task.media_idx]
        if item.media_type != "video":
            return
        # Не конкурируем с активной загрузкой файлов за RAM Render Free (512 МБ)
        for _ in range(30):
            if (time.time() - float(self._last_upload_activity_ts or 0.0)) >= 20.0:
                break
            await asyncio.sleep(2.0)

        meta_update: dict[str, Any] | None = None
        fetched_media_bytes: bytes | None = None
        need_meta = float(item.duration_sec or 0.0) <= 0.0
        need_mod = str(getattr(rec, "content_rating_version", "") or "") != ANALYZER_VERSION
        if need_meta or need_mod:
            await storage.update_media_processing_state(
                bot, task.album_code, task.media_idx, status="processing", message="Обработка видео…"
            )
            media = await asyncio.to_thread(self.fetch_media_bytes, task.album_code, str(task.media_idx), download=False, thumb=False)
            if media is not None:
                fetched_media_bytes = media[0]
                if need_meta:
                    meta_update = await asyncio.to_thread(probe_video_metadata, fetched_media_bytes)
                    await storage.update_media_processing_state(
                        bot, task.album_code, task.media_idx, status="processing", message="Метаданные готовы", meta=meta_update
                    )
                if need_mod:
                    try:
                        mod_res = await asyncio.to_thread(self.content_moderator.analyze_video_bytes, fetched_media_bytes)
                        if mod_res.frames_analyzed > 0:
                            # Пограничный needs_review без внешней/ONNX-модели не должен скрывать видео от других пользователей
                            eff_rating = "safe" if (mod_res.rating == "needs_review" and not getattr(self.content_moderator, "onnx_available", False)) else mod_res.rating
                            eff_label = "Без возрастных ограничений" if eff_rating == "safe" else mod_res.label
                            await storage.update_publication_content_rating(
                                bot,
                                task.album_code,
                                rating=eff_rating,
                                label=eff_label,
                                score=mod_res.score,
                                version=mod_res.version,
                                frames=mod_res.frames_analyzed,
                            )
                        else:
                            logger.warning("Не удалось извлечь кадры для модерации %s[%s], оставляем публикацию видимой", task.album_code, task.media_idx)
                    except Exception as mod_exc:
                        logger.warning("Ошибка локальной модерации видео %s[%s]: %s", task.album_code, task.media_idx, mod_exc)
                fetched_media_bytes = None

        prov = sub_svc.get_provider_status()
        persisted_tracks: list[dict[str, Any]] = []
        if prov.get("asr_configured") and not item.subtitles:
            await storage.update_media_processing_state(
                bot, task.album_code, task.media_idx, status="processing", message="Подготовка субтитров…"
            )

            async def _fetch_bytes() -> tuple[bytes, str] | None:
                return await asyncio.to_thread(
                    self.fetch_media_bytes, task.album_code, str(task.media_idx), download=False, thumb=False
                )

            orig_job = sub_svc.ensure_auto_subtitles(
                album_code=task.album_code,
                media_idx=task.media_idx,
                media_item=item,
                fetch_media_coro_factory=_fetch_bytes,
            )
            if orig_job is not None:
                for _ in range(180):
                    cur_j = sub_svc.get_job(orig_job.job_id)
                    if cur_j is None or cur_j.status != "processing":
                        break
                    await asyncio.sleep(1.0)
                cur_j = sub_svc.get_job(orig_job.job_id)
                if cur_j and cur_j.status == "ready" and cur_j.track_id:
                    orig_tr = sub_svc.get_track_vtt(task.album_code, task.media_idx, item, cur_j.track_id)
                    if orig_tr:
                        persisted_tracks.append({
                            "id": orig_tr.id,
                            "lang": orig_tr.lang,
                            "label": orig_tr.label,
                            "source": orig_tr.source,
                            "source_lang": orig_tr.source_lang,
                            "vtt_text": orig_tr.vtt_text,
                        })
                        if prov.get("translate_configured"):
                            await storage.update_media_processing_state(
                                bot, task.album_code, task.media_idx, status="subtitles_ready", message="Субтитры готовы, выполняется перевод…", subtitles_add=persisted_tracks
                            )
                            for tgt_lang in self.media_pipeline.pretranslate_langs:
                                if tgt_lang == (orig_tr.lang or "").lower():
                                    continue
                                try:
                                    tr_job = sub_svc.start_generate_job(
                                        album_code=task.album_code,
                                        media_idx=task.media_idx,
                                        media_item=item,
                                        mode="translate",
                                        source_lang=orig_tr.lang or "auto",
                                        target_lang=tgt_lang,
                                        fetch_media_coro_factory=_fetch_bytes,
                                    )
                                    for _ in range(60):
                                        tj = sub_svc.get_job(tr_job.job_id)
                                        if tj is None or tj.status != "processing":
                                            break
                                        await asyncio.sleep(0.5)
                                    tj = sub_svc.get_job(tr_job.job_id)
                                    if tj and tj.status == "ready" and tj.track_id:
                                        tr_obj = sub_svc.get_track_vtt(task.album_code, task.media_idx, item, tj.track_id)
                                        if tr_obj:
                                            persisted_tracks.append({
                                                "id": tr_obj.id,
                                                "lang": tr_obj.lang,
                                                "label": tr_obj.label,
                                                "source": tr_obj.source,
                                                "source_lang": tr_obj.source_lang,
                                                "vtt_text": tr_obj.vtt_text,
                                            })
                                except Exception:
                                    pass

        final_status = "ready"
        final_msg = "Готово"
        if not persisted_tracks and not item.subtitles and sub_svc._is_no_speech_cached(sub_svc.media_key(task.album_code, task.media_idx, item)):
            final_status = "no_speech"
            final_msg = "Речь не обнаружена"
        await storage.update_media_processing_state(
            bot,
            task.album_code,
            task.media_idx,
            status=final_status,
            message=final_msg,
            meta=meta_update,
            subtitles_add=persisted_tracks or None,
        )
        gc.collect()

    def schedule_auto_subtitles_for_items(self, rec: Any, start_idx: int = 0) -> None:
        """Ставит новые видео публикации в асинхронную очередь фоновой обработки (метаданные + субтитры + переводы)."""
        if not self.loop:
            return

        async def _enqueue_all() -> None:
            self.media_pipeline.ensure_workers(process_coro=self._run_media_pipeline_task)
            for idx in range(max(0, start_idx), len(rec.items)):
                item = rec.items[idx]
                if getattr(item, "media_type", "") != "video":
                    continue
                self.media_pipeline.enqueue(
                    album_code=rec.code,
                    media_idx=idx,
                    file_unique_id=str(getattr(item, "file_unique_id", "") or getattr(item, "file_id", "")),
                )

        asyncio.run_coroutine_threadsafe(_enqueue_all(), self.loop)

    def fetch_media_bytes(
        self,
        code: str,
        key: str,
        *,
        download: bool = False,
        thumb: bool = False,
        quality: str = "",
        viewer_id: int | None = None,
    ) -> tuple[bytes, str] | None:
        _, settings, bot, dp = self.ensure_started()
        if decode_publication_code(code, settings.link_secret) is None:
            return None
        storage: TelegramChannelStorage = dp["storage"]

        # Для крупных чанкованных видео (>18 МБ) собираем все чанки, чтобы PyAV/Whisper получил полную дорожку и moov-атом
        if not thumb and not quality:
            meta_chk = self.fetch_media_item_meta(code, key, download=download, thumb=False)
            if meta_chk is not None and meta_chk.chunk_file_ids and 0 < int(meta_chk.file_size or 0) <= 120 * 1024 * 1024:
                parts_buf: list[bytes] = []
                for cfid in meta_chk.chunk_file_ids:
                    cb = self.fetch_telegram_chunk_bytes(cfid)
                    if not cb:
                        parts_buf = []
                        break
                    parts_buf.append(cb)
                if parts_buf:
                    return b"".join(parts_buf), (meta_chk.mime_type or "video/mp4")

        async def _download() -> tuple[bytes, str] | None:
            rec = await storage.get_publication_by_code(bot, code)
            if rec is None:
                return None
            if download and not rec.allow_download:
                raise PermissionDeniedError("Автор запретил скачивание фотографий этого альбома.")

            if key == "cover":
                item = rec.cover_item or (rec.items[rec.cover_index] if rec.items else None)
            elif key.isdigit():
                idx = int(key)
                item = rec.items[idx] if 0 <= idx < len(rec.items) else None
            else:
                return None

            if item is None:
                return None

            if thumb:
                if item.thumb_file_id:
                    target_fid = item.thumb_file_id
                    target_mime = item.thumb_mime_type or "image/jpeg"
                elif item.media_type == "video":
                    cached_th = self._auto_thumb_cache.get(item.file_id)
                    if cached_th is not None:
                        self._auto_thumb_cache.move_to_end(item.file_id)
                        return cached_th
                    # Скачиваем видео (или первые чанки для >18 МБ) и извлекаем нечёрный кадр на сервере
                    vid_bytes: bytes | None = None
                    if item.file_id in self._media_bytes_cache:
                        vid_bytes = self._media_bytes_cache[item.file_id][0]
                    elif item.chunk_file_ids:
                        parts_th: list[bytes] = []
                        acc_sz = 0
                        for cfid in item.chunk_file_ids:
                            cb = await asyncio.to_thread(self.fetch_telegram_chunk_bytes, cfid)
                            if not cb:
                                break
                            parts_th.append(cb)
                            acc_sz += len(cb)
                            if acc_sz >= 18 * 1024 * 1024:
                                break
                        if parts_th:
                            vid_bytes = b"".join(parts_th)
                    else:
                        now_v = time.monotonic()
                        c_fp = self._file_path_cache.get(item.file_id)
                        v_path = c_fp[0] if c_fp and c_fp[1] > now_v else None
                        if not v_path:
                            tg_vf = await bot.get_file(item.file_id)
                            if tg_vf.file_path:
                                v_path = tg_vf.file_path
                                self._file_path_cache[item.file_id] = (v_path, now_v + FILE_PATH_CACHE_TTL)
                        if v_path:
                            vbuf = io.BytesIO()
                            await bot.download_file(v_path, destination=vbuf)
                            vid_bytes = vbuf.getvalue()
                            if len(vid_bytes) <= 20 * 1024 * 1024:
                                self._media_bytes_cache[item.file_id] = (vid_bytes, item.mime_type or "video/mp4")
                                self._media_bytes_cache.move_to_end(item.file_id)
                                while len(self._media_bytes_cache) > 12:
                                    self._media_bytes_cache.popitem(last=False)
                    if not vid_bytes:
                        return None
                    jpg = await asyncio.to_thread(_extract_bright_video_thumb_jpeg, vid_bytes, item.mime_type or "video/mp4")
                    if not jpg:
                        return None
                    res_th = (jpg, "image/jpeg")
                    self._auto_thumb_cache[item.file_id] = res_th
                    self._auto_thumb_cache.move_to_end(item.file_id)
                    while len(self._auto_thumb_cache) > 48:
                        self._auto_thumb_cache.popitem(last=False)
                    return res_th
                else:
                    return None
            else:
                target_fid = item.file_id
                target_mime = item.mime_type or "image/jpeg"
                if quality:
                    q_norm = quality.strip().lower()
                    for qv in (getattr(item, "quality_variants", None) or []):
                        if isinstance(qv, dict) and str(qv.get("label", "")).strip().lower() == q_norm and qv.get("file_id"):
                            target_fid = str(qv["file_id"])
                            target_mime = str(qv.get("mime_type", target_mime) or target_mime)
                            break

            # Validate only publication photos and image thumbnails, not video/audio data.
            photo_mime = target_mime if thumb or item.media_type == "photo" else ""

            def valid_cached(cached: tuple[bytes, str] | None) -> tuple[bytes, str] | None:
                if cached is None or not cached[0]:
                    return None
                if not photo_mime:
                    return cached
                if not self._valid_photo_payload(cached[0], photo_mime):
                    return None
                return cached[0], self._sniff_media_mime(cached[0], photo_mime)

            # 1. Сначала проверяем RAM и локальный дисковый кэш — без обращения к Telegram API.
            if target_fid in self._media_bytes_cache:
                cached = valid_cached(self._media_bytes_cache[target_fid])
                if cached is not None:
                    self._media_bytes_cache.move_to_end(target_fid)
                    return cached
                self._media_bytes_cache.pop(target_fid, None)

            disk_cached = valid_cached(await asyncio.to_thread(self._read_media_disk_cache, target_fid))
            if disk_cached is not None:
                self._store_media_bytes_cache(target_fid, disk_cached[0], disk_cached[1])
                return disk_cached

            # 2. Дедупликация параллельных скачиваний одного и того же file_id.
            fid_lock = self._inflight_media_async_locks.get(target_fid)
            if fid_lock is None:
                fid_lock = asyncio.Lock()
                self._inflight_media_async_locks[target_fid] = fid_lock
            try:
                async with fid_lock:
                    if target_fid in self._media_bytes_cache:
                        cached = valid_cached(self._media_bytes_cache[target_fid])
                        if cached is not None:
                            self._media_bytes_cache.move_to_end(target_fid)
                            return cached
                        self._media_bytes_cache.pop(target_fid, None)

                    disk_cached = valid_cached(await asyncio.to_thread(self._read_media_disk_cache, target_fid))
                    if disk_cached is not None:
                        self._store_media_bytes_cache(target_fid, disk_cached[0], disk_cached[1])
                        return disk_cached

                    raw = await self._download_telegram_file_bytes(bot, target_fid, attempts=3, photo_mime=photo_mime)
                    if not raw:
                        return None
                    resolved_mime = self._sniff_media_mime(raw, target_mime)
                    result = (raw, resolved_mime)
                    if len(raw) <= 20 * 1024 * 1024:
                        self._store_media_bytes_cache(target_fid, raw, resolved_mime)
                        await asyncio.to_thread(self._write_media_disk_cache, target_fid, raw, resolved_mime)
                    return result
            finally:
                if not fid_lock.locked() and len(self._inflight_media_async_locks) > 256:
                    self._inflight_media_async_locks.pop(target_fid, None)

        return self.run(_download(), timeout=35.0)


    def fetch_media_item_meta(
        self,
        code: str,
        key: str,
        *,
        download: bool = False,
        thumb: bool = False,
    ) -> MediaItem | None:
        _, settings, bot, dp = self.ensure_started()
        if decode_publication_code(code, settings.link_secret) is None:
            return None
        storage: TelegramChannelStorage = dp["storage"]

        async def _get() -> MediaItem | None:
            rec = await storage.get_publication_by_code(bot, code)
            if rec is None:
                return None
            if download and not rec.allow_download:
                raise PermissionDeniedError("Автор запретил скачивание файлов этого альбома.")
            if key == "cover":
                return rec.cover_item or (rec.items[rec.cover_index] if rec.items else None)
            if key.isdigit():
                idx = int(key)
                return rec.items[idx] if 0 <= idx < len(rec.items) else None
            return None

        return self.run(_get(), timeout=20.0)

    def fetch_profile_track_media_item(self, user_id: int, track_id: str, *, is_cover: bool = False) -> Any | None:
        _, _, bot, dp = self.ensure_started()
        storage: TelegramChannelStorage = dp["storage"]
        return self.run(storage.get_profile_track_media_item(bot, user_id, track_id, is_cover=is_cover), timeout=15.0)

    def fetch_profile_media_item(self, user_id: int, slot: str) -> Any | None:
        _, _, bot, dp = self.ensure_started()
        storage: TelegramChannelStorage = dp["storage"]
        return self.run(storage.get_profile_media_item(bot, user_id, slot), timeout=15.0)

    def fetch_profile_media_bytes(self, user_id: int, slot: str) -> tuple[bytes, str] | None:
        _, _, bot, dp = self.ensure_started()
        storage: TelegramChannelStorage = dp["storage"]
        ref = self.run(storage.get_profile_media_ref(bot, user_id, slot), timeout=15.0)
        if not ref:
            return None
        file_id, mime_type = ref
        cached = self._media_bytes_cache.get(file_id)
        if cached is not None:
            self._media_bytes_cache.move_to_end(file_id)
            return cached
        disk_cached = self._read_media_disk_cache(file_id)
        if disk_cached is not None:
            self._store_media_bytes_cache(file_id, disk_cached[0], disk_cached[1])
            return disk_cached
        raw = self.fetch_telegram_chunk_bytes(file_id)
        if not raw:
            return None
        resolved_mime = self._sniff_media_mime(raw, mime_type)
        self._store_media_bytes_cache(file_id, raw, resolved_mime)
        self._write_media_disk_cache(file_id, raw, resolved_mime)
        return raw, resolved_mime

    def fetch_telegram_chunk_bytes(self, file_id: str) -> bytes | None:
        """Скачивает один 16 МБ чанк из Telegram с LRU-кешем (макс. 4 чанка в RAM) и дедупликацией параллельных запросов."""
        if file_id in self._chunk_bytes_cache:
            self._chunk_bytes_cache.move_to_end(file_id)
            return self._chunk_bytes_cache[file_id]

        with self._inflight_chunk_guard:
            fid_lock = self._inflight_chunk_locks.get(file_id)
            if fid_lock is None:
                fid_lock = threading.Lock()
                self._inflight_chunk_locks[file_id] = fid_lock

        with fid_lock:
            if file_id in self._chunk_bytes_cache:
                self._chunk_bytes_cache.move_to_end(file_id)
                return self._chunk_bytes_cache[file_id]
            return self._fetch_telegram_chunk_bytes_locked(file_id)

    def _fetch_telegram_chunk_bytes_locked(self, file_id: str) -> bytes | None:
        _, _, bot, _ = self.ensure_started()

        async def _dl() -> bytes | None:
            return await self._download_telegram_file_bytes(bot, file_id, attempts=3)

        raw = self.run(_dl(), timeout=60.0)
        if raw is not None:
            self._chunk_bytes_cache[file_id] = raw
            self._chunk_bytes_cache.move_to_end(file_id)
            while len(self._chunk_bytes_cache) > 4:
                self._chunk_bytes_cache.popitem(last=False)
        return raw

    def warm_prefetch_batch(self, album_codes: list[str], author_ids: list[int]) -> dict[str, int]:
        """Фоново прогревает file_path и байтовый кэш первых изображений ленты."""
        clean_codes = [str(c).strip() for c in (album_codes or []) if str(c).strip()][:5]
        clean_authors = [int(a) for a in (author_ids or []) if isinstance(a, int) or str(a).isdigit()][:4]
        if not clean_codes and not clean_authors:
            return {"queued_file_ids": 0}
        _, _, bot, dp = self.ensure_started()
        storage: TelegramChannelStorage = dp["storage"]

        async def _warm() -> int:
            await storage.ensure_loaded(bot)
            fids: list[str] = []
            image_targets: list[tuple[str, str]] = []
            chunk_targets: list[str] = []
            for code in clean_codes:
                rec = await storage.get_publication_by_code(bot, code)
                if not rec or not rec.items:
                    continue
                if rec.cover_item and rec.cover_item.file_id:
                    fids.append(rec.cover_item.file_id)
                    if rec.cover_item.media_type == "photo":
                        image_targets.append((rec.cover_item.file_id, rec.cover_item.mime_type or "image/jpeg"))
                # Альбом открывается с первого визуального элемента, а не обязательно с cover_index.
                first_item = next((it for it in rec.items if it.media_type != "audio"), rec.items[0])
                if first_item.thumb_file_id:
                    fids.append(first_item.thumb_file_id)
                    image_targets.append((first_item.thumb_file_id, first_item.thumb_mime_type or "image/jpeg"))
                if first_item.chunk_file_ids:
                    first_chunk_id = first_item.chunk_file_ids[0]
                    fids.append(first_chunk_id)
                    if len(chunk_targets) < 2:
                        chunk_targets.append(first_chunk_id)
                elif first_item.file_id:
                    fids.append(first_item.file_id)
                    if first_item.media_type == "photo":
                        # Прогреваем оригинал даже при наличии отдельной миниатюры:
                        # карточка уже быстрая, но без этого открытие самого поста ждёт Telegram.
                        image_targets.append((first_item.file_id, first_item.mime_type or "image/jpeg"))
            for aid in clean_authors:
                prof = storage.get_cached_profile(aid)
                if prof is None:
                    continue
                if prof.avatar_file_id:
                    fids.append(prof.avatar_file_id)
                if prof.banner_file_id:
                    fids.append(prof.banner_file_id)

            # Дедупликация и ограничение за один проход (макс. 12 file_id).
            now = time.monotonic()
            unique_fids: list[str] = []
            seen: set[str] = set()
            for fid in fids:
                if not fid or fid in seen:
                    continue
                seen.add(fid)
                cached = self._file_path_cache.get(fid)
                if cached and cached[1] > now + 60:
                    continue
                unique_fids.append(fid)
                if len(unique_fids) >= 12:
                    break
            warmed = 0
            for fid in unique_fids:
                try:
                    tg_f = await bot.get_file(fid)
                    if tg_f and tg_f.file_path:
                        self._file_path_cache[fid] = (tg_f.file_path, time.monotonic() + FILE_PATH_CACHE_TTL)
                        warmed += 1
                except Exception:
                    pass

            # Прогреваем именно байты миниатюр/первых фото, а не только Telegram file_path.
            # Тогда открытие карточки не ждёт отдельного скачивания из Telegram.
            seen_images: set[str] = set()
            for fid, mime in image_targets:
                if not fid or fid in seen_images or fid in self._media_bytes_cache:
                    continue
                seen_images.add(fid)
                if not str(mime).lower().startswith("image/"):
                    continue
                try:
                    raw = await self._download_telegram_file_bytes(bot, fid, attempts=1, photo_mime=mime)
                    if raw and len(raw) <= 20 * 1024 * 1024:
                        resolved_mime = self._sniff_media_mime(raw, mime)
                        self._store_media_bytes_cache(fid, raw, resolved_mime)
                        await asyncio.to_thread(self._write_media_disk_cache, fid, raw, resolved_mime)
                        warmed += 1
                except Exception:
                    pass
            # Для чанкованных видео Telegram отдаёт отдельный файл-чанк (обычно до 16 МБ).
            # Range-запрос браузера иначе вынуждает скачивать этот чанк в момент открытия поста.
            for fid in chunk_targets:
                if fid in self._chunk_bytes_cache:
                    self._chunk_bytes_cache.move_to_end(fid)
                    continue
                try:
                    raw_chunk = await self._download_telegram_file_bytes(bot, fid, attempts=1)
                    if raw_chunk:
                        self._chunk_bytes_cache[fid] = raw_chunk
                        self._chunk_bytes_cache.move_to_end(fid)
                        while len(self._chunk_bytes_cache) > 4:
                            self._chunk_bytes_cache.popitem(last=False)
                        warmed += 1
                except Exception:
                    pass
            return warmed

        if self.loop and self.loop.is_running():
            asyncio.run_coroutine_threadsafe(_warm(), self.loop)
            return {"queued_albums": len(clean_codes), "queued_authors": len(clean_authors)}
        return {"queued_albums": 0, "queued_authors": 0}

    def read_chunked_media_range(self, item: MediaItem, start: int, end: int) -> bytes:
        """Возвращает точный диапазон байт [start..end] из чанкованного видео, скачивая только нужные чанки."""
        csize = int(item.chunk_size or (16 * 1024 * 1024))
        total = int(item.file_size or 0)
        if not item.chunk_file_ids or total <= 0:
            return b""
        start = max(0, min(start, total - 1))
        end = max(start, min(end, total - 1))
        first_ci = start // csize
        last_ci = min(len(item.chunk_file_ids) - 1, end // csize)
        parts: list[bytes] = []
        for ci in range(first_ci, last_ci + 1):
            chunk_data = self.fetch_telegram_chunk_bytes(item.chunk_file_ids[ci])
            if not chunk_data:
                raise StorageError("Не удалось загрузить фрагмент видео из хранилища.")
            c_start_global = ci * csize
            s_off = max(0, start - c_start_global)
            e_off = min(len(chunk_data), (end - c_start_global) + 1)
            if e_off > s_off:
                parts.append(chunk_data[s_off:e_off])
        return b"".join(parts)

    def cleanup_old_upload_sessions(self) -> None:
        now = time.time()
        for uid in list(self._upload_sessions.keys()):
            sess = self._upload_sessions.get(uid)
            if sess and (now - float(sess.get("updated_at", 0))) > 3600:
                self.drop_upload_session(uid)

    def create_upload_session(self, user_id: int, filename: str, mime_type: str, total_size: int) -> dict[str, Any]:
        self.cleanup_old_upload_sessions()
        if total_size <= 0:
            raise ValidationError("Передан пустой файл.")
        try:
            free_disk = shutil.disk_usage(self._upload_dir).free
            if free_disk < total_size + (32 * 1024 * 1024):
                raise ValidationError(
                    "Недостаточно свободного места на диске сервера для временного файла — попробуйте позже."
                )
        except ValidationError:
            raise
        except Exception:
            pass
        upload_id = uuid.uuid4().hex
        self._last_upload_activity_ts = time.time()
        chunk_size = 2 * 1024 * 1024  # 2 МБ на один HTTP-чанк (стабильно на Render Free и мобильной сети)
        stage_path = self._upload_dir / f"{upload_id}.bin"
        stage_path.write_bytes(b"")
        sess = {
            "upload_id": upload_id,
            "user_id": user_id,
            "filename": filename or "media.bin",
            "mime_type": mime_type or "application/octet-stream",
            "total_size": int(total_size),
            "chunk_size": chunk_size,
            "total_chunks": max(1, (int(total_size) + chunk_size - 1) // chunk_size),
            "received_chunks": set(),
            "path": stage_path,
            "updated_at": time.time(),
        }
        self._upload_sessions[upload_id] = sess
        return {
            "upload_id": upload_id,
            "chunk_size": chunk_size,
            "total_chunks": sess["total_chunks"],
        }

    def write_upload_chunk(self, user_id: int, upload_id: str, chunk_index: int, raw_bytes: bytes) -> dict[str, Any]:
        sess = self._upload_sessions.get(upload_id)
        if not sess or sess["user_id"] != user_id:
            raise ValidationError("Сессия загрузки не найдена или истекла.")
        if chunk_index < 0 or chunk_index >= sess["total_chunks"]:
            raise ValidationError("Некорректный номер фрагмента загрузки.")
        if len(raw_bytes) > sess["chunk_size"] + 1024 * 1024:
            raise ValidationError("Слишком большой фрагмент загрузки.")
        offset = chunk_index * sess["chunk_size"]
        stage_path: Path = sess["path"]
        with stage_path.open("r+b") as fh:
            fh.seek(offset)
            fh.write(raw_bytes)
        sess["received_chunks"].add(chunk_index)
        sess["updated_at"] = time.time()
        self._last_upload_activity_ts = time.time()
        return {
            "upload_id": upload_id,
            "chunk_index": chunk_index,
            "received": len(sess["received_chunks"]),
            "total_chunks": sess["total_chunks"],
        }

    def get_ready_upload_session(self, user_id: int, upload_id: str) -> dict[str, Any]:
        sess = self._upload_sessions.get(upload_id)
        if not sess or sess["user_id"] != user_id:
            raise ValidationError("Загруженный файл не найден. Повторите загрузку.")
        stage_path: Path = sess["path"]
        if not stage_path.exists():
            raise ValidationError("Временный файл загрузки потерян. Повторите загрузку.")
        if len(sess["received_chunks"]) < sess["total_chunks"]:
            raise ValidationError("Загрузка файла не завершена. Нажмите «Продолжить загрузку».")
        return sess

    def drop_upload_session(self, upload_id: str) -> None:
        sess = self._upload_sessions.pop(upload_id, None)
        if sess:
            p_stage = sess.get("path")
            if isinstance(p_stage, Path) and p_stage.exists():
                try:
                    p_stage.unlink()
                except Exception:
                    pass

    def _cleanup_old_publish_jobs(self) -> None:
        now = time.time()
        for jid in list(self._publish_jobs.keys()):
            job = self._publish_jobs.get(jid)
            if job and (now - float(job.get("updated_at", 0))) > 3600:
                self._publish_jobs.pop(jid, None)

    def start_publish_job(
        self,
        *,
        user_id: int,
        coro_factory: Any,
        used_ids: list[str],
        is_append: bool = False,
        files_count: int = 1,
        loop_override: asyncio.AbstractEventLoop | None = None,
    ) -> dict[str, Any]:
        """Запускает публикацию/добавление файлов в фоне, чтобы HTTP-запрос не падал по таймауту Render."""
        self._cleanup_old_publish_jobs()
        job_id = uuid.uuid4().hex
        job: dict[str, Any] = {
            "job_id": job_id,
            "user_id": user_id,
            "status": "processing",
            "progress_text": f"Сохранение файлов ({files_count})…",
            "album": None,
            "error": "",
            "created_at": time.time(),
            "updated_at": time.time(),
        }
        self._publish_jobs[job_id] = job
        loop = loop_override or self.ensure_started()[0]

        async def _runner() -> None:
            try:
                rec = await coro_factory()
                start_idx = max(0, len(rec.items) - files_count) if is_append else 0
                try:
                    self.schedule_auto_subtitles_for_items(rec, start_idx)
                except Exception:
                    pass
                job["album"] = _album_to_detail(rec, user_id)
                job["status"] = "ready"
                job["progress_text"] = "Готово"
                job["updated_at"] = time.time()
                # Удаляем временные файлы с диска ТОЛЬКО после успешной публикации
                for uid in used_ids:
                    self.drop_upload_session(uid)
            except Exception as exc:
                logger.exception("Ошибка фоновой публикации %s: %s", job_id, exc)
                job["status"] = "error"
                job["error"] = str(exc) or "Не удалось сохранить публикацию."
                job["updated_at"] = time.time()

        asyncio.run_coroutine_threadsafe(_runner(), loop)
        return {
            "job_id": job_id,
            "status": "processing",
            "progress_text": job["progress_text"],
        }

    def get_publish_job(self, user_id: int, job_id: str) -> dict[str, Any]:
        job = self._publish_jobs.get(job_id)
        if not job or job.get("user_id") != user_id:
            raise ValidationError("Задача публикации не найдена или истекла.")
        return {
            "job_id": job["job_id"],
            "status": job["status"],
            "progress_text": job.get("progress_text", ""),
            "album": job.get("album"),
            "error": job.get("error", ""),
        }

_RUNTIME = _AsyncRuntime()


def _mime_to_ext(mime_type: str) -> str:
    return {
        "image/jpeg": "jpg",
        "image/jpg": "jpg",
        "image/png": "png",
        "image/avif": "avif",
        "image/heic": "heic",
        "image/webp": "webp",
        "image/gif": "gif",
        "video/mp4": "mp4",
        "video/webm": "webm",
        "video/quicktime": "mov",
        "audio/mpeg": "mp3",
        "audio/mp3": "mp3",
        "audio/mp4": "m4a",
        "audio/x-m4a": "m4a",
        "audio/ogg": "ogg",
        "audio/wav": "wav",
        "audio/flac": "flac",
    }.get(mime_type.lower(), "bin")


class handler(BaseHTTPRequestHandler):
    """HTTP-обработчик Webhook, Telegram Mini App (SPA-fallback) и REST API."""

    def _auth_user(self, *, required: bool = True) -> TelegramWebAppUser | None:
        _, settings, _, _ = _RUNTIME.ensure_started()
        raw_init = self.headers.get("X-Telegram-Init-Data", "").strip()
        raw_token = self.headers.get("X-Telegram-Auth-Token", "").strip()
        if raw_init:
            try:
                return verify_telegram_init_data(raw_init, settings.bot_token)
            except AuthError:
                if not raw_token:
                    raise
        if raw_token:
            return verify_signed_user_token(raw_token, settings.bot_token)
        if not required:
            return None
        raise AuthError("Требуется вход через Telegram.")

    def _read_json_body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length > 0 else b"{}"
        data = json.loads(raw.decode("utf-8"))
        return data if isinstance(data, dict) else {}

    def _send_html(self, html_text: str, status_code: int = 200) -> None:
        body = html_text.encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, status_code: int, data: dict[str, Any]) -> None:
        try:
            dp_m = _RUNTIME.dp
            suite_m = dp_m.get("admin_suite") if dp_m is not None else None
            if suite_m is not None:
                req_t0 = getattr(self, "_req_started_mono", None)
                dur_ms = (time.monotonic() - req_t0) * 1000.0 if req_t0 else 1.0
                suite_m.metrics.record_request(status_code, dur_ms, path=getattr(self, "path", ""))
        except Exception:
            pass
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _handle_api_error(self, exc: Exception) -> None:
        if isinstance(exc, AuthError):
            self._send_json(401, {"ok": False, "error": str(exc)})
        elif isinstance(exc, PermissionDeniedError):
            self._send_json(403, {"ok": False, "error": str(exc)})
        elif isinstance(exc, (ValidationError, PublicationLimitError)):
            self._send_json(400, {"ok": False, "error": str(exc)})
        elif isinstance(exc, StorageError):
            self._send_json(400, {"ok": False, "error": str(exc)})
        elif isinstance(exc, TimeoutError):
            self._send_json(504, {"ok": False, "error": "Хранилище Telegram отвечало слишком долго (504). Данные в редакторе сохранены — нажмите «Сохранить» ещё раз."})
        else:
            logger.exception("API error: %s", exc)
            self._send_json(500, {"ok": False, "error": f"Ошибка сервера ({type(exc).__name__}). Попробуйте ещё раз."})

    def do_HEAD(self) -> None:  # noqa: N802
        parsed = urlsplit(self.path)
        raw_path = parsed.path.rstrip("/") or "/"
        path_lower = raw_path.lower()
        query = parse_qs(parsed.query)
        if path_lower in {"/health", "/api/health"}:
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if raw_path.startswith("/media/"):
            parts = raw_path.removeprefix("/media/").split("/")
            if len(parts) == 2:
                try:
                    download = query.get("download", ["0"])[0] == "1"
                    thumb = query.get("thumb", ["0"])[0] == "1"
                    quality = query.get("quality", [""])[0].strip()
                    viewer = self._auth_user(required=False)
                    if not thumb and not quality:
                        meta_item = _RUNTIME.fetch_media_item_meta(parts[0], parts[1], download=download, thumb=False)
                        if meta_item is not None and meta_item.file_size > 0:
                            self.send_response(200)
                            self.send_header("Content-Type", meta_item.mime_type or "video/mp4")
                            self.send_header("Accept-Ranges", "bytes")
                            self.send_header("Content-Length", str(int(meta_item.file_size)))
                            self.send_header("Access-Control-Allow-Origin", "*")
                            self.send_header("Access-Control-Expose-Headers", "Content-Range, Accept-Ranges, Content-Length")
                            self.send_header("Cache-Control", "public, max-age=86400")
                            self.end_headers()
                            return
                    media = _RUNTIME.fetch_media_bytes(
                        parts[0], parts[1], download=download, thumb=thumb, quality=quality, viewer_id=viewer.id if viewer else None
                    )
                    if media is not None:
                        data, mime_type = media
                        self.send_response(200)
                        self.send_header("Content-Type", mime_type)
                        self.send_header("Accept-Ranges", "bytes")
                        self.send_header("Content-Length", str(len(data)))
                        self.send_header("Access-Control-Allow-Origin", "*")
                        self.send_header("Access-Control-Expose-Headers", "Content-Range, Accept-Ranges, Content-Length")
                        self.send_header("Cache-Control", "public, max-age=86400")
                        self.end_headers()
                        return
                except Exception:
                    pass
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        self._req_started_mono = time.monotonic()
        parsed = urlparse(self.path)
        raw_path = parsed.path.rstrip("/") or "/"
        path_lower = raw_path.lower()
        query = parse_qs(parsed.query)

        if path_lower == "/manifest.json":
            self._send_json(
                200,
                {
                    "name": "FrankPhoto",
                    "short_name": "FrankPhoto",
                    "start_url": "/app",
                    "display": "standalone",
                    "background_color": "#0b0b0d",
                    "theme_color": "#0b0b0d",
                    "orientation": "any",
                },
            )
            return

        if path_lower in {"/api/webhook", "/health"}:
            self._send_json(200, {"status": "ok", "service": "telegram-photobot", "mode": "miniapp+webhook"})
            return

        if path_lower.startswith("/api/") or path_lower.startswith("/media/"):
            try:
                _, settings, bot, dp = _RUNTIME.ensure_started()
                storage: TelegramChannelStorage = dp["storage"]

                if path_lower.startswith("/media/comment/"):
                    parts = raw_path.removeprefix("/media/comment/").split("/")
                    if len(parts) == 3 and parts[2].isdigit():
                        item = _RUNTIME.run(
                            storage.get_comment_media_item(bot, parts[0], parts[1], int(parts[2]))
                        )
                        if item is not None:
                            chunks = list(item.chunk_file_ids or [])
                            if chunks:
                                buffers = [_RUNTIME.fetch_telegram_chunk_bytes(fid) for fid in chunks]
                                data = b"".join(x for x in buffers if x) if all(buffers) else b""
                            else:
                                data = _RUNTIME.fetch_telegram_chunk_bytes(item.file_id) or b""
                            if data:
                                self.send_response(200)
                                self.send_header("Content-Type", item.mime_type or "application/octet-stream")
                                self.send_header("Content-Length", str(len(data)))
                                self.send_header("Cache-Control", "public, max-age=86400")
                                self.send_header("Access-Control-Allow-Origin", "*")
                                self.end_headers()
                                self.wfile.write(data)
                                return
                    self._send_json(404, {"ok": False, "error": "comment_media_not_found"})
                    return

                if path_lower == "/api/me":
                    user = self._auth_user(required=True)
                    assert user is not None
                    profile = UserProfile(
                        id=user.id,
                        display_name=user.display_name,
                        username=user.username,
                        photo_url=user.photo_url,
                    )
                    profile = _RUNTIME.run(storage.upsert_profile(bot, profile))
                    notifs = _RUNTIME.run(storage.list_notifications(bot, user.id))
                    unread = sum(1 for n in notifs if not n.read)
                    session_token = create_signed_user_token(user, settings.bot_token)
                    me_user_payload = {**profile.to_dict(), **profile.to_public_dict()}
                    self._send_json(
                        200,
                        {
                            "ok": True,
                            "user": me_user_payload,
                            "session_token": session_token,
                            "unread_notifications": unread,
                            "is_admin": False,
                        },
                    )
                    return

                if path_lower == "/api/feed":
                    tab = query.get("tab", [""])[0].strip().lower()
                    sort_by = query.get("sort", ["popular"])[0].strip().lower()
                    if not tab:
                        tab = {"newest": "fresh", "popular": "for_you"}.get(sort_by, "for_you")
                    window = query.get("window", ["24h"])[0].strip().lower()
                    tag = query.get("tag", [""])[0].strip()
                    q_text = query.get("q", [""])[0].strip()
                    offset = int(query.get("offset", ["0"])[0] or "0")
                    limit = int(query.get("limit", ["20"])[0] or "20")
                    viewer = self._auth_user(required=False)
                    records, total, has_more = _RUNTIME.run(
                        storage.list_recommended_feed(
                            bot,
                            tab=tab,
                            window=window,
                            tag=tag,
                            query=q_text,
                            viewer_id=viewer.id if viewer else None,
                            offset=offset,
                            limit=limit,
                        )
                    )
                    self._send_json(
                        200,
                        {
                            "ok": True,
                            "tab": tab,
                            "total": total,
                            "has_more": has_more,
                            "next_offset": offset + len(records),
                            "items": [_album_to_card(r) for r in records],
                        },
                    )
                    return

                if path_lower == "/api/hashtags":
                    tag = query.get("tag", [""])[0].strip()
                    prefix = query.get("prefix", [""])[0].strip()
                    info = _RUNTIME.run(storage.get_hashtags_info(bot, tag=tag, prefix=prefix))
                    self._send_json(200, {"ok": True, **info})
                    return

                if raw_path.startswith("/api/albums/") and raw_path.endswith("/similar"):
                    code = raw_path.removeprefix("/api/albums/").removesuffix("/similar").strip("/")
                    viewer = self._auth_user(required=False)
                    sim = _RUNTIME.run(storage.get_similar_publications(bot, code, viewer_id=viewer.id if viewer else None))
                    self._send_json(200, {"ok": True, "items": [_album_to_card(r) for r in sim]})
                    return

                if raw_path.startswith("/api/authors/"):
                    aid_str = raw_path.removeprefix("/api/authors/").strip("/")
                    if not aid_str.isdigit():
                        self._send_json(400, {"ok": False, "error": "bad_author_id"})
                        return
                    viewer = self._auth_user(required=False)
                    off = int(query.get("offset", ["0"])[0] or "0")
                    lim = int(query.get("limit", ["18"])[0] or "18")
                    prof = _RUNTIME.run(storage.get_author_profile(bot, int(aid_str), viewer_id=viewer.id if viewer else None, offset=off, limit=lim))
                    self._send_json(
                        200,
                        {
                            "ok": True,
                            "author": {
                                **{k: v for k, v in prof.items() if k != "posts"},
                                "posts": [_album_to_card(r) for r in prof["posts"]],
                            },
                        },
                    )
                    return

                if path_lower.startswith("/api/admin/") or path_lower == "/api/admin":
                    self._send_json(
                        403,
                        {
                            "ok": False,
                            "error": "Админ-панель отключена в Mini App и доступна исключительно в Telegram-боте (/admin).",
                        },
                    )
                    return

                if path_lower == "/api/user/blocks":
                    user = self._auth_user(required=True)
                    assert user is not None
                    blocks = _RUNTIME.run(storage.get_user_blocks(bot, user.id))
                    self._send_json(200, {"ok": True, **blocks})
                    return

                if path_lower == "/api/my-analytics":
                    user = self._auth_user(required=True)
                    assert user is not None
                    analytics = _RUNTIME.run(storage.get_author_analytics(bot, user.id))
                    self._send_json(200, {"ok": True, "analytics": analytics})
                    return

                if path_lower == "/api/photos":
                    sort_by = query.get("sort", ["popular"])[0]
                    viewer = self._auth_user(required=False)
                    items = _RUNTIME.run(
                        storage.list_public_photos(bot, sort=sort_by, viewer_id=viewer.id if viewer else None)
                    )
                    self._send_json(200, {"ok": True, "items": items})
                    return

                if path_lower == "/api/my-albums":
                    user = self._auth_user(required=True)
                    assert user is not None
                    mine = _RUNTIME.run(storage.list_user_publications(bot, user.id))
                    saved = _RUNTIME.run(storage.list_saved_publications(bot, user.id))
                    liked = _RUNTIME.run(storage.list_liked_publications(bot, user.id))
                    reposted = _RUNTIME.run(storage.list_reposted_publications(bot, user.id))
                    total_received_likes = sum(r.reaction_counts().get("👍", 0) for r in mine)
                    self._send_json(
                        200,
                        {
                            "ok": True,
                            "mine": [_album_to_card(r) for r in mine],
                            "saved": [_album_to_card(r) for r in saved],
                            "liked": [_album_to_card(r) for r in liked],
                            "reposted": [_album_to_card(r) for r in reposted],
                            "total_received_likes": int(total_received_likes),
                        },
                    )
                    return

                if raw_path.startswith("/api/albums/") and raw_path.endswith("/processing"):
                    code_p = raw_path.removeprefix("/api/albums/").removesuffix("/processing").strip("/")
                    rec_p = _RUNTIME.run(storage.get_publication_by_code(bot, code_p))
                    if rec_p is None:
                        self._send_json(404, {"ok": False, "error": "album_not_found"})
                        return
                    self._send_json(
                        200,
                        {
                            "ok": True,
                            "pipeline": _RUNTIME.media_pipeline.get_capabilities(),
                            "items": [
                                {
                                    "index": idx,
                                    "media_type": it.media_type,
                                    "duration_sec": float(it.duration_sec or 0.0),
                                    "width": int(it.width or 0),
                                    "height": int(it.height or 0),
                                    "orientation": it.orientation,
                                    "processing_status": it.processing_status,
                                    "processing_message": it.processing_message,
                                    "subtitles_count": len(it.subtitles or []),
                                }
                                for idx, it in enumerate(rec_p.items)
                            ],
                        },
                    )
                    return

                if raw_path.startswith("/api/uploads/jobs/"):
                    user = self._auth_user(required=True)
                    assert user is not None
                    jid = raw_path.removeprefix("/api/uploads/jobs/").strip("/")
                    job_state = _RUNTIME.get_publish_job(user.id, jid)
                    self._send_json(200, {"ok": True, "job": job_state})
                    return

                if path_lower == "/api/notifications":
                    user = self._auth_user(required=True)
                    assert user is not None
                    notifs = _RUNTIME.run(storage.list_notifications(bot, user.id))
                    unread = sum(1 for n in notifs if not n.read)
                    self._send_json(
                        200,
                        {
                            "ok": True,
                            "unread": unread,
                            "items": [n.to_dict() for n in notifs],
                        },
                    )
                    return

                if raw_path.startswith("/api/album/"):
                    code = raw_path.removeprefix("/api/album/").strip()
                    if decode_publication_code(code, settings.link_secret) is None:
                        self._send_json(404, {"ok": False, "error": "Альбом не найден."})
                        return
                    viewer = self._auth_user(required=False)
                    rec = _RUNTIME.run(storage.get_publication_by_code(bot, code))
                    if rec is None or not rec.items:
                        self._send_json(404, {"ok": False, "error": "Альбом не найден или удалён."})
                        return
                    v_id = viewer.id if viewer else None
                    # Прямая ссылка открывает публикацию в рамках её доступа независимо от глобального фильтра 18+ в ленте
                    if rec.moderated_hidden and (not v_id or int(v_id) != int(rec.owner_id)):
                        self._send_json(404, {"ok": False, "error": "Публикация недоступна."})
                        return
                    self._send_json(200, _album_to_detail(rec, v_id))
                    return

                if raw_path.startswith("/api/subtitles/jobs/"):
                    job_id = raw_path.removeprefix("/api/subtitles/jobs/").strip("/")
                    _, _, _, _ = _RUNTIME.ensure_started()
                    sub_svc = _RUNTIME.subtitle_service
                    job = sub_svc.get_job(job_id) if sub_svc else None
                    if job is None:
                        self._send_json(404, {"ok": False, "error": "job_not_found"})
                        return
                    album_code_q = query.get("code", [""])[0].strip()
                    media_idx_q = int(query.get("idx", ["0"])[0] or 0) if query.get("idx", ["0"])[0].isdigit() else 0
                    self._send_json(200, {"ok": True, "job": job.to_dict(album_code_q, media_idx_q)})
                    return

                if raw_path.startswith("/api/albums/") and "/media/" in raw_path and "/subtitles" in raw_path:
                    _, _, bot_s, dp_s = _RUNTIME.ensure_started()
                    storage_s: TelegramChannelStorage = dp_s["storage"]
                    sub_svc = _RUNTIME.subtitle_service
                    rest = raw_path.removeprefix("/api/albums/")
                    code_part, tail = rest.split("/media/", 1)
                    tail_parts = tail.split("/")
                    if len(tail_parts) < 2 or not tail_parts[0].isdigit() or tail_parts[1] != "subtitles":
                        self._send_json(400, {"ok": False, "error": "bad_subtitles_path"})
                        return
                    media_idx = int(tail_parts[0])
                    rec_s = _RUNTIME.run(storage_s.get_publication_by_code(bot_s, code_part))
                    if rec_s is None or media_idx < 0 or media_idx >= len(rec_s.items):
                        self._send_json(404, {"ok": False, "error": "media_not_found"})
                        return
                    m_item = rec_s.items[media_idx]
                    assert sub_svc is not None
                    if len(tail_parts) == 2:
                        tracks = sub_svc.list_tracks(code_part, media_idx, m_item)
                        active_job = sub_svc.get_active_job_for_media(code_part, media_idx, m_item)
                        if (
                            not tracks
                            and active_job is None
                            and getattr(m_item, "media_type", "") == "video"
                            and query.get("auto", ["1"])[0] != "0"
                        ):
                            async def _ensure_auto() -> Any:
                                async def _fetch_bytes() -> tuple[bytes, str] | None:
                                    return await asyncio.to_thread(
                                        _RUNTIME.fetch_media_bytes, code_part, str(media_idx), download=False, thumb=False
                                    )

                                return sub_svc.ensure_auto_subtitles(
                                    album_code=code_part,
                                    media_idx=media_idx,
                                    media_item=m_item,
                                    fetch_media_coro_factory=_fetch_bytes,
                                )

                            active_job = _RUNTIME.run(_ensure_auto())
                        media_uid = getattr(m_item, "file_id", "") or getattr(m_item, "file_unique_id", "") or f"idx_{media_idx}"
                        self._send_json(
                            200,
                            {
                                "ok": True,
                                "album_code": code_part,
                                "media_index": media_idx,
                                "media_id": str(media_uid),
                                "tracks": tracks,
                                "provider": sub_svc.get_provider_status(),
                                "active_job": active_job.to_dict(code_part, media_idx) if active_job else None,
                            },
                        )
                        return
                    if len(tail_parts) == 3 and tail_parts[2].endswith(".vtt"):
                        tid = tail_parts[2].removesuffix(".vtt")
                        tr = sub_svc.get_track_vtt(code_part, media_idx, m_item, tid)
                        if tr is None:
                            self._send_json(404, {"ok": False, "error": "subtitle_track_not_found"})
                            return
                        vtt_bytes = tr.vtt_text.encode("utf-8")
                        self.send_response(200)
                        self.send_header("Content-Type", "text/vtt; charset=utf-8")
                        self.send_header("Content-Length", str(len(vtt_bytes)))
                        self.send_header("Cache-Control", "public, max-age=86400")
                        self.end_headers()
                        self.wfile.write(vtt_bytes)
                        return

                if raw_path.startswith("/media/profile/"):
                    p_parts = raw_path.removeprefix("/media/profile/").strip("/").split("/")
                    if len(p_parts) == 3 and p_parts[0].isdigit() and p_parts[1] in {"track", "track_cover"}:
                        t_uid = int(p_parts[0])
                        t_is_cov = p_parts[1] == "track_cover"
                        t_id = p_parts[2]
                        t_item = _RUNTIME.fetch_profile_track_media_item(t_uid, t_id, is_cover=t_is_cov)
                        if t_item is None:
                            self._send_json(404, {"ok": False, "error": "profile_track_not_found"})
                            return
                        t_mime = t_item.mime_type or ("image/jpeg" if t_is_cov else "audio/mpeg")
                        is_dl = (not t_is_cov) and (query.get("download", ["0"])[0] == "1")
                        dl_disp = ""
                        if is_dl:
                            from urllib.parse import quote as _url_quote
                            t_fn = (getattr(t_item, "filename", "") or f"track_{t_id}.mp3").strip()
                            ascii_fn = "".join(ch if 32 <= ord(ch) < 127 and ch not in '\"\\' else "_" for ch in t_fn) or f"track_{t_id}.mp3"
                            dl_disp = f'attachment; filename="{ascii_fn}"; filename*=UTF-8''{_url_quote(t_fn)}'
                        if not t_is_cov and t_item.chunk_file_ids and t_item.file_size > 0:
                            total_t = int(t_item.file_size)
                            range_hdr = self.headers.get("Range", "").strip()
                            if range_hdr.startswith("bytes="):
                                spec = range_hdr.removeprefix("bytes=").split(",")[0].strip()
                                s_p, e_p = spec.split("-", 1)
                                start_b = int(s_p) if s_p else 0
                                max_sl = 2 * 1024 * 1024
                                req_e = int(e_p) if e_p else min(total_t - 1, start_b + max_sl - 1)
                                start_b = max(0, min(start_b, total_t - 1))
                                end_b = max(start_b, min(req_e, total_t - 1, start_b + max_sl - 1))
                                sl = _RUNTIME.read_chunked_media_range(t_item, start_b, end_b)
                                act_e = start_b + len(sl) - 1
                                self.send_response(206)
                                self.send_header("Content-Type", t_mime)
                                self.send_header("Accept-Ranges", "bytes")
                                self.send_header("Content-Range", f"bytes {start_b}-{act_e}/{total_t}")
                                self.send_header("Content-Length", str(len(sl)))
                                self.send_header("Access-Control-Allow-Origin", "*")
                                self.send_header("Access-Control-Expose-Headers", "Content-Range, Accept-Ranges, Content-Length")
                                self.send_header("Cache-Control", "public, max-age=86400")
                                self.end_headers()
                                self.wfile.write(sl)
                                return
                            self.send_response(200)
                            self.send_header("Content-Type", t_mime)
                            self.send_header("Accept-Ranges", "bytes")
                            self.send_header("Content-Length", str(total_t))
                            self.send_header("X-Content-Type-Options", "nosniff")
                            if dl_disp:
                                self.send_header("Content-Disposition", dl_disp)
                            self.send_header("Access-Control-Allow-Origin", "*")
                            self.send_header("Cache-Control", "public, max-age=86400")
                            self.end_headers()
                            for cfid in t_item.chunk_file_ids:
                                cb = _RUNTIME.fetch_telegram_chunk_bytes(cfid)
                                if not cb:
                                    break
                                self.wfile.write(cb)
                            return
                        raw_t = _RUNTIME.fetch_telegram_chunk_bytes(t_item.file_id)
                        if raw_t is None:
                            self._send_json(404, {"ok": False, "error": "profile_track_not_found"})
                            return
                        total_t = len(raw_t)
                        range_hdr = self.headers.get("Range", "").strip()
                        if range_hdr.startswith("bytes=") and total_t > 0:
                            try:
                                spec = range_hdr.removeprefix("bytes=").split(",")[0].strip()
                                s_p, e_p = spec.split("-", 1)
                                start_b = int(s_p) if s_p else 0
                                end_b = int(e_p) if e_p else total_t - 1
                                start_b = max(0, min(start_b, total_t - 1))
                                end_b = max(start_b, min(end_b, total_t - 1))
                                sl = raw_t[start_b : end_b + 1]
                                self.send_response(206)
                                self.send_header("Content-Type", t_mime)
                                self.send_header("Accept-Ranges", "bytes")
                                self.send_header("Content-Range", f"bytes {start_b}-{end_b}/{total_t}")
                                self.send_header("Content-Length", str(len(sl)))
                                self.send_header("Access-Control-Allow-Origin", "*")
                                self.send_header("Access-Control-Expose-Headers", "Content-Range, Accept-Ranges, Content-Length")
                                self.send_header("Cache-Control", "public, max-age=86400")
                                self.end_headers()
                                self.wfile.write(sl)
                                return
                            except Exception:
                                pass
                        self.send_response(200)
                        self.send_header("Content-Type", t_mime)
                        self.send_header("Accept-Ranges", "bytes")
                        self.send_header("Content-Length", str(total_t))
                        self.send_header("X-Content-Type-Options", "nosniff")
                        if dl_disp:
                            self.send_header("Content-Disposition", dl_disp)
                        self.send_header("Access-Control-Allow-Origin", "*")
                        self.send_header("Access-Control-Expose-Headers", "Content-Range, Accept-Ranges, Content-Length, Content-Disposition")
                        self.send_header("Cache-Control", "public, max-age=86400")
                        self.end_headers()
                        self.wfile.write(raw_t)
                        return
                    if len(p_parts) != 2 or not p_parts[0].isdigit():
                        self._send_json(400, {"ok": False, "error": "bad_profile_media_path"})
                        return
                    # Потоковый HTTP 206 Range для крупных чанкованных видеоаватарок/видеообложек (> 18 МБ)
                    p_item = _RUNTIME.fetch_profile_media_item(int(p_parts[0]), p_parts[1])
                    if p_item is not None and p_item.chunk_file_ids and p_item.file_size > 0:
                        total_p = int(p_item.file_size)
                        p_mime = p_item.mime_type or "video/mp4"
                        range_hdr = self.headers.get("Range", "").strip()
                        if range_hdr.startswith("bytes="):
                            spec = range_hdr.removeprefix("bytes=").split(",")[0].strip()
                            s_part, e_part = spec.split("-", 1)
                            start_b = int(s_part) if s_part else 0
                            max_slice = 2 * 1024 * 1024
                            req_end = int(e_part) if e_part else min(total_p - 1, start_b + max_slice - 1)
                            start_b = max(0, min(start_b, total_p - 1))
                            end_b = max(start_b, min(req_end, total_p - 1, start_b + max_slice - 1))
                            slice_b = _RUNTIME.read_chunked_media_range(p_item, start_b, end_b)
                            actual_end = start_b + len(slice_b) - 1
                            self.send_response(206)
                            self.send_header("Content-Type", p_mime)
                            self.send_header("Accept-Ranges", "bytes")
                            self.send_header("Content-Range", f"bytes {start_b}-{actual_end}/{total_p}")
                            self.send_header("Content-Length", str(len(slice_b)))
                            self.send_header("Access-Control-Allow-Origin", "*")
                            self.send_header("Access-Control-Expose-Headers", "Content-Range, Accept-Ranges, Content-Length")
                            self.send_header("Cache-Control", "public, max-age=86400")
                            self.end_headers()
                            self.wfile.write(slice_b)
                            return
                        self.send_response(200)
                        self.send_header("Content-Type", p_mime)
                        self.send_header("Accept-Ranges", "bytes")
                        self.send_header("Content-Length", str(total_p))
                        self.send_header("Access-Control-Allow-Origin", "*")
                        self.send_header("Access-Control-Expose-Headers", "Content-Range, Accept-Ranges, Content-Length")
                        self.send_header("Cache-Control", "public, max-age=86400")
                        self.end_headers()
                        for cfid in p_item.chunk_file_ids:
                            cbytes = _RUNTIME.fetch_telegram_chunk_bytes(cfid)
                            if not cbytes:
                                break
                            self.wfile.write(cbytes)
                        return
                    p_media = _RUNTIME.fetch_profile_media_bytes(int(p_parts[0]), p_parts[1])
                    if p_media is None:
                        self._send_json(404, {"ok": False, "error": "profile_media_not_found"})
                        return
                    p_data, p_mime = p_media
                    total_p = len(p_data)
                    range_hdr = self.headers.get("Range", "").strip()
                    if range_hdr.startswith("bytes=") and total_p > 0:
                        try:
                            spec = range_hdr.removeprefix("bytes=").split(",")[0].strip()
                            s_part, e_part = spec.split("-", 1)
                            start_b = int(s_part) if s_part else 0
                            end_b = int(e_part) if e_part else total_p - 1
                            start_b = max(0, min(start_b, total_p - 1))
                            end_b = max(start_b, min(end_b, total_p - 1))
                            slice_b = p_data[start_b : end_b + 1]
                            self.send_response(206)
                            self.send_header("Content-Type", p_mime)
                            self.send_header("Accept-Ranges", "bytes")
                            self.send_header("Content-Range", f"bytes {start_b}-{end_b}/{total_p}")
                            self.send_header("Content-Length", str(len(slice_b)))
                            self.send_header("Access-Control-Allow-Origin", "*")
                            self.send_header("Access-Control-Expose-Headers", "Content-Range, Accept-Ranges, Content-Length")
                            self.send_header("Cache-Control", "public, max-age=86400")
                            self.end_headers()
                            self.wfile.write(slice_b)
                            return
                        except Exception:
                            pass
                    etag_p = f'W/"prof-{p_parts[0]}-{p_parts[1]}-{total_p}"'
                    if self.headers.get("If-None-Match", "").strip() == etag_p:
                        self.send_response(304)
                        self.send_header("ETag", etag_p)
                        self.send_header("Cache-Control", "public, max-age=86400")
                        self.end_headers()
                        return
                    self.send_response(200)
                    self.send_header("Content-Type", p_mime)
                    self.send_header("Accept-Ranges", "bytes")
                    self.send_header("Content-Length", str(total_p))
                    self.send_header("ETag", etag_p)
                    self.send_header("Access-Control-Allow-Origin", "*")
                    self.send_header("Access-Control-Expose-Headers", "Content-Range, Accept-Ranges, Content-Length")
                    self.send_header("Cache-Control", "public, max-age=86400")
                    self.end_headers()
                    self.wfile.write(p_data)
                    return

                if raw_path.startswith("/static/editor/"):
                    fname = raw_path.removeprefix("/static/editor/").strip("/")
                    allowed_editor = {
                        "editor.css": "text/css; charset=utf-8",
                        "editor_projects.js": "application/javascript; charset=utf-8",
                        "photo_editor.js": "application/javascript; charset=utf-8",
                        "video_editor.js": "application/javascript; charset=utf-8",
                        "editor_shell.js": "application/javascript; charset=utf-8",
                    }
                    if fname not in allowed_editor:
                        self._send_json(404, {"ok": False, "error": "not_found"})
                        return
                    asset_path = Path(__file__).resolve().parent.parent / "bot" / "web" / "editor" / fname
                    if not asset_path.is_file():
                        self._send_json(404, {"ok": False, "error": "not_found"})
                        return
                    raw_bytes = asset_path.read_bytes()
                    self.send_response(200)
                    self.send_header("Content-Type", allowed_editor[fname])
                    self.send_header("Content-Length", str(len(raw_bytes)))
                    self.send_header("Cache-Control", "public, max-age=300")
                    self.end_headers()
                    self.wfile.write(raw_bytes)
                    return

                if raw_path.startswith("/media/"):
                    parts = raw_path.removeprefix("/media/").split("/")
                    if len(parts) != 2:
                        self._send_json(400, {"ok": False, "error": "bad_media_path"})
                        return
                    download = query.get("download", ["0"])[0] == "1"
                    thumb = query.get("thumb", ["0"])[0] == "1"
                    quality = query.get("quality", [""])[0].strip()
                    viewer = self._auth_user(required=False)
                    # Потоковый HTTP 206 Range для крупных чанкованных видео (> 18 МБ) без загрузки всего файла в RAM
                    if not thumb and not quality:
                        meta_item = _RUNTIME.fetch_media_item_meta(parts[0], parts[1], download=download, thumb=False)
                        if meta_item is not None and meta_item.chunk_file_ids and meta_item.file_size > 0:
                            total_len = int(meta_item.file_size)
                            mime_type = meta_item.mime_type or "video/mp4"
                            ext = _mime_to_ext(mime_type)
                            disp = f'attachment; filename="media.{ext}"' if download else f'inline; filename="media.{ext}"'
                            range_header = self.headers.get("Range", "").strip()
                            if range_header.startswith("bytes=") and not download:
                                spec = range_header.removeprefix("bytes=").split(",")[0].strip()
                                start_s, end_s = spec.split("-", 1)
                                start = int(start_s) if start_s else 0
                                max_slice = 2 * 1024 * 1024
                                req_end = int(end_s) if end_s else min(total_len - 1, start + max_slice - 1)
                                start = max(0, min(start, total_len - 1))
                                end = max(start, min(req_end, total_len - 1, start + max_slice - 1))
                                chunk_slice = _RUNTIME.read_chunked_media_range(meta_item, start, end)
                                actual_end = start + len(chunk_slice) - 1
                                self.send_response(206)
                                self.send_header("Content-Type", mime_type)
                                self.send_header("Accept-Ranges", "bytes")
                                self.send_header("Content-Range", f"bytes {start}-{actual_end}/{total_len}")
                                self.send_header("Content-Length", str(len(chunk_slice)))
                                self.send_header("Access-Control-Allow-Origin", "*")
                                self.send_header("Access-Control-Expose-Headers", "Content-Range, Accept-Ranges, Content-Length")
                                self.send_header("Cache-Control", "public, max-age=86400")
                                self.end_headers()
                                self.wfile.write(chunk_slice)
                                return
                            self.send_response(200)
                            self.send_header("Content-Type", mime_type)
                            self.send_header("Accept-Ranges", "bytes")
                            self.send_header("Content-Length", str(total_len))
                            self.send_header("Access-Control-Allow-Origin", "*")
                            self.send_header("Access-Control-Expose-Headers", "Content-Range, Accept-Ranges, Content-Length")
                            self.send_header("Cache-Control", "public, max-age=86400")
                            self.send_header("Content-Disposition", disp)
                            self.end_headers()
                            for cfid in meta_item.chunk_file_ids:
                                cbytes = _RUNTIME.fetch_telegram_chunk_bytes(cfid)
                                if not cbytes:
                                    break
                                self.wfile.write(cbytes)
                            return

                    try:
                        media = _RUNTIME.fetch_media_bytes(
                            parts[0], parts[1], download=download, thumb=thumb, quality=quality, viewer_id=viewer.id if viewer else None
                        )
                    except PermissionDeniedError:
                        raise
                    except Exception as media_exc:
                        logger.warning("Временная ошибка загрузки медиа %s/%s: %s", parts[0], parts[1], media_exc)
                        body_err = json.dumps({"ok": False, "error": "media_temporarily_unavailable"}).encode("utf-8")
                        self.send_response(503)
                        self.send_header("Content-Type", "application/json; charset=utf-8")
                        self.send_header("Cache-Control", "no-store")
                        self.send_header("Retry-After", "2")
                        self.send_header("Content-Length", str(len(body_err)))
                        self.end_headers()
                        self.wfile.write(body_err)
                        return
                    if media is None or not media[0]:
                        self._send_json(404, {"ok": False, "error": "media_not_found"})
                        return
                    if download:
                        try:
                            _, _, bot_dl, dp_dl = _RUNTIME.ensure_started()
                            storage_dl: TelegramChannelStorage = dp_dl["storage"]
                            if viewer is not None:
                                dl_key = f"u:{viewer.id}"
                            else:
                                ip = (self.headers.get("X-Forwarded-For") or (self.client_address[0] if self.client_address else "")).split(",")[0].strip()
                                dl_key = f"g:{ip or 'anon'}"
                            _RUNTIME.run(
                                storage_dl.record_download(bot_dl, parts[0], dl_key, viewer_id=viewer.id if viewer else None)
                            )
                        except Exception:
                            pass
                    data, mime_type = media
                    total_len = len(data)
                    ext = _mime_to_ext(mime_type)
                    disp = f'attachment; filename="media.{ext}"' if download else f'inline; filename="media.{ext}"'
                    range_header = self.headers.get("Range", "").strip()
                    if range_header.startswith("bytes=") and not download:
                        try:
                            spec = range_header.removeprefix("bytes=").split(",")[0].strip()
                            start_s, end_s = spec.split("-", 1)
                            start = int(start_s) if start_s else 0
                            end = int(end_s) if end_s else total_len - 1
                            start = max(0, min(start, total_len - 1))
                            end = max(start, min(end, total_len - 1))
                            chunk = data[start : end + 1]
                            self.send_response(206)
                            self.send_header("Content-Type", mime_type)
                            self.send_header("Accept-Ranges", "bytes")
                            self.send_header("Content-Range", f"bytes {start}-{end}/{total_len}")
                            self.send_header("Content-Length", str(len(chunk)))
                            self.send_header("Access-Control-Allow-Origin", "*")
                            self.send_header("Access-Control-Expose-Headers", "Content-Range, Accept-Ranges, Content-Length")
                            self.send_header("Cache-Control", "public, max-age=86400")
                            self.end_headers()
                            self.wfile.write(chunk)
                            return
                        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                            logger.debug("Клиент закрыл Range-запрос медиа %s/%s", parts[0], parts[1])
                            return
                        except Exception:
                            pass

                    etag = f'W/"{parts[0]}-{parts[1]}-{"t" if thumb else "m"}-{total_len}"'
                    if not download and self.headers.get("If-None-Match", "").strip() == etag:
                        self.send_response(304)
                        self.send_header("ETag", etag)
                        self.send_header("Cache-Control", "public, max-age=86400")
                        self.end_headers()
                        return
                    self.send_response(200)
                    self.send_header("Content-Type", mime_type)
                    self.send_header("Accept-Ranges", "bytes")
                    self.send_header("Content-Length", str(total_len))
                    self.send_header("ETag", etag)
                    self.send_header("Cache-Control", "public, max-age=86400")
                    self.send_header("Access-Control-Allow-Origin", "*")
                    self.send_header("Access-Control-Expose-Headers", "Content-Range, Accept-Ranges, Content-Length")
                    self.send_header("Content-Disposition", disp)
                    self.end_headers()
                    self.wfile.write(data)
                    return
            # Telegram WebView отменяет устаревшие Range-запросы при перелистывании;
            # закрытие соединения клиентом не должно превращаться в серверную ошибку.
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                logger.debug("Клиент закрыл поток медиа %s/%s", parts[0], parts[1])
                return
            except Exception as exc:
                self._handle_api_error(exc)
                return

            self._send_json(404, {"ok": False, "error": "api_not_found"})
            return

        if path_lower.startswith("/a/") or path_lower.startswith("/album/"):
            code = unquote(raw_path.split("/", 2)[-1]).strip().strip("/")
            _, settings, _, _ = _RUNTIME.ensure_started()
            self._send_html(render_miniapp_html(code, _RUNTIME.bot_username, settings.miniapp_short_name))
            return

        _, settings, _, _ = _RUNTIME.ensure_started()
        init_code = (
            query.get("tgWebAppStartParam", [""])[0]
            or query.get("startapp", [""])[0]
            or query.get("album", [""])[0]
        ).strip()
        self._send_html(render_miniapp_html(init_code, _RUNTIME.bot_username, settings.miniapp_short_name))

    def do_POST(self) -> None:  # noqa: N802
        self._req_started_mono = time.monotonic()
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"

        if path == "/api/webhook":
            try:
                _, settings, _, _ = _RUNTIME.ensure_started()
            except Exception as exc:
                logger.error("Ошибка конфигурации: %s", exc)
                self._send_json(500, {"ok": False, "error": "configuration_error"})
                return

            if settings.webhook_secret:
                if self.headers.get("X-Telegram-Bot-Api-Secret-Token", "") != settings.webhook_secret:
                    self._send_json(403, {"ok": False, "error": "forbidden"})
                    return
            try:
                payload = self._read_json_body()
            except Exception:
                self._send_json(400, {"ok": False, "error": "invalid_json"})
                return
            _RUNTIME.schedule_update(payload)
            self._send_json(200, {"ok": True})
            return

        try:
            if path.startswith("/api/albums/") and "/media/" in path and path.endswith("/subtitles/upload"):
                _, _, bot_s, dp_s = _RUNTIME.ensure_started()
                storage_s: TelegramChannelStorage = dp_s["storage"]
                sub_svc = _RUNTIME.subtitle_service
                assert sub_svc is not None
                rest = path.removeprefix("/api/albums/").removesuffix("/subtitles/upload")
                code_part, idx_part = rest.split("/media/", 1)
                idx_part = idx_part.strip("/")
                if not idx_part.isdigit():
                    self._send_json(400, {"ok": False, "error": "bad_media_index"})
                    return
                media_idx = int(idx_part)
                rec_s = _RUNTIME.run(storage_s.get_publication_by_code(bot_s, code_part))
                if rec_s is None or media_idx < 0 or media_idx >= len(rec_s.items):
                    self._send_json(404, {"ok": False, "error": "media_not_found"})
                    return
                payload = self._read_json_body()
                raw_vtt = str(payload.get("vtt_text", "") or "").strip()
                if len(raw_vtt) > 400_000:
                    self._send_json(400, {"ok": False, "error": "Файл субтитров слишком большой (макс. 400 КБ)."})
                    return
                lang = str(payload.get("lang", "en") or "en").strip().lower()
                label = str(payload.get("label", "") or "").strip()
                m_item = rec_s.items[media_idx]
                try:
                    track = sub_svc.save_uploaded_track(
                        album_code=code_part,
                        media_idx=media_idx,
                        media_item=m_item,
                        raw_text=raw_vtt,
                        lang=lang,
                        label=label,
                    )
                except ValueError as exc:
                    self._send_json(400, {"ok": False, "error": str(exc)})
                    return
                # Сохраняем компактные субтитры в индекс, если размер <= 64 КБ
                if len(track.vtt_text.encode("utf-8")) <= 64 * 1024:
                    try:
                        _RUNTIME.run(
                            storage_s.attach_subtitle_track(
                                bot_s,
                                code_part,
                                media_idx,
                                {
                                    "id": track.id,
                                    "lang": track.lang,
                                    "label": track.label,
                                    "source": track.source,
                                    "source_lang": track.source_lang,
                                    "vtt_text": track.vtt_text,
                                },
                            )
                        )
                    except Exception:
                        pass
                self._send_json(
                    200,
                    {
                        "ok": True,
                        "track": track.to_meta(code_part, media_idx),
                        "tracks": sub_svc.list_tracks(code_part, media_idx, m_item),
                        "provider": sub_svc.get_provider_status(),
                    },
                )
                return

            if path.startswith("/api/albums/") and "/media/" in path and path.endswith("/subtitles/generate"):
                _, _, bot_s, dp_s = _RUNTIME.ensure_started()
                storage_s: TelegramChannelStorage = dp_s["storage"]
                sub_svc = _RUNTIME.subtitle_service
                assert sub_svc is not None
                rest = path.removeprefix("/api/albums/").removesuffix("/subtitles/generate")
                code_part, idx_part = rest.split("/media/", 1)
                idx_part = idx_part.strip("/")
                if not idx_part.isdigit():
                    self._send_json(400, {"ok": False, "error": "bad_media_index"})
                    return
                media_idx = int(idx_part)
                rec_s = _RUNTIME.run(storage_s.get_publication_by_code(bot_s, code_part))
                if rec_s is None or media_idx < 0 or media_idx >= len(rec_s.items):
                    self._send_json(404, {"ok": False, "error": "media_not_found"})
                    return
                m_item = rec_s.items[media_idx]
                payload = self._read_json_body()
                mode = str(payload.get("mode", "translate")).strip().lower()
                source_lang = str(payload.get("source_lang", "auto")).strip().lower()
                target_lang = str(payload.get("target_lang", "ru")).strip().lower()

                async def _start_job() -> Any:
                    async def _fetch_bytes() -> tuple[bytes, str] | None:
                        return await asyncio.to_thread(
                            _RUNTIME.fetch_media_bytes, code_part, str(media_idx), download=False, thumb=False
                        )

                    return sub_svc.request_subtitles(
                        album_code=code_part,
                        media_idx=media_idx,
                        media_item=m_item,
                        fetch_media_coro_factory=_fetch_bytes,
                        mode=mode,
                        source_lang=source_lang,
                        target_lang=target_lang,
                        force_retry=bool(payload.get("force_retry")),
                    )

                job = _RUNTIME.run(_start_job())
                self._send_json(
                    200,
                    {
                        "ok": True,
                        "job": job.to_dict(code_part, media_idx),
                        "tracks": sub_svc.list_tracks(code_part, media_idx, m_item),
                        "provider": sub_svc.get_provider_status(),
                    },
                )
                return

            if path.startswith("/api/albums/") and path.endswith("/view"):
                code = path.removeprefix("/api/albums/").removesuffix("/view").strip("/")
                _, _, bot, dp = _RUNTIME.ensure_started()
                storage: TelegramChannelStorage = dp["storage"]
                viewer = self._auth_user(required=False)
                if viewer is not None:
                    viewer_key = f"u:{viewer.id}"
                else:
                    hdr_key = (self.headers.get("X-Viewer-Key") or "").strip()[:64]
                    ip = (self.headers.get("X-Forwarded-For") or (self.client_address[0] if self.client_address else "")).split(",")[0].strip()
                    viewer_key = f"g:{hdr_key or ip or 'anon'}"
                body = self._read_json_body() if int(self.headers.get("Content-Length", "0") or "0") > 0 else {}
                src = str(body.get("source", "feed") or "feed")
                views_count, counted = _RUNTIME.run(
                    storage.record_view(bot, code, viewer_key, source=src, viewer_id=viewer.id if viewer else None)
                )
                self._send_json(200, {"ok": True, "views_count": views_count, "counted": counted})
                return

            if path.startswith("/api/albums/") and path.endswith("/share"):
                code = path.removeprefix("/api/albums/").removesuffix("/share").strip("/")
                _, _, bot, dp = _RUNTIME.ensure_started()
                storage: TelegramChannelStorage = dp["storage"]
                viewer = self._auth_user(required=False)
                if viewer is not None:
                    viewer_key = f"u:{viewer.id}"
                else:
                    hdr_key = (self.headers.get("X-Viewer-Key") or "").strip()[:64]
                    ip = (self.headers.get("X-Forwarded-For") or (self.client_address[0] if self.client_address else "")).split(",")[0].strip()
                    viewer_key = f"g:{hdr_key or ip or 'anon'}"
                shares_count, counted = _RUNTIME.run(
                    storage.record_share(bot, code, viewer_key, viewer_id=viewer.id if viewer else None)
                )
                self._send_json(200, {"ok": True, "shares_count": shares_count, "counted": counted})
                return

            user = self._auth_user(required=True)
            assert user is not None
            profile = UserProfile(
                id=user.id,
                display_name=user.display_name,
                username=user.username,
                photo_url=user.photo_url,
            )
            _, _, bot, dp = _RUNTIME.ensure_started()
            storage: TelegramChannelStorage = dp["storage"]
            # Для всех действий используем сохранённый профиль FrankPhoto,
            # а не имя Telegram из свежего initData на каждом запросе.
            _RUNTIME.run(storage.ensure_loaded(bot))
            stored_profile = storage.get_cached_profile(user.id)
            if stored_profile is not None:
                profile = stored_profile
            else:
                profile = _RUNTIME.run(storage.upsert_profile(bot, profile))
            actor_display_name = profile.effective_display_name()

            if path == "/api/signals":
                body = self._read_json_body()
                sig = str(body.get("signal", "")).strip()
                if sig:
                    _RUNTIME.run(
                        storage.record_signal(
                            bot,
                            user.id,
                            sig,
                            album_code=str(body.get("album_code", "")).strip(),
                            tag=str(body.get("tag", "")).strip(),
                            author_id=int(body["author_id"]) if body.get("author_id") else None,
                            dwell_seconds=float(body.get("dwell_seconds", 0.0) or 0.0),
                        )
                    )
                self._send_json(200, {"ok": True})
                return

            if path.startswith("/api/authors/") and path.endswith("/follow"):
                aid_str = path.removeprefix("/api/authors/").removesuffix("/follow").strip("/")
                if not aid_str.isdigit():
                    raise ValidationError("Некорректный ID автора.")
                is_f, cnt = _RUNTIME.run(storage.toggle_follow(bot, user.id, int(aid_str)))
                self._send_json(200, {"ok": True, "is_following": is_f, "followers_count": cnt})
                return

            if path.startswith("/api/albums/") and path.endswith("/hide"):
                code = path.removeprefix("/api/albums/").removesuffix("/hide").strip("/")
                _RUNTIME.run(storage.hide_publication(bot, user.id, code))
                self._send_json(200, {"ok": True})
                return

            if path.startswith("/api/albums/") and path.endswith("/report"):
                code = path.removeprefix("/api/albums/").removesuffix("/report").strip("/")
                body = self._read_json_body()
                rep = _RUNTIME.run(
                    storage.report_publication(
                        bot, user.id, code, str(body.get("reason", "")), reporter_name=actor_display_name
                    )
                )
                # Отправляем уведомление о жалобе каждому админу в Telegram
                for admin_id in settings.admin_ids:
                    _RUNTIME.notify_telegram_async(
                        admin_id,
                        (
                            f"🚩 Новая жалоба на пост «{rep['album_title']}»\n"
                            f"Автор: {rep['author_name']} (ID: {rep['author_id']})\n"
                            f"Отправил: {rep['reporter_name']} (ID: {rep['reporter_id']})\n"
                            f"Причина: {rep['reason']}"
                        ),
                        code,
                    )
                self._send_json(200, {"ok": True})
                return

            if path.startswith("/api/admin/") or path == "/api/admin":
                self._send_json(
                    403,
                    {
                        "ok": False,
                        "error": "Админ-панель отключена в Mini App и доступна исключительно в Telegram-боте (/admin).",
                    },
                )
                return

            if path.startswith("/api/user/blocked-authors/") and path.endswith("/toggle"):
                aid_s = path.removeprefix("/api/user/blocked-authors/").removesuffix("/toggle").strip("/")
                if not aid_s.isdigit():
                    raise ValidationError("Некорректный ID автора.")
                is_blk = _RUNTIME.run(storage.toggle_mute_author(bot, user.id, int(aid_s)))
                self._send_json(200, {"ok": True, "is_blocked": is_blk})
                return

            if path.startswith("/api/user/hidden-posts/") and path.endswith("/unhide"):
                hcode = path.removeprefix("/api/user/hidden-posts/").removesuffix("/unhide").strip("/")
                _RUNTIME.run(storage.unhide_publication(bot, user.id, hcode))
                self._send_json(200, {"ok": True})
                return

            if path == "/api/settings/content":
                body = self._read_json_body()
                allow_nsfw = body.get("allow_nsfw") if "allow_nsfw" in body else None
                birth_year = body.get("birth_year") if "birth_year" in body else None
                onboarding_done = bool(body.get("onboarding_done", True))
                updated_prof = _RUNTIME.run(
                    storage.update_content_preferences(
                        bot,
                        user.id,
                        allow_nsfw=(bool(allow_nsfw) if allow_nsfw is not None else None),
                        birth_year=(int(birth_year) if birth_year not in (None, "") else None),
                        onboarding_done=onboarding_done,
                    )
                )
                self._send_json(200, {"ok": True, "user": updated_prof.to_public_dict()})
                return

            if path == "/api/prefetch":
                body_pf = self._read_json_body()
                pf_codes = body_pf.get("album_codes") if isinstance(body_pf.get("album_codes"), list) else []
                pf_authors = body_pf.get("author_ids") if isinstance(body_pf.get("author_ids"), list) else []
                pf_res = _RUNTIME.warm_prefetch_batch(pf_codes, pf_authors)
                self._send_json(200, {"ok": True, **pf_res})
                return

            if path == "/api/profile/tracks":
                content_type = self.headers.get("Content-Type", "")
                if "application/json" in content_type.lower():
                    body_tr = self._read_json_body()
                    up_id = str(body_tr.get("upload_id", "")).strip()
                    if not up_id:
                        raise ValidationError("Не указан аудиофайл.")
                    sess = _RUNTIME.get_ready_upload_session(user.id, up_id)
                    cov_tuple = None
                    cov_up_id = str(body_tr.get("cover_upload_id", "")).strip()
                    if cov_up_id:
                        try:
                            cs = _RUNTIME.get_ready_upload_session(user.id, cov_up_id)
                            cov_tuple = (cs["filename"], cs["path"].read_bytes(), cs["mime_type"])
                        except Exception:
                            cov_tuple = None
                    try:
                        saved_p = _RUNTIME.run(
                            storage.add_profile_track(
                                bot,
                                user.id,
                                sess["filename"],
                                sess["path"],
                                sess["mime_type"],
                                title=str(body_tr.get("title", "") or ""),
                                artist=str(body_tr.get("artist", "") or ""),
                                cover_tuple=cov_tuple,
                            ),
                            timeout=300.0,
                        )
                    finally:
                        _RUNTIME.drop_upload_session(up_id)
                        if cov_up_id:
                            _RUNTIME.drop_upload_session(cov_up_id)
                    self._send_json(201, {"ok": True, "user": saved_p.to_public_dict()})
                    return

                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0:
                    raise ValidationError("Аудиофайл не передан.")
                raw_body = self.rfile.read(length)
                fields, files = _parse_multipart(content_type, raw_body)
                audio_f = next((f for f in files if f[0] == "audio"), files[0] if files else None)
                cover_f = next((f for f in files if f[0] == "cover"), None)
                if not audio_f:
                    raise ValidationError("Аудиофайл не передан.")
                _, afn, adata, amime = audio_f
                cov_t = (cover_f[1], cover_f[2], cover_f[3]) if cover_f else None
                saved_p = _RUNTIME.run(
                    storage.add_profile_track(
                        bot, user.id, afn, adata, amime,
                        title=fields.get("title", ""),
                        artist=fields.get("artist", ""),
                        cover_tuple=cov_t,
                    ),
                    timeout=180.0,
                )
                self._send_json(201, {"ok": True, "user": saved_p.to_public_dict()})
                return

            if path == "/api/profile/media":
                content_type = self.headers.get("Content-Type", "")
                if "application/json" in content_type.lower():
                    body_pm = self._read_json_body()
                    slot = str(body_pm.get("slot", "")).strip()
                    up_id = str(body_pm.get("upload_id", "")).strip()
                    if not up_id:
                        raise ValidationError("Не указан идентификатор загруженного файла.")
                    sess = _RUNTIME.get_ready_upload_session(user.id, up_id)
                    try:
                        saved_p = _RUNTIME.run(
                            storage.upload_profile_media(
                                bot, user.id, slot, sess["filename"], sess["path"], sess["mime_type"]
                            ),
                            timeout=300.0,
                        )
                    finally:
                        _RUNTIME.drop_upload_session(up_id)
                    self._send_json(200, {"ok": True, "user": saved_p.to_public_dict()})
                    return

                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0:
                    raise ValidationError("Файл не передан.")
                raw_body = self.rfile.read(length)
                fields, files = _parse_multipart(content_type, raw_body)
                slot = str(fields.get("slot", "")).strip()
                if not files:
                    raise ValidationError("Файл не передан.")
                _, fname, fdata, fmime = files[0]
                saved_p = _RUNTIME.run(
                    storage.upload_profile_media(bot, user.id, slot, fname, fdata, fmime),
                    timeout=180.0,
                )
                fid_warm = {
                    "avatar": saved_p.avatar_file_id,
                    "banner": saved_p.banner_file_id,
                    "bg": saved_p.bg_file_id,
                    "custom_frame": saved_p.custom_frame_file_id,
                }.get(slot, "")
                mime_warm = {
                    "avatar": saved_p.avatar_mime_type,
                    "banner": saved_p.banner_mime_type,
                    "bg": saved_p.bg_mime_type,
                    "custom_frame": saved_p.custom_frame_mime_type,
                }.get(slot, fmime or "application/octet-stream")
                if fid_warm and len(fdata) <= 20 * 1024 * 1024:
                    _RUNTIME._media_bytes_cache[fid_warm] = (fdata, mime_warm)
                    _RUNTIME._media_bytes_cache.move_to_end(fid_warm)
                    while len(_RUNTIME._media_bytes_cache) > 24 or sum(len(v[0]) for v in _RUNTIME._media_bytes_cache.values()) > 48 * 1024 * 1024:
                        if len(_RUNTIME._media_bytes_cache) <= 1:
                            break
                        _RUNTIME._media_bytes_cache.popitem(last=False)
                self._send_json(200, {"ok": True, "user": saved_p.to_public_dict()})
                return

            if path.startswith("/api/profile/") and "/comments/" in path and path.endswith("/react"):
                rest = path.removeprefix("/api/profile/").removesuffix("/react")
                tid_s, cid = rest.split("/comments/", 1)
                if not tid_s.strip("/").isdigit():
                    raise ValidationError("Некорректный ID профиля.")
                body = self._read_json_body()
                updated_c = _RUNTIME.run(
                    storage.toggle_profile_comment_reaction(bot, int(tid_s.strip("/")), cid.strip("/"), user.id, str(body.get("emoji", "")))
                )
                self._send_json(200, {"ok": True, "comment": updated_c})
                return

            if path.startswith("/api/profile/") and path.endswith("/comments"):
                if _RUNTIME.run(storage.is_user_blocked(bot, user.id)):
                    raise PermissionDeniedError("Ваш аккаунт заблокирован администратором.")
                tid_s = path.removeprefix("/api/profile/").removesuffix("/comments").strip("/")
                if not tid_s.isdigit():
                    raise ValidationError("Некорректный ID профиля.")
                body = self._read_json_body()
                created_c = _RUNTIME.run(
                    storage.add_profile_comment(
                        bot,
                        int(tid_s),
                        profile,
                        str(body.get("text", "")),
                        reply_to_id=str(body.get("reply_to_id", "")),
                    )
                )
                if int(tid_s) != user.id:
                    _RUNTIME.notify_telegram_async(
                        int(tid_s),
                        f"{actor_display_name} оставил(а) комментарий в вашем профиле: {str(body.get('text', ''))[:70]}",
                        "",
                    )
                self._send_json(201, {"ok": True, "comment": created_c})
                return

            if path == "/api/notifications/read":
                _RUNTIME.run(storage.mark_notifications_read(bot, user.id))
                self._send_json(200, {"ok": True})
                return

            if path == "/api/settings/notifications":
                body = self._read_json_body()
                enabled = bool(body.get("enabled", True))
                saved_enabled = _RUNTIME.run(storage.set_notifications_enabled(bot, user.id, enabled))
                self._send_json(200, {"ok": True, "notifications_enabled": saved_enabled})
                return

            if path == "/api/upload" or (path.startswith("/api/albums/") and (path.endswith("/photos") or path.endswith("/comments") or path.endswith("/react"))):
                if _RUNTIME.run(storage.is_user_blocked(bot, user.id)):
                    raise PermissionDeniedError("Ваш аккаунт заблокирован администратором.")

            if path.startswith("/api/uploads/"):
                if _RUNTIME.run(storage.is_user_blocked(bot, user.id)):
                    raise PermissionDeniedError("Ваш аккаунт заблокирован администратором.")

                if path == "/api/uploads/init":
                    body = self._read_json_body()
                    fname = str(body.get("filename", "media.bin")).strip() or "media.bin"
                    mime = str(body.get("mime_type", "")).strip()
                    total_size = int(body.get("total_size", 0) or 0)
                    ext = Path(fname).suffix.lower()
                    if mime.lower() in ("", "application/octet-stream"):
                        ext_map = {
                            ".mp4": "video/mp4", ".mov": "video/quicktime", ".webm": "video/webm",
                            ".mkv": "video/x-matroska", ".m4v": "video/mp4", ".mp3": "audio/mpeg",
                            ".mpga": "audio/mpeg", ".aac": "audio/aac", ".opus": "audio/ogg",
                            ".oga": "audio/ogg", ".ogg": "audio/ogg", ".wav": "audio/wav",
                            ".m4a": "audio/mp4", ".m4b": "audio/mp4", ".flac": "audio/flac",
                            ".amr": "audio/amr", ".wma": "audio/x-ms-wma", ".aiff": "audio/aiff",
                            ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
                            ".png": "image/png", ".webp": "image/webp", ".gif": "image/gif",
                        }
                        mime = ext_map.get(ext, mime or "application/octet-stream")
                    if not (mime.lower() in ALLOWED_UPLOAD_MIMES or mime.lower().startswith(("image/", "video/", "audio/"))):
                        raise ValidationError(f"Неподдерживаемый формат файла: {fname}")
                    info = _RUNTIME.create_upload_session(user.id, fname, mime, total_size)
                    self._send_json(200, {"ok": True, **info})
                    return

                if path.endswith("/chunk"):
                    uid_part = path.removeprefix("/api/uploads/").removesuffix("/chunk").strip("/")
                    qs = parse_qs(parsed.query)
                    idx_raw = (qs.get("index", [""])[0] or self.headers.get("X-Chunk-Index", "")).strip()
                    if not idx_raw.isdigit():
                        raise ValidationError("Не указан номер фрагмента загрузки.")
                    length = int(self.headers.get("Content-Length", "0"))
                    if length <= 0 or length > 8 * 1024 * 1024:
                        raise ValidationError("Некорректный размер фрагмента.")
                    raw_chunk = self.rfile.read(length)
                    try:
                        st = _RUNTIME.write_upload_chunk(user.id, uid_part, int(idx_raw), raw_chunk)
                    except ValidationError as exc:
                        if "не найдена или истекла" in str(exc):
                            self._send_json(
                                410,
                                {
                                    "ok": False,
                                    "code": "session_expired",
                                    "error": "Сессия загрузки истекла на сервере — выполняем повторную загрузку.",
                                },
                            )
                            return
                        raise
                    self._send_json(200, {"ok": True, **st})
                    return

                if path == "/api/uploads/publish":
                    body = self._read_json_body()
                    album_code = str(body.get("album_code", "")).strip()
                    items_spec = body.get("items") or []
                    if not isinstance(items_spec, list) or not items_spec:
                        raise ValidationError("Нет загруженных файлов для публикации.")
                    files_to_store: list[tuple[str, bytes | Path, str]] = []
                    thumbs_to_store: dict[int, tuple[str, bytes, str]] = {}
                    used_ids: list[str] = []
                    expired_ids: list[str] = []
                    for i, entry in enumerate(items_spec):
                        uid = str(entry.get("upload_id", "")).strip()
                        try:
                            sess = _RUNTIME.get_ready_upload_session(user.id, uid)
                        except ValidationError:
                            expired_ids.append(uid)
                            continue
                        used_ids.append(uid)
                        files_to_store.append((sess["filename"], sess["path"], sess["mime_type"]))
                        th_uid = str(entry.get("thumb_upload_id", "")).strip()
                        if th_uid:
                            try:
                                th_sess = _RUNTIME.get_ready_upload_session(user.id, th_uid)
                                used_ids.append(th_uid)
                                thumbs_to_store[i] = (th_sess["filename"], th_sess["path"].read_bytes(), th_sess["mime_type"])
                            except Exception:
                                pass
                    custom_cover_tuple: tuple[str, bytes, str] | None = None
                    cov_uid = str(body.get("cover_upload_id", "")).strip()
                    if cov_uid:
                        try:
                            cov_sess = _RUNTIME.get_ready_upload_session(user.id, cov_uid)
                            used_ids.append(cov_uid)
                            custom_cover_tuple = (cov_sess["filename"], cov_sess["path"].read_bytes(), cov_sess["mime_type"])
                        except ValidationError:
                            expired_ids.append(cov_uid)

                    if expired_ids:
                        self._send_json(
                            410,
                            {
                                "ok": False,
                                "code": "session_expired",
                                "expired_ids": expired_ids,
                                "error": "Часть временных файлов истекла на сервере — выполняем повторную загрузку.",
                            },
                        )
                        return

                    if album_code:
                        def _make_coro():
                            return storage.append_uploaded_files(
                                bot=bot,
                                user_id=user.id,
                                code=album_code,
                                files=files_to_store,
                                thumbnails=thumbs_to_store or None,
                            )
                    else:
                        pub_title = str(body.get("title", ""))
                        pub_desc = str(body.get("description", ""))
                        pub_game = str(body.get("game", ""))
                        pub_tags = str(body.get("hashtags", ""))
                        pub_cover_idx = int(body.get("cover_index", 0) or 0)
                        pub_allow_dl = bool(body.get("allow_download", True))
                        pub_vis = "link_only" if str(body.get("visibility", "public")) == "link_only" else "public"

                        def _make_coro():
                            return storage.publish_uploaded_files(
                                bot=bot,
                                profile=profile,
                                files=files_to_store,
                                title=pub_title,
                                description=pub_desc,
                                game=pub_game,
                                hashtags=pub_tags,
                                cover_index=pub_cover_idx,
                                custom_cover=custom_cover_tuple,
                                thumbnails=thumbs_to_store or None,
                                allow_download=pub_allow_dl,
                                visibility=pub_vis,
                            )

                    job_info = _RUNTIME.start_publish_job(
                        user_id=user.id,
                        coro_factory=_make_coro,
                        used_ids=used_ids,
                        is_append=bool(album_code),
                        files_count=len(files_to_store),
                    )
                    self._send_json(202, {"ok": True, "job": job_info})
                    return

            if path == "/api/upload":
                content_type = self.headers.get("Content-Type", "")
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0:
                    raise ValidationError("Файл не передан.")
                raw_body = self.rfile.read(length)
                fields, files = _parse_multipart(content_type, raw_body)

                photo_files: list[tuple[str, bytes, str]] = []
                custom_cover: tuple[str, bytes, str] | None = None
                thumbnails: dict[int, tuple[str, bytes, str]] = {}
                for field_name, fname, data, mime in files:
                    ext = Path(fname).suffix.lower()
                    if mime.lower() in ("", "application/octet-stream"):
                        ext_map = {".mp4": "video/mp4", ".mov": "video/quicktime", ".webm": "video/webm", ".mkv": "video/x-matroska", ".m4v": "video/mp4", ".mp3": "audio/mpeg", ".ogg": "audio/ogg", ".wav": "audio/wav", ".m4a": "audio/mp4", ".flac": "audio/flac", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp", ".gif": "image/gif"}
                        mime = ext_map.get(ext, mime)
                    if not (mime.lower() in ALLOWED_UPLOAD_MIMES or mime.lower().startswith(("image/", "video/", "audio/"))):
                        raise ValidationError(f"Неподдерживаемый формат файла: {fname}")
                    if field_name == "cover":
                        custom_cover = (fname, data, mime)
                    elif field_name == "photos":
                        photo_files.append((fname, data, mime))
                    elif field_name.startswith("thumb_"):
                        idx_s = field_name.removeprefix("thumb_")
                        if idx_s.isdigit():
                            thumbnails[int(idx_s)] = (fname, data, mime)

                cover_idx = int(fields.get("cover_index", "0") or "0")
                allow_dl = fields.get("allow_download", "1") != "0"
                vis = "link_only" if fields.get("visibility") == "link_only" else "public"

                rec = _RUNTIME.run(
                    storage.publish_uploaded_files(
                        bot=bot,
                        profile=profile,
                        files=photo_files,
                        title=fields.get("title", ""),
                        description=fields.get("description", ""),
                        game=fields.get("game", ""),
                        hashtags=fields.get("hashtags", ""),
                        cover_index=cover_idx,
                        custom_cover=custom_cover,
                        thumbnails=thumbnails,
                        allow_download=allow_dl,
                        visibility=vis,
                    ),
                    timeout=180.0,
                )
                _RUNTIME.warm_media_cache(rec.items, photo_files)
                _RUNTIME.schedule_auto_subtitles_for_items(rec, 0)
                self._send_json(201, {"ok": True, "album": _album_to_detail(rec, user.id)})
                return

            if path.startswith("/api/albums/") and path.endswith("/cover"):
                code = path.removeprefix("/api/albums/").removesuffix("/cover").strip("/")
                content_type = self.headers.get("Content-Type", "")
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0:
                    raise ValidationError("Файл обложки не передан.")
                raw_body = self.rfile.read(length)
                _, files = _parse_multipart(content_type, raw_body)
                if not files:
                    raise ValidationError("Файл обложки не передан.")
                _, fname, fdata, fmime = files[0]
                rec = _RUNTIME.run(
                    storage.update_publication_cover(bot, user.id, code, fname, fdata, fmime),
                    timeout=90.0,
                )
                if rec.cover_item and rec.cover_item.file_id and len(fdata) <= 20 * 1024 * 1024:
                    _RUNTIME._media_bytes_cache[rec.cover_item.file_id] = (fdata, fmime or "image/jpeg")
                    _RUNTIME._media_bytes_cache.move_to_end(rec.cover_item.file_id)
                self._send_json(200, {"ok": True, "album": _album_to_detail(rec, user.id)})
                return

            if path.startswith("/api/albums/") and path.endswith("/photos"):
                code = path.removeprefix("/api/albums/").removesuffix("/photos").strip("/")
                content_type = self.headers.get("Content-Type", "")
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0:
                    raise ValidationError("Файл не передан.")
                raw_body = self.rfile.read(length)
                _, files = _parse_multipart(content_type, raw_body)
                photo_files: list[tuple[str, bytes, str]] = []
                thumbnails: dict[int, tuple[str, bytes, str]] = {}
                for field_name, fname, data, mime in files:
                    ext = Path(fname).suffix.lower()
                    if mime.lower() in ("", "application/octet-stream"):
                        ext_map = {".mp4": "video/mp4", ".mov": "video/quicktime", ".webm": "video/webm", ".mkv": "video/x-matroska", ".m4v": "video/mp4", ".mp3": "audio/mpeg", ".ogg": "audio/ogg", ".wav": "audio/wav", ".m4a": "audio/mp4", ".flac": "audio/flac", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp", ".gif": "image/gif"}
                        mime = ext_map.get(ext, mime)
                    if not (mime.lower() in ALLOWED_UPLOAD_MIMES or mime.lower().startswith(("image/", "video/", "audio/"))):
                        raise ValidationError(f"Неподдерживаемый формат файла: {fname}")
                    if field_name == "photos":
                        photo_files.append((fname, data, mime))
                    elif field_name.startswith("thumb_"):
                        idx_s = field_name.removeprefix("thumb_")
                        if idx_s.isdigit():
                            thumbnails[int(idx_s)] = (fname, data, mime)
                rec = _RUNTIME.run(
                    storage.append_uploaded_files(bot, user.id, code, photo_files, thumbnails=thumbnails),
                    timeout=180.0,
                )
                _RUNTIME.warm_media_cache(rec.items[-len(photo_files):], photo_files)
                _RUNTIME.schedule_auto_subtitles_for_items(rec, max(0, len(rec.items) - len(photo_files)))
                self._send_json(200, {"ok": True, "album": _album_to_detail(rec, user.id)})
                return

            if path.startswith("/api/albums/") and path.endswith("/move-photo"):
                code = path.removeprefix("/api/albums/").removesuffix("/move-photo").strip("/")
                body = self._read_json_body()
                photo_idx = int(body.get("photo_index", -1))
                target_code = str(body.get("target_code", "")).strip()
                src_deleted, src_rec, dst_rec = _RUNTIME.run(
                    storage.move_photo_between_publications(bot, user.id, code, photo_idx, target_code)
                )
                self._send_json(
                    200,
                    {
                        "ok": True,
                        "source_deleted": src_deleted,
                        "source_album": _album_to_detail(src_rec, user.id) if src_rec else None,
                        "target_album": _album_to_detail(dst_rec, user.id),
                    },
                )
                return

            if path == "/api/editor/ai/remove-bg":
                from bot.services.ai_retouch import process_ai_remove_background
                ct_ai = self.headers.get("Content-Type") or ""
                _, files_ai = _parse_multipart(ct_ai, body)
                if not files_ai:
                    self._send_json(400, {"ok": False, "error": "Не передано изображение для обработки."})
                    return
                _, fname_ai, fdata_ai, fmime_ai = files_ai[0]
                res_ai = process_ai_remove_background(fdata_ai, filename=fname_ai or "image.png", mime=fmime_ai or "image/png")
                self._send_json(200, res_ai)
                return

            if path.startswith("/api/albums/") and "/media/" in path and path.endswith("/replace"):
                rest_r = path.removeprefix("/api/albums/").removesuffix("/replace").strip("/")
                parts_r = rest_r.split("/media/")
                if len(parts_r) != 2 or not parts_r[1].isdigit():
                    self._send_json(400, {"ok": False, "error": "Некорректный адрес медиафайла."})
                    return
                code_r, idx_r = parts_r[0].strip("/"), int(parts_r[1])
                ct_r = self.headers.get("Content-Type") or ""
                if "multipart/form-data" in ct_r.lower():
                    fields_r, files_r = _parse_multipart(ct_r, body)
                    main_f = next((f for f in files_r if f[0] == "file"), files_r[0] if files_r else None)
                    thumb_f = next((f for f in files_r if f[0] == "thumb"), None)
                    if not main_f:
                        self._send_json(400, {"ok": False, "error": "Не передан файл для сохранения."})
                        return
                    _, fn_r, fbytes_r, fmime_r = main_f
                    th_bytes_r = thumb_f[2] if thumb_f else None
                    w_r = int(fields_r.get("width") or 0)
                    h_r = int(fields_r.get("height") or 0)
                    dur_r = float(fields_r.get("duration_sec") or 0.0)
                else:
                    payload_r = json.loads(body.decode("utf-8") or "{}")
                    up_id = str(payload_r.get("upload_id") or "").strip()
                    if not up_id:
                        self._send_json(400, {"ok": False, "error": "Не указан upload_id."})
                        return
                    up_path = _RUNTIME.uploads.assemble_file(up_id, user.id)
                    fbytes_r = up_path.read_bytes()
                    sess_meta = _RUNTIME.uploads.get_session_meta(up_id)
                    fn_r = str(sess_meta.get("filename") or "edited_video.mp4")
                    fmime_r = str(sess_meta.get("mime_type") or "video/mp4")
                    th_bytes_r = None
                    th_up_id = str(payload_r.get("thumb_upload_id") or "").strip()
                    if th_up_id:
                        try:
                            th_bytes_r = _RUNTIME.uploads.assemble_file(th_up_id, user.id).read_bytes()
                        except Exception:
                            th_bytes_r = None
                    w_r = int(payload_r.get("width") or 0)
                    h_r = int(payload_r.get("height") or 0)
                    dur_r = float(payload_r.get("duration_sec") or 0.0)
                updated_rec = _RUNTIME.run(
                    storage.replace_media_in_publication(
                        bot,
                        user.id,
                        code_r,
                        idx_r,
                        filename=fn_r,
                        data=fbytes_r,
                        mime_type=fmime_r,
                        thumb_bytes=th_bytes_r,
                        width=w_r,
                        height=h_r,
                        duration_sec=dur_r,
                    )
                )
                self._send_json(200, {"ok": True, "album": _album_to_detail(updated_rec, viewer_id=user.id)})
                return

            if path.startswith("/api/albums/") and path.endswith("/save"):
                code = path.removeprefix("/api/albums/").removesuffix("/save").strip("/")
                saves_count, is_saved, notify_owner, album_title = _RUNTIME.run(
                    storage.toggle_save(bot, user.id, code, actor_name=actor_display_name)
                )
                if notify_owner:
                    _RUNTIME.notify_telegram_async(
                        notify_owner,
                        f"{actor_display_name} сохранил(а) ваш альбом «{album_title}»",
                        code,
                    )
                self._send_json(200, {"ok": True, "saves_count": saves_count, "is_saved": is_saved})
                return

            if path.startswith("/api/albums/") and "/comments/" in path and path.endswith("/react"):
                rest = path.removeprefix("/api/albums/").removesuffix("/react").strip("/")
                code, cid = rest.split("/comments/", 1)
                body = self._read_json_body()
                emoji = str(body.get("emoji", ""))
                counts, my_react, notify_target, album_title = _RUNTIME.run(
                    storage.toggle_comment_reaction(
                        bot, user.id, code.strip("/"), cid.strip("/"), emoji, actor_name=actor_display_name
                    )
                )
                if notify_target:
                    act = "лайкнул(а)" if emoji == "👍" else "дизлайкнул(а)"
                    _RUNTIME.notify_telegram_async(
                        notify_target,
                        f"{actor_display_name} {act} ваш комментарий в «{album_title}»",
                        code.strip("/"),
                    )
                self._send_json(200, {"ok": True, "reaction_counts": counts, "my_reaction": my_react})
                return

            if path.startswith("/api/albums/") and path.endswith("/react"):
                code = path.removeprefix("/api/albums/").removesuffix("/react").strip("/")
                body = self._read_json_body()
                emoji = str(body.get("emoji", ""))
                counts, my_react, notify_owner, album_title = _RUNTIME.run(
                    storage.toggle_reaction(bot, user.id, code, emoji, actor_name=actor_display_name)
                )
                if notify_owner:
                    act = "поставил(а) лайк" if emoji == "👍" else "поставил(а) дизлайк"
                    _RUNTIME.notify_telegram_async(
                        notify_owner,
                        f"{actor_display_name} {act} вашему альбому «{album_title}»",
                        code,
                    )
                self._send_json(200, {"ok": True, "reaction_counts": counts, "my_reaction": my_react})
                return

            if path.startswith("/api/albums/") and path.endswith("/comments"):
                code = path.removeprefix("/api/albums/").removesuffix("/comments").strip("/")
                content_type = self.headers.get("Content-Type") or ""
                attachments: list[MediaItem] = []
                if "multipart/form-data" in content_type.lower():
                    length = int(self.headers.get("Content-Length", "0") or 0)
                    if length <= 0 or length > 110 * 1024 * 1024:
                        raise ValidationError("Размер вложений комментария слишком большой.")
                    fields, uploaded_files = _parse_multipart(content_type, self.rfile.read(length))
                    if len(uploaded_files) > 5:
                        raise ValidationError("Можно прикрепить не более 5 файлов к одному комментарию.")
                    text_value = fields.get("text", "")
                    reply_value = fields.get("reply_to_id", "")
                    anonymous_value = fields.get("is_anonymous", "false").lower() in {"1", "true", "yes"}
                    total_upload = sum(len(item[2]) for item in uploaded_files)
                    if total_upload > 100 * 1024 * 1024:
                        raise ValidationError("Общий размер вложений не должен превышать 100 МБ.")
                    for idx, (filename, raw_file, mime) in enumerate(
                        ( (fn, data, mt) for _, fn, data, mt in uploaded_files )
                    ):
                        if not mime.lower().startswith(("image/", "video/", "audio/")):
                            raise ValidationError("В комментариях поддерживаются фото, видео и аудио.")
                        if len(raw_file) > 50 * 1024 * 1024:
                            raise ValidationError("Размер одного вложения не должен превышать 50 МБ.")
                        _, media_item = _RUNTIME.run(
                            storage._store_single_or_chunked_file(bot, idx, filename, raw_file, mime)
                        )
                        attachments.append(media_item)
                else:
                    body = self._read_json_body()
                    text_value = str(body.get("text", ""))
                    reply_value = str(body.get("reply_to_id", ""))
                    anonymous_value = bool(body.get("is_anonymous", False))
                comment, notify_target, album_title = _RUNTIME.run(
                    storage.add_comment(
                        bot,
                        profile,
                        code,
                        str(text_value),
                        reply_to_id=str(reply_value),
                        is_anonymous=anonymous_value,
                        attachments=attachments,
                    )
                )
                if notify_target:
                    prefix = "ответил(а) на ваш комментарий" if comment.reply_to_id else "оставил(а) комментарий"
                    _RUNTIME.notify_telegram_async(
                        notify_target,
                        f"{comment.author_name} {prefix} в «{album_title}»: {comment.text[:80]}",
                        code,
                    )
                self._send_json(201, {"ok": True, "comment": comment.to_public_dict(user.id, code)})
                return
        except Exception as exc:
            self._handle_api_error(exc)
            return

        self._send_json(404, {"ok": False, "error": "not_found"})

    def do_PATCH(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")
        try:
            user = self._auth_user(required=True)
            assert user is not None
            _, _, bot, dp = _RUNTIME.ensure_started()
            storage: TelegramChannelStorage = dp["storage"]

            if path.startswith("/api/profile/tracks/"):
                tid_tr = path.removeprefix("/api/profile/tracks/").strip("/")
                body_tr = self._read_json_body()
                saved_p = _RUNTIME.run(
                    storage.update_profile_track(
                        bot,
                        user.id,
                        tid_tr,
                        title=body_tr.get("title") if "title" in body_tr else None,
                        artist=body_tr.get("artist") if "artist" in body_tr else None,
                        set_primary=bool(body_tr.get("set_primary")),
                        move_dir=str(body_tr.get("move") or "") or None,
                    )
                )
                self._send_json(200, {"ok": True, "user": saved_p.to_public_dict()})
                return

            if path.startswith("/api/profile/") and "/comments/" in path:
                rest = path.removeprefix("/api/profile/")
                tid_s, cid = rest.split("/comments/", 1)
                if not tid_s.strip("/").isdigit():
                    raise ValidationError("Некорректный ID профиля.")
                body_c = self._read_json_body()
                edited_c = _RUNTIME.run(
                    storage.edit_profile_comment(bot, int(tid_s.strip("/")), cid.strip("/"), user.id, str(body_c.get("text", "")))
                )
                self._send_json(200, {"ok": True, "comment": edited_c})
                return

            if path == "/api/profile":
                body = self._read_json_body()
                saved_p = _RUNTIME.run(storage.update_user_profile(bot, user.id, body))
                self._send_json(200, {"ok": True, "user": saved_p.to_public_dict()})
                return

            if path.startswith("/api/albums/"):
                code = path.removeprefix("/api/albums/").strip("/")
                body = self._read_json_body()
                rec = _RUNTIME.run(
                    storage.update_publication(
                        bot,
                        user.id,
                        code,
                        title=body.get("title"),
                        description=body.get("description"),
                        game=body.get("game"),
                        hashtags=body.get("hashtags"),
                        cover_index=body.get("cover_index"),
                        allow_download=body.get("allow_download"),
                        visibility=body.get("visibility"),
                    )
                )
                self._send_json(
                    200,
                    {
                        "ok": True,
                        "title": rec.title,
                        "description": rec.description,
                        "game": rec.game,
                        "hashtags": list(rec.hashtags),
                        "allow_download": rec.allow_download,
                        "visibility": rec.visibility,
                        "cover_index": rec.cover_index,
                        "has_custom_cover": bool(rec.cover_item),
                    },
                )
                return
        except Exception as exc:
            self._handle_api_error(exc)
            return
        self._send_json(404, {"ok": False, "error": "not_found"})

    def do_DELETE(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")
        try:
            user = self._auth_user(required=True)
            assert user is not None
            _, _, bot, dp = _RUNTIME.ensure_started()
            storage: TelegramChannelStorage = dp["storage"]

            if path.startswith("/api/profile/tracks/"):
                tid_tr = path.removeprefix("/api/profile/tracks/").strip("/")
                saved_p = _RUNTIME.run(storage.delete_profile_track(bot, user.id, tid_tr))
                self._send_json(200, {"ok": True, "user": saved_p.to_public_dict()})
                return

            if path.startswith("/api/profile/") and "/comments/" in path:
                rest = path.removeprefix("/api/profile/")
                tid_s, cid = rest.split("/comments/", 1)
                if not tid_s.strip("/").isdigit():
                    raise ValidationError("Некорректный ID профиля.")
                deleted = _RUNTIME.run(storage.delete_profile_comment(bot, int(tid_s.strip("/")), cid.strip("/"), user.id))
                self._send_json(200, {"ok": True, "deleted": deleted})
                return

            if path.startswith("/api/albums/") and "/comments/" in path:
                rest = path.removeprefix("/api/albums/")
                code, cid = rest.split("/comments/", 1)
                deleted = _RUNTIME.run(storage.delete_comment(bot, user.id, code.strip("/"), cid.strip("/")))
                self._send_json(200, {"ok": True, "deleted": deleted})
                return

            if path.startswith("/api/albums/") and "/photos/" in path:
                rest = path.removeprefix("/api/albums/")
                code, idx_raw = rest.split("/photos/", 1)
                if not idx_raw.isdigit():
                    raise ValidationError("Некорректный индекс фото.")
                deleted_album, _ = _RUNTIME.run(
                    storage.delete_photo_from_publication(bot, user.id, code.strip("/"), int(idx_raw))
                )
                self._send_json(200, {"ok": True, "deleted_album": deleted_album})
                return

            if path.startswith("/api/albums/"):
                code = path.removeprefix("/api/albums/").strip("/")
                deleted = _RUNTIME.run(storage.delete_user_publication(bot, user.id, code))
                self._send_json(200, {"ok": True, "deleted": deleted})
                return
        except Exception as exc:
            self._handle_api_error(exc)
            return
        self._send_json(404, {"ok": False, "error": "not_found"})

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        req_t0 = getattr(self, "_req_started_mono", None)
        if req_t0:
            duration_ms = (time.monotonic() - req_t0) * 1000.0
            logger.info("%s - %s (%.1f ms)", self.address_string(), format % args, duration_ms)
        else:
            logger.info("%s - %s", self.address_string(), format % args)
