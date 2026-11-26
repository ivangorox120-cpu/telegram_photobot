"""Валидация формата и размера входящих фотографий и подписей."""

from __future__ import annotations

from dataclasses import dataclass

from aiogram.types import Message

MAX_PHOTO_SIZE_BYTES = 10 * 1024 * 1024  # 10 МБ (лимит Telegram Bot API для фото)
SUPPORTED_IMAGE_MIMES = frozenset({"image/jpeg", "image/png", "image/webp"})


@dataclass(frozen=True, slots=True)
class PhotoValidationResult:
    """Результат проверки сообщения с фотографией."""

    ok: bool
    file_id: str = ""
    error_message: str = ""


def validate_photo_message(message: Message) -> PhotoValidationResult:
    """Проверяет, что сообщение содержит корректную фотографию Telegram."""
    if message.photo:
        best_photo = message.photo[-1]
        if best_photo.file_size and best_photo.file_size > MAX_PHOTO_SIZE_BYTES:
            return PhotoValidationResult(
                ok=False,
                error_message=(
                    "⚠️ Фотография слишком большая (максимум 10 МБ). "
                    "Пожалуйста, отправьте изображение меньшего размера."
                ),
            )
        return PhotoValidationResult(ok=True, file_id=best_photo.file_id)

    if message.document:
        mime = (message.document.mime_type or "").lower()
        if mime in SUPPORTED_IMAGE_MIMES:
            return PhotoValidationResult(
                ok=False,
                error_message=(
                    "📎 Вы отправили изображение как <b>файл (документ)</b>.\n\n"
                    "Чтобы другие пользователи могли просматривать фото мгновенно без скачивания, "
                    "отправьте его обычным способом — <b>как фотографию</b> (с включённым сжатием)."
                ),
            )
        return PhotoValidationResult(
            ok=False,
            error_message=(
                "❌ Этот формат файла не поддерживается.\n"
                "Отправьте обычную фотографию (JPG, PNG или WEBP) из галереи Telegram."
            ),
        )

    if message.video or message.animation or message.sticker or message.voice or message.audio:
        return PhotoValidationResult(
            ok=False,
            error_message=(
                "❌ Бот принимает только <b>фотографии</b> (одиночные или альбомом до 10 шт.).\n"
                "Видео, GIF, стикеры и аудио не поддерживаются."
            ),
        )

    return PhotoValidationResult(
        ok=False,
        error_message="📷 Пожалуйста, отправьте фотографию (или альбом из нескольких фото).",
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
            f"Максимум — {max_length} символов. Сократите текст и отправьте снова.",
        )
    return True, cleaned
