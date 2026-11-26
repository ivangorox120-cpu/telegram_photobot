"""Обработка /start (включая запуск Mini App и deep-link), «🔗 Получить ссылку» и «ℹ️ О боте»."""

from __future__ import annotations

import html

from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message, WebAppInfo

from bot.config import Settings
from bot.keyboards import (
    BTN_ABOUT,
    BTN_GET_LINK,
    main_menu_keyboard,
    publications_list_keyboard,
    viewer_actions_keyboard,
)
from bot.links import build_gallery_url, decode_publication_code
from bot.services.storage import TelegramChannelStorage

router = Router(name="start")


def _miniapp_url(settings: Settings) -> str:
    if settings.public_base_url.startswith("https://"):
        return f"{settings.public_base_url}/app"
    return ""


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
    decoded = decode_publication_code(code, settings.link_secret)
    if decoded is None:
        await bot.send_message(
            chat_id=chat_id,
            text="❌ <b>Неверная или повреждённая ссылка.</b>",
            reply_markup=main_menu_keyboard(_miniapp_url(settings)),
        )
        return False

    username = await _get_bot_username(bot)
    gallery_url = build_gallery_url(settings.public_base_url, decoded.code, username)
    share_kb = viewer_actions_keyboard(gallery_url)

    if decoded.kind == "photo":
        delivered = await storage.copy_publication_to_chat(
            bot=bot, target_chat_id=chat_id, message_ids=decoded.message_ids, reply_markup=share_kb
        )
    else:
        delivered = await storage.copy_publication_to_chat(
            bot=bot, target_chat_id=chat_id, message_ids=decoded.message_ids
        )
        if delivered:
            await bot.send_message(
                chat_id=chat_id,
                text=f"📚 <b>Альбом ({len(decoded.message_ids)} фото)</b>\n🔗 {gallery_url}",
                reply_markup=share_kb,
                disable_web_page_preview=True,
            )

    if not delivered:
        await bot.send_message(
            chat_id=chat_id,
            text="😕 <b>Публикация не найдена или удалена автором.</b>",
            reply_markup=main_menu_keyboard(_miniapp_url(settings)),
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
    await state.clear()
    await send_publication_by_code(
        bot=bot,
        chat_id=message.chat.id,
        code=(command.args or "").strip(),
        settings=settings,
        storage=storage,
    )


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext, settings: Settings) -> None:
    await state.clear()
    app_url = _miniapp_url(settings)
    await message.answer(
        "👋 <b>Добро пожаловать в Photo Mini App!</b>\n\n"
        "• Нажмите <b>«📱 Открыть Photo Mini App»</b> — внутри приложения можно загружать альбомы с обложкой и описанием, ставить реакции, комментировать и удалять фото через крестик ×.\n"
        "• Или просто отправьте фото/альбом прямо в этот чат — я сразу выдам ссылку.",
        reply_markup=main_menu_keyboard(app_url),
    )
    if app_url:
        await message.answer(
            "Откройте галерею прямо внутри Telegram:",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(text="📱 Открыть Photo Mini App", web_app=WebAppInfo(url=app_url))]
                ]
            ),
        )


@router.message(Command("help"))
@router.message(F.text == BTN_ABOUT)
async def cmd_about(message: Message, settings: Settings) -> None:
    await message.answer(
        "ℹ️ <b>О Photo Mini App</b>\n\n"
        "• Авторизация происходит автоматически через ваш Telegram.\n"
        "• Внутри Mini App доступны: общая галерея, загрузка альбомов с обложкой, "
        "реакции (❤️🔥👍😂😍), комментарии с ответами и быстрое удаление через крестик ×.\n"
        "• Все фотографии хранятся в Telegram без внешних серверов.",
        reply_markup=main_menu_keyboard(_miniapp_url(settings)),
    )


@router.message(F.text == BTN_GET_LINK)
async def cmd_get_link(
    message: Message,
    bot: Bot,
    settings: Settings,
    storage: TelegramChannelStorage,
) -> None:
    if not message.from_user:
        return

    records = await storage.list_user_publications(bot, message.from_user.id)
    if not records:
        await message.answer(
            "🔗 У вас пока нет публикаций. Загрузите первый альбом в Mini App или отправьте фото сюда.",
            reply_markup=main_menu_keyboard(_miniapp_url(settings)),
        )
        return

    username = await _get_bot_username(bot)
    lines = ["🔗 <b>Ссылки на ваши последние публикации:</b>\n"]
    for idx, rec in enumerate(records[:5], start=1):
        link = build_gallery_url(settings.public_base_url, rec.code, username)
        icon = "📚" if rec.count > 1 else "🖼"
        title = html.escape(rec.effective_title())
        lines.append(f"{idx}. {icon} {title}\n<code>{link}</code>")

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
    code = (callback.data or "").removeprefix("view:")
    await callback.answer()
    if callback.message:
        await send_publication_by_code(
            bot=bot, chat_id=callback.message.chat.id, code=code, settings=settings, storage=storage
        )


@router.callback_query(F.data == "noop")
async def cb_noop(callback: CallbackQuery) -> None:
    await callback.answer()
