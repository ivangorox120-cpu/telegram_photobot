"""Упрощённый обработчик бота: мгновенный запуск FrankPhoto Mini App и прямые ссылки на публикации."""

from __future__ import annotations

import re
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


def _start_payload_to_code(payload: str) -> str:
    """Extract a post code from /start payload, including post-login return links."""
    clean = (payload or "").strip()
    if clean.startswith("login_"):
        return clean.removeprefix("login_").strip()
    return "" if clean in {"", "login"} else clean


def _signed_miniapp_url(message: Message, settings: Settings, start_code: str = "") -> str:
    """Формирует URL Mini App с криптографически подписанным токеном текущего пользователя."""
    if not settings.public_base_url.startswith("https://"):
        return ""
    clean_code = start_code.strip()
    photo_idx = ""
    m = re.match(r"^(.+)_p(\d+)$", clean_code)
    if m:
        clean_code = m.group(1)
        photo_idx = m.group(2)

    base = (
        f"{settings.public_base_url}/a/{quote(clean_code, safe='')}"
        if clean_code
        else f"{settings.public_base_url}/app"
    )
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
    if start_code.strip():
        params.append(f"startapp={quote(start_code.strip(), safe='')}")
    if photo_idx:
        params.append(f"photo={photo_idx}")
    return f"{base}?{'&'.join(params)}" if params else base


async def _send_open_miniapp_only(
    message: Message, settings: Settings, *, start_code: str = ""
) -> None:
    """Убирает старую Reply-клавиатуру и отправляет кнопку запуска FrankPhoto."""
    app_url = _signed_miniapp_url(message, settings, start_code=start_code)
    try:
        cleanup = await message.answer("…", reply_markup=ReplyKeyboardRemove())
        await cleanup.delete()
    except Exception:
        pass

    if not app_url:
        await message.answer("⚠️ URL Mini App не настроен.")
        return

    btn_text = "Открыть публикацию в FrankPhoto" if start_code else "Открыть FrankPhoto"
    prompt_text = (
        "Нажмите кнопку ниже, чтобы открыть публикацию:"
        if start_code
        else "FrankPhoto готов к работе — откройте приложение:"
    )
    rows = [[InlineKeyboardButton(text=btn_text, web_app=WebAppInfo(url=app_url))]]
    if message.from_user and int(message.from_user.id) in settings.admin_ids:
        rows.append([InlineKeyboardButton(text="🛡 Админ-панель", callback_data="adm:menu")])
    await message.answer(
        prompt_text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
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
    start_code = _start_payload_to_code(payload)
    await _send_open_miniapp_only(message, settings, start_code=start_code)


@router.message(CommandStart())
@router.message(Command("help"))
async def cmd_start(message: Message, state: FSMContext, settings: Settings) -> None:
    await state.clear()
    await _send_open_miniapp_only(message, settings)


@router.message(F.text)
async def cmd_any_text(message: Message, state: FSMContext, settings: Settings) -> None:
    """На любое текстовое сообщение показываем кнопку запуска FrankPhoto."""
    await state.clear()
    await _send_open_miniapp_only(message, settings)
