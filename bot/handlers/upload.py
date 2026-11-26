"""Загрузка одиночных фото и альбомов (1 загрузка = 1 компактное сообщение без спама)."""

from __future__ import annotations

import html

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from bot.config import Settings
from bot.keyboards import (
    BTN_ABOUT,
    BTN_CANCEL,
    BTN_GET_LINK,
    BTN_MY_PUBLICATIONS,
    BTN_UPLOAD,
    cancel_keyboard,
    main_menu_keyboard,
    published_actions_keyboard,
)
from bot.links import build_gallery_url
from bot.services.storage import (
    MediaItem,
    PublicationLimitError,
    StorageError,
    TelegramChannelStorage,
)
from bot.services.validator import (
    is_supported_image_message,
    validate_caption,
    validate_photo_message,
)
from bot.states import UploadStates

router = Router(name="upload")

MENU_BUTTONS = {BTN_UPLOAD, BTN_MY_PUBLICATIONS, BTN_GET_LINK, BTN_ABOUT}


def format_photo_count(count: int) -> str:
    """Склонение слова «фотография» по-русски (1 фотография, 2 фотографии, 10 фотографий)."""
    mod100 = count % 100
    mod10 = count % 10
    if 11 <= mod100 <= 14:
        return f"{count} фотографий"
    if mod10 == 1:
        return f"{count} фотография"
    if 2 <= mod10 <= 4:
        return f"{count} фотографии"
    return f"{count} фотографий"


@router.message(F.text == BTN_UPLOAD)
async def cmd_upload_start(message: Message, state: FSMContext) -> None:
    """Начало загрузки по кнопке «📤 Загрузить фото»."""
    await state.set_state(UploadStates.waiting_for_photo)
    await message.answer(
        "📤 <b>Отправьте фото или выберите сразу альбом</b> (до 10 фотографий).\n"
        "💡 Чтобы сохранить 100% оригинал без сжатия, можно отправить изображения как файлы.\n"
        "📝 Подпись (название альбома) можно добавить прямо к фото при отправке.",
        reply_markup=cancel_keyboard(),
    )


@router.message(F.text == BTN_CANCEL)
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    """Отмена режима ожидания фото."""
    await state.clear()
    await message.answer("↩️ Отменено.", reply_markup=main_menu_keyboard())


@router.message(F.photo | F.document)
async def handle_incoming_media(
    message: Message,
    state: FSMContext,
    bot: Bot,
    settings: Settings,
    storage: TelegramChannelStorage,
    album: list[Message] | None = None,
) -> None:
    """Принимает 1 фото или полный альбом (Media Group) и отвечает ровно ОДНИМ сообщением."""
    if not message.from_user:
        return

    messages = album if album else [message]

    if len(messages) == 1 and not is_supported_image_message(messages[0]):
        validation = validate_photo_message(messages[0])
        await message.answer(validation.error_message, reply_markup=main_menu_keyboard())
        return

    items: list[MediaItem] = []
    raw_caption = ""
    skipped_errors: list[str] = []

    for msg in messages[: settings.max_album_photos]:
        validation = validate_photo_message(msg)
        if not validation.ok:
            skipped_errors.append(validation.error_message)
            continue
        items.append(
            MediaItem(
                file_id=validation.file_id,
                file_unique_id=validation.file_unique_id,
                is_document=validation.is_document,
                mime_type=validation.mime_type,
            )
        )
        if not raw_caption and msg.caption:
            raw_caption = msg.caption

    if not items:
        err_text = skipped_errors[0] if skipped_errors else "❌ Не удалось распознать фотографии."
        await message.answer(err_text, reply_markup=main_menu_keyboard())
        return

    ok_cap, cleaned_caption = validate_caption(raw_caption, max_length=settings.max_caption_length)
    if not ok_cap:
        await message.answer(cleaned_caption, reply_markup=main_menu_keyboard())
        return

    try:
        record = await storage.publish_media(
            bot=bot,
            user_id=message.from_user.id,
            items=items,
            caption=cleaned_caption,
        )
    except PublicationLimitError as exc:
        await state.clear()
        await message.answer(f"⚠️ {html.escape(str(exc))}", reply_markup=main_menu_keyboard())
        return
    except StorageError as exc:
        await message.answer(f"❌ {html.escape(str(exc))}", reply_markup=main_menu_keyboard())
        return

    await state.clear()
    me = await bot.get_me()
    gallery_url = build_gallery_url(settings.public_base_url, record.code, me.username or "")

    is_album = record.count > 1
    title = "Альбом успешно загружен" if is_album else "Фото успешно загружено"
    count_line = format_photo_count(record.count)
    caption_line = f"\n📝 {html.escape(record.caption)}" if record.caption else ""

    await message.answer(
        f"✅ <b>{title}</b>\n"
        f"{count_line}{caption_line}\n\n"
        f"<code>{gallery_url}</code>",
        reply_markup=published_actions_keyboard(
            record.code,
            gallery_url,
            record.caption,
            is_album=is_album,
        ),
        disable_web_page_preview=True,
    )


@router.message(F.video | F.animation | F.sticker | F.voice | F.audio)
async def handle_unsupported_media(message: Message) -> None:
    """Понятная ошибка для видео, стикеров и аудио."""
    validation = validate_photo_message(message)
    await message.answer(validation.error_message, reply_markup=main_menu_keyboard())


@router.message(UploadStates.waiting_for_photo)
async def handle_non_photo_in_upload(message: Message) -> None:
    """Подсказка, если в режиме загрузки пришёл текст вместо фото."""
    await message.answer(
        "📷 Отправьте фотографию или выберите сразу несколько фото альбомом.",
        reply_markup=cancel_keyboard(),
    )


@router.message(F.text & ~F.text.startswith("/") & ~F.text.in_(MENU_BUTTONS))
async def handle_fallback_text(message: Message) -> None:
    """Подсказка для произвольного текста."""
    await message.answer(
        "📷 Просто отправьте фото или альбом в этот чат — я сразу создам ссылку.",
        reply_markup=main_menu_keyboard(),
    )
