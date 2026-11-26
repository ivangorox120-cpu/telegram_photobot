"""Раздел «🖼 Мои публикации»: список, пагинация, повторная ссылка и удаление с защитой."""

from __future__ import annotations

import html

from aiogram import Bot, F, Router
from aiogram.types import CallbackQuery, Message

from bot.config import Settings
from bot.keyboards import (
    BTN_MY_PUBLICATIONS,
    delete_confirm_keyboard,
    main_menu_keyboard,
    publication_manage_keyboard,
    publications_list_keyboard,
)
from bot.links import build_gallery_url
from bot.services.storage import TelegramChannelStorage

router = Router(name="publications")


def _format_list_text(total: int) -> str:
    return (
        f"🖼 <b>Мои публикации</b> (всего: {total})\n\n"
        "Выберите публикацию, чтобы открыть её, получить ссылку повторно или удалить:"
    )


@router.message(F.text == BTN_MY_PUBLICATIONS)
async def cmd_my_publications(
    message: Message,
    bot: Bot,
    storage: TelegramChannelStorage,
) -> None:
    """Показывает список публикаций пользователя."""
    if not message.from_user:
        return

    records = await storage.list_user_publications(bot, message.from_user.id)
    if not records:
        await message.answer(
            "🖼 У вас пока нет публикаций.\n\n"
            "Отправьте фото или альбом в этот чат — я сразу создам ссылку.",
            reply_markup=main_menu_keyboard(),
        )
        return

    await message.answer(
        _format_list_text(len(records)),
        reply_markup=publications_list_keyboard(records, page=0),
    )


@router.callback_query(F.data.startswith("page:"))
async def cb_publications_page(
    callback: CallbackQuery,
    bot: Bot,
    storage: TelegramChannelStorage,
) -> None:
    """Переключение страниц списка публикаций."""
    await callback.answer()
    if not callback.from_user or not callback.message:
        return

    try:
        page = int((callback.data or "page:0").removeprefix("page:"))
    except ValueError:
        page = 0

    records = await storage.list_user_publications(bot, callback.from_user.id)
    if not records:
        await callback.message.edit_text("🖼 У вас пока нет публикаций.")
        return

    await callback.message.edit_text(
        _format_list_text(len(records)),
        reply_markup=publications_list_keyboard(records, page=page),
    )


@router.callback_query(F.data.startswith("pub:"))
async def cb_publication_card(
    callback: CallbackQuery,
    bot: Bot,
    settings: Settings,
    storage: TelegramChannelStorage,
) -> None:
    """Карточка управления конкретной публикацией."""
    await callback.answer()
    if not callback.from_user or not callback.message:
        return

    code = (callback.data or "").removeprefix("pub:")
    rec = await storage.get_user_publication(bot, callback.from_user.id, code)
    if not rec:
        await callback.message.edit_text("😕 Публикация не найдена или уже удалена.")
        return

    me = await bot.get_me()
    gallery_url = build_gallery_url(settings.public_base_url, rec.code, me.username or "")
    kind_label = f"📚 Альбом ({rec.count} фото)" if rec.count > 1 else "🖼 Фотография"
    caption_line = html.escape(rec.caption) if rec.caption else "<i>без подписи</i>"
    date_line = rec.created_at.replace("T", " ") + " UTC" if rec.created_at else "—"

    text = (
        f"<b>{kind_label}</b>\n"
        f"📅 Создано: {date_line}\n"
        f"📝 Подпись: {caption_line}\n\n"
        f"🔗 Ссылка:\n<code>{gallery_url}</code>"
    )
    await callback.message.edit_text(
        text,
        reply_markup=publication_manage_keyboard(
            rec.code,
            gallery_url,
            rec.caption,
            is_album=rec.count > 1,
        ),
        disable_web_page_preview=True,
    )


@router.callback_query(F.data.startswith("link:"))
async def cb_resend_link(
    callback: CallbackQuery,
    bot: Bot,
    settings: Settings,
    storage: TelegramChannelStorage,
) -> None:
    """Повторная отправка ссылки отдельным удобным сообщением для пересылки."""
    if not callback.from_user or not callback.message:
        return

    code = (callback.data or "").removeprefix("link:")
    rec = await storage.get_user_publication(bot, callback.from_user.id, code)
    if not rec:
        await callback.answer("Публикация не найдена", show_alert=True)
        return

    me = await bot.get_me()
    gallery_url = build_gallery_url(settings.public_base_url, rec.code, me.username or "")
    await callback.answer("Ссылка отправлена")
    await callback.message.answer(
        f"🔗 Ссылка на публикацию:\n<code>{gallery_url}</code>",
        disable_web_page_preview=True,
    )


@router.callback_query(F.data.startswith("del_ask:"))
async def cb_delete_ask(
    callback: CallbackQuery,
    bot: Bot,
    storage: TelegramChannelStorage,
) -> None:
    """Шаг подтверждения удаления (защита от случайного нажатия)."""
    await callback.answer()
    if not callback.from_user or not callback.message:
        return

    code = (callback.data or "").removeprefix("del_ask:")
    rec = await storage.get_user_publication(bot, callback.from_user.id, code)
    if not rec:
        await callback.message.edit_text("😕 Публикация не найдена или уже удалена.")
        return

    await callback.message.edit_text(
        "⚠️ <b>Подтвердите удаление</b>\n\n"
        "Фотографии будут удалены из хранилища Telegram, и ссылка на альбом сразу перестанет работать.\n"
        "Удалить публикацию?",
        reply_markup=delete_confirm_keyboard(code),
    )


@router.callback_query(F.data.startswith("del_yes:"))
async def cb_delete_confirm(
    callback: CallbackQuery,
    bot: Bot,
    storage: TelegramChannelStorage,
) -> None:
    """Окончательное удаление публикации после подтверждения."""
    if not callback.from_user or not callback.message:
        return

    code = (callback.data or "").removeprefix("del_yes:")
    deleted = await storage.delete_user_publication(bot, callback.from_user.id, code)
    if not deleted:
        await callback.answer("Публикация уже удалена", show_alert=True)
        await callback.message.edit_text("😕 Публикация уже удалена.")
        return

    await callback.answer("Публикация удалена")
    records = await storage.list_user_publications(bot, callback.from_user.id)
    if records:
        await callback.message.edit_text(
            "🗑 <b>Публикация удалена.</b>\n\n" + _format_list_text(len(records)),
            reply_markup=publications_list_keyboard(records, page=0),
        )
    else:
        await callback.message.edit_text("🗑 <b>Публикация удалена.</b>\n\nУ вас больше нет публикаций.")
