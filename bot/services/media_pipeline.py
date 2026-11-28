"""Асинхронный конвейер фоновой обработки видео FrankPhoto v52.

Выполняет после загрузки (вне HTTP-запроса и вне просмотра):
1. Извлечение реальных метаданных видео (разрешение, длительность, FPS, кодек, аудио, ориентация).
2. Автоматическое распознавание речи и предварительный перевод субтитров (ru, en) с сохранением в индекс.
3. Опциональный вызов внешнего AI-upscale сервиса (если задан FRANKPHOTO_AI_UPSCALE_URL), без имитации 4K.
4. Защиту от повторной обработки, контроль нагрузки (очередь + воркеры) и возобновление после перезапуска.
"""

from __future__ import annotations

import asyncio
import io
import logging
import os
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Coroutine

logger = logging.getLogger(__name__)

DEFAULT_PRETRANSLATE_LANGS: tuple[str, ...] = ("ru", "en")


def _parse_mp4_mvhd_duration(raw: bytes) -> float:
    """Лёгкий чистый Python-парсер длительности из MP4-бокса mvhd (fallback без PyAV/ffprobe)."""
    idx = raw.find(b"mvhd")
    if idx < 0 or idx + 28 > len(raw):
        return 0.0
    try:
        version = raw[idx + 4]
        if version == 0 and idx + 24 <= len(raw):
            timescale, duration = struct.unpack(">II", raw[idx + 16 : idx + 24])
        elif version == 1 and idx + 36 <= len(raw):
            timescale = struct.unpack(">I", raw[idx + 24 : idx + 28])[0]
            duration = struct.unpack(">Q", raw[idx + 28 : idx + 36])[0]
        else:
            return 0.0
        if timescale > 0 and duration > 0:
            return round(float(duration) / float(timescale), 2)
    except Exception:
        return 0.0
    return 0.0


def probe_video_metadata(source: bytes | Path) -> dict[str, Any]:
    """Определяет реальные метаданные видео (width, height, duration_sec, fps, codec, has_audio, orientation)."""
    meta: dict[str, Any] = {
        "width": 0,
        "height": 0,
        "duration_sec": 0.0,
        "fps": 0.0,
        "codec": "",
        "has_audio": False,
        "orientation": "landscape",
    }
    try:
        import av  # type: ignore

        container_arg: Any = str(source) if isinstance(source, Path) else io.BytesIO(source)
        with av.open(container_arg) as container:
            if container.duration:
                meta["duration_sec"] = round(float(container.duration) / 1_000_000.0, 2)
            v_streams = [s for s in container.streams if s.type == "video"]
            a_streams = [s for s in container.streams if s.type == "audio"]
            meta["has_audio"] = bool(a_streams)
            if v_streams:
                vs = v_streams[0]
                w = int(getattr(vs, "width", 0) or 0)
                h = int(getattr(vs, "height", 0) or 0)
                rot = 0
                try:
                    sd = getattr(vs, "side_data", None) or {}
                    rot = int(sd.get("DISPLAYMATRIX", 0) or 0)
                except Exception:
                    rot = 0
                if abs(rot) in (90, 270):
                    w, h = h, w
                meta["width"] = w
                meta["height"] = h
                if vs.average_rate:
                    try:
                        meta["fps"] = round(float(vs.average_rate), 2)
                    except Exception:
                        pass
                cc = getattr(vs, "codec_context", None)
                if cc and getattr(cc, "name", None):
                    meta["codec"] = str(cc.name)
                if not meta["duration_sec"] and vs.duration and vs.time_base:
                    meta["duration_sec"] = round(float(vs.duration * vs.time_base), 2)
    except Exception:
        # Чистый fallback на MP4 mvhd, если PyAV недоступен
        raw = source.read_bytes() if isinstance(source, Path) and source.exists() else (source if isinstance(source, bytes) else b"")
        if raw:
            meta["duration_sec"] = _parse_mp4_mvhd_duration(raw)

    w = int(meta["width"] or 0)
    h = int(meta["height"] or 0)
    if w > 0 and h > 0:
        if h > w * 1.05:
            meta["orientation"] = "portrait"
        elif w > h * 1.05:
            meta["orientation"] = "landscape"
        else:
            meta["orientation"] = "square"
    return meta


