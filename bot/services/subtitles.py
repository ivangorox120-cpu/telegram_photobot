"""Сервис субтитров (WebVTT) и ИИ-перевода субтитров (ТОЛЬКО ТЕКСТ, без озвучивания).

Принципы работы:
- Работает исключительно с текстовыми субтитрами (WebVTT). Не генерирует голос,
  не создаёт аудиодорожки и никак не изменяет оригинальный звук видео.
- Использует реальные внешние API (OpenAI-совместимый Whisper/Chat, Gemini, LibreTranslate),
  если на сервере заданы соответствующие API-ключи.
- Если провайдер не подключён, честно возвращает статус `provider_unconfigured` и никогда
  не генерирует фиктивные субтитры или фиктивный перевод.
- Кеширует готовые WebVTT-дорожки в памяти и на диске (по file_unique_id / коду медиа),
  чтобы повторно не обрабатывать одно и то же видео.
- Обработка выполняется асинхронно в фоне (не блокирует запуск и просмотр видео).
"""

from __future__ import annotations

import asyncio
import gc
import hashlib
import importlib.util
import threading
import json
import logging
import os
import re
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

SUPPORTED_LANGUAGES: tuple[dict[str, str], ...] = (
    {"code": "ru", "name": "Русский"},
    {"code": "en", "name": "English"},
    {"code": "uk", "name": "Українська"},
    {"code": "es", "name": "Español"},
    {"code": "de", "name": "Deutsch"},
    {"code": "fr", "name": "Français"},
    {"code": "ja", "name": "日本語"},
    {"code": "ko", "name": "한국어"},
    {"code": "zh", "name": "中文"},
    {"code": "tr", "name": "Türkçe"},
    {"code": "pt", "name": "Português"},
    {"code": "it", "name": "Italiano"},
    {"code": "pl", "name": "Polski"},
)

LANGUAGE_NAME_MAP: dict[str, str] = {item["code"]: item["name"] for item in SUPPORTED_LANGUAGES}

_VTT_TIME_RE = re.compile(
    r"(?:(?P<h>\d{1,2}):)?(?P<m>\d{2}):(?P<s>\d{2})[.,](?P<ms>\d{3})"
)


@dataclass(slots=True)
class SubtitleCue:
    start: float
    end: float
    text: str


@dataclass(slots=True)
class SubtitleTrack:
    id: str
    lang: str
    label: str
    source: str = "original"  # "original" | "auto" | "ai_translated"
    source_lang: str = ""
    vtt_text: str = ""
    created_at: float = field(default_factory=time.time)

    def to_meta(self, album_code: str, media_idx: int) -> dict[str, Any]:
        return {
            "id": self.id,
            "lang": self.lang,
            "label": self.label,
            "source": self.source,
            "source_lang": self.source_lang,
            "format": "vtt",
            "url": f"/api/albums/{album_code}/media/{media_idx}/subtitles/{self.id}.vtt",
        }


@dataclass(slots=True)
class SubtitleJob:
    job_id: str
    cache_key: str
    status: str = "processing"  # "processing" | "ready" | "error" | "provider_unconfigured"
    message: str = ""
    code: str = ""
    track_id: str = ""
    original_track_id: str = ""
    detected_lang: str = ""
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)

    def to_dict(self, album_code: str = "", media_idx: int = 0) -> dict[str, Any]:
        res: dict[str, Any] = {
            "job_id": self.job_id,
            "status": self.status,
            "message": self.message,
            "code": self.code,
            "track_id": self.track_id,
            "original_track_id": self.original_track_id,
            "detected_lang": self.detected_lang,
        }
        if self.track_id and album_code:
            res["track_url"] = f"/api/albums/{album_code}/media/{media_idx}/subtitles/{self.track_id}.vtt"
        if self.original_track_id and album_code:
            res["original_track_url"] = (
                f"/api/albums/{album_code}/media/{media_idx}/subtitles/{self.original_track_id}.vtt"
            )
        return res


def _parse_ts(raw: str) -> float | None:
    m = _VTT_TIME_RE.search(raw.strip())
    if not m:
        return None
    hours = int(m.group("h") or 0)
    mins = int(m.group("m"))
    secs = int(m.group("s"))
    ms = int(m.group("ms"))
    return hours * 3600.0 + mins * 60.0 + secs + ms / 1000.0


def _format_ts(sec: float) -> str:
    sec = max(0.0, float(sec))
    total_ms = int(round(sec * 1000))
    ms = total_ms % 1000
    total_s = total_ms // 1000
    s = total_s % 60
    total_m = total_s // 60
    m = total_m % 60
    h = total_m // 60
    return f"{h:02d}:{m:02d}:{s:02d}.{ms:03d}"


def parse_vtt(vtt_text: str) -> list[SubtitleCue]:
    """Разбирает WebVTT или SRT текст в список реплик с временными метками."""
    if not vtt_text:
        return []
    text = vtt_text.replace("\r\n", "\n").replace("\r", "\n").lstrip("\ufeff")
    blocks = re.split(r"\n\s*\n", text)
    cues: list[SubtitleCue] = []
    for block in blocks:
        lines = [ln.strip() for ln in block.split("\n") if ln.strip()]
        if not lines:
            continue
        if lines[0].upper().startswith("WEBVTT") or lines[0].upper().startswith("NOTE"):
            continue
        time_idx = -1
        for i, ln in enumerate(lines):
            if "-->" in ln:
                time_idx = i
                break
        if time_idx < 0:
            continue
        parts = lines[time_idx].split("-->")
        if len(parts) < 2:
            continue
        start = _parse_ts(parts[0])
        end = _parse_ts(parts[1].split()[0] if parts[1].strip() else "")
        if start is None or end is None:
            continue
        cue_text = "\n".join(lines[time_idx + 1 :]).strip()
        if cue_text:
            cues.append(SubtitleCue(start=start, end=max(end, start + 0.1), text=cue_text))
    return cues


def split_long_cue(cue: SubtitleCue, max_chars: int = 84) -> list[SubtitleCue]:
    """Разбивает длинную реплику на читаемые фрагменты по границам предложений/слов без обрезки текста."""
    clean = re.sub(r"\s+", " ", (cue.text or "").strip())
    if not clean:
        return []
    if len(clean) <= max_chars:
        return [SubtitleCue(start=cue.start, end=max(cue.end, cue.start + 0.2), text=clean)]

    words = clean.split(" ")
    parts: list[str] = []
    buf: list[str] = []
    cur_len = 0
    for w in words:
        add_len = len(w) + (1 if buf else 0)
        if buf and cur_len + add_len > max_chars:
            parts.append(" ".join(buf))
            buf = [w]
            cur_len = len(w)
        else:
            buf.append(w)
            cur_len += add_len
            if cur_len >= int(max_chars * 0.6) and re.search(r"[.!?…]$", w):
                parts.append(" ".join(buf))
                buf = []
                cur_len = 0
    if buf:
        parts.append(" ".join(buf))

    total_chars = sum(len(x) for x in parts) or 1
    total_dur = max(0.4, float(cue.end) - float(cue.start))
    out: list[SubtitleCue] = []
    cursor = float(cue.start)
    for i, part in enumerate(parts):
        frac = len(part) / total_chars
        seg_dur = max(0.25, total_dur * frac)
        end_t = float(cue.end) if i == len(parts) - 1 else min(float(cue.end), cursor + seg_dur)
        out.append(SubtitleCue(start=cursor, end=max(end_t, cursor + 0.2), text=part))
        cursor = end_t
    return out


