"""Админ-панель FrankPhoto — доступна исключительно владельцу и администраторам внутри Telegram-бота."""

from __future__ import annotations

import asyncio

import html
from typing import Any

from aiogram import Bot, F, Router
from aiogram.filters import Command
import io
from aiogram.types import BufferedInputFile, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from bot.config import Settings
from bot.services.admin_suite import AdminSuite
from bot.services.storage import TelegramChannelStorage, UserProfile

router = Router(name="admin")

_FALLBACK_SUITE = AdminSuite()


def _get_suite(admin_suite: AdminSuite | None) -> AdminSuite:
    return admin_suite if admin_suite is not None else _FALLBACK_SUITE


def _is_admin(user_id: int | None, settings: Settings) -> bool:
    return bool(user_id and int(user_id) in settings.admin_ids)


def _render_bar_chart(daily_activity: list[tuple[str, int]]) -> str:
    if not daily_activity:
        return "нет данных"
    max_val = max((v for _, v in daily_activity), default=0)
    lines: list[str] = []
    for day_lbl, val in daily_activity:
        bars = int(round((val / max_val) * 8)) if max_val > 0 else 0
        bar_str = ("█" * bars) + ("░" * (8 - bars))
        lines.append(f"<code>{day_lbl} {bar_str} {val}</code>")
    return "\n".join(lines)


def _admin_menu_kb(reports_count: int, blocked_count: int, sim_running: bool) -> InlineKeyboardMarkup:
    bot_status = "🟢" if sim_running else "⚪"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📊 Статистика", callback_data="adm:stats:all"),
                InlineKeyboardButton(text="🧪 Тест загрузок", callback_data="adm:uploads"),
            ],
            [
                InlineKeyboardButton(text=f"🤖 Тест-боты {bot_status}", callback_data="adm:bots"),
                InlineKeyboardButton(text="⚡ Нагрузка", callback_data="adm:load"),
            ],
            [
                InlineKeyboardButton(text=f"📋 Жалобы ({reports_count})", callback_data="adm:reports"),
                InlineKeyboardButton(text=f"🚫 Бан-лист ({blocked_count})", callback_data="adm:blocked"),
            ],
            [
                InlineKeyboardButton(text="🛠 Восстановить посты", callback_data="adm:recover"),
                InlineKeyboardButton(text="🩺 Аудит БД", callback_data="adm:audit"),
            ],
            [
                InlineKeyboardButton(text="💾 Бэкап БД", callback_data="adm:backup"),
                InlineKeyboardButton(text="♻️ Перезагрузить БД", callback_data="adm:reload"),
            ],
            [InlineKeyboardButton(text="🔄 Обновить", callback_data="adm:menu")],
        ]
    )


async def _render_admin_home(
    bot: Bot, storage: TelegramChannelStorage, suite: AdminSuite
) -> tuple[str, InlineKeyboardMarkup]:
    data = await storage.get_admin_overview(bot)
    stats = await storage.get_admin_statistics(bot, period="all")
    m = suite.metrics.snapshot()
    reports = data.get("reports") or []
    blocked = data.get("blocked_users") or []
    text = (
        "🛡 <b>Админ-панель FrankPhoto</b>\n\n"
        f"• Пользователей: <b>{stats['real_users']}</b> (тестовых: {stats['test_users']})\n"
        f"• Публикаций: <b>{stats['publications']}</b> (фото: {stats['photos']}, видео: {stats['videos']})\n"
        f"• Онлайн (5 мин): <b>{m['online_users']}</b> · Ср. ответ: <b>{m['avg_response_ms']} мс</b>\n"
        f"• Активных жалоб: <b>{len(reports)}</b> · Заблокировано: <b>{len(blocked)}</b>\n\n"
        "Команды:\n"
        "<code>/admin</code> — открыть панель\n"
        "<code>/ban &lt;id&gt;</code> / <code>/unban &lt;id&gt;</code> — бан/разбан\n"
        "<code>/delpost &lt;код&gt;</code> — удалить пост\n"
        "<code>/finduser имя</code> — найти пользователя по кастомному/TG имени\n"
        "<code>/setauthor Название | Автор</code> — сменить автора поста\n"
        "<code>/restore_index</code> — (ответом на .json) восстановить БД"
    )
    return text, _admin_menu_kb(len(reports), len(blocked), suite.simulator.running)


