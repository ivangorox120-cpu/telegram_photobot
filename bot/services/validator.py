"""Валидация формата и размера входящих фотографий (включая оригиналы без сжатия) и подписей."""

from __future__ import annotations

from dataclasses import dataclass

from aiogram.types import Message

# Лимит скачивания файла через Telegram Bot API (для проксирования оригинала в галерею)
MAX_IMAGE_SIZE_BYTES = 20 * 1024 * 1024  # 20 МБ
SUPPORTED_IMAGE_MIMES = frozenset({"image/jpeg", "image/png", "image/webp", "image/gif"})


@dataclass(frozen=True, slots=True)
class PhotoValidationResult:
    """Результат проверки сообщения с изображением."""

    ok: bool
    file_id: str = ""
    file_unique_id: str = ""
    is_document: bool = False
    mime_type: str = "image/jpeg"
    error_message: str = ""


def is_supported_image_message(message: Message) -> bool:
    """Быстрая проверка: является ли сообщение фотографией или изображением без сжатия."""
    if message.photo:
        return True
    if message.document:
        mime = (message.document.mime_type or "").lower()
        return mime in SUPPORTED_IMAGE_MIMES
    return False


def validate_photo_message(message: Message) -> PhotoValidationResult:
    """Проверяет сообщение с фото или несжатым изображением (документом)."""
    if message.photo:
        best_photo = message.photo[-1]
        if best_photo.file_size and best_photo.file_size > MAX_IMAGE_SIZE_BYTES:
            return PhotoValidationResult(
                ok=False,
                error_message="⚠️ Фотография слишком большая (максимум 20 МБ).",
            )
        return PhotoValidationResult(
            ok=True,
            file_id=best_photo.file_id,
            file_unique_id=getattr(best_photo, "file_unique_id", best_photo.file_id),
            is_document=False,
            mime_type="image/jpeg",
        )

    if message.document:
        mime = (message.document.mime_type or "").lower()
        if mime in SUPPORTED_IMAGE_MIMES:
            file_size = getattr(message.document, "file_size", None)
            if file_size and file_size > MAX_IMAGE_SIZE_BYTES:
                return PhotoValidationResult(
                    ok=False,
                    error_message=(
                        "⚠️ Файл изображения больше 20 МБ — это ограничение Telegram Bot API. "
                        "Отправьте файл размером до 20 МБ."
                    ),
                )
            return PhotoValidationResult(
                ok=True,
                file_id=message.document.file_id,
                file_unique_id=getattr(
                    message.document, "file_unique_id", message.document.file_id
                ),
                is_document=True,
                mime_type=mime,
            )
        return PhotoValidationResult(
            ok=False,
            error_message=(
                "❌ Этот формат файла не поддерживается.\n"
                "Отправьте фотографию (JPG, PNG или WEBP) из галереи или как файл без сжатия."
            ),
        )

    if message.video or message.animation or message.sticker or message.voice or message.audio:
        return PhotoValidationResult(
            ok=False,
            error_message=(
                "❌ Бот принимает только <b>фотографии</b> (одиночные или альбомом до 10 шт., "
                "включая отправку «без сжатия»).\n"
                "Видео, стикеры и аудио не поддерживаются."
            ),
        )

    return PhotoValidationResult(
        ok=False,
        error_message="📷 Отправьте фотографию или выберите сразу несколько фото альбомом.",
    )


def validate_caption(text: str | None, max_length: int = 900) -> tuple[bool, str]:
    """Проверяет и очищает подпись к публикации."""
    if text is None:
        return True, ""
    cleaned = text.strip()
    if len(cleaned) > max_length:
        return (
            False,
            f"⚠️ Подпись слишком длинная ({len(cleaned)} символов). "
            f"Максимум — {max_length} символов.",
        )
    return True, cleaned
