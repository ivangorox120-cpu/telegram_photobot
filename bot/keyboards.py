"""Клавиатуры (Reply и Inline) для простого и понятного интерфейса бота."""

from __future__ import annotations

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from bot.links import build_share_url
from bot.services.storage import PublicationRecord

BTN_UPLOAD = "📤 Загрузить фото"
BTN_MY_PUBLICATIONS = "🖼 Мои публикации"
BTN_GET_LINK = "🔗 Получить ссылку"
BTN_ABOUT = "ℹ️ О боте"
BTN_CANCEL = "❌ Отмена"


def main_menu_keyboard() -> ReplyKeyboardMarkup:
    """Главное меню бота."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BTN_UPLOAD), KeyboardButton(text=BTN_MY_PUBLICATIONS)],
            [KeyboardButton(text=BTN_GET_LINK), KeyboardButton(text=BTN_ABOUT)],
        ],
        resize_keyboard=True,
        input_field_placeholder="Выберите действие или отправьте фото...",
    )


def cancel_keyboard() -> ReplyKeyboardMarkup:
    """Клавиатура с кнопкой отмены текущего шага."""
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=BTN_CANCEL)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def preview_actions_keyboard(has_caption: bool) -> InlineKeyboardMarkup:
    """Кнопки под превью загруженного фото перед публикацией."""
    rows: list[list[InlineKeyboardButton]] = []
    if has_caption:
        rows.append(
            [InlineKeyboardButton(text="✅ Опубликовать с подписью", callback_data="draft:publish")]
        )
        rows.append(
            [
                InlineKeyboardButton(text="✏️ Изменить подпись", callback_data="draft:caption"),
                InlineKeyboardButton(text="🧹 Без подписи", callback_data="draft:publish_nocap"),
            ]
        )
    else:
        rows.append(
            [InlineKeyboardButton(text="✅ Опубликовать без подписи", callback_data="draft:publish")]
        )
        rows.append(
            [InlineKeyboardButton(text="✏️ Добавить подпись", callback_data="draft:caption")]
        )

    rows.append([InlineKeyboardButton(text="❌ Отменить", callback_data="draft:cancel")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def published_actions_keyboard(
    code: str, deep_link: str, caption: str = ""
) -> InlineKeyboardMarkup:
    """Кнопки сразу после публикации («Поделиться» и «Открыть фотографию»)."""
    share_url = build_share_url(deep_link, caption)
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📤 Поделиться", url=share_url)],
            [InlineKeyboardButton(text="👁 Открыть фотографию", callback_data=f"view:{code}")],
        ]
    )


def viewer_actions_keyboard(deep_link: str, caption: str = "") -> InlineKeyboardMarkup:
    """Кнопка «Поделиться» под фотографией, открытой по ссылке."""
    share_url = build_share_url(deep_link, caption)
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="📤 Поделиться ссылкой", url=share_url)]]
    )


def publications_list_keyboard(
    records: list[PublicationRecord],
    page: int,
    per_page: int = 5,
) -> InlineKeyboardMarkup:
    """Список публикаций пользователя с пагинацией."""
    total = len(records)
    total_pages = max(1, (total + per_page - 1) // per_page)
    safe_page = max(0, min(page, total_pages - 1))
    chunk = records[safe_page * per_page : (safe_page + 1) * per_page]

    rows: list[list[InlineKeyboardButton]] = []
    for rec in chunk:
        icon = "📚" if rec.kind == "album" else "🖼"
        date_short = rec.created_at[:10] if rec.created_at else ""
        label_body = rec.caption.strip() if rec.caption.strip() else (
            f"Альбом ({rec.count} фото)" if rec.kind == "album" else "Фото без подписи"
        )
        if len(label_body) > 26:
            label_body = label_body[:23].rstrip() + "..."
        title = f"{icon} {label_body} ({date_short})" if date_short else f"{icon} {label_body}"
        rows.append([InlineKeyboardButton(text=title, callback_data=f"pub:{rec.code}")])

    if total_pages > 1:
        nav: list[InlineKeyboardButton] = []
        if safe_page > 0:
            nav.append(InlineKeyboardButton(text="⬅️ Назад", callback_data=f"page:{safe_page - 1}"))
        nav.append(
            InlineKeyboardButton(text=f"{safe_page + 1}/{total_pages}", callback_data="noop")
        )
        if safe_page < total_pages - 1:
            nav.append(InlineKeyboardButton(text="Вперёд ➡️", callback_data=f"page:{safe_page + 1}"))
        rows.append(nav)

    return InlineKeyboardMarkup(inline_keyboard=rows)


def publication_manage_keyboard(
    code: str, deep_link: str, caption: str = ""
) -> InlineKeyboardMarkup:
    """Кнопки управления отдельной публикацией."""
    share_url = build_share_url(deep_link, caption)
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="👁 Открыть фотографию", callback_data=f"view:{code}")],
            [
                InlineKeyboardButton(text="🔗 Ссылка повторно", callback_data=f"link:{code}"),
                InlineKeyboardButton(text="📤 Поделиться", url=share_url),
            ],
            [InlineKeyboardButton(text="🗑 Удалить публикацию", callback_data=f"del_ask:{code}")],
            [InlineKeyboardButton(text="⬅️ К списку публикаций", callback_data="page:0")],
        ]
    )


def delete_confirm_keyboard(code: str) -> InlineKeyboardMarkup:
    """Защита от случайного удаления публикации."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Да, удалить", callback_data=f"del_yes:{code}"),
                InlineKeyboardButton(text="↩️ Отмена", callback_data=f"pub:{code}"),
            ]
        ]
    )
