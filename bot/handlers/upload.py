"""Сценарий загрузки фотографий и альбомов: приём -> превью -> подпись -> публикация."""

from __future__ import annotations

import html

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.config import Settings
from bot.keyboards import (
    BTN_ABOUT,
    BTN_CANCEL,
    BTN_GET_LINK,
    BTN_MY_PUBLICATIONS,
    BTN_UPLOAD,
    cancel_keyboard,
    main_menu_keyboard,
    preview_actions_keyboard,
    published_actions_keyboard,
)
from bot.links import build_deep_link
from bot.services.storage import PublicationLimitError, StorageError, TelegramChannelStorage
from bot.services.validator import validate_caption, validate_photo_message
from bot.states import UploadStates

router = Router(name="upload")

MENU_BUTTONS = {BTN_UPLOAD, BTN_MY_PUBLICATIONS, BTN_GET_LINK, BTN_ABOUT}


async def _show_preview(
    *,
    message: Message,
    file_ids: list[str],
    caption: str,
) -> None:
    """Показывает пользователю превью фото/альбома и кнопки публикации."""
    count = len(file_ids)
    header = (
        f"👀 <b>Превью альбома ({count} фото)</b>"
        if count > 1
        else "👀 <b>Превью фотографии</b>"
    )
    caption_block = (
        f"\n📝 <b>Подпись:</b> {html.escape(caption)}"
        if caption
        else "\n📝 <i>Подпись не задана</i>"
    )
    text = (
        f"{header}{caption_block}\n\n"
        "Выберите действие ниже: опубликовать сразу или добавить подпись."
    )
    await message.answer_photo(
        photo=file_ids[0],
        caption=text,
        reply_markup=preview_actions_keyboard(has_caption=bool(caption)),
    )


async def _finalize_publication(
    *,
    bot: Bot,
    chat_id: int,
    user_id: int,
    file_ids: list[str],
    caption: str,
    storage: TelegramChannelStorage,
    state: FSMContext,
) -> None:
    """Публикует фото/альбом в канале-хранилище и отправляет пользователю ссылку."""
    try:
        record = await storage.publish_photos(
            bot=bot,
            user_id=user_id,
            file_ids=file_ids,
            caption=caption,
        )
    except PublicationLimitError as exc:
        await state.clear()
        await bot.send_message(
            chat_id=chat_id,
            text=f"⚠️ {html.escape(str(exc))}",
            reply_markup=main_menu_keyboard(),
        )
        return
    except StorageError as exc:
        await bot.send_message(
            chat_id=chat_id,
            text=f"❌ {html.escape(str(exc))}",
            reply_markup=main_menu_keyboard(),
        )
        return

    await state.clear()
    me = await bot.get_me()
    deep_link = build_deep_link(me.username or "", record.code)

    title = (
        f"📚 Альбом ({record.count} фото) опубликован!"
        if record.kind == "album"
        else "Фото опубликовано!"
    )
    await bot.send_message(
        chat_id=chat_id,
        text=(
            f"✅ <b>{title}</b>\n\n"
            f"Ссылка для просмотра:\n"
            f"<code>{deep_link}</code>\n\n"
            "Вы можете переслать эту ссылку кому угодно — фото откроется прямо в Telegram."
        ),
        reply_markup=published_actions_keyboard(record.code, deep_link, record.caption),
        disable_web_page_preview=True,
    )


@router.message(F.text == BTN_UPLOAD)
async def cmd_upload_start(message: Message, state: FSMContext) -> None:
    """Начало загрузки по кнопке «📤 Загрузить фото»."""
    await state.set_state(UploadStates.waiting_for_photo)
    await message.answer(
        "📤 <b>Отправьте фотографию</b> (или выберите сразу несколько — до 10 фото в альбоме).\n\n"
        "💡 Подпись можно прикрепить сразу к фото или добавить на следующем шаге.",
        reply_markup=cancel_keyboard(),
    )


@router.message(F.text == BTN_CANCEL)
async def cmd_cancel(
    message: Message,
    state: FSMContext,
    bot: Bot,
    storage: TelegramChannelStorage,
) -> None:
    """Отмена текущего шага загрузки или ввода подписи."""
    await state.clear()
    if message.from_user:
        await storage.clear_draft(bot, message.from_user.id)
    await message.answer("↩️ Действие отменено.", reply_markup=main_menu_keyboard())


