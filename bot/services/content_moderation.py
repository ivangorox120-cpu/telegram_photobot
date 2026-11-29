"""Локальный автономный анализатор видеоконтента 18+ (без облачных API и внешней отправки видео).

Архитектура:
- Выборка нескольких кадров с равномерным интервалом по всей длительности видео (PyAV).
- Контекстный локальный анализ (NumPy YCbCr/HSV + защита от ложных срабатываний на тёплый свет,
  сепию, портреты крупным планом и одиночные шумные кадры) + поддержка опциональной локальной
  ONNX-модели (FRANKPHOTO_NSFW_ONNX_PATH) через переиспользуемый экземпляр onnxruntime.InferenceSession.
- Трёхуровневая классификация:
    * "safe"         -> "Без возрастных ограничений"
    * "nsfw"         -> "18+"
    * "needs_review" -> "Требуется проверка"
"""

from __future__ import annotations

import io
import logging
import os
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

ANALYZER_VERSION = "local_cv_v1"

RATING_LABELS: dict[str, str] = {
    "safe": "Без возрастных ограничений",
    "nsfw": "18+",
    "needs_review": "Требуется проверка",
}


@dataclass(slots=True)
class ModerationResult:
    rating: str  # "safe" | "nsfw" | "needs_review"
    label: str
    score: float
    frames_analyzed: int
    version: str = ANALYZER_VERSION
    reason: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "content_rating": self.rating,
            "content_rating_label": self.label,
            "content_rating_score": round(float(self.score), 4),
            "content_rating_frames": int(self.frames_analyzed),
            "content_rating_version": self.version,
            "reason": self.reason,
        }


