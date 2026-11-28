"""Собственный автономный микросервис FrankPhoto для распознавания речи (Whisper) и текстового перевода субтитров.

Особенности:
- Полностью бесплатный и автономный (использует локальную модель faster-whisper).
- Работает ТОЛЬКО с текстовыми субтитрами (WebVTT). Никакой ИИ-озвучки или изменения звука.
- Готов к запуску локально, на VPS или бесплатно на Hugging Face Spaces (Docker, 16 ГБ RAM, порт 7860).
"""

from __future__ import annotations

import json
import logging
import os
import tempfile
import urllib.parse
import urllib.request
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("frankphoto-subtitle-service")

WHISPER_MODEL_NAME = os.getenv("WHISPER_MODEL", "small").strip() or "small"
WHISPER_DEVICE = os.getenv("WHISPER_DEVICE", "cpu").strip() or "cpu"
WHISPER_COMPUTE = os.getenv("WHISPER_COMPUTE_TYPE", "int8").strip() or "int8"
SERVICE_TOKEN = os.getenv("SUBTITLE_SERVICE_TOKEN", "").strip()
PORT = int(os.getenv("PORT", "7860"))

_MODEL: Any = None


def _get_whisper_model() -> Any:
    global _MODEL
    if _MODEL is None:
        from faster_whisper import WhisperModel  # type: ignore[import-not-found]

        logger.info("Загрузка модели faster-whisper (%s, %s, %s)…", WHISPER_MODEL_NAME, WHISPER_DEVICE, WHISPER_COMPUTE)
        _MODEL = WhisperModel(WHISPER_MODEL_NAME, device=WHISPER_DEVICE, compute_type=WHISPER_COMPUTE)
        logger.info("Модель faster-whisper готова.")
    return _MODEL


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


def _translate_gtx(text: str, source_lang: str, target_lang: str) -> str:
    q = urllib.parse.quote(text)
    sl = source_lang if source_lang and source_lang != "auto" else "auto"
    url = f"https://translate.googleapis.com/translate_a/single?client=gtx&sl={sl}&tl={target_lang}&dt=t&q={q}"
    req = urllib.request.Request(url, headers={"User-Agent": "FrankPhotoSubtitleService/1.0"})
    with urllib.request.urlopen(req, timeout=25) as resp:
        data = json.loads(resp.read().decode("utf-8", errors="replace"))
    if isinstance(data, list) and data and isinstance(data[0], list):
        return "".join(str(part[0]) for part in data[0] if isinstance(part, list) and part and part[0] is not None)
    return text


class SubtitleServiceHandler(BaseHTTPRequestHandler):
    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _check_auth(self) -> bool:
        if not SERVICE_TOKEN:
            return True
        auth = self.headers.get("Authorization", "").strip()
        if auth == f"Bearer {SERVICE_TOKEN}" or self.headers.get("X-Service-Token", "").strip() == SERVICE_TOKEN:
            return True
        self._send_json(HTTPStatus.UNAUTHORIZED, {"ok": False, "error": "unauthorized"})
        return False

    def do_GET(self) -> None:  # noqa: N802
        path = urllib.parse.urlsplit(self.path).path.rstrip("/") or "/"
        if path in {"/", "/health"}:
            self._send_json(
                HTTPStatus.OK,
                {
                    "ok": True,
                    "service": "frankphoto-subtitle-service",
                    "model": WHISPER_MODEL_NAME,
                    "text_only": True,
                    "dubbing_enabled": False,
                },
            )
            return
        self._send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "not_found"})

    def do_POST(self) -> None:  # noqa: N802
        if not self._check_auth():
            return
        parsed = urllib.parse.urlsplit(self.path)
        path = parsed.path.rstrip("/") or "/"
        query = urllib.parse.parse_qs(parsed.query)
        content_len = int(self.headers.get("Content-Length", "0") or 0)
        if content_len <= 0 or content_len > 60 * 1024 * 1024:
            self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "invalid_payload_size"})
            return
        body = self.rfile.read(content_len)

        if path == "/transcribe":
            source_lang = (query.get("language", ["auto"])[0] or "auto").strip().lower()
            ext = (query.get("ext", ["mp4"])[0] or "mp4").strip().lower().lstrip(".")
            if ext not in {"mp4", "webm", "mov", "mkv", "mp3", "ogg", "wav", "m4a"}:
                ext = "mp4"
            tmp_path: Path | None = None
            try:
                with tempfile.NamedTemporaryFile(delete=False, suffix=f".{ext}") as tf:
                    tf.write(body)
                    tmp_path = Path(tf.name)
                model = _get_whisper_model()
                kwargs: dict[str, Any] = {"vad_filter": True, "beam_size": 3}
                if source_lang and source_lang != "auto":
                    kwargs["language"] = source_lang
                segments, info = model.transcribe(str(tmp_path), **kwargs)
                lines = ["WEBVTT", ""]
                cue_count = 0
                for seg in segments:
                    txt = (seg.text or "").strip()
                    if not txt:
                        continue
                    lines.append(f"{_format_ts(seg.start)} --> {_format_ts(seg.end)}")
                    lines.append(txt)
                    lines.append("")
                    cue_count += 1
                detected = str(getattr(info, "language", "") or ("" if source_lang == "auto" else source_lang))
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "ok": True,
                        "language": detected,
                        "cues_count": cue_count,
                        "vtt": "\n".join(lines).strip() + "\n",
                        "text_only": True,
                    },
                )
            except Exception as exc:
                logger.exception("Ошибка распознавания речи: %s", exc)
                self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": str(exc)})
            finally:
                if tmp_path and tmp_path.exists():
                    try:
                        tmp_path.unlink()
                    except Exception:
                        pass
            return

        if path == "/translate":
            try:
                payload = json.loads(body.decode("utf-8"))
                lines_in = payload.get("lines") or []
                src = str(payload.get("source_lang", "auto") or "auto")
                tgt = str(payload.get("target_lang", "ru") or "ru")
                translated = [_translate_gtx(str(ln), src, tgt) for ln in lines_in]
                self._send_json(HTTPStatus.OK, {"ok": True, "translations": translated, "text_only": True})
            except Exception as exc:
                self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": str(exc)})
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "not_found"})


def main() -> None:
    server = ThreadingHTTPServer(("0.0.0.0", PORT), SubtitleServiceHandler)
    logger.info("FrankPhoto Subtitle Service запущен на порту %s", PORT)
    server.serve_forever()


if __name__ == "__main__":
    main()
