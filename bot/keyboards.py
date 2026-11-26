"""Клавиатуры (Reply и Inline) для бота.

Важно по спецификации Telegram Bot API:
Reply-кнопка `KeyboardButton(web_app=...)` НЕ передаёт `initData` в Mini App.
Поэтому Mini App открывается через Inline-кнопку (`InlineKeyboardButton(web_app=...)`)
с подписанным токеном и через синюю кнопку Menu Button (`MenuButtonWebApp`).
"""

from __future__ import annotations

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
    WebAppInfo,
)

from bot.links import build_share_url
from bot.services.storage import PublicationRecord

BTN_UPLOAD = "📤 Загрузить фото"
BTN_MY_PUBLICATIONS = "🖼 Мои публикации"
BTN_GET_LINK = "🔗 Получить ссылку"
BTN_ABOUT = "ℹ️ О боте"
BTN_CANCEL = "❌ Отмена"


def main_menu_keyboard(_miniapp_url: str = "") -> ReplyKeyboardMarkup:
    """Главное Reply-меню бота (без KeyboardButton web_app, чтобы не ломать initData)."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BTN_UPLOAD), KeyboardButton(text=BTN_MY_PUBLICATIONS)],
            [KeyboardButton(text=BTN_GET_LINK), KeyboardButton(text=BTN_ABOUT)],
        ],
        resize_keyboard=True,
        input_field_placeholder="Отправьте фото или откройте Mini App...",
    )


def cancel_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=BTN_CANCEL)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def _open_album_button(
    code: str, gallery_url: str, label: str = "🖼 Открыть альбом"
) -> InlineKeyboardButton:
    if gallery_url.startswith("https://") and "/a/" in gallery_url:
        return InlineKeyboardButton(text=label, web_app=WebAppInfo(url=gallery_url))
    return InlineKeyboardButton(text=label, callback_data=f"view:{code}")


def published_actions_keyboard(
    code: str,
    gallery_url: str,
    caption: str = "",
    *,
    is_album: bool = True,
) -> InlineKeyboardMarkup:
    open_label = "🖼 Открыть альбом" if is_album else "🖼 Открыть фото"
    share_url = build_share_url(gallery_url, caption)
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [_open_album_button(code, gallery_url, label=open_label)],
            [InlineKeyboardButton(text="📤 Поделиться", url=share_url)],
        ]
    )


def viewer_actions_keyboard(gallery_url: str, caption: str = "") -> InlineKeyboardMarkup:
    share_url = build_share_url(gallery_url, caption)
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="📤 Поделиться ссылкой", url=share_url)]]
    )


def publications_list_keyboard(
    records: list[PublicationRecord],
    page: int,
    per_page: int = 5,
) -> InlineKeyboardMarkup:
    total = len(records)
    total_pages = max(1, (total + per_page - 1) // per_page)
    safe_page = max(0, min(page, total_pages - 1))
    chunk = records[safe_page * per_page : (safe_page + 1) * per_page]

    rows: list[list[InlineKeyboardButton]] = []
    for rec in chunk:
        icon = "📚" if rec.count > 1 else "🖼"
        date_short = rec.created_at[:10] if rec.created_at else ""
        label_body = rec.effective_title()
        if len(label_body) > 26:
            label_body = label_body[:23].rstrip() + "..."
        title = f"{icon} {label_body} ({date_short})" if date_short else f"{icon} {label_body}"
        rows.append([InlineKeyboardButton(text=title, callback_data=f"pub:{rec.code}")])

    if total_pages > 1:
        nav: list[InlineKeyboardButton] = []
        if safe_page > 0:
            nav.append(InlineKeyboardButton(text="⬅️ Назад", callback_data=f"page:{safe_page - 1}"))
        nav.append(InlineKeyboardButton(text=f"{safe_page + 1}/{total_pages}", callback_data="noop"))
        if safe_page < total_pages - 1:
            nav.append(InlineKeyboardButton(text="Вперёд ➡️", callback_data=f"page:{safe_page + 1}"))
        rows.append(nav)

    return InlineKeyboardMarkup(inline_keyboard=rows)


def publication_manage_keyboard(
    code: str, gallery_url: str, caption: str = "", *, is_album: bool = True
) -> InlineKeyboardMarkup:
    open_label = "🖼 Открыть альбом" if is_album else "🖼 Открыть фото"
    share_url = build_share_url(gallery_url, caption)
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [_open_album_button(code, gallery_url, label=open_label)],
            [
                InlineKeyboardButton(text="🔗 Ссылка повторно", callback_data=f"link:{code}"),
                InlineKeyboardButton(text="📤 Поделиться", url=share_url),
            ],
            [InlineKeyboardButton(text="🗑 Удалить публикацию", callback_data=f"del_ask:{code}")],
            [InlineKeyboardButton(text="⬅️ К списку публикаций", callback_data="page:0")],
        ]
    )


def delete_confirm_keyboard(code: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Да, удалить", callback_data=f"del_yes:{code}"),
                InlineKeyboardButton(text="↩️ Отмена", callback_data=f"pub:{code}"),
            ]
        ]
    )