async def _render_stats(
    bot: Bot, storage: TelegramChannelStorage, suite: AdminSuite, period: str = "all"
) -> tuple[str, InlineKeyboardMarkup]:
    st = await storage.get_admin_statistics(bot, period=period)
    m = suite.metrics.snapshot()
    p_names = {"day": "Сегодня", "week": "Неделя", "month": "Месяц", "all": "Всё время"}
    p_lbl = p_names.get(st["period"], "Всё время")
    chart = _render_bar_chart(st.get("daily_activity") or [])
    text = (
        f"📊 <b>Статистика FrankPhoto ({p_lbl})</b>\n\n"
        f"👥 <b>Пользователи (реальные):</b>\n"
        f"• Всего: <b>{st['real_users']}</b>\n"
        f"• Новых: сегодня <b>{st['new_day']}</b> · неделя <b>{st['new_week']}</b> · месяц <b>{st['new_month']}</b>\n"
        f"• Активных за период: <b>{st['active_users']}</b> · Онлайн (5 мин): <b>{m['online_users']}</b>\n"
        f"• Тестовых аккаунтов (отдельно): <b>{st['test_users']}</b> (тест. постов: {st['test_publications']})\n\n"
        f"🗂 <b>Контент и активность:</b>\n"
        f"• Публикаций: <b>{st['publications']}</b> (фото: {st['photos']}, видео: {st['videos']})\n"
        f"• Комментариев: <b>{st['comments']}</b> · Реакций: <b>{st['reactions']}</b>\n\n"
        f"⚙️ <b>Серверные метрики:</b>\n"
        f"• Запросов: <b>{m['total_requests']}</b> · Ошибок 5xx: <b>{m['server_errors']}</b> · Неудачных: <b>{m['failed_requests']}</b>\n"
        f"• Загрузок: <b>{m['upload_attempts']}</b> (успешно: {m['upload_success']}, сбоев: {m['upload_failed']})\n"
        f"• Ср. время ответа: <b>{m['avg_response_ms']} мс</b>\n\n"
        f"📈 <b>Публикации за 7 дней:</b>\n{chart}"
    )
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=("• День" if period == "day" else "День"), callback_data="adm:stats:day"),
                InlineKeyboardButton(text=("• Неделя" if period == "week" else "Неделя"), callback_data="adm:stats:week"),
                InlineKeyboardButton(text=("• Месяц" if period == "month" else "Месяц"), callback_data="adm:stats:month"),
                InlineKeyboardButton(text=("• Всё" if period == "all" else "Всё"), callback_data="adm:stats:all"),
            ],
            [InlineKeyboardButton(text="⬅️ В меню", callback_data="adm:menu")],
        ]
    )
    return text, kb


def _render_uploads_panel(suite: AdminSuite) -> tuple[str, InlineKeyboardMarkup]:
    rep = suite.upload_runner.last_report
    lines = ["🧪 <b>Тестовые загрузки медиа</b>\n"]
    if suite.upload_runner.running:
        lines.append("⏳ Выполняется проверка загрузок…")
    elif rep:
        status_ico = "✅" if rep["ok"] else "⚠️"
        lines.append(
            f"{status_ico} Последний прогон ({rep['finished_at']}, режим: <code>{rep['mode']}</code>):\n"
            f"• Успешно: <b>{rep['passed']}</b> · Ошибок: <b>{rep['failed']}</b>\n"
            f"• Общее время: <b>{rep['total_ms']} мс</b> · Автоочищено: <b>{rep['cleaned']}</b>\n"
        )
        for c in rep.get("cases", []):
            ico = "✅" if c["ok"] else "❌"
            lines.append(
                f"{ico} {html.escape(c['name'])}: {c['duration_ms']} мс ({c['speed_kbps']} КБ/с)"
            )
    else:
        lines.append("Запустите проверку загрузки фото, видео или параллельной отправки. Все тестовые файлы автоматически удаляются после проверки.")

    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🖼 Тест фото", callback_data="adm:up_run:photo"),
                InlineKeyboardButton(text="🎬 Тест видео", callback_data="adm:up_run:video"),
            ],
            [
                InlineKeyboardButton(text="⚡ Параллельно (×3)", callback_data="adm:up_run:parallel"),
                InlineKeyboardButton(text="🚀 Полный тест", callback_data="adm:up_run:all"),
            ],
            [InlineKeyboardButton(text="⬅️ В меню", callback_data="adm:menu")],
        ]
    )
    return "\n".join(lines), kb