def format_vtt(cues: list[SubtitleCue]) -> str:
    """Форматирует список реплик в валидный WebVTT."""
    out = ["WEBVTT", ""]
    for cue in cues:
        clean = (cue.text or "").strip()
        if not clean:
            continue
        out.append(f"{_format_ts(cue.start)} --> {_format_ts(cue.end)}")
        out.append(clean)
        out.append("")
    return "\n".join(out).strip() + "\n"


def normalize_lang_code(raw: str, allow_auto: bool = False) -> str:
    code = (raw or "").strip().lower().replace("_", "-")
    if not code:
        return "auto" if allow_auto else "ru"
    if allow_auto and code == "auto":
        return "auto"
    short = code.split("-")[0]
    if short in LANGUAGE_NAME_MAP:
        return short
    if re.fullmatch(r"[a-z]{2,3}", short):
        return short
    return "auto" if allow_auto else "ru"


def lang_label(code: str) -> str:
    if code == "auto":
        return "Автоопределение"
    return LANGUAGE_NAME_MAP.get(code, code.upper())


def _encode_multipart_formdata(
    fields: dict[str, str],
    file_field: str,
    filename: str,
    file_bytes: bytes,
    content_type: str = "video/mp4",
) -> tuple[bytes, str]:
    boundary = f"----FrankPhotoBoundary{uuid.uuid4().hex}"
    chunks: list[bytes] = []
    for k, v in fields.items():
        chunks.append(f"--{boundary}\r\n".encode("utf-8"))
        chunks.append(f'Content-Disposition: form-data; name="{k}"\r\n\r\n'.encode("utf-8"))
        chunks.append(f"{v}\r\n".encode("utf-8"))
    chunks.append(f"--{boundary}\r\n".encode("utf-8"))
    chunks.append(
        f'Content-Disposition: form-data; name="{file_field}"; filename="{filename}"\r\n'.encode("utf-8")
    )
    chunks.append(f"Content-Type: {content_type}\r\n\r\n".encode("utf-8"))
    chunks.append(file_bytes)
    chunks.append(f"\r\n--{boundary}--\r\n".encode("utf-8"))
    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"


_WHISPER_HALLUCINATION_PHRASES: tuple[str, ...] = (
    "субтитры создавал",
    "субтитры сделал",
    "редактор субтитров",
    "корректор субтитров",
    "продолжение следует",
    "подпишитесь на канал",
    "подписывайтесь на канал",
    "ставьте лайки",
    "спасибо за просмотр",
    "thank you for watching",
    "thanks for watching",
    "please subscribe",
    "subtitles by",
    "amara.org",
    "dimatorzok",
    "dima torzok",
    "mbc 뉴스",
    "ご視聴ありがとう",
    "시청해주셔서 감사합니다",
)


def _is_hallucinated_segment(seg: Any, text: str) -> bool:
    """Отсеивает галлюцинации Whisper (тишина, музыка без речи, зацикливание, штампы)."""
    clean = (text or "").strip()
    if not clean:
        return True
    # Только пунктуация, ноты, скобки или слишком короткий мусор
    alnum = re.sub(r"[^\wА-Яа-яЁё]+", "", clean)
    if len(alnum) < 2:
        return True

    norm = re.sub(r"\s+", " ", clean.lower()).strip(" .!?,;:-—…♪♫[]()")
    for phrase in _WHISPER_HALLUCINATION_PHRASES:
        if phrase in norm:
            return True

    # Проверка метрик уверенности Whisper (поддерживает и объекты faster-whisper, и dict OpenAI/Groq)
    def _metric(name: str, default: float) -> float:
        try:
            val = seg.get(name) if isinstance(seg, dict) else getattr(seg, name, None)
            return float(val) if val is not None else default
        except Exception:
            return default

    no_speech = _metric("no_speech_prob", 0.0)
    avg_logprob = _metric("avg_logprob", 0.0)
    comp_ratio = _metric("compression_ratio", 1.0)
    if no_speech > 0.62:
        return True
    if avg_logprob < -1.05:
        return True
    if comp_ratio > 2.2:
        return True

    # Патологическое повторение одного слова подряд или в пределах одной реплики
    words = re.findall(r"[\wА-Яа-яЁё]+", norm)
    if len(words) >= 4:
        run = 1
        for i in range(1, len(words)):
            if words[i] == words[i - 1]:
                run += 1
                if run >= 4:
                    return True
            else:
                run = 1
    if len(words) >= 6:
        most_common = max(words.count(w) for w in set(words))
        if (most_common / len(words)) >= 0.65:
            return True
    return False