@dataclass(slots=True)
class MediaPipelineTask:
    album_code: str
    media_idx: int
    file_unique_id: str
    dedup_key: str
    attempt: int = 0


class MediaProcessingPipeline:
    """Очередь фоновой обработки видео с контролем нагрузки, дедупликацией и повторами."""

    def __init__(
        self,
        *,
        max_workers: int = 1,
        pretranslate_langs: tuple[str, ...] = DEFAULT_PRETRANSLATE_LANGS,
        ai_upscale_url: str = "",
        cdn_base_url: str = "",
    ) -> None:
        self.max_workers = max(1, min(4, int(max_workers or 1)))
        self.pretranslate_langs = pretranslate_langs
        self.ai_upscale_url = (ai_upscale_url or os.getenv("FRANKPHOTO_AI_UPSCALE_URL", "")).strip()
        self.cdn_base_url = (cdn_base_url or os.getenv("FRANKPHOTO_CDN_BASE_URL", "")).strip().rstrip("/")
        self._queue: asyncio.Queue[MediaPipelineTask] = asyncio.Queue()
        self._in_flight: set[str] = set()
        self._completed: set[str] = set()
        self._workers: list[asyncio.Task[Any]] = []
        self._started = False

    def make_dedup_key(self, album_code: str, media_idx: int, file_unique_id: str) -> str:
        return f"{album_code}:{media_idx}:{file_unique_id or 'nouid'}"

    def ensure_workers(
        self,
        *,
        process_coro: Callable[[MediaPipelineTask], Coroutine[Any, Any, None]],
    ) -> None:
        if self._started:
            return
        self._started = True
        for wi in range(self.max_workers):
            t = asyncio.create_task(self._worker_loop(wi, process_coro), name=f"fp-media-worker-{wi}")
            self._workers.append(t)

    def enqueue(
        self,
        *,
        album_code: str,
        media_idx: int,
        file_unique_id: str,
        force: bool = False,
    ) -> bool:
        key = self.make_dedup_key(album_code, media_idx, file_unique_id)
        if not force and (key in self._in_flight or key in self._completed):
            return False
        self._in_flight.add(key)
        self._queue.put_nowait(
            MediaPipelineTask(
                album_code=album_code,
                media_idx=media_idx,
                file_unique_id=file_unique_id,
                dedup_key=key,
                attempt=0,
            )
        )
        return True

    async def _worker_loop(
        self,
        worker_idx: int,
        process_coro: Callable[[MediaPipelineTask], Coroutine[Any, Any, None]],
    ) -> None:
        while True:
            task = await self._queue.get()
            try:
                await process_coro(task)
                self._completed.add(task.dedup_key)
                self._in_flight.discard(task.dedup_key)
            except Exception as exc:
                logger.warning(
                    "Worker %s ошибка обработки %s (попытка %s): %s",
                    worker_idx,
                    task.dedup_key,
                    task.attempt + 1,
                    exc,
                )
                if task.attempt < 2:
                    task.attempt += 1
                    await asyncio.sleep(1.5 * task.attempt)
                    await self._queue.put(task)
                else:
                    self._in_flight.discard(task.dedup_key)
            finally:
                self._queue.task_done()

    def build_media_url(self, album_code: str, media_idx: int, query: str = "") -> str:
        base = f"{self.cdn_base_url}/media/{album_code}/{media_idx}" if self.cdn_base_url else f"/media/{album_code}/{media_idx}"
        return f"{base}?{query}" if query else base

    def get_capabilities(self) -> dict[str, Any]:
        return {
            "workers": self.max_workers,
            "pretranslate_langs": list(self.pretranslate_langs),
            "ai_upscale_configured": bool(self.ai_upscale_url),
            "cdn_configured": bool(self.cdn_base_url),
            "queue_size": self._queue.qsize(),
            "in_flight": len(self._in_flight),
        }
