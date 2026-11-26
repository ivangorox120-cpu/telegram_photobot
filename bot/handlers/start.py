"""Обработка /start (включая deep-link просмотр), «🔗 Получить ссылку» и «ℹ️ О боте»."""

from __future__ import annotations

import html

from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.config import Settings
from bot.keyboards import (
    BTN_ABOUT,
    BTN_GET_LINK,
    main_menu_keyboard,
    publications_list_keyboard,
    viewer_actions_keyboard,
)
from bot.links import build_deep_link, decode_publication_code
from bot.services.storage import TelegramChannelStorage

router = Router(name="start")


async def _get_bot_username(bot: Bot) -> str:
    me = await bot.get_me()
    return me.username or ""


async def send_publication_by_code(
    *,
    bot: Bot,
    chat_id: int,
    code: str,
    settings: Settings,
    storage: TelegramChannelStorage,
) -> bool:
    """Проверяет deep-link код и отправляет фото/альбом напрямую из канала-хранилища."""
    decoded = decode_publication_code(code, settings.link_secret)
    if decoded is None:
        await bot.send_message(
            chat_id=chat_id,
            text=(
                "❌ <b>Неверная или повреждённая ссылка.</b>\n\n"
                "Проверьте, что ссылка скопирована полностью, или попросите автора прислать её заново."
            ),
            reply_markup=main_menu_keyboard(),
        )
        return False

    username = await _get_bot_username(bot)
    deep_link = build_deep_link(username, decoded.code)
    share_kb = viewer_actions_keyboard(deep_link)

    if decoded.kind == "photo":
        delivered = await storage.copy_publication_to_chat(
            bot=bot,
            target_chat_id=chat_id,
            message_ids=decoded.message_ids,
            reply_markup=share_kb,
        )
    else:
        delivered = await storage.copy_publication_to_chat(
            bot=bot,
            target_chat_id=chat_id,
            message_ids=decoded.message_ids,
        )
        if delivered:
            await bot.send_message(
                chat_id=chat_id,
                text=f"📚 <b>Альбом ({len(decoded.message_ids)} фото)</b>\n🔗 {deep_link}",
                reply_markup=share_kb,
                disable_web_page_preview=True,
            )

    if not delivered:
        await bot.send_message(
            chat_id=chat_id,
            text=(
                "😕 <b>Публикация не найдена.</b>\n\n"
                "Возможно, автор удалил эту фотографию или ссылка устарела."
            ),
            reply_markup=main_menu_keyboard(),
        )
        return False

    return True


@router.message(CommandStart(deep_link=True))
async def cmd_start_deep_link(
    message: Message,
    command: CommandObject,
    state: FSMContext,
    bot: Bot,
    settings: Settings,
    storage: TelegramChannelStorage,
) -> None:
    """Открытие публикации по ссылке вида https://t.me/BOT?start=p_..."""
    await state.clear()
    payload = (command.args or "").strip()
    await send_publication_by_code(
        bot=bot,
        chat_id=message.chat.id,
        code=payload,
        settings=settings,
        storage=storage,
    )


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    """Приветствие и показ главного меню."""
    await state.clear()
    await message.answer(
        "👋 <b>Привет! Я фотобот для быстрого обмена снимками по ссылке.</b>\n\n"
        "• Отправьте фотографию (или альбом до 10 фото) — я сохраню её в Telegram и выдам короткую ссылку.\n"
        "• Любой человек сможет открыть ссылку и посмотреть фото прямо в чате без скачивания.\n\n"
        "Выберите действие в меню ниже или просто отправьте фотографию сюда 👇",
        reply_markup=main_menu_keyboard(),
    )


@router.message(Command("help"))
@router.message(F.text == BTN_ABOUT)
async def cmd_about(message: Message, settings: Settings) -> None:
    """Раздел «ℹ️ О боте»."""
    limit_text = (
        f"до {settings.max_publications_per_user} публикаций на пользователя"
        if settings.max_publications_per_user > 0
        else "без ограничения на количество публикаций"
    )
    await message.answer(
        "ℹ️ <b>О боте</b>\n\n"
        "Этот бот позволяет публиковать фотографии и делиться ими по короткой ссылке прямо внутри Telegram.\n\n"
        "<b>Как это работает:</b>\n"
        "1. Нажмите <b>«📤 Загрузить фото»</b> или просто отправьте снимок (можно сразу альбомом до 10 фото).\n"
        "2. При желании добавьте подпись и подтвердите публикацию.\n"
        "3. Получите уникальную ссылку и перешлите её друзьям, в чаты или каналы.\n"
        "4. Фотографии хранятся в Telegram — ничего не нужно скачивать на устройство.\n\n"
        f"<b>Условия:</b> {limit_text}. Вы можете в любой момент удалить свои публикации в разделе "
        "<b>«🖼 Мои публикации»</b> — после удаления ссылка сразу перестанет работать.",
        reply_markup=main_menu_keyboard(),
    )


@router.message(F.text == BTN_GET_LINK)
async def cmd_get_link(
    message: Message,
    bot: Bot,
    settings: Settings,
    storage: TelegramChannelStorage,
) -> None:
    """Раздел «🔗 Получить ссылку» — быстрая выдача ссылок на последние публикации."""
    if not message.from_user:
        return

    records = await storage.list_user_publications(bot, message.from_user.id)
    if not records:
        await message.answer(
            "🔗 У вас пока нет публикаций.\n\n"
            "Нажмите <b>«📤 Загрузить фото»</b> или отправьте фотографию в этот чат — "
            "и я сразу создам для неё ссылку.",
            reply_markup=main_menu_keyboard(),
        )
        return

    username = await _get_bot_username(bot)
    lines = ["🔗 <b>Ссылки на ваши последние публикации:</b>\n"]
    for idx, rec in enumerate(records[:5], start=1):
        link = build_deep_link(username, rec.code)
        icon = "📚" if rec.kind == "album" else "🖼"
        title = html.escape(rec.caption) if rec.caption else (
            f"Альбом ({rec.count} фото)" if rec.kind == "album" else "Фото без подписи"
        )
        if len(title) > 40:
            title = title[:37].rstrip() + "..."
        lines.append(f"{idx}. {icon} {title}\n<code>{link}</code>")

    lines.append("\nНажмите на публикацию ниже, чтобы открыть, поделиться или удалить её:")
    await message.answer(
        "\n".join(lines),
        reply_markup=publications_list_keyboard(records, page=0),
        disable_web_page_preview=True,
    )


@router.callback_query(F.data.startswith("view:"))
async def cb_view_publication(
    callback: CallbackQuery,
    bot: Bot,
    settings: Settings,
    storage: TelegramChannelStorage,
) -> None:
    """Открытие публикации по кнопке «👁 Открыть фотографию»."""
    code = (callback.data or "").removeprefix("view:")
    await callback.answer()
    if callback.message:
        await send_publication_by_code(
            bot=bot,
            chat_id=callback.message.chat.id,
            code=code,
            settings=settings,
            storage=storage,
        )


@router.callback_query(F.data == "noop")
async def cb_noop(callback: CallbackQuery) -> None:
    await callback.answer()