@router.message(F.photo)
async def handle_incoming_photo(
    message: Message,
    state: FSMContext,
    bot: Bot,
    settings: Settings,
    storage: TelegramChannelStorage,
    album: list[Message] | None = None,
) -> None:
    """Принимает одиночное фото или собранный альбом (в любое время, без лишних шагов)."""
    if not message.from_user:
        return

    messages = album if album else [message]
    file_ids: list[str] = []
    raw_caption = ""

    for msg in messages[: settings.max_album_photos]:
        validation = validate_photo_message(msg)
        if not validation.ok:
            await message.answer(validation.error_message, reply_markup=main_menu_keyboard())
            return
        file_ids.append(validation.file_id)
        if not raw_caption and msg.caption:
            raw_caption = msg.caption

    ok_cap, cleaned_caption = validate_caption(raw_caption, max_length=settings.max_caption_length)
    if not ok_cap:
        await message.answer(cleaned_caption, reply_markup=main_menu_keyboard())
        return

    await storage.save_draft(
        bot=bot,
        user_id=message.from_user.id,
        file_ids=file_ids,
        caption=cleaned_caption,
        awaiting_caption=False,
    )
    await state.set_state(UploadStates.confirming_preview)
    await state.update_data(file_ids=file_ids, caption=cleaned_caption)

    await _show_preview(message=message, file_ids=file_ids, caption=cleaned_caption)


@router.message(UploadStates.waiting_for_photo)
async def handle_invalid_media_in_upload(message: Message) -> None:
    """Понятная ошибка, если вместо фото прислан документ, видео, стикер или текст."""
    validation = validate_photo_message(message)
    await message.answer(validation.error_message, reply_markup=cancel_keyboard())


@router.message(F.document | F.video | F.animation | F.sticker)
async def handle_unsupported_media_outside_state(message: Message) -> None:
    """Подсказка, если пользователь отправил изображение как файл или неподдерживаемый формат."""
    validation = validate_photo_message(message)
    await message.answer(validation.error_message, reply_markup=main_menu_keyboard())


@router.callback_query(F.data == "draft:publish")
async def cb_publish_draft(
    callback: CallbackQuery,
    state: FSMContext,
    bot: Bot,
    storage: TelegramChannelStorage,
) -> None:
    """Публикация черновика (с текущей подписью или без неё)."""
    await callback.answer("Публикую...")
    if not callback.from_user or not callback.message:
        return

    data = await state.get_data()
    file_ids: list[str] = data.get("file_ids", [])
    caption: str = data.get("caption", "")

    if not file_ids:
        draft = await storage.get_draft(bot, callback.from_user.id)
        if draft:
            file_ids = draft.file_ids
            caption = draft.caption

    if not file_ids:
        await callback.message.answer(
            "⚠️ Черновик устарел. Пожалуйста, отправьте фотографию заново.",
            reply_markup=main_menu_keyboard(),
        )
        return

    try:
        await callback.message.edit_reply_markup(reply_markup=None)
    except Exception:
        pass

    await _finalize_publication(
        bot=bot,
        chat_id=callback.message.chat.id,
        user_id=callback.from_user.id,
        file_ids=file_ids,
        caption=caption,
        storage=storage,
        state=state,
    )


@router.callback_query(F.data == "draft:publish_nocap")
async def cb_publish_draft_without_caption(
    callback: CallbackQuery,
    state: FSMContext,
    bot: Bot,
    storage: TelegramChannelStorage,
) -> None:
    """Публикация черновика принудительно без подписи."""
    await callback.answer("Публикую без подписи...")
    if not callback.from_user or not callback.message:
        return

    data = await state.get_data()
    file_ids: list[str] = data.get("file_ids", [])
    if not file_ids:
        draft = await storage.get_draft(bot, callback.from_user.id)
        if draft:
            file_ids = draft.file_ids

    if not file_ids:
        await callback.message.answer(
            "⚠️ Черновик устарел. Пожалуйста, отправьте фотографию заново.",
            reply_markup=main_menu_keyboard(),
        )
        return

    try:
        await callback.message.edit_reply_markup(reply_markup=None)
    except Exception:
        pass

    await _finalize_publication(
        bot=bot,
        chat_id=callback.message.chat.id,
        user_id=callback.from_user.id,
        file_ids=file_ids,
        caption="",
        storage=storage,
        state=state,
    )