def _render_bots_panel(suite: AdminSuite) -> tuple[str, InlineKeyboardMarkup]:
    sim = suite.simulator
    status = "🟢 Запущены" if sim.running else "⚪ Остановлены"
    int_lbl = {"low": "Низкая", "medium": "Средняя", "high": "Высокая"}.get(sim.intensity, "Средняя")
    lines = [
        "🤖 <b>Тестовые боты-пользователи</b>\n",
        f"• Статус: <b>{status}</b>",
        f"• Создано аккаунтов: <b>{len(sim.bots)}</b>",
        f"• Интенсивность: <b>{int_lbl}</b> · Длительность: <b>{sim.duration_sec} сек</b>",
        "\nТестовые аккаунты помечены <code>is_test_account=True</code> и не смешиваются с реальной статистикой.",
    ]
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="+2 бота", callback_data="adm:bot_add:2"),
                InlineKeyboardButton(text="+5 ботов", callback_data="adm:bot_add:5"),
                InlineKeyboardButton(text="+10 ботов", callback_data="adm:bot_add:10"),
            ],
            [
                InlineKeyboardButton(text="▶ Запустить", callback_data="adm:bot_start"),
                InlineKeyboardButton(text="⏹ Остановить", callback_data="adm:bot_stop"),
            ],
            [
                InlineKeyboardButton(text="Инт: Низк", callback_data="adm:bot_int:low"),
                InlineKeyboardButton(text="Инт: Сред", callback_data="adm:bot_int:medium"),
                InlineKeyboardButton(text="Инт: Выс", callback_data="adm:bot_int:high"),
            ],
            [
                InlineKeyboardButton(text="⏱ 1 мин", callback_data="adm:bot_dur:60"),
                InlineKeyboardButton(text="⏱ 3 мин", callback_data="adm:bot_dur:180"),
                InlineKeyboardButton(text="⏱ 5 мин", callback_data="adm:bot_dur:300"),
            ],
            [
                InlineKeyboardButton(text="📋 Активность ботов", callback_data="adm:bot_log"),
                InlineKeyboardButton(text="🗑 Удалить тестовых", callback_data="adm:bot_purge"),
            ],
            [InlineKeyboardButton(text="⬅️ В меню", callback_data="adm:menu")],
        ]
    )
    return "\n".join(lines), kb


def _render_load_panel(suite: AdminSuite) -> tuple[str, InlineKeyboardMarkup]:
    sim = suite.simulator
    rep = sim.last_load_report
    lines = [
        "⚡ <b>Безопасное нагрузочное тестирование</b>\n",
        f"• Состояние: <b>{'🟢 Идёт нагрузочный тест' if (sim.running and sim.load_mode) else '⚪ Остановлен'}</b>",
        f"• Тестовых ботов в пуле: <b>{len(sim.bots)}</b> · Длительность: <b>{sim.duration_sec} сек</b>",
        "• Плавный ramp-up, лимит 2 параллельных загрузки, автостоп при задержке &gt; 3000 мс или ошибках &gt; 20%.",
    ]
    if rep:
        lines.append(
            f"\n📊 <b>Последний отчёт ({rep['finished_at']}):</b>\n"
            f"• Операций: <b>{rep['total_ops']}</b> · Ошибок: <b>{rep['errors']}</b>\n"
            f"• Ср. задержка: <b>{rep['avg_ms']} мс</b> · Пик: <b>{rep['max_ms']} мс</b>\n"
            f"• Пик активных ботов: <b>{rep['peak_active_bots']}</b> · Время: <b>{rep['duration_sec']} с</b>"
        )
        if rep.get("auto_stopped_reason"):
            lines.append(f"⚠️ {html.escape(rep['auto_stopped_reason'])}")
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🚀 Старт нагрузки", callback_data="adm:load_start"),
                InlineKeyboardButton(text="⏹ Стоп", callback_data="adm:bot_stop"),
            ],
            [InlineKeyboardButton(text="🔄 Обновить отчёт", callback_data="adm:load")],
            [InlineKeyboardButton(text="⬅️ В меню", callback_data="adm:menu")],
        ]
    )
    return "\n".join(lines), kb


