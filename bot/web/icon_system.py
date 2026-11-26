"""Единая система подключения SVG-иконок из папки `bot/web/icons/`.

Загружает все `.svg` файлы один раз при старте, собирает единый встроенный
SVG-спрайт (`<symbol id="ic-...">`) и кэширует его в памяти.
Благодаря этому:
- ни одна иконка не загружается повторно при переключении экранов;
- все иконки автоматически адаптируются под тёмную и светлую темы (`currentColor`);
- для замены любой иконки достаточно подменить `.svg` файл в `bot/web/icons/`.
"""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

ICONS_DIR = Path(__file__).resolve().parent / "icons"

_SVG_OPEN_RE = re.compile(r"<svg[^>]*>", re.IGNORECASE | re.DOTALL)
_SVG_CLOSE_RE = re.compile(r"</svg\s*>", re.IGNORECASE)
_VIEWBOX_RE = re.compile(r'viewBox="([^"]+)"', re.IGNORECASE)


@lru_cache(maxsize=1)
def build_svg_sprite() -> str:
    """Компилирует все SVG-файлы из `bot/web/icons/` в один скрытый `<svg>`-спрайт."""
    symbols: list[str] = []
    if not ICONS_DIR.exists():
        return ""

    for svg_file in sorted(ICONS_DIR.glob("*.svg")):
        raw = svg_file.read_text(encoding="utf-8").strip()
        vb_match = _VIEWBOX_RE.search(raw)
        view_box = vb_match.group(1) if vb_match else "0 0 24 24"
        inner = _SVG_OPEN_RE.sub("", raw, count=1)
        inner = _SVG_CLOSE_RE.sub("", inner).strip()
        icon_id = svg_file.stem
        symbols.append(
            f'<symbol id="ic-{icon_id}" viewBox="{view_box}" '
            f'fill="none" stroke="currentColor" stroke-width="1.75" '
            f'stroke-linecap="round" stroke-linejoin="round">{inner}</symbol>'
        )

    return (
        '<svg xmlns="http://www.w3.org/2000/svg" style="display:none" aria-hidden="true">'
        + "".join(symbols)
        + "</svg>"
    )


def icon_tag(name: str, css_class: str = "ic") -> str:
    """Возвращает HTML-тег использования иконки из единого спрайта."""
    return f'<svg class="{css_class}" aria-hidden="true"><use href="#ic-{name}"></use></svg>'
