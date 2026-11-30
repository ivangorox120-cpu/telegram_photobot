"""Модуль подключения нейросетевых инструментов ретуши и удаления фона для редактора FrankPhoto.

Не имитирует AI-удаление объектов или фона обычным размытием.
Поддерживает:
1. Внешний HTTP-сервис AI-обработки (`FRANKPHOTO_AI_RETOUCH_URL`, POST multipart `image` + `mode`).
2. API remove.bg (`REMOVE_BG_API_KEY`) для удаления фона.
3. Когда внешний AI-провайдер не подключён — возвращает честный статус `configured=False`,
   после чего клиентский редактор использует детерминированный локальный алгоритм
   (edge-aware chroma/color-distance segmentation с настраиваемым порогом и смягчением краёв).
"""

from __future__ import annotations

import base64
import logging
import os
import urllib.error
import urllib.request
import uuid
from typing import Any

logger = logging.getLogger(__name__)


def get_ai_retouch_capabilities() -> dict[str, Any]:
    custom_url = (os.getenv("FRANKPHOTO_AI_RETOUCH_URL") or "").strip()
    remove_bg_key = (os.getenv("REMOVE_BG_API_KEY") or "").strip()
    provider = "custom_http" if custom_url else ("remove_bg" if remove_bg_key else "none")
    return {
        "configured": bool(custom_url or remove_bg_key),
        "provider": provider,
        "supports_remove_bg": bool(custom_url or remove_bg_key),
        "supports_inpaint": bool(custom_url),
    }


def _encode_multipart(fields: dict[str, str], file_field: str, filename: str, data: bytes, mime: str) -> tuple[bytes, str]:
    boundary = f"----FrankPhotoAI{uuid.uuid4().hex}"
    chunks: list[bytes] = []
    for k, v in fields.items():
        chunks.append(
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode("utf-8")
        )
    chunks.append(
        (
            f"--{boundary}\r\n"
            f"Content-Disposition: form-data; name=\"{file_field}\"; filename=\"{filename}\"\r\n"
            f"Content-Type: {mime}\r\n\r\n"
        ).encode("utf-8")
    )
    chunks.append(data)
    chunks.append(f"\r\n--{boundary}--\r\n".encode("utf-8"))
    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"


def process_ai_remove_background(image_bytes: bytes, *, filename: str = "image.png", mime: str = "image/png") -> dict[str, Any]:
    """Удаляет фон через подключённый AI-провайдер или возвращает честный статус для локального режима."""
    caps = get_ai_retouch_capabilities()
    if not caps["configured"]:
        return {
            "ok": True,
            "configured": False,
            "mode": "local_chroma",
            "message": "Внешний AI-модуль не подключён (задайте FRANKPHOTO_AI_RETOUCH_URL или REMOVE_BG_API_KEY). Применён локальный алгоритм выделения фона по цвету краёв.",
        }

    custom_url = (os.getenv("FRANKPHOTO_AI_RETOUCH_URL") or "").strip()
    remove_bg_key = (os.getenv("REMOVE_BG_API_KEY") or "").strip()

    try:
        if custom_url:
            body, ctype = _encode_multipart({"mode": "remove_bg"}, "image", filename, image_bytes, mime)
            req = urllib.request.Request(custom_url, data=body, method="POST", headers={"Content-Type": ctype})
        else:
            body, ctype = _encode_multipart({"size": "auto"}, "image_file", filename, image_bytes, mime)
            req = urllib.request.Request(
                "https://api.remove.bg/v1.0/removebg",
                data=body,
                method="POST",
                headers={"Content-Type": ctype, "X-Api-Key": remove_bg_key},
            )
        with urllib.request.urlopen(req, timeout=25) as resp:
            out_bytes = resp.read()
        if not out_bytes:
            raise RuntimeError("AI-сервис вернул пустой ответ")
        b64 = base64.b64encode(out_bytes).decode("ascii")
        return {
            "ok": True,
            "configured": True,
            "mode": caps["provider"],
            "image_data_url": f"data:image/png;base64,{b64}",
        }
    except Exception as exc:
        logger.warning("AI remove-bg failed, falling back to local mode: %s", exc)
        return {
            "ok": True,
            "configured": False,
            "mode": "local_chroma",
            "message": f"AI-сервис временно недоступен ({exc}). Применён локальный алгоритм выделения фона.",
        }