async def _safe_edit(callback: CallbackQuery, text: str, kb: InlineKeyboardMarkup) -> None:
    if not callback.message:
        return
    try:
        await callback.message.edit_text(text, reply_markup=kb)
    except Exception:
        pass


@router.message(Command("admin"))
async def cmd_admin(
    message: Message,
    bot: Bot,
    storage: TelegramChannelStorage,
    settings: Settings,
    admin_suite: AdminSuite | None = None,
) -> None:
    uid = message.from_user.id if message.from_user else None
    if not _is_admin(uid, settings):
        await message.answer("⛔ Доступ запрещён. Админ-панель доступна только администраторам бота.")
        return
    text, kb = await _render_admin_home(bot, storage, _get_suite(admin_suite))
    await message.answer(text, reply_markup=kb)


@router.message(Command("ban"))
async def cmd_ban(message: Message, bot: Bot, storage: TelegramChannelStorage, settings: Settings) -> None:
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
async def cmd_unban(message: Message, bot: Bot, storage: TelegramChannelStorage, settings: Settings) -> None:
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
async def cmd_delpost(message: Message, bot: Bot, storage: TelegramChannelStorage, settings: Settings) -> None:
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





@router.message(Command("finduser"))
async def cmd_finduser(
    message: Message,
    bot: Bot,
    storage: TelegramChannelStorage,
    settings: Settings,
) -> None:
    if not _is_admin(message.from_user.id if message.from_user else None, settings):
        await message.answer("Доступно только администраторам бота.")
        return
    parts = (message.text or "").split(maxsplit=1)
    q = parts[1].strip() if len(parts) > 1 else ""
    found = await storage.search_profiles_by_query(bot, q, limit=20)
    if not found:
        await message.answer(f"Пользователи по запросу «{html.escape(q)}» не найдены.")
        return
    lines = [f"🔎 <b>Найденные пользователи ({len(found)}):</b>"]
    for u in found:
        uname = f" · @{html.escape(u['username'])}" if u["username"] else ""
        tg_note = f" (TG: {html.escape(u['tg_name'])})" if u["custom_name"] and u["tg_name"] and u["tg_name"] != u["custom_name"] else ""
        lines.append(f"• <b>{html.escape(u['display_name'])}</b>{tg_note}{uname} — <code>{u['id']}</code> (постов: {u['posts']})")
    await message.answer("\n".join(lines), parse_mode="HTML")


@router.message(Command("setauthor"))
async def cmd_setauthor(
    message: Message,
    bot: Bot,
    storage: TelegramChannelStorage,
    settings: Settings,
) -> None:
    if not _is_admin(message.from_user.id if message.from_user else None, settings):
        await message.answer("Доступно только администраторам бота.")
        return
    raw = (message.text or "").split(maxsplit=1)
    if len(raw) < 2 or not raw[1].strip():
        await message.answer(
            "Использование:\n"
            "<code>/setauthor Название поста | Имя или @username или ID</code>\n"
            "Пример: <code>/setauthor LEWD GOD | Frank 2.0</code>",
            parse_mode="HTML",
        )
        return
    body = raw[1].strip()
    if "|" in body:
        post_q, author_q = [x.strip() for x in body.split("|", 1)]
    else:
        parts = body.split(maxsplit=1)
        if len(parts) < 2:
            await message.answer(
                "Разделите название поста и автора символом <code>|</code>:\n"
                "<code>/setauthor LEWD GOD | Frank 2.0</code>",
                parse_mode="HTML",
            )
            return
        post_q, author_q = parts[0].strip(), parts[1].strip()
    try:
        res = await storage.admin_reassign_publication_author(bot, post_q, author_q)
        await message.answer(
            f"✅ Автор публикации <b>{html.escape(res['title'])}</b> изменён на "
            f"<b>{html.escape(res['new_author_name'])}</b> (<code>{res['new_author_id']}</code>).",
            parse_mode="HTML",
        )
    except Exception as exc:
        await message.answer(f"❌ {html.escape(str(exc))}", parse_mode="HTML")