class SubtitleService:
    """Управление субтитрами, кешем WebVTT и текстовым ИИ-переводом (без озвучки)."""

    def __init__(
        self,
        *,
        subtitle_service_url: str = "",
        subtitle_service_token: str = "",
        hf_api_token: str = "",
        hf_asr_model: str = "openai/whisper-large-v3-turbo",
        builtin_translate_enabled: bool = True,
        local_whisper_enabled: bool = True,
        local_whisper_model: str = "tiny",
        groq_api_key: str = "",
        groq_asr_model: str = "whisper-large-v3-turbo",
        openai_api_key: str = "",
        openai_base_url: str = "https://api.openai.com/v1",
        asr_model: str = "whisper-1",
        translate_model: str = "gpt-4o-mini",
        gemini_api_key: str = "",
        gemini_model: str = "gemini-2.0-flash",
        libretranslate_url: str = "",
        libretranslate_api_key: str = "",
        cache_dir: str = "",
    ) -> None:
        self.subtitle_service_url = subtitle_service_url.strip().rstrip("/")
        self.subtitle_service_token = subtitle_service_token.strip()
        self.hf_api_token = hf_api_token.strip()
        self.hf_asr_model = hf_asr_model.strip() or "openai/whisper-large-v3-turbo"
        self.builtin_translate_enabled = bool(builtin_translate_enabled)
        self.local_whisper_enabled = bool(local_whisper_enabled)
        self.local_whisper_model = local_whisper_model.strip() or "tiny"
        self._whisper_lock = threading.Lock()
        self._whisper_model_instance: Any = None
        self._local_whisper_error: str = ""
        self._no_speech_keys: set[str] = set()
        self.groq_api_key = groq_api_key.strip()
        self.groq_asr_model = groq_asr_model.strip() or "whisper-large-v3-turbo"
        self.openai_api_key = openai_api_key.strip()
        self.openai_base_url = (openai_base_url.strip() or "https://api.openai.com/v1").rstrip("/")
        self.asr_model = asr_model.strip() or "whisper-1"
        self.translate_model = translate_model.strip() or "gpt-4o-mini"
        self.gemini_api_key = gemini_api_key.strip()
        self.gemini_model = gemini_model.strip() or "gemini-2.0-flash"
        self.libretranslate_url = libretranslate_url.strip().rstrip("/")
        self.libretranslate_api_key = libretranslate_api_key.strip()

        base_cache = Path(cache_dir) if cache_dir.strip() else Path(tempfile.gettempdir()) / "frankphoto_subtitles_cache"
        self.cache_dir = base_cache
        self.cache_dir.mkdir(parents=True, exist_ok=True)

        # media_key -> {track_id: SubtitleTrack}
        self._tracks: dict[str, dict[str, SubtitleTrack]] = {}
        # job_id -> SubtitleJob
        self._jobs: dict[str, SubtitleJob] = {}
        # cache_key -> job_id (защита от повторной параллельной обработки)
        self._active_by_key: dict[str, str] = {}
        self._tasks: dict[str, asyncio.Task[Any]] = {}

    def get_provider_status(self) -> dict[str, Any]:
        if self.subtitle_service_url:
            asr_provider = "frankphoto_service"
        elif self.groq_api_key:
            asr_provider = "groq"
        elif self.openai_api_key:
            asr_provider = "openai"
        elif self.hf_api_token:
            asr_provider = "huggingface"
        elif self._is_local_whisper_available():
            asr_provider = "local_whisper"
        else:
            asr_provider = ""

        if self.openai_api_key:
            translate_provider = "openai"
        elif self.gemini_api_key:
            translate_provider = "gemini"
        elif self.libretranslate_url:
            translate_provider = "libretranslate"
        elif self.builtin_translate_enabled:
            translate_provider = "frankphoto_builtin"
        else:
            translate_provider = ""

        return {
            "asr_configured": bool(asr_provider),
            "translate_configured": bool(translate_provider),
            "asr_provider": asr_provider,
            "translate_provider": translate_provider,
            "asr_error": self._local_whisper_error if not asr_provider else "",
            "builtin_translate": translate_provider == "frankphoto_builtin",
            "upload_supported": True,
            "text_only": True,
            "dubbing_enabled": False,
            "supported_languages": list(SUPPORTED_LANGUAGES),
        }

    def _is_local_whisper_available(self) -> bool:
        if not self.local_whisper_enabled:
            self._local_whisper_error = "Локальный faster-whisper отключён настройкой LOCAL_WHISPER_ENABLED=0."
            return False
        try:
            if importlib.util.find_spec("faster_whisper") is None:
                self._local_whisper_error = "Модуль faster-whisper не установлен в окружении сервера."
                return False
            self._local_whisper_error = ""
            return True
        except Exception as exc:
            self._local_whisper_error = f"Ошибка проверки faster-whisper: {exc}"
            return False

    def _no_speech_path(self, mkey: str) -> Path:
        return self.cache_dir / f"{mkey}.nospeech"

    def _is_no_speech_cached(self, mkey: str) -> bool:
        if mkey in self._no_speech_keys:
            return True
        if self._no_speech_path(mkey).exists():
            self._no_speech_keys.add(mkey)
            return True
        return False

    def _mark_no_speech(self, mkey: str) -> None:
        self._no_speech_keys.add(mkey)
        try:
            self._no_speech_path(mkey).write_text("1", encoding="utf-8")
        except Exception:
            pass

    def _clear_no_speech(self, mkey: str) -> None:
        self._no_speech_keys.discard(mkey)
        try:
            p_ns = self._no_speech_path(mkey)
            if p_ns.exists():
                p_ns.unlink()
        except Exception:
            pass

    def get_active_job_for_media(self, album_code: str, media_idx: int, media_item: Any) -> SubtitleJob | None:
        mkey = self.media_key(album_code, media_idx, media_item)
        for key, jid in list(self._active_by_key.items()):
            if key.startswith(f"{mkey}:"):
                job = self._jobs.get(jid)
                if job and job.status == "processing":
                    return job
        if self._is_no_speech_cached(mkey):
            return SubtitleJob(
                job_id=f"nospeech-{mkey[:8]}",
                cache_key=f"{mkey}:orig:auto",
                status="no_speech",
                code="no_speech",
                message="В этом видео не обнаружена речь для субтитров.",
            )
        return None

    def ensure_auto_subtitles(
        self,
        *,
        album_code: str,
        media_idx: int,
        media_item: Any,
        fetch_media_coro_factory: Any,
    ) -> SubtitleJob | None:
        """Автоматически запускает генерацию оригинальных субтитров для видео в фоне, если их ещё нет."""
        if getattr(media_item, "media_type", "") != "video":
            return None
        mkey = self.media_key(album_code, media_idx, media_item)
        self._sync_embedded_tracks(mkey, media_item)
        if self._find_original_track(mkey, "auto") is not None:
            return None
        if self._is_no_speech_cached(mkey):
            return SubtitleJob(
                job_id=f"nospeech-{mkey[:8]}",
                cache_key=f"{mkey}:orig:auto",
                status="no_speech",
                code="no_speech",
                message="В этом видео не обнаружена речь для субтитров.",
            )
        if not self.get_provider_status()["asr_configured"]:
            return None
        return self.request_subtitles(
            album_code=album_code,
            media_idx=media_idx,
            media_item=media_item,
            fetch_media_coro_factory=fetch_media_coro_factory,
            mode="original",
            source_lang="auto",
            target_lang="ru",
        )

    @staticmethod
    def media_key(album_code: str, media_idx: int, media_item: Any) -> str:
        raw = getattr(media_item, "file_unique_id", "") or getattr(media_item, "file_id", "") or f"{album_code}:{media_idx}"
        return hashlib.sha256(str(raw).encode("utf-8")).hexdigest()[:24]

    def _disk_path(self, mkey: str, track_id: str) -> Path:
        safe_id = re.sub(r"[^a-zA-Z0-9_.-]+", "_", track_id)[:64]
        return self.cache_dir / f"{mkey}__{safe_id}.json"

    def _save_track(self, mkey: str, track: SubtitleTrack) -> None:
        self._tracks.setdefault(mkey, {})[track.id] = track
        try:
            payload = {
                "id": track.id,
                "lang": track.lang,
                "label": track.label,
                "source": track.source,
                "source_lang": track.source_lang,
                "vtt_text": track.vtt_text,
                "created_at": track.created_at,
            }
            self._disk_path(mkey, track.id).write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        except Exception as exc:
            logger.debug("Не удалось записать кеш субтитров на диск: %s", exc)

    def _load_disk_tracks(self, mkey: str) -> None:
        bucket = self._tracks.setdefault(mkey, {})
        prefix = f"{mkey}__"
        try:
            for p in self.cache_dir.glob(f"{prefix}*.json"):
                try:
                    data = json.loads(p.read_text(encoding="utf-8"))
                    tid = str(data.get("id", "")).strip()
                    vtt = str(data.get("vtt_text", "")).strip()
                    if tid and vtt and tid not in bucket:
                        bucket[tid] = SubtitleTrack(
                            id=tid,
                            lang=str(data.get("lang", "en")),
                            label=str(data.get("label", lang_label(str(data.get("lang", "en"))))),
                            source=str(data.get("source", "original")),
                            source_lang=str(data.get("source_lang", "")),
                            vtt_text=vtt,
                            created_at=float(data.get("created_at", time.time())),
                        )
                except Exception:
                    continue
        except Exception:
            pass

    def _sync_embedded_tracks(self, mkey: str, media_item: Any) -> None:
        self._load_disk_tracks(mkey)
        bucket = self._tracks.setdefault(mkey, {})
        for raw in getattr(media_item, "subtitles", []) or []:
            if not isinstance(raw, dict):
                continue
            tid = str(raw.get("id", "")).strip()
            vtt = str(raw.get("vtt_text", "")).strip()
            if not tid or not vtt:
                continue
            if tid not in bucket:
                lang = normalize_lang_code(str(raw.get("lang", "en")))
                bucket[tid] = SubtitleTrack(
                    id=tid,
                    lang=lang,
                    label=str(raw.get("label", "") or lang_label(lang)),
                    source=str(raw.get("source", "original") or "original"),
                    source_lang=str(raw.get("source_lang", "")),
                    vtt_text=vtt,
                )

    def list_tracks(self, album_code: str, media_idx: int, media_item: Any) -> list[dict[str, Any]]:
        mkey = self.media_key(album_code, media_idx, media_item)
        self._sync_embedded_tracks(mkey, media_item)
        tracks = list(self._tracks.get(mkey, {}).values())
        tracks.sort(key=lambda t: (0 if t.source == "original" else (1 if t.source == "auto" else 2), t.lang, t.id))
        return [t.to_meta(album_code, media_idx) for t in tracks]

    def get_track_vtt(self, album_code: str, media_idx: int, media_item: Any, track_id: str) -> SubtitleTrack | None:
        mkey = self.media_key(album_code, media_idx, media_item)
        self._sync_embedded_tracks(mkey, media_item)
        return self._tracks.get(mkey, {}).get(track_id)

    def get_job(self, job_id: str) -> SubtitleJob | None:
        return self._jobs.get(job_id)

    def save_uploaded_track(
        self,
        *,
        album_code: str,
        media_idx: int,
        media_item: Any,
        raw_text: str,
        lang: str = "en",
        label: str = "",
    ) -> SubtitleTrack:
        cues = parse_vtt(raw_text)
        if not cues:
            raise ValueError("Файл субтитров пуст или имеет некорректный формат (поддерживаются .vtt и .srt).")
        norm_vtt = format_vtt(cues)
        norm_lang = normalize_lang_code(lang, allow_auto=False)
        mkey = self.media_key(album_code, media_idx, media_item)
        self._sync_embedded_tracks(mkey, media_item)
        track = SubtitleTrack(
            id=f"orig_{norm_lang}",
            lang=norm_lang,
            label=(label or "").strip()[:48] or lang_label(norm_lang),
            source="original",
            source_lang=norm_lang,
            vtt_text=norm_vtt,
        )
        self._save_track(mkey, track)
        return track

    def _find_original_track(self, mkey: str, source_lang: str) -> SubtitleTrack | None:
        tracks = list(self._tracks.get(mkey, {}).values())
        originals = [t for t in tracks if t.source in {"original", "auto"}]
        if not originals:
            return None
        if source_lang != "auto":
            for t in originals:
                if t.lang == source_lang:
                    return t
        # Предпочитаем вручную загруженные оригиналы перед автосубтитрами
        originals.sort(key=lambda t: (0 if t.source == "original" else 1, t.created_at))
        return originals[0]

    def _find_translated_track(self, mkey: str, source_lang: str, target_lang: str) -> SubtitleTrack | None:
        for t in self._tracks.get(mkey, {}).values():
            if t.source == "ai_translated" and t.lang == target_lang:
                if source_lang == "auto" or not t.source_lang or t.source_lang == source_lang:
                    return t
        return None

    def request_subtitles(
        self,
        *,
        album_code: str,
        media_idx: int,
        media_item: Any,
        fetch_media_coro_factory: Any,
        mode: str = "translate",
        source_lang: str = "auto",
        target_lang: str = "ru",
        force_retry: bool = False,
    ) -> SubtitleJob:
        """Возвращает готовые кешированные субтитры, запускает фоновую задачу или честно сообщает об отсутствии API."""
        mode = "original" if mode == "original" else "translate"
        src = normalize_lang_code(source_lang, allow_auto=True)
        tgt = normalize_lang_code(target_lang, allow_auto=False)
        mkey = self.media_key(album_code, media_idx, media_item)
        self._sync_embedded_tracks(mkey, media_item)

        orig = self._find_original_track(mkey, src)

        # 1. Быстрый возврат из кеша (без повторного обращения к API)
        if mode == "original" and orig is not None:
            job = SubtitleJob(
                job_id=f"cached-{uuid.uuid4().hex[:10]}",
                cache_key=f"{mkey}:orig:{src}",
                status="ready",
                message="Субтитры загружены из кеша.",
                track_id=orig.id,
                original_track_id=orig.id,
                detected_lang=orig.lang,
            )
            self._jobs[job.job_id] = job
            return job

        if mode == "translate":
            if orig is not None and orig.lang == tgt:
                job = SubtitleJob(
                    job_id=f"cached-{uuid.uuid4().hex[:10]}",
                    cache_key=f"{mkey}:tr:{src}:{tgt}",
                    status="ready",
                    message="Оригинальные субтитры уже на выбранном языке.",
                    track_id=orig.id,
                    original_track_id=orig.id,
                    detected_lang=orig.lang,
                )
                self._jobs[job.job_id] = job
                return job
            tr = self._find_translated_track(mkey, src, tgt)
            if tr is not None:
                job = SubtitleJob(
                    job_id=f"cached-{uuid.uuid4().hex[:10]}",
                    cache_key=f"{mkey}:tr:{src}:{tgt}",
                    status="ready",
                    message="Перевод субтитров загружен из кеша.",
                    track_id=tr.id,
                    original_track_id=orig.id if orig else "",
                    detected_lang=tr.source_lang or (orig.lang if orig else ""),
                )
                self._jobs[job.job_id] = job
                return job

        # 1.5. При ручном повторе очищаем кеш no_speech и перепроверяем видео заново
        if force_retry:
            self._clear_no_speech(mkey)
        if orig is None and not force_retry and self._is_no_speech_cached(mkey):
            job = SubtitleJob(
                job_id=f"nospeech-{uuid.uuid4().hex[:8]}",
                cache_key=f"{mkey}:{mode}:{src}:{tgt}",
                status="no_speech",
                code="no_speech",
                message="В этом видео не обнаружена речь для субтитров.",
            )
            self._jobs[job.job_id] = job
            return job

        # 2. Проверяем наличие провайдеров ДО запуска фоновой задачи (никакой имитации!)
        status_info = self.get_provider_status()
        if orig is None and not status_info["asr_configured"]:
            job = SubtitleJob(
                job_id=f"unconf-{uuid.uuid4().hex[:10]}",
                cache_key=f"{mkey}:{mode}:{src}:{tgt}",
                status="provider_unconfigured",
                code="asr_not_configured",
                message=(
                    "У этого видео нет встроенных субтитров, а распознавание речи на сервере сейчас недоступно"
                    + (f" ({status_info.get('asr_error')})" if status_info.get("asr_error") else "")
                    + ". Установите faster-whisper или укажите FRANKPHOTO_SUBTITLE_SERVICE_URL / OPENAI_API_KEY / HF_API_TOKEN в Render, либо загрузите файл .vtt/.srt."
                ),
            )
            self._jobs[job.job_id] = job
            return job

        if mode == "translate" and not status_info["translate_configured"]:
            job = SubtitleJob(
                job_id=f"unconf-{uuid.uuid4().hex[:10]}",
                cache_key=f"{mkey}:{mode}:{src}:{tgt}",
                status="provider_unconfigured",
                code="translate_not_configured",
                message=(
                    "Сервис ИИ-перевода субтитров не подключён на сервере. "
                    "Укажите OPENAI_API_KEY, GEMINI_API_KEY или LIBRETRANSLATE_URL в настройках Render."
                ),
                original_track_id=orig.id if orig else "",
            )
            self._jobs[job.job_id] = job
            return job

        # 3. Защита от повторной параллельной обработки того же видео
        cache_key = f"{mkey}:{mode}:{src}:{tgt}"
        existing_job_id = self._active_by_key.get(cache_key)
        if existing_job_id and existing_job_id in self._jobs:
            existing = self._jobs[existing_job_id]
            if existing.status == "processing":
                return existing

        job = SubtitleJob(
            job_id=f"sub-{uuid.uuid4().hex[:12]}",
            cache_key=cache_key,
            status="processing",
            message="Распознавание речи и перевод субтитров…" if mode == "translate" else "Создание субтитров…",
        )
        self._jobs[job.job_id] = job
        self._active_by_key[cache_key] = job.job_id

        async def _runner() -> None:
            try:
                cur_orig = orig
                if cur_orig is None:
                    # Если параллельно уже идёт автораспознавание этого же видео, ждём его результат, чтобы не декодировать дважды
                    for active_k, active_jid in list(self._active_by_key.items()):
                        if active_jid != job.job_id and active_k.startswith(f"{mkey}:original:"):
                            peer_task = self._tasks.get(active_jid)
                            if peer_task and not peer_task.done():
                                job.message = "Ожидание завершения распознавания речи…"
                                job.updated_at = time.time()
                                try:
                                    await asyncio.shield(peer_task)
                                except Exception:
                                    pass
                                cur_orig = self._find_original_track(mkey, src)
                                break
                if cur_orig is None and self._is_no_speech_cached(mkey):
                    job.status = "no_speech"
                    job.code = "no_speech"
                    job.message = "В этом видео не обнаружена речь для субтитров."
                    job.updated_at = time.time()
                    return
                if cur_orig is None:
                    job.message = "Загрузка видео для извлечения речи…"
                    job.updated_at = time.time()
                    media_tuple = await fetch_media_coro_factory()
                    if not media_tuple:
                        raise RuntimeError("Не удалось получить видеофайл из хранилища Telegram.")
                    video_bytes, mime_type = media_tuple
                    job.message = "Распознавание речи в текст (WebVTT)…"
                    job.updated_at = time.time()
                    vtt_orig, detected_lang = await asyncio.to_thread(
                        self._transcribe_audio_to_vtt,
                        video_bytes,
                        mime_type,
                        src,
                    )
                    cues = parse_vtt(vtt_orig)
                    if not cues:
                        self._mark_no_speech(mkey)
                        job.status = "no_speech"
                        job.code = "no_speech"
                        job.message = "В этом видео не обнаружена речь для субтитров."
                        job.updated_at = time.time()
                        return
                    norm_vtt = format_vtt(cues)
                    det = normalize_lang_code(detected_lang or (src if src != "auto" else "en"))
                    cur_orig = SubtitleTrack(
                        id=f"auto_{det}",
                        lang=det,
                        label=f"{lang_label(det)} (авто)",
                        source="auto",
                        source_lang=det,
                        vtt_text=norm_vtt,
                    )
                    self._save_track(mkey, cur_orig)

                job.original_track_id = cur_orig.id
                job.detected_lang = cur_orig.lang

                if mode == "original" or cur_orig.lang == tgt:
                    job.track_id = cur_orig.id
                    job.status = "ready"
                    job.message = "Субтитры готовы."
                    job.updated_at = time.time()
                    return

                job.message = f"ИИ-перевод текста субтитров на {lang_label(tgt)}…"
                job.updated_at = time.time()
                orig_cues = parse_vtt(cur_orig.vtt_text)
                if not orig_cues:
                    raise RuntimeError("Исходные субтитры не содержат текстовых реплик.")
                translated_cues = await asyncio.to_thread(
                    self._translate_cues,
                    orig_cues,
                    cur_orig.lang,
                    tgt,
                )
                tr_vtt = format_vtt(translated_cues)
                tr_track = SubtitleTrack(
                    id=f"ai_{cur_orig.lang}_to_{tgt}",
                    lang=tgt,
                    label=f"{lang_label(tgt)} (ИИ-перевод)",
                    source="ai_translated",
                    source_lang=cur_orig.lang,
                    vtt_text=tr_vtt,
                )
                self._save_track(mkey, tr_track)
                job.track_id = tr_track.id
                job.status = "ready"
                job.message = f"Субтитры переведены на {lang_label(tgt)} (только текст)."
                job.updated_at = time.time()
            except Exception as exc:
                logger.warning("Ошибка обработки субтитров (%s): %s", job.job_id, exc)
                job.status = "error"
                job.code = "processing_failed"
                job.message = str(exc) or "Не удалось обработать субтитры."
                job.updated_at = time.time()
            finally:
                if self._active_by_key.get(cache_key) == job.job_id:
                    self._active_by_key.pop(cache_key, None)
                self._tasks.pop(job.job_id, None)

        task = asyncio.create_task(_runner())
        self._tasks[job.job_id] = task
        return job

    def _transcribe_audio_to_vtt(
        self,
        media_bytes: bytes,
        mime_type: str,
        source_lang: str,
    ) -> tuple[str, str]:
        """Реальное распознавание речи в WebVTT: собственный сервис FrankPhoto -> Hugging Face -> OpenAI."""
        if self.subtitle_service_url:
            return self._transcribe_via_frankphoto_service(media_bytes, mime_type, source_lang)
        use_groq = bool(self.groq_api_key)
        if use_groq or self.openai_api_key:
            pass
        elif self.hf_api_token:
            return self._transcribe_via_huggingface(media_bytes, mime_type, source_lang)
        elif self._is_local_whisper_available():
            return self._transcribe_via_local_whisper(media_bytes, mime_type, source_lang)
        else:
            raise RuntimeError("Провайдер распознавания речи не настроен.")
        ext = "mp4"
        if "webm" in (mime_type or "").lower():
            ext = "webm"
        elif "quicktime" in (mime_type or "").lower():
            ext = "mov"
        api_base = "https://api.groq.com/openai/v1" if use_groq else self.openai_base_url
        api_key = self.groq_api_key if use_groq else self.openai_api_key
        api_model = self.groq_asr_model if use_groq else self.asr_model
        fields = {
            "model": api_model,
            "response_format": "verbose_json",
            "temperature": "0",
        }
        if source_lang and source_lang != "auto":
            fields["language"] = source_lang

        body, content_type = _encode_multipart_formdata(
            fields=fields,
            file_field="file",
            filename=f"video.{ext}",
            file_bytes=media_bytes,
            content_type=mime_type or "video/mp4",
        )
        req = urllib.request.Request(
            f"{api_base}/audio/transcriptions",
            data=body,
            method="POST",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": content_type,
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")[:260]
            raise RuntimeError(f"Ошибка API распознавания речи (HTTP {exc.code}): {err_body}") from exc
        except Exception as exc:
            raise RuntimeError(f"Сетевая ошибка при распознавании речи: {exc}") from exc

        data = json.loads(raw)
        detected = str(data.get("language", "") or "")
        segments = data.get("segments") or []
        cues: list[SubtitleCue] = []
        for seg in segments:
            text = str(seg.get("text", "")).strip()
            if _is_hallucinated_segment(seg, text):
                continue
            start = float(seg.get("start", 0.0))
            end = float(seg.get("end", start + 1.0))
            cues.extend(split_long_cue(SubtitleCue(start=start, end=max(end, start + 0.2), text=text)))
        if not cues and str(data.get("text", "")).strip():
            cues.append(SubtitleCue(start=0.0, end=5.0, text=str(data["text"]).strip()))
        return format_vtt(cues), detected

    def _translate_cues(
        self,
        cues: list[SubtitleCue],
        source_lang: str,
        target_lang: str,
    ) -> list[SubtitleCue]:
        """Переводит ТОЛЬКО текстовые строки субтитров, сохраняя исходные временные метки 1-к-1."""
        texts = [c.text for c in cues]
        if self.openai_api_key:
            translated = self._translate_batch_openai(texts, source_lang, target_lang)
        elif self.gemini_api_key:
            translated = self._translate_batch_gemini(texts, source_lang, target_lang)
        elif self.libretranslate_url:
            translated = self._translate_batch_libretranslate(texts, source_lang, target_lang)
        elif self.builtin_translate_enabled:
            translated = self._translate_batch_builtin(texts, source_lang, target_lang)
        else:
            raise RuntimeError("Провайдер перевода субтитров отключён.")

        if len(translated) != len(cues):
            raise RuntimeError("Провайдер перевода вернул несовпадающее количество реплик субтитров.")
        return [
            SubtitleCue(start=cue.start, end=cue.end, text=(tr or cue.text).strip())
            for cue, tr in zip(cues, translated)
        ]

    def _translate_batch_openai(self, texts: list[str], source_lang: str, target_lang: str) -> list[str]:
        target_name = lang_label(target_lang)
        payload = {
            "model": self.translate_model,
            "temperature": 0.1,
            "response_format": {"type": "json_object"},
            "messages": [
                {
                    "role": "system",
                    "content": (
                        f"You are a subtitle translator. Translate each subtitle string from {source_lang} to "
                        f"{target_name} ({target_lang}). Preserve exact array length and order. "
                        'Return ONLY valid JSON: {"translations": ["..."]}.'
                    ),
                },
                {"role": "user", "content": json.dumps({"lines": texts}, ensure_ascii=False)},
            ],
        }
        req = urllib.request.Request(
            f"{self.openai_base_url}/chat/completions",
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            method="POST",
            headers={
                "Authorization": f"Bearer {self.openai_api_key}",
                "Content-Type": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")[:260]
            raise RuntimeError(f"Ошибка API перевода (HTTP {exc.code}): {err_body}") from exc
        content = data["choices"][0]["message"]["content"]
        parsed = json.loads(content)
        arr = parsed.get("translations")
        if not isinstance(arr, list):
            raise RuntimeError("Некорректный формат ответа API перевода.")
        return [str(x) for x in arr]

    def _translate_batch_gemini(self, texts: list[str], source_lang: str, target_lang: str) -> list[str]:
        target_name = lang_label(target_lang)
        prompt = (
            f"Translate each subtitle string from {source_lang} to {target_name} ({target_lang}). "
            f"Keep the exact same count ({len(texts)}) and order. "
            'Return ONLY JSON object {"translations": ["..."]}.\n'
            + json.dumps({"lines": texts}, ensure_ascii=False)
        )
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1},
        }
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.gemini_model}:generateContent?key={self.gemini_api_key}"
        )
        req = urllib.request.Request(
            url,
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")[:260]
            raise RuntimeError(f"Ошибка Gemini API перевода (HTTP {exc.code}): {err_body}") from exc
        raw_text = data["candidates"][0]["content"]["parts"][0]["text"]
        parsed = json.loads(raw_text)
        arr = parsed.get("translations")
        if not isinstance(arr, list):
            raise RuntimeError("Некорректный формат ответа Gemini API перевода.")
        return [str(x) for x in arr]

    def _translate_batch_libretranslate(self, texts: list[str], source_lang: str, target_lang: str) -> list[str]:
        out: list[str] = []
        for line in texts:
            payload: dict[str, Any] = {
                "q": line,
                "source": source_lang if source_lang != "auto" else "auto",
                "target": target_lang,
                "format": "text",
            }
            if self.libretranslate_api_key:
                payload["api_key"] = self.libretranslate_api_key
            req = urllib.request.Request(
                f"{self.libretranslate_url}/translate",
                data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                method="POST",
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
            out.append(str(data.get("translatedText", line)))
        return out

    def _transcribe_via_frankphoto_service(
        self,
        media_bytes: bytes,
        mime_type: str,
        source_lang: str,
    ) -> tuple[str, str]:
        ext = "mp4"
        if "webm" in (mime_type or "").lower():
            ext = "webm"
        elif "quicktime" in (mime_type or "").lower():
            ext = "mov"
        qs = urllib.parse.urlencode({"language": source_lang or "auto", "ext": ext})
        headers = {"Content-Type": mime_type or "video/mp4"}
        if self.subtitle_service_token:
            headers["Authorization"] = f"Bearer {self.subtitle_service_token}"
        req = urllib.request.Request(
            f"{self.subtitle_service_url}/transcribe?{qs}",
            data=media_bytes,
            method="POST",
            headers=headers,
        )
        try:
            with urllib.request.urlopen(req, timeout=180) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")[:260]
            raise RuntimeError(f"Ошибка собственного сервиса субтитров (HTTP {exc.code}): {err_body}") from exc
        except Exception as exc:
            raise RuntimeError(f"Собственный сервис субтитров недоступен: {exc}") from exc
        if not data.get("ok") or not data.get("vtt"):
            raise RuntimeError(str(data.get("error") or "Собственный сервис не вернул субтитры."))
        return str(data["vtt"]), str(data.get("language") or "")

    def _transcribe_via_huggingface(
        self,
        media_bytes: bytes,
        mime_type: str,
        source_lang: str,
    ) -> tuple[str, str]:
        url = f"https://api-inference.huggingface.co/models/{self.hf_asr_model}"
        req = urllib.request.Request(
            url,
            data=media_bytes,
            method="POST",
            headers={
                "Authorization": f"Bearer {self.hf_api_token}",
                "Content-Type": mime_type or "video/mp4",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")[:260]
            raise RuntimeError(f"Ошибка Hugging Face Whisper API (HTTP {exc.code}): {err_body}") from exc
        cues: list[SubtitleCue] = []
        chunks = data.get("chunks") if isinstance(data, dict) else None
        if isinstance(chunks, list):
            for ch in chunks:
                txt = str(ch.get("text", "")).strip()
                ts = ch.get("timestamp")
                if not txt or not isinstance(ts, list) or len(ts) < 2:
                    continue
                st = float(ts[0] or 0.0)
                en = float(ts[1] if ts[1] is not None else st + 2.0)
                cues.append(SubtitleCue(start=st, end=max(en, st + 0.2), text=txt))
        if not cues and isinstance(data, dict) and str(data.get("text", "")).strip():
            cues.append(SubtitleCue(start=0.0, end=5.0, text=str(data["text"]).strip()))
        return format_vtt(cues), ("" if source_lang == "auto" else source_lang)

    @staticmethod
    def _norm_gtx_lang(code: str) -> str:
        c = (code or "").strip().lower()
        if not c or c == "auto":
            return "auto"
        if c == "zh":
            return "zh-CN"
        return c

    def _translate_single_gtx(self, text: str, source_lang: str, target_lang: str) -> str:
        sl = self._norm_gtx_lang(source_lang)
        tl = self._norm_gtx_lang(target_lang)
        qs = urllib.parse.urlencode({"client": "gtx", "sl": sl, "tl": tl, "dt": "t"})
        body = urllib.parse.urlencode({"q": text}).encode("utf-8")
        req = urllib.request.Request(
            f"https://translate.googleapis.com/translate_a/single?{qs}",
            data=body,
            method="POST",
            headers={
                "User-Agent": "FrankPhoto/41",
                "Content-Type": "application/x-www-form-urlencoded; charset=utf-8",
            },
        )
        with urllib.request.urlopen(req, timeout=25) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
        if isinstance(data, list) and data and isinstance(data[0], list):
            out = "".join(str(part[0]) for part in data[0] if isinstance(part, list) and part and part[0] is not None)
            if out.strip():
                return out
        raise RuntimeError("Некорректный ответ встроенного переводчика (gtx).")

    def _translate_single_mymemory(self, text: str, source_lang: str, target_lang: str) -> str:
        sl = source_lang if source_lang and source_lang != "auto" else "en"
        qs = urllib.parse.urlencode({"q": text[:480], "langpair": f"{sl}|{target_lang}"})
        req = urllib.request.Request(
            f"https://api.mymemory.translated.net/get?{qs}",
            headers={"User-Agent": "FrankPhoto/41"},
        )
        with urllib.request.urlopen(req, timeout=25) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
        status_code = int(data.get("responseStatus") or 0)
        tr = str((data.get("responseData") or {}).get("translatedText") or "").strip()
        if status_code and status_code != 200:
            raise RuntimeError(f"MyMemory вернул статус {status_code}: {tr[:120]}")
        if not tr or tr.upper().startswith("MYMEMORY WARNING"):
            raise RuntimeError("Резервный переводчик (MyMemory) временно ограничил лимит запросов.")
        return tr

    def _translate_batch_builtin(self, texts: list[str], source_lang: str, target_lang: str) -> list[str]:
        """Встроенный бесплатный переводчик FrankPhoto (без платных API-ключей, только текст)."""
        if not texts:
            return []
        sep = "\n<<<FP_SUB_SEP>>>\n"
        out: list[str] = []
        batch: list[str] = []
        batch_len = 0

        def _flush(items: list[str]) -> list[str]:
            if not items:
                return []
            if len(items) > 1:
                joined = sep.join(items)
                try:
                    raw_tr = self._translate_single_gtx(joined, source_lang, target_lang)
                    parts = [p.strip() for p in re.split(r"\s*<<<\s*FP_SUB_SEP\s*>>>\s*", raw_tr)]
                    if len(parts) == len(items):
                        return parts
                except Exception as exc:
                    logger.debug("Пакетный перевод gtx не совпал, переход на построчный: %s", exc)
            res: list[str] = []
            for ln in items:
                try:
                    res.append(self._translate_single_gtx(ln, source_lang, target_lang).strip())
                except Exception as gtx_err:
                    try:
                        res.append(self._translate_single_mymemory(ln, source_lang, target_lang).strip())
                    except Exception as mm_err:
                        raise RuntimeError(
                            f"Ошибка перевода субтитров: основной ({gtx_err}) и резервный ({mm_err}) сервисы недоступны."
                        ) from mm_err
            return res

        for line in texts:
            clean = line.replace("\n", " ").strip()
            if batch and (batch_len + len(clean) + len(sep) > 900 or len(batch) >= 12):
                out.extend(_flush(batch))
                batch = []
                batch_len = 0
            batch.append(clean)
            batch_len += len(clean) + len(sep)
        if batch:
            out.extend(_flush(batch))
        return out

    @staticmethod
    def _preprocess_audio_for_whisper(audio: Any) -> Any:
        """Убирает DC-смещение и мягко нормализует тихую речь без клиппинга и разгона тишины."""
        import numpy as np  # type: ignore[import-not-found]

        arr = np.asarray(audio, dtype=np.float32)
        if arr.size == 0:
            return arr
        arr = np.nan_to_num(arr, nan=0.0, posinf=0.0, neginf=0.0)
        arr = arr - float(np.mean(arr))
        peak = float(np.max(np.abs(arr)))
        if 0.002 < peak < 0.72:
            gain = min(10.0, 0.85 / peak)
            arr = np.clip(arr * gain, -0.98, 0.98)
        return np.ascontiguousarray(arr, dtype=np.float32)

    @staticmethod
    def _decode_audio_to_float32_16k(media_path: Path) -> Any:
        """Декодирует аудиодорожку из видео/аудио в mono 16kHz float32 numpy.ndarray.

        Обходит баг несовместимости faster-whisper с PyAV (`open() got an unexpected keyword argument 'metadata_errors'`),
        потому что открывает контейнер без `metadata_errors` и передаёт готовый массив в WhisperModel.transcribe().
        """
        import numpy as np  # type: ignore[import-not-found]

        av_err: Exception | None = None
        try:
            import av  # type: ignore[import-not-found]

            chunks: list[Any] = []
            with av.open(str(media_path), mode="r") as container:
                audio_streams = [s for s in container.streams if s.type == "audio"]
                if not audio_streams:
                    return np.zeros(0, dtype=np.float32)
                stream = audio_streams[0]
                resampler = av.AudioResampler(format="fltp", layout="mono", rate=16000)
                for frame in container.decode(stream):
                    out_frames = resampler.resample(frame)
                    if out_frames is None:
                        continue
                    if not isinstance(out_frames, list):
                        out_frames = [out_frames]
                    for of in out_frames:
                        arr = of.to_ndarray()
                        if arr.ndim > 1:
                            arr = arr[0]
                        chunks.append(np.asarray(arr, dtype=np.float32).reshape(-1))
                # Сбрасываем буфер ресемплера
                flushed = resampler.resample(None)
                if flushed is not None:
                    if not isinstance(flushed, list):
                        flushed = [flushed]
                    for of in flushed:
                        arr = of.to_ndarray()
                        if arr.ndim > 1:
                            arr = arr[0]
                        chunks.append(np.asarray(arr, dtype=np.float32).reshape(-1))
            if not chunks:
                return np.zeros(0, dtype=np.float32)
            audio = np.concatenate(chunks)
            return np.ascontiguousarray(audio, dtype=np.float32)
        except Exception as exc:
            av_err = exc
            logger.debug("PyAV декодирование не удалось (%s), пробуем ffmpeg…", exc)

        # Резерв: системный ffmpeg (если установлен в контейнере)
        try:
            proc = subprocess.run(
                [
                    "ffmpeg",
                    "-nostdin",
                    "-v",
                    "error",
                    "-i",
                    str(media_path),
                    "-f",
                    "f32le",
                    "-ac",
                    "1",
                    "-ar",
                    "16000",
                    "-vn",
                    "-",
                ],
                capture_output=True,
                timeout=90,
                check=False,
            )
            if proc.returncode == 0 and proc.stdout:
                audio = np.frombuffer(proc.stdout, dtype=np.float32)
                return np.ascontiguousarray(audio, dtype=np.float32)
            ff_err = (proc.stderr or b"").decode("utf-8", errors="replace").strip()[:180]
            raise RuntimeError(f"ffmpeg rc={proc.returncode}: {ff_err}")
        except Exception as ff_exc:
            raise RuntimeError(
                f"Не удалось извлечь аудиодорожку из видео (PyAV: {av_err}; ffmpeg: {ff_exc})"
            ) from ff_exc

    def _transcribe_via_local_whisper(
        self,
        media_bytes: bytes,
        mime_type: str,
        source_lang: str,
    ) -> tuple[str, str]:
        """Встроенное бесплатное распознавание речи через локальный faster-whisper (int8, CPU)."""
        ext = "mp4"
        if "webm" in (mime_type or "").lower():
            ext = "webm"
        elif "quicktime" in (mime_type or "").lower():
            ext = "mov"
        tmp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=f".{ext}") as tf:
                tf.write(media_bytes)
                tmp_path = Path(tf.name)
            model_dir = self.cache_dir / "whisper_models"
            model_dir.mkdir(parents=True, exist_ok=True)
            with self._whisper_lock:
                if self._whisper_model_instance is None:
                    try:
                        from faster_whisper import WhisperModel  # type: ignore[import-not-found]
                    except Exception as exc:
                        self._local_whisper_error = f"Не удалось импортировать faster-whisper: {exc}"
                        raise RuntimeError(self._local_whisper_error) from exc

                    logger.info("Загрузка встроенной модели faster-whisper (%s, int8, cpu)…", self.local_whisper_model)
                    try:
                        self._whisper_model_instance = WhisperModel(
                            self.local_whisper_model,
                            device="cpu",
                            compute_type="int8",
                            cpu_threads=1,
                            download_root=str(model_dir),
                        )
                    except Exception as exc:
                        self._local_whisper_error = f"Не удалось загрузить модель Whisper ({self.local_whisper_model}): {exc}"
                        raise RuntimeError(self._local_whisper_error) from exc

                # Декодируем аудио в 16kHz float32 + убираем DC-смещение и мягко нормализуем тихую речь
                audio_input: Any = str(tmp_path)
                try:
                    decoded_audio = self._decode_audio_to_float32_16k(tmp_path)
                    if getattr(decoded_audio, "size", 0) == 0:
                        return "WEBVTT\n", ("" if source_lang == "auto" else source_lang)
                    audio_input = self._preprocess_audio_for_whisper(decoded_audio)
                except Exception as dec_exc:
                    logger.warning("Преддекодирование аудио не удалось (%s), передаём файл напрямую в Whisper…", dec_exc)

                has_onnx = importlib.util.find_spec("onnxruntime") is not None
                gentle_vad = {
                    "threshold": 0.38,
                    "min_speech_duration_ms": 150,
                    "min_silence_duration_ms": 450,
                    "speech_pad_ms": 120,
                }

                def _run_chunk(chunk_in: Any, offset_sec: float, chunk_dur_sec: float, forced_lang: str) -> tuple[list[SubtitleCue], str]:
                    # Включаем VAD уже на роликах > 6с, чтобы музыка без речи не порождала галлюцинации
                    use_vad_here = has_onnx and chunk_dur_sec > 6.0
                    beam = 2 if chunk_dur_sec <= 320.0 else 1
                    kw: dict[str, Any] = {
                        "vad_filter": use_vad_here,
                        "beam_size": beam,
                        "temperature": (0.0, 0.2),
                        "compression_ratio_threshold": 2.2,
                        "log_prob_threshold": -0.95,
                        "condition_on_previous_text": False,
                        "no_speech_threshold": 0.60,
                        "repetition_penalty": 1.15,
                        "no_repeat_ngram_size": 3,
                        "word_timestamps": True,
                    }
                    if use_vad_here:
                        kw["vad_parameters"] = gentle_vad
                    if forced_lang and forced_lang != "auto":
                        kw["language"] = forced_lang

                    def _exec(run_kw: dict[str, Any]) -> tuple[list[Any], Any]:
                        segs, inf = self._whisper_model_instance.transcribe(chunk_in, **run_kw)
                        return list(segs), inf

                    try:
                        segs_out, inf_out = _exec(kw)
                    except Exception as first_exc:
                        if kw.get("vad_filter"):
                            logger.warning("faster-whisper с VAD завершился ошибкой (%s), повтор без VAD…", first_exc)
                            kw["vad_filter"] = False
                            kw.pop("vad_parameters", None)
                            try:
                                segs_out, inf_out = _exec(kw)
                            except Exception as second_exc:
                                raise RuntimeError(f"Ошибка распознавания речи (faster-whisper): {second_exc}") from second_exc
                        else:
                            raise RuntimeError(f"Ошибка распознавания речи (faster-whisper): {first_exc}") from first_exc

                    # Если мягкий VAD не нашёл ни одного сегмента, но в аудио есть энергия — повторяем без VAD
                    if not segs_out and kw.get("vad_filter") and not isinstance(chunk_in, str):
                        try:
                            import numpy as np  # type: ignore[import-not-found]
                            rms = float(np.sqrt(np.mean(np.square(chunk_in)))) if getattr(chunk_in, "size", 0) else 0.0
                            if rms > 0.0025:
                                kw["vad_filter"] = False
                                kw.pop("vad_parameters", None)
                                segs_out, inf_out = _exec(kw)
                        except Exception:
                            pass

                    chunk_cues: list[SubtitleCue] = []
                    for seg in segs_out:
                        txt = (getattr(seg, "text", "") or "").strip()
                        if _is_hallucinated_segment(seg, txt):
                            continue
                        seg_words = list(getattr(seg, "words", None) or [])
                        valid_words = [
                            w for w in seg_words
                            if (getattr(w, "word", "") or "").strip()
                            and getattr(w, "start", None) is not None
                            and getattr(w, "end", None) is not None
                        ]
                        if valid_words:
                            # Точные границы по словам: субтитр появляется строго в момент произнесения первого слова, а не заранее
                            buf_w: list[Any] = []
                            buf_len = 0
                            for w in valid_words:
                                wt = (getattr(w, "word", "") or "").strip()
                                if buf_w and (buf_len + 1 + len(wt) > 76 or (float(w.start) - float(buf_w[-1].end) > 0.75)):
                                    w_st = offset_sec + float(buf_w[0].start)
                                    w_en = offset_sec + float(buf_w[-1].end)
                                    w_txt = " ".join((getattr(x, "word", "") or "").strip() for x in buf_w).strip()
                                    if w_txt:
                                        chunk_cues.append(SubtitleCue(start=w_st, end=max(w_en, w_st + 0.18), text=w_txt))
                                    buf_w = []
                                    buf_len = 0
                                buf_w.append(w)
                                buf_len += (1 if buf_len else 0) + len(wt)
                            if buf_w:
                                w_st = offset_sec + float(buf_w[0].start)
                                w_en = offset_sec + float(buf_w[-1].end)
                                w_txt = " ".join((getattr(x, "word", "") or "").strip() for x in buf_w).strip()
                                if w_txt:
                                    chunk_cues.append(SubtitleCue(start=w_st, end=max(w_en, w_st + 0.18), text=w_txt))
                        else:
                            st = offset_sec + float(getattr(seg, "start", 0.0) or 0.0)
                            en = offset_sec + float(getattr(seg, "end", st - offset_sec + 1.0) or (st - offset_sec + 1.0))
                            chunk_cues.extend(split_long_cue(SubtitleCue(start=st, end=max(en, st + 0.2), text=txt)))
                    det_l = str(getattr(inf_out, "language", "") or ("" if forced_lang == "auto" else forced_lang))
                    return chunk_cues, det_l

                cues: list[SubtitleCue] = []
                detected = "" if source_lang == "auto" else source_lang
                sr = 16000
                total_samples = int(getattr(audio_input, "size", 0)) if not isinstance(audio_input, str) else 0
                total_sec = total_samples / sr if total_samples > 0 else 0.0

                if total_samples > 0 and total_sec > 600.0:
                    # Длинное видео (>10 мин, включая 30+ мин): чанки по 300с с перекрытием 5с
                    chunk_len = 300 * sr
                    overlap_len = 5 * sr
                    step = chunk_len - overlap_len
                    pos = 0
                    while pos < total_samples:
                        end_pos = min(total_samples, pos + chunk_len)
                        sub_arr = audio_input[pos:end_pos]
                        off_sec = pos / sr
                        ch_cues, ch_lang = _run_chunk(sub_arr, off_sec, (end_pos - pos) / sr, detected or source_lang)
                        if not detected and ch_lang:
                            detected = ch_lang
                        for cc in ch_cues:
                            # Дедупликация на 5-секундной границе перекрытия
                            if cues and cc.start < cues[-1].end - 0.15:
                                prev_norm = cues[-1].text.strip().lower()
                                cur_norm = cc.text.strip().lower()
                                if prev_norm == cur_norm or cur_norm in prev_norm:
                                    continue
                                cc.start = max(cc.start, cues[-1].end)
                                cc.end = max(cc.end, cc.start + 0.2)
                            cues.append(cc)
                        if end_pos >= total_samples:
                            break
                        pos += step
                else:
                    cues, det_lang = _run_chunk(audio_input, 0.0, total_sec or 60.0, source_lang)
                    if source_lang != "auto":
                        detected = source_lang
                    else:
                        detected = det_lang
            return format_vtt(cues), detected
        finally:
            # Освобождаем модель Whisper из RAM сразу после транскрибации (критично для Render Free 512 МБ, чтобы не падали загрузки с 502/503)
            with self._whisper_lock:
                self._whisper_model_instance = None
            gc.collect()
            if tmp_path and tmp_path.exists():
                try:
                    tmp_path.unlink()
                except Exception:
                    pass
