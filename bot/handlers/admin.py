"""Админ-панель FrankPhoto — доступна исключительно администраторам внутри Telegram-бота."""

from __future__ import annotations

import html

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from bot.config import Settings
from bot.services.storage import TelegramChannelStorage

router = Router(name="admin")


def _is_admin(user_id: int | None, settings: Settings) -> bool:
    return bool(user_id and int(user_id) in settings.admin_ids)


def _admin_menu_kb(reports_count: int, blocked_count: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=f"📋 Жалобы ({reports_count})", callback_data="adm:reports")],
            [InlineKeyboardButton(text=f"🚫 Заблокированные ({blocked_count})", callback_data="adm:blocked")],
            [InlineKeyboardButton(text="🔄 Обновить", callback_data="adm:menu")],
        ]
    )


async def _render_admin_home(bot: Bot, storage: TelegramChannelStorage) -> tuple[str, InlineKeyboardMarkup]:
    data = await storage.get_admin_overview(bot)
    reports = data.get("reports") or []
    blocked = data.get("blocked_users") or []
    text = (
        "🛡 <b>Админ-панель FrankPhoto</b>\n\n"
        f"• Активных жалоб: <b>{len(reports)}</b>\n"
        f"• Заблокированных пользователей: <b>{len(blocked)}</b>\n\n"
        "Команды:\n"
        "<code>/ban &lt;telegram_id&gt;</code> — заблокировать пользователя\n"
        "<code>/unban &lt;telegram_id&gt;</code> — разблокировать пользователя\n"
        "<code>/delpost &lt;код_альбома&gt;</code> — удалить публикацию"
    )
    return text, _admin_menu_kb(len(reports), len(blocked))


@router.message(Command("admin"))
async def cmd_admin(
    message: Message,
    bot: Bot,
    storage: TelegramChannelStorage,
    settings: Settings,
) -> None:
    uid = message.from_user.id if message.from_user else None
    if not _is_admin(uid, settings):
        await message.answer("⛔ Доступ запрещён. Админ-панель доступна только администраторам бота.")
        return
    text, kb = await _render_admin_home(bot, storage)
    await message.answer(text, reply_markup=kb)


@router.message(Command("ban"))
async def cmd_ban(
    message: Message,
    bot: Bot,
    storage: TelegramChannelStorage,
    settings: Settings,
) -> None:
    uid = message.from_user.id if message.from_user else None
    if not _is_admin(uid, settings):
        await message.answer("⛔ Доступ запрещён.")
        return
    parts = (message.text or "").split(maxsplit=1)
    target_raw = parts[1].strip() if len(parts) > 1 else ""
    if not target_raw.isdigit():
        await message.answer("Использование: <code>/ban 123456789</code>")
        return
    target_id = int(target_raw)
    if target_id in settings.admin_ids:
        await message.answer("Нельзя заблокировать администратора.")
        return
    await storage.admin_block_user(bot, target_id)
    await message.answer(f"🚫 Пользователь <code>{target_id}</code> заблокирован.")


@router.message(Command("unban"))
async def cmd_unban(
    message: Message,
    bot: Bot,
    storage: TelegramChannelStorage,
    settings: Settings,
) -> None:
    uid = message.from_user.id if message.from_user else None
    if not _is_admin(uid, settings):
        await message.answer("⛔ Доступ запрещён.")
        return
    parts = (message.text or "").split(maxsplit=1)
    target_raw = parts[1].strip() if len(parts) > 1 else ""
    if not target_raw.isdigit():
        await message.answer("Использование: <code>/unban 123456789</code>")
        return
    target_id = int(target_raw)
    await storage.admin_unblock_user(bot, target_id)
    await message.answer(f"✅ Пользователь <code>{target_id}</code> разблокирован.")


@router.message(Command("delpost"))
async def cmd_delpost(
    message: Message,
    bot: Bot,
    storage: TelegramChannelStorage,
    settings: Settings,
) -> None:
    uid = message.from_user.id if message.from_user else None
    if not _is_admin(uid, settings):
        await message.answer("⛔ Доступ запрещён.")
        return
    parts = (message.text or "").split(maxsplit=1)
    code = parts[1].strip() if len(parts) > 1 else ""
    if not code:
        await message.answer("Использование: <code>/delpost &lt;код_альбома&gt;</code>")
        return
    deleted = await storage.admin_delete_publication(bot, code)
    if deleted:
        await message.answer(f"🗑 Публикация <code>{html.escape(code)}</code> удалена.")
    else:
        await message.answer(f"Публикация <code>{html.escape(code)}</code> не найдена (связанные жалобы очищены).")