@router.message(Command("restore_index"))
async def cmd_restore_index(
    message: Message,
    bot: Bot,
    storage: TelegramChannelStorage,
    settings: Settings,
) -> None:
    if not _is_admin(message.from_user.id if message.from_user else None, settings):
        await message.answer("Доступно только администраторам бота.")
        return
    doc = message.document or (message.reply_to_message.document if message.reply_to_message else None)
    if not doc:
        await message.answer(
            "Ответьте командой <code>/restore_index</code> на сообщение с файлом <code>photobot_index.json</code> "
            "(или отправьте файл с подписью <code>/restore_index</code>).",
            parse_mode="HTML",
        )
        return
    try:
        buf = io.BytesIO()
        await bot.download(doc, destination=buf)
        counts = await storage.merge_index_bytes(bot, buf.getvalue(), save_rollback_backup=True)
        await message.answer(
            f"✅ База восстановлена: профилей <b>{counts['profiles']}</b>, публикаций <b>{counts['publications']}</b>.",
            parse_mode="HTML",
        )
    except Exception as exc:
        await message.answer(f"❌ Не удалось восстановить индекс: {html.escape(str(exc))}", parse_mode="HTML")


@router.callback_query(F.data.startswith("adm:"))
async def cb_admin(
    callback: CallbackQuery,
    bot: Bot,
    storage: TelegramChannelStorage,
    settings: Settings,
    admin_suite: AdminSuite | None = None,
) -> None:
    uid = callback.from_user.id if callback.from_user else None
    if not _is_admin(uid, settings):
        await callback.answer("Доступ только для администраторов.", show_alert=True)
        return

    suite = _get_suite(admin_suite)
    action = (callback.data or "").split(":", 2)
    cmd = action[1] if len(action) > 1 else "menu"
    arg = action[2] if len(action) > 2 else ""

    if cmd == "menu":
        text, kb = await _render_admin_home(bot, storage, suite)
        await _safe_edit(callback, text, kb)
        await callback.answer()
        return

    if cmd == "stats":
        text, kb = await _render_stats(bot, storage, suite, period=arg or "all")
        await _safe_edit(callback, text, kb)
        await callback.answer()
        return

    if cmd == "uploads":
        text, kb = _render_uploads_panel(suite)
        await _safe_edit(callback, text, kb)
        await callback.answer()
        return

    if cmd == "up_run":
        await callback.answer("Запущен тест загрузок…")
        await suite.upload_runner.run_suite(bot, storage, mode=arg or "all", auto_cleanup=True)
        text, kb = _render_uploads_panel(suite)
        await _safe_edit(callback, text, kb)
        return

    if cmd == "bots":
        text, kb = _render_bots_panel(suite)
        await _safe_edit(callback, text, kb)
        await callback.answer()
        return

    if cmd == "bot_add" and arg.isdigit():
        created = await suite.simulator.create_bots(bot, storage, int(arg))
        await callback.answer(f"Создано тестовых ботов: {len(created)}")
        text, kb = _render_bots_panel(suite)
        await _safe_edit(callback, text, kb)
        return

    if cmd == "bot_int":
        suite.simulator.set_intensity(arg)
        await callback.answer("Интенсивность обновлена")
        text, kb = _render_bots_panel(suite)
        await _safe_edit(callback, text, kb)
        return

    if cmd == "bot_dur" and arg.isdigit():
        suite.simulator.set_duration(int(arg))
        await callback.answer(f"Длительность: {arg} сек")
        text, kb = _render_bots_panel(suite)
        await _safe_edit(callback, text, kb)
        return

    if cmd == "bot_start":
        started = await suite.simulator.start(bot, storage, load_test=False)
        await callback.answer("Тестовые боты запущены" if started else "Уже запущены")
        text, kb = _render_bots_panel(suite)
        await _safe_edit(callback, text, kb)
        return

    if cmd == "bot_stop":
        await suite.simulator.stop()
        await callback.answer("Тестовые боты остановлены")
        text, kb = _render_bots_panel(suite)
        await _safe_edit(callback, text, kb)
        return

    if cmd == "bot_log":
        bots = list(suite.simulator.bots.values())
        if not bots:
            lines = ["📋 <b>Активность тестовых ботов</b>\n\nТестовых аккаунтов пока нет."]
        else:
            lines = [f"📋 <b>Активность тестовых ботов ({len(bots)})</b>\n"]
            for b in bots[:12]:
                lines.append(
                    f"• <b>{html.escape(b.display_name)}</b> ({b.role}): "
                    f"действ. {b.actions} (👁{b.views} 👍{b.reactions} 💬{b.comments} 📤{b.uploads})\n"
                    f"  └ <i>{html.escape(b.last_action)}</i>"
                )
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Обновить", callback_data="adm:bot_log")],
            [InlineKeyboardButton(text="⬅️ К ботам", callback_data="adm:bots")],
        ])
        await _safe_edit(callback, "\n".join(lines), kb)
        await callback.answer()
        return

    if cmd == "bot_purge":
        removed = await suite.simulator.purge_all(bot, storage, protected_ids=set(settings.admin_ids))
        await callback.answer(f"Удалено ботов: {removed['profiles']}, постов: {removed['publications']}", show_alert=True)
        text, kb = _render_bots_panel(suite)
        await _safe_edit(callback, text, kb)
        return

    if cmd == "load":
        text, kb = _render_load_panel(suite)
        await _safe_edit(callback, text, kb)
        await callback.answer()
        return

    if cmd == "load_start":
        started = await suite.simulator.start(bot, storage, load_test=True)
        await callback.answer("Нагрузочный тест запущен" if started else "Уже выполняется")
        text, kb = _render_load_panel(suite)
        await _safe_edit(callback, text, kb)
        return

    if cmd == "reports":
        data = await storage.get_admin_overview(bot)
        reports = data.get("reports") or []
        if not reports:
            kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="adm:menu")]])
            await _safe_edit(callback, "📋 <b>Жалобы</b>\n\nАктивных жалоб нет.", kb)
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
        await _safe_edit(callback, "\n".join(lines), InlineKeyboardMarkup(inline_keyboard=rows))
        await callback.answer()
        return

    if cmd == "blocked":
        data = await storage.get_admin_overview(bot)
        blocked = data.get("blocked_users") or []
        if not blocked:
            kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="adm:menu")]])
            await _safe_edit(callback, "🚫 <b>Заблокированные</b>\n\nСписок пуст.", kb)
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
        await _safe_edit(callback, "\n".join(lines), InlineKeyboardMarkup(inline_keyboard=rows))
        await callback.answer()
        return

    if cmd == "dismiss" and arg:
        await storage.dismiss_report(bot, arg)
        await callback.answer("Жалоба отклонена")
        text, kb = await _render_admin_home(bot, storage, suite)
        await _safe_edit(callback, text, kb)
        return

    if cmd == "del" and arg:
        await storage.admin_delete_publication(bot, arg)
        await callback.answer("Публикация удалена")
        text, kb = await _render_admin_home(bot, storage, suite)
        await _safe_edit(callback, text, kb)
        return

    if cmd == "ban" and arg.isdigit():
        target_id = int(arg)
        if target_id in settings.admin_ids:
            await callback.answer("Нельзя заблокировать администратора", show_alert=True)
            return
        await storage.admin_block_user(bot, target_id)
        await callback.answer(f"Пользователь {target_id} заблокирован")
        text, kb = await _render_admin_home(bot, storage, suite)
        await _safe_edit(callback, text, kb)
        return

    if cmd == "unban" and arg.isdigit():
        target_id = int(arg)
        await storage.admin_unblock_user(bot, target_id)
        await callback.answer(f"Пользователь {target_id} разблокирован")
        text, kb = await _render_admin_home(bot, storage, suite)
        await _safe_edit(callback, text, kb)
        return

    if cmd == "backup":
        try:
            raw = await storage.export_index_bytes(bot)
            if callback.message:
                await callback.message.answer_document(
                    BufferedInputFile(raw, filename="photobot_index_backup.json"),
                    caption="💾 Резервная копия индекса FrankPhoto. Для восстановления ответьте на файл командой /restore_index.",
                )
            await callback.answer("Бэкап отправлен")
        except Exception as exc:
            await callback.answer(f"Ошибка бэкапа: {str(exc)[:100]}", show_alert=True)
        return

    if cmd == "reload":
        try:
            await storage.ensure_loaded(bot, force_reload=True)
            await callback.answer("Индекс перезагружен из канала")
            text, kb = await _render_admin_home(bot, storage, suite)
            await _safe_edit(callback, text, kb)
        except Exception as exc:
            await callback.answer(f"Ошибка перезагрузки: {str(exc)[:100]}", show_alert=True)
        return

    if cmd == "audit":
        a = await storage.audit_database(bot)
        txt = (
            "🩺 <b>Аудит базы данных FrankPhoto</b>\n\n"
            f"• Профилей (реальных): <b>{a['total_profiles']}</b> (тест: {a['test_profiles']})\n"
            f"• ID ≤ 9 цифр: <b>{a['ids_9_or_less']}</b> · ID ≥ 10 цифр: <b>{a['ids_10_or_more']}</b>\n"
            f"• Публикаций всего: <b>{a['total_publications']}</b> (авторов: <b>{a['distinct_authors']}</b>)\n"
            f"• Валидных ссылок: <b>{a['valid_links']} / {a['total_publications']}</b>\n"
            f"• Постов без профиля автора: <b>{a['missing_author_profile']}</b>\n"
            f"• Постов без медиафайлов: <b>{a['missing_media']}</b>\n"
            f"• Дубликатов по файлам: <b>{a['duplicate_publications']}</b>\n"
            f"• Скрытых / недоступных всем: <b>{a['restricted_visibility']}</b>"
        )
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="🔄 Обновить аудит", callback_data="adm:audit")],
                [InlineKeyboardButton(text="⬅️ В меню", callback_data="adm:menu")],
            ]
        )
        await _safe_edit(callback, txt, kb)
        await callback.answer()
        return

    if cmd == "recover_stop":
        ev = getattr(suite, "_recovery_stop_event", None)
        if ev is not None:
            ev.set()
            await callback.answer("Останавливаю и сохраняю найденное…")
        else:
            await callback.answer("Восстановление не запущено")
        return

    if cmd == "recover":
        # Если предыдущая задача ещё висит — мягко останавливаем и перезапускаем
        old_task = getattr(suite, "_recovery_task", None)
        old_ev = getattr(suite, "_recovery_stop_event", None)
        if old_task is not None and not old_task.done():
            if old_ev is not None:
                old_ev.set()
            old_task.cancel()
            await asyncio.sleep(0.1)

        stop_ev = asyncio.Event()
        suite._recovery_stop_event = stop_ev
        suite._recovery_running = True
        await callback.answer("Восстановление запущено!")
        owner_id = callback.from_user.id if callback.from_user else (settings.admin_ids[0] if settings.admin_ids else 8414054937)
        owner_name = (callback.from_user.full_name if callback.from_user else "") or "Администратор"
        owner_uname = (callback.from_user.username if callback.from_user else "") or ""
        owner_prof = storage.get_cached_profile(owner_id) or UserProfile(
            id=owner_id, display_name=owner_name, username=owner_uname
        )
        msg_chat_id = callback.message.chat.id if callback.message else owner_id
        msg_id = callback.message.message_id if callback.message else None
        prog_kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="⏹ Остановить и применить", callback_data="adm:recover_stop")],
                [InlineKeyboardButton(text="⬅️ В меню", callback_data="adm:menu")],
            ]
        )
        done_kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="♻️ Перезагрузить БД", callback_data="adm:reload")],
                [InlineKeyboardButton(text="⬅️ В меню", callback_data="adm:menu")],
            ]
        )

        await _safe_edit(
            callback,
            "🛠 <b>Восстановление публикаций запущено…</b>\n\n"
            "Прогресс обновляется каждые 10 сообщений. Нажмите «⏹ Остановить и применить», если нужно завершить раньше.",
            prog_kb,
        )

        async def _bg_recover() -> None:
            try:
                async def _on_prog(scanned: int, total: int, found_files: int, max_mid: int, note: str = "") -> None:
                    if msg_id is None:
                        return
                    extra = f"\n{html.escape(note)}" if note else ""
                    try:
                        await bot.edit_message_text(
                            chat_id=msg_chat_id,
                            message_id=msg_id,
                            text=(
                                "🛠 <b>Восстановление публикаций из канала…</b>\n\n"
                                f"• Проверено: <b>{scanned} / {total}</b> (до ID {max_mid})\n"
                                f"• Найдено медиафайлов: <b>{found_files}</b>{extra}"
                            ),
                            reply_markup=prog_kb,
                            parse_mode="HTML",
                        )
                    except Exception:
                        pass

                res = await storage.recover_from_channel(
                    bot,
                    owner_profile=owner_prof,
                    max_scan=5000,
                    progress_cb=_on_prog,
                    replace_overlapping=True,
                    stop_event=stop_ev,
                )
                # Принудительно перезагружаем индекс в память, чтобы Mini App сразу увидел обновлённую базу
                try:
                    await storage.ensure_loaded(bot, force_reload=True)
                except Exception:
                    pass

                mode_label = (
                    "из старой копии photobot_index.json"
                    if res["mode"] == "backup_json"
                    else "из медиафайлов приватного канала"
                )
                final_txt = (
                    f"✅ <b>Восстановление завершено ({mode_label})</b>\n\n"
                    f"• Проверено сообщений: <b>{res['scanned']}</b> (верхний ID: {res.get('max_mid', 0)})\n"
                    f"• Восстановлено публикаций: <b>{res['restored_publications']}</b>\n"
                    f"• Восстановлено файлов: <b>{res['restored_files']}</b>\n"
                    + (
                        f"• Проверено бэкапов в канале: <b>{res.get('backups_checked', 0)}</b> (авторов: <b>{res.get('distinct_authors', 0)}</b>)\n\n"
                        if res["mode"] == "backup_json" else "\n"
                    )
                    + "Кэш базы обновлён — откройте Mini App и обновите ленту."
                )
                if msg_id is not None:
                    try:
                        await bot.edit_message_text(
                            chat_id=msg_chat_id,
                            message_id=msg_id,
                            text=final_txt,
                            reply_markup=done_kb,
                            parse_mode="HTML",
                        )
                    except Exception:
                        await bot.send_message(chat_id=msg_chat_id, text=final_txt, reply_markup=done_kb, parse_mode="HTML")
                else:
                    await bot.send_message(chat_id=msg_chat_id, text=final_txt, reply_markup=done_kb, parse_mode="HTML")
            except asyncio.CancelledError:
                pass
            except Exception as exc:
                err_txt = f"❌ <b>Ошибка восстановления:</b> {html.escape(str(exc))}"
                try:
                    await bot.send_message(chat_id=msg_chat_id, text=err_txt, reply_markup=done_kb, parse_mode="HTML")
                except Exception:
                    pass
            finally:
                suite._recovery_running = False

        suite._recovery_task = asyncio.create_task(_bg_recover())
        return

    await callback.answer("Неизвестная команда")