@router.callback_query(F.data == "draft:caption")
async def cb_ask_caption(
    callback: CallbackQuery,
    state: FSMContext,
    bot: Bot,
    settings: Settings,
    storage: TelegramChannelStorage,
) -> None:
    """Перевод в режим ожидания текста подписи."""
    await callback.answer()
    if not callback.from_user or not callback.message:
        return

    data = await state.get_data()
    file_ids: list[str] = data.get("file_ids", [])
    caption: str = data.get("caption", "")

    if not file_ids:
        draft = await storage.get_draft(bot, callback.from_user.id)
        if draft:
            file_ids = draft.file_ids
            caption = draft.caption

    if not file_ids:
        await callback.message.answer(
            "⚠️ Черновик устарел. Пожалуйста, отправьте фотографию заново.",
            reply_markup=main_menu_keyboard(),
        )
        return

    await storage.save_draft(
        bot=bot,
        user_id=callback.from_user.id,
        file_ids=file_ids,
        caption=caption,
        awaiting_caption=True,
    )
    await state.set_state(UploadStates.waiting_for_caption)
    await state.update_data(file_ids=file_ids, caption=caption)

    await callback.message.answer(
        f"✏️ Отправьте текст подписи (до {settings.max_caption_length} символов).\n"
        "После этого фотография будет сразу опубликована.",
        reply_markup=cancel_keyboard(),
    )


@router.callback_query(F.data == "draft:cancel")
async def cb_cancel_draft(
    callback: CallbackQuery,
    state: FSMContext,
    bot: Bot,
    storage: TelegramChannelStorage,
) -> None:
    """Отмена публикации из превью."""
    await callback.answer("Отменено")
    await state.clear()
    if callback.from_user:
        await storage.clear_draft(bot, callback.from_user.id)
    if callback.message:
        try:
            await callback.message.edit_reply_markup(reply_markup=None)
        except Exception:
            pass
        await callback.message.answer(
            "❌ Публикация отменена.",
            reply_markup=main_menu_keyboard(),
        )


@router.message(UploadStates.waiting_for_caption, F.text)
async def handle_caption_input_fsm(
    message: Message,
    state: FSMContext,
    bot: Bot,
    settings: Settings,
    storage: TelegramChannelStorage,
) -> None:
    """Приём подписи в FSM-состоянии и мгновенная публикация."""
    if not message.from_user or not message.text:
        return

    ok, result = validate_caption(message.text, max_length=settings.max_caption_length)
    if not ok:
        await message.answer(result, reply_markup=cancel_keyboard())
        return

    data = await state.get_data()
    file_ids: list[str] = data.get("file_ids", [])
    if not file_ids:
        draft = await storage.get_draft(bot, message.from_user.id)
        if draft:
            file_ids = draft.file_ids

    if not file_ids:
        await state.clear()
        await message.answer(
            "⚠️ Черновик устарел. Пожалуйста, отправьте фотографию заново.",
            reply_markup=main_menu_keyboard(),
        )
        return

    await _finalize_publication(
        bot=bot,
        chat_id=message.chat.id,
        user_id=message.from_user.id,
        file_ids=file_ids,
        caption=result,
        storage=storage,
        state=state,
    )


@router.message(F.text & ~F.text.startswith("/") & ~F.text.in_(MENU_BUTTONS))
async def handle_fallback_text_or_serverless_caption(
    message: Message,
    state: FSMContext,
    bot: Bot,
    settings: Settings,
    storage: TelegramChannelStorage,
) -> None:
    """Подхватывает подпись на serverless после cold start или подсказывает, как загрузить фото."""
    if not message.from_user or not message.text:
        return

    draft = await storage.get_draft(bot, message.from_user.id)
    if draft and draft.awaiting_caption:
        ok, result = validate_caption(message.text, max_length=settings.max_caption_length)
        if not ok:
            await message.answer(result, reply_markup=cancel_keyboard())
            return

        await _finalize_publication(
            bot=bot,
            chat_id=message.chat.id,
            user_id=message.from_user.id,
            file_ids=draft.file_ids,
            caption=result,
            storage=storage,
            state=state,
        )
        return

    await message.answer(
        "📷 Чтобы создать публикацию, просто отправьте фотографию в этот чат "
        "или воспользуйтесь кнопками меню ниже.",
        reply_markup=main_menu_keyboard(),
    )