@router.callback_query(F.data.startswith("adm:"))
async def cb_admin(
    callback: CallbackQuery,
    bot: Bot,
    storage: TelegramChannelStorage,
    settings: Settings,
) -> None:
    uid = callback.from_user.id if callback.from_user else None
    if not _is_admin(uid, settings):
        await callback.answer("Доступ только для администраторов.", show_alert=True)
        return

    action = (callback.data or "").split(":", 2)
    cmd = action[1] if len(action) > 1 else "menu"
    arg = action[2] if len(action) > 2 else ""

    if cmd == "menu":
        text, kb = await _render_admin_home(bot, storage)
        if callback.message:
            await callback.message.edit_text(text, reply_markup=kb)
        await callback.answer()
        return

    if cmd == "reports":
        data = await storage.get_admin_overview(bot)
        reports = data.get("reports") or []
        if not reports:
            kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="adm:menu")]])
            if callback.message:
                await callback.message.edit_text("📋 <b>Жалобы</b>\n\nАктивных жалоб нет.", reply_markup=kb)
            await callback.answer()
            return
        lines = ["📋 <b>Активные жалобы</b> (показаны до 5):\n"]
        rows: list[list[InlineKeyboardButton]] = []
        for idx, r in enumerate(reports[:5], 1):
            rid = str(r.get("id", ""))
            acode = str(r.get("album_code", ""))
            aid = int(r.get("author_id", 0) or 0)
            title = html.escape(str(r.get("album_title") or "Публикация")[:40])
            author = html.escape(str(r.get("author_name") or f"ID {aid}")[:32])
            reason = html.escape(str(r.get("reason") or "Жалоба")[:80])
            lines.append(f"<b>{idx}. {title}</b> (<code>{html.escape(acode)}</code>)\nАвтор: {author} (<code>{aid}</code>)\nПричина: {reason}\n")
            rows.append([
                InlineKeyboardButton(text=f"✅ Откл. #{idx}", callback_data=f"adm:dismiss:{rid}"),
                InlineKeyboardButton(text=f"🗑 Пост #{idx}", callback_data=f"adm:del:{acode}"),
                InlineKeyboardButton(text=f"🚫 Бан #{idx}", callback_data=f"adm:ban:{aid}"),
            ])
        rows.append([InlineKeyboardButton(text="⬅️ В меню", callback_data="adm:menu")])
        if callback.message:
            await callback.message.edit_text("\n".join(lines), reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
        await callback.answer()
        return

    if cmd == "blocked":
        data = await storage.get_admin_overview(bot)
        blocked = data.get("blocked_users") or []
        if not blocked:
            kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="adm:menu")]])
            if callback.message:
                await callback.message.edit_text("🚫 <b>Заблокированные</b>\n\nСписок пуст.", reply_markup=kb)
            await callback.answer()
            return
        lines = ["🚫 <b>Заблокированные пользователи</b> (показаны до 10):\n"]
        rows = []
        for u in blocked[:10]:
            b_id = int(u.get("id", 0) or 0)
            b_name = html.escape(str(u.get("display_name") or f"ID {b_id}")[:36])
            lines.append(f"• {b_name} (<code>{b_id}</code>)")
            rows.append([InlineKeyboardButton(text=f"✅ Разблокировать {b_id}", callback_data=f"adm:unban:{b_id}")])
        rows.append([InlineKeyboardButton(text="⬅️ В меню", callback_data="adm:menu")])
        if callback.message:
            await callback.message.edit_text("\n".join(lines), reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
        await callback.answer()
        return

    if cmd == "dismiss" and arg:
        await storage.dismiss_report(bot, arg)
        await callback.answer("Жалоба отклонена")
        text, kb = await _render_admin_home(bot, storage)
        if callback.message:
            await callback.message.edit_text(text, reply_markup=kb)
        return

    if cmd == "del" and arg:
        await storage.admin_delete_publication(bot, arg)
        await callback.answer("Публикация удалена")
        text, kb = await _render_admin_home(bot, storage)
        if callback.message:
            await callback.message.edit_text(text, reply_markup=kb)
        return

    if cmd == "ban" and arg.isdigit():
        target_id = int(arg)
        if target_id in settings.admin_ids:
            await callback.answer("Нельзя заблокировать администратора", show_alert=True)
            return
        await storage.admin_block_user(bot, target_id)
        await callback.answer(f"Пользователь {target_id} заблокирован")
        text, kb = await _render_admin_home(bot, storage)
        if callback.message:
            await callback.message.edit_text(text, reply_markup=kb)
        return

    if cmd == "unban" and arg.isdigit():
        target_id = int(arg)
        await storage.admin_unblock_user(bot, target_id)
        await callback.answer(f"Пользователь {target_id} разблокирован")
        text, kb = await _render_admin_home(bot, storage)
        if callback.message:
            await callback.message.edit_text(text, reply_markup=kb)
        return

    await callback.answer("Неизвестная команда")
