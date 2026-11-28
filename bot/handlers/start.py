"""Упрощённый обработчик бота: в чате отображается только кнопка открытия Mini App."""

from __future__ import annotations

from urllib.parse import quote

from aiogram import F, Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
    ReplyKeyboardRemove,
    WebAppInfo,
)

from bot.config import Settings
from bot.web.auth import TelegramWebAppUser, create_signed_user_token

router = Router(name="start")


def _signed_miniapp_url(message: Message, settings: Settings, start_code: str = "") -> str:
    """Формирует URL Mini App с криптографически подписанным токеном текущего пользователя."""
    if not settings.public_base_url.startswith("https://"):
        return ""
    base = f"{settings.public_base_url}/a/{quote(start_code, safe='')}" if start_code else f"{settings.public_base_url}/app"
    params: list[str] = []
    if message.from_user:
        user = TelegramWebAppUser(
            id=message.from_user.id,
            first_name=message.from_user.first_name or "",
            last_name=message.from_user.last_name or "",
            username=message.from_user.username or "",
        )
        token = create_signed_user_token(user, settings.bot_token)
        params.append(f"tg_auth={quote(token, safe='')}")
    if start_code:
        params.append(f"startapp={quote(start_code, safe='')}")
    return f"{base}?{'&'.join(params)}" if params else base


async def _send_open_miniapp_only(
    message: Message, settings: Settings, *, start_code: str = ""
) -> None:
    """Убирает старую Reply-клавиатуру и отправляет единственную кнопку открытия Mini App."""
    app_url = _signed_miniapp_url(message, settings, start_code=start_code)
    # Сначала скрываем старую Reply-клавиатуру, если она осталась у пользователя
    cleanup = await message.answer("⏳", reply_markup=ReplyKeyboardRemove())
    try:
        await cleanup.delete()
    except Exception:
        pass

    if not app_url:
        await message.answer("⚠️ URL Mini App не настроен.")
        return

    btn_text = "Открыть альбом в Mini App" if start_code else "Открыть Mini App"
    await message.answer(
        "Нажмите кнопку ниже, чтобы открыть приложение:",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text=btn_text, web_app=WebAppInfo(url=app_url))]
            ]
        ),
    )


@router.message(CommandStart(deep_link=True))
async def cmd_start_deep_link(
    message: Message,
    command: CommandObject,
    state: FSMContext,
    settings: Settings,
) -> None:
    await state.clear()
    payload = (command.args or "").strip()
    start_code = "" if payload in {"", "login"} else payload
    await _send_open_miniapp_only(message, settings, start_code=start_code)


@router.message(CommandStart())
@router.message(Command("help"))
async def cmd_start(message: Message, state: FSMContext, settings: Settings) -> None:
    await state.clear()
    await _send_open_miniapp_only(message, settings)


@router.message(F.text)
async def cmd_any_text(message: Message, state: FSMContext, settings: Settings) -> None:
    """На любое текстовое сообщение (включая старые кнопки меню) показываем только Mini App."""
    await state.clear()
    await _send_open_miniapp_only(message, settings)