class LocalContentModerationService:
    """Переиспользуемый локальный анализатор видео (без сторонних облачных сервисов)."""

    def __init__(self, *, onnx_model_path: str = "", max_frames: int = 8) -> None:
        self.onnx_model_path = (onnx_model_path or os.getenv("FRANKPHOTO_NSFW_ONNX_PATH", "")).strip()
        self.max_frames = max(3, min(16, int(max_frames)))
        self._lock = threading.Lock()
        self._onnx_session: Any = None
        self._onnx_input_name: str = ""
        self._onnx_load_attempted = False

    def _ensure_onnx_session(self) -> Any:
        """Загружает локальную ONNX-модель один раз и переиспользует между задачами очереди."""
        if not self.onnx_model_path:
            return None
        with self._lock:
            if self._onnx_session is not None:
                return self._onnx_session
            if self._onnx_load_attempted:
                return None
            self._onnx_load_attempted = True
            p = Path(self.onnx_model_path)
            if not p.exists() or not p.is_file():
                logger.info("Локальная ONNX-модель модерации не найдена по пути %s; используется встроенный CV-анализатор.", p)
                return None
            try:
                import onnxruntime as ort  # type: ignore[import-not-found]
                sess = ort.InferenceSession(str(p), providers=["CPUExecutionProvider"])
                self._onnx_session = sess
                self._onnx_input_name = sess.get_inputs()[0].name
                logger.info("Загружена локальная ONNX-модель модерации контента: %s", p.name)
                return self._onnx_session
            except Exception as exc:
                logger.warning("Не удалось загрузить локальную ONNX-модель модерации (%s): %s", p, exc)
                return None

    def _extract_sampled_frames(self, media_bytes: bytes) -> list[Any]:
        """Извлекает до max_frames кадров с равномерным интервалом по всей длительности видео (224x224 RGB)."""
        if not media_bytes:
            return []
        try:
            import av  # type: ignore[import-not-found]
            import numpy as np  # type: ignore[import-not-found]
        except Exception as exc:
            logger.warning("PyAV/NumPy недоступны для анализа кадров: %s", exc)
            return []

        frames_rgb: list[Any] = []
        try:
            with av.open(io.BytesIO(media_bytes)) as container:
                vstreams = [s for s in container.streams if s.type == "video"]
                if not vstreams:
                    return []
                stream = vstreams[0]
                duration_sec = 0.0
                if stream.duration and stream.time_base:
                    duration_sec = float(stream.duration * stream.time_base)
                elif container.duration:
                    duration_sec = float(container.duration) / 1_000_000.0

                # Планируем равномерные временные точки от 8% до 92% длительности (не только первый кадр)
                if duration_sec > 1.0:
                    n_pts = self.max_frames
                    target_times = [
                        duration_sec * (0.08 + (0.84 * i / max(1, n_pts - 1)))
                        for i in range(n_pts)
                    ]
                    for t_sec in target_times:
                        try:
                            if stream.time_base:
                                ts = int(t_sec / float(stream.time_base))
                                container.seek(ts, stream=stream, backward=True, any_frame=False)
                            for frame in container.decode(video=0):
                                rgb = frame.reformat(width=224, height=224, format="rgb24").to_ndarray()
                                if rgb is not None and rgb.size > 0:
                                    # Пропускаем полностью чёрные переходные кадры
                                    if float(np.mean(rgb)) >= 6.0:
                                        frames_rgb.append(rgb)
                                        break
                        except Exception:
                            continue
                else:
                    # Короткий ролик (<1 с) или без метаданных длительности — берём каждый N-й кадр
                    total_seen = 0
                    for frame in container.decode(video=0):
                        if total_seen % 5 == 0:
                            rgb = frame.reformat(width=224, height=224, format="rgb24").to_ndarray()
                            if rgb is not None and rgb.size > 0 and float(np.mean(rgb)) >= 6.0:
                                frames_rgb.append(rgb)
                                if len(frames_rgb) >= self.max_frames:
                                    break
                        total_seen += 1
        except Exception as exc:
            logger.debug("Ошибка декодирования кадров для модерации: %s", exc)
        return frames_rgb

    def _score_frame_onnx(self, rgb: Any) -> float | None:
        """Локальный инференс ONNX-модели (если подключена)."""
        sess = self._ensure_onnx_session()
        if sess is None or not self._onnx_input_name:
            return None
        try:
            import numpy as np  # type: ignore[import-not-found]
            inp = (rgb.astype(np.float32) / 255.0)
            inp_shape = sess.get_inputs()[0].shape
            if len(inp_shape) == 4 and inp_shape[1] == 3:
                tensor = np.transpose(inp, (2, 0, 1))[None, ...]
            else:
                tensor = inp[None, ...]
            out = sess.run(None, {self._onnx_input_name: tensor})[0]
            arr = np.asarray(out, dtype=np.float32).reshape(-1)
            if arr.size == 1:
                return float(max(0.0, min(1.0, arr[0])))
            if arr.size >= 2:
                # Стандартный бинарный или multi-class выход (последний/NSFW класс после softmax)
                ex = np.exp(arr - np.max(arr))
                probs = ex / np.sum(ex)
                return float(max(0.0, min(1.0, probs[-1])))
        except Exception as exc:
            logger.debug("Ошибка локального ONNX-инференса: %s", exc)
        return None

    def _score_frame_local_cv(self, rgb: Any) -> float:
        """Контекстный локальный CV-скоринг кадра с защитой от ложных срабатываний на свет и портреты."""
        import numpy as np  # type: ignore[import-not-found]

        arr = rgb.astype(np.float32)
        r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]

        # 1. YCbCr skin chrominance + RGB-правила освещённости
        y = 0.299 * r + 0.587 * g + 0.114 * b
        cb = 128.0 - 0.168736 * r - 0.331264 * g + 0.5 * b
        cr = 128.0 + 0.5 * r - 0.418688 * g - 0.081312 * b

        skin_mask = (
            (y > 55.0) & (y < 240.0)
            & (cb >= 77.0) & (cb <= 127.0)
            & (cr >= 133.0) & (cr <= 173.0)
            & (r > g) & (r > b)
            & ((r - g) > 12.0)
        )
        total_px = float(skin_mask.size)
        if total_px <= 0:
            return 0.0
        skin_ratio = float(np.sum(skin_mask)) / total_px

        # 2. Защита от ложных срабатываний на тёплое освещение / сепию / закат / оранжевый фон:
        # если по краям кадра такой же тёплый цветовой сдвиг, снижаем вклад
        border_mask = np.zeros_like(skin_mask, dtype=bool)
        border_mask[:18, :] = True
        border_mask[-18:, :] = True
        border_mask[:, :18] = True
        border_mask[:, -18:] = True
        border_skin_ratio = float(np.sum(skin_mask & border_mask)) / max(1.0, float(np.sum(border_mask)))
        discount = 1.0
        if border_skin_ratio > 0.52:
            # Весь кадр залит тёплым светом/цветокоррекцией
            discount *= 0.45

        # 3. Защита от ложных срабатываний на обычные портреты/селфи (лицо в верхней центральной зоне):
        h, w = skin_mask.shape
        upper_center = skin_mask[int(h * 0.05):int(h * 0.45), int(w * 0.25):int(w * 0.75)]
        torso_center = skin_mask[int(h * 0.35):int(h * 0.90), int(w * 0.15):int(w * 0.85)]
        upper_ratio = float(np.sum(upper_center)) / max(1.0, float(upper_center.size))
        torso_ratio = float(np.sum(torso_center)) / max(1.0, float(torso_center.size))

        # Если кожа почти полностью в зоне лица и торс не открыт — обычный влог/портрет
        if upper_ratio > 0.35 and torso_ratio < 0.28:
            discount *= 0.4

        # 4. Проверка текстуры/цветового разнообразия (однотонный оранжевый/бежевый баннер имеет низкую дисперсию)
        skin_vals = y[skin_mask]
        if skin_vals.size > 20:
            luma_std = float(np.std(skin_vals))
            if luma_std < 8.5:
                discount *= 0.30

        # Итоговый нормированный скор [0.0 .. 1.0] с учётом центральной зоны и защит от ложных срабатываний
        combined = ((skin_ratio * 0.65) + (torso_ratio * 0.35)) * discount
        # Масштабируем так, чтобы <0.25 было однозначно safe, 0.38..0.58 -> needs_review, >=0.60 -> nsfw
        score = max(0.0, min(1.0, combined / 0.78))
        return float(score)

    def analyze_frames(self, frames_rgb: list[Any]) -> ModerationResult:
        """Классифицирует набор кадров с учётом контекста всего ролика."""
        if not frames_rgb:
            return ModerationResult(
                rating="needs_review",
                label=RATING_LABELS["needs_review"],
                score=0.0,
                frames_analyzed=0,
                reason="Не удалось извлечь кадры видео — требуется проверка.",
            )

        frame_scores: list[float] = []
        for rgb in frames_rgb:
            onnx_sc = self._score_frame_onnx(rgb)
            if onnx_sc is not None:
                frame_scores.append(onnx_sc)
            else:
                frame_scores.append(self._score_frame_local_cv(rgb))

        frame_scores.sort(reverse=True)
        n = len(frame_scores)
        top_score = frame_scores[0]
        # Берём среднее по 2-3 наиболее выраженным кадрам (контекст ролика, а не 1 случайный кадр)
        top_k = frame_scores[: min(3, n)]
        context_score = sum(top_k) / len(top_k)
        high_frames = sum(1 for s in frame_scores if s >= 0.72)
        borderline_frames = sum(1 for s in frame_scores if s >= 0.45)

        if (high_frames >= 2 and context_score >= 0.72) or (n <= 2 and top_score >= 0.80):
            return ModerationResult(
                rating="nsfw",
                label=RATING_LABELS["nsfw"],
                score=context_score,
                frames_analyzed=n,
                reason="Обнаружены устойчивые чувствительные сцены на нескольких кадрах.",
            )
        if context_score >= 0.45 or top_score >= 0.65 or borderline_frames >= 2:
            return ModerationResult(
                rating="needs_review",
                label=RATING_LABELS["needs_review"],
                score=max(context_score, top_score * 0.85),
                frames_analyzed=n,
                reason="Пограничный результат анализа — видео отправлено на дополнительную проверку.",
            )
        return ModerationResult(
            rating="safe",
            label=RATING_LABELS["safe"],
            score=context_score,
            frames_analyzed=n,
            reason="Чувствительных сцен не обнаружено.",
        )

    def analyze_video_bytes(self, media_bytes: bytes) -> ModerationResult:
        """Синхронный анализ видео (вызывается внутри asyncio.to_thread из очереди MediaPipeline)."""
        frames = self._extract_sampled_frames(media_bytes)
        return self.analyze_frames(frames)
