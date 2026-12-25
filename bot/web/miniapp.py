"""Telegram Photo Mini App v4 — единая система SVG-иконок, поиск, тёмная/светлая тема.

Ни одного разношёрстного эмодзи в интерфейсе: все иконки подключены через единый
встроенный SVG-спрайт (`bot/web/icons/*.svg` + `bot/web/icon_system.py`) с
одинаковой толщиной линий (1.75px), геометрией и адаптацией под тёмную/светлую тему.
"""

from __future__ import annotations

import html

from bot.web.icon_system import build_svg_sprite, icon_tag


from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def _load_inline_editor_assets() -> tuple[str, str]:
    """Читает модули редактора из bot/web/editor/ один раз и встраивает их прямо в HTML для мгновенного запуска."""
    ed_dir = Path(__file__).resolve().parent / "editor"
    css_text = (ed_dir / "editor.css").read_text(encoding="utf-8") if (ed_dir / "editor.css").is_file() else ""
    js_parts = []
    for fname in ("editor_projects.js", "photo_editor.js", "video_editor.js", "editor_shell.js"):
        fp = ed_dir / fname
        if fp.is_file():
            js_parts.append(fp.read_text(encoding="utf-8"))
    return css_text, "\n;\n".join(js_parts)


def render_miniapp_html(initial_album_code: str = "", bot_username: str = "", miniapp_short_name: str = "") -> str:
    """Возвращает self-contained HTML/CSS/JS интерфейс Telegram Photo Mini App."""
    safe_code = html.escape(initial_album_code, quote=True)
    safe_bot = html.escape(bot_username.lstrip("@"), quote=True)
    safe_short = html.escape(miniapp_short_name.strip().strip("/"), quote=True)
    sprite = build_svg_sprite()
    editor_css_inline, editor_js_inline = _load_inline_editor_assets()

    ic_home = icon_tag("home")
    ic_plus = icon_tag("plus")
    ic_album = icon_tag("album")
    ic_profile = icon_tag("profile")
    ic_search = icon_tag("search")
    ic_settings = icon_tag("settings")
    ic_edit = icon_tag("edit")
    ic_close = icon_tag("close")
    ic_arrow_left = icon_tag("arrow-left")
    ic_arrow_right = icon_tag("arrow-right")
    ic_share = icon_tag("share")
    ic_download = icon_tag("download")
    ic_fullscreen = icon_tag("fullscreen")
    ic_upload = icon_tag("upload", "ic ic-lg")
    ic_empty = icon_tag("gallery", "ic ic-xl")
    ic_sun = icon_tag("sun")
    ic_moon = icon_tag("moon")
    ic_bell = icon_tag("bell")
    ic_menu = icon_tag("menu")
    ic_bookmark = icon_tag("bookmark")
    ic_grid = icon_tag("grid")
    ic_heart = icon_tag("heart")
    ic_repost = icon_tag("repost")
    ic_grid_xl = icon_tag("grid", "ic ic-xl")
    ic_heart_xl = icon_tag("heart", "ic ic-xl")
    ic_bookmark_xl = icon_tag("bookmark", "ic ic-xl")
    ic_repost_xl = icon_tag("repost", "ic ic-xl")
    ic_lock = icon_tag("lock", "ic ic-sm")
    ic_globe = icon_tag("globe", "ic ic-sm")
    ic_link = icon_tag("link", "ic ic-sm")
    ic_gallery = icon_tag("gallery")
    ic_gamepad = icon_tag("gamepad", "ic ic-sm")
    ic_move = icon_tag("move", "ic ic-sm")
    ic_hash = icon_tag("hash", "ic ic-sm")
    ic_eye_off = icon_tag("eye-off", "ic ic-sm")
    ic_flag = icon_tag("flag", "ic ic-sm")
    ic_user_plus = icon_tag("user-plus", "ic ic-sm")
    ic_chart = icon_tag("bar-chart", "ic ic-sm")

    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover" />
  <meta name="theme-color" content="#0b0b0d" />
  <title>FrankPhoto</title>
  <link rel="manifest" href="/manifest.json" />
  <meta name="mobile-web-app-capable" content="yes" />
  <meta name="apple-mobile-web-app-capable" content="yes" />
  <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent" />
  <script src="https://telegram.org/js/telegram-web-app.js"></script>
  <style>{editor_css_inline}</style>
  <style>
    :root {{
      --bg: #0b0b0d;
      --surface: #141418;
      --surface-2: #1d1d23;
      --border: rgba(255, 255, 255, 0.09);
      --border-strong: rgba(255, 255, 255, 0.22);
      --text: #f5f5f7;
      --muted: #8e909b;
      --accent: #ffffff;
      --accent-fg: #0b0b0d;
      --danger: #ff5a5f;
      --overlay: rgba(11, 11, 13, 0.88);
      --radius: 16px;
    }}

    [data-theme="light"] {{
      --bg: #f5f6f8;
      --surface: #ffffff;
      --surface-2: #eceef2;
      --border: rgba(15, 18, 25, 0.09);
      --border-strong: rgba(15, 18, 25, 0.20);
      --text: #111318;
      --muted: #646874;
      --accent: #111318;
      --accent-fg: #ffffff;
      --danger: #d9363e;
      --overlay: rgba(245, 246, 248, 0.90);
    }}

    * {{
      box-sizing: border-box;
      -webkit-tap-highlight-color: transparent;
    }}

    html, body {{
      margin: 0;
      padding: 0;
      min-height: 100%;
      background: var(--bg);
      color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, Helvetica, Arial, sans-serif;
      overscroll-behavior-y: contain;
      transition: background 0.18s ease, color 0.18s ease;
    }}

    body {{
      padding-bottom: calc(78px + env(safe-area-inset-bottom));
    }}

    /* Единый стиль SVG-иконок */
    .ic {{
      width: 18px;
      height: 18px;
      display: inline-block;
      vertical-align: middle;
      flex-shrink: 0;
    }}
    .ic-sm {{ width: 15px; height: 15px; }}
    .ic-lg {{ width: 26px; height: 26px; }}
    .ic-xl {{ width: 42px; height: 42px; opacity: 0.5; }}

    .header {{
      position: sticky;
      top: 0;
      z-index: 30;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      padding: max(12px, env(safe-area-inset-top)) 14px 12px;
      background: var(--overlay);
      backdrop-filter: blur(14px);
      border-bottom: 1px solid var(--border);
    }}

    .header-left {{
      display: flex;
      align-items: center;
      gap: 10px;
      min-width: 0;
    }}

    .icon-btn {{
      width: 34px;
      height: 34px;
      border-radius: 999px;
      border: 1px solid var(--border-strong);
      background: var(--surface);
      color: var(--text);
      display: inline-flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      padding: 0;
      flex-shrink: 0;
    }}

    .header-title {{
      margin: 0;
      font-size: 17px;
      font-weight: 600;
      letter-spacing: -0.01em;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }}

    .user-chip {{
      display: flex;
      align-items: center;
      gap: 8px;
      padding: 4px 10px 4px 4px;
      border-radius: 999px;
      background: var(--surface);
      border: 1px solid var(--border);
      font-size: 12.5px;
      color: var(--text);
      cursor: pointer;
      max-width: 155px;
    }}

    .avatar {{
      width: 26px;
      height: 26px;
      border-radius: 999px;
      background: var(--surface-2);
      color: var(--text);
      display: inline-flex;
      align-items: center;
      justify-content: center;
      font-size: 12px;
      font-weight: 600;
      overflow: hidden;
      flex-shrink: 0;
    }}

    .avatar img, .avatar video {{ width: 100%; height: 100%; object-fit: cover; display: block; border-radius: 50%; pointer-events: none; }}
    .user-chip span {{ overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}

    .container {{
      max-width: 780px;
      margin: 0 auto;
      padding: 12px 14px 24px;
    }}

    .view {{ display: none; }}
    .view.active {{ display: block; animation: fadeIn 0.14s cubic-bezier(0.22, 1, 0.36, 1); }}

    @keyframes fadeIn {{
      from {{ opacity: 0; }}
      to {{ opacity: 1; }}
    }}

    /* Поиск */
    .search-box {{
      position: relative;
      margin-bottom: 12px;
    }}

    .search-box .search-ic {{
      position: absolute;
      left: 12px;
      top: 50%;
      transform: translateY(-50%);
      color: var(--muted);
      pointer-events: none;
    }}

    .search-input {{
      width: 100%;
      border-radius: 12px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      padding: 10px 12px 10px 38px;
      font-size: 14px;
      outline: none;
    }}

    .search-input:focus {{
      border-color: var(--border-strong);
    }}

    /* Сетка карточек */
    .grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 12px;
    }}

    @media (min-width: 640px) {{
      .grid {{ grid-template-columns: repeat(3, minmax(0, 1fr)); }}
    }}

    .card {{
      position: relative;
      border-radius: var(--radius);
      background: var(--surface);
      border: 1px solid var(--border);
      overflow: hidden;
      cursor: pointer;
      transition: transform 0.14s ease, border-color 0.14s ease;
    }}

    .card:active {{ transform: scale(0.985); }}

    .card-cover {{
      position: relative;
      aspect-ratio: 4 / 5;
      background: var(--surface-2);
      overflow: hidden;
    }}

    .card-cover img {{
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
    }}

    .badge-count {{
      position: absolute;
      right: 8px;
      bottom: 8px;
      padding: 3px 8px;
      border-radius: 999px;
      background: rgba(11, 11, 13, 0.78);
      color: #fff;
      border: 1px solid rgba(255, 255, 255, 0.16);
      font-size: 11px;
      font-weight: 500;
    }}

    .card-delete-x {{
      position: absolute;
      top: 8px;
      right: 8px;
      z-index: 5;
      width: 28px;
      height: 28px;
      border-radius: 999px;
      border: 1px solid rgba(255, 255, 255, 0.28);
      background: rgba(15, 15, 18, 0.84);
      color: #fff;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      padding: 0;
    }}

    .card-body {{ padding: 10px 11px 11px; }}

    .card-title {{
      margin: 0;
      font-size: 13.5px;
      font-weight: 600;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }}

    .card-sub {{
      margin-top: 5px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 6px;
      font-size: 11.5px;
      color: var(--muted);
    }}

    .card-author {{
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }}

    .card-stats {{
      display: inline-flex;
      align-items: center;
      gap: 8px;
      flex-shrink: 0;
    }}

    .stat-pair {{
      display: inline-flex;
      align-items: center;
      gap: 3px;
    }}

    /* Страница альбома */
    .album-stage {{
      position: relative;
      background: #050506;
      border: 1px solid var(--border);
      border-radius: var(--radius);
      overflow: hidden;
      height: 62dvh;
      min-height: 300px;
    }}
    .carousel-track {{
      display: flex;
      flex-direction: column;
      width: 100%;
      height: 100%;
      overflow-y: auto;
      overflow-x: hidden;
      scroll-snap-type: y mandatory;
      scroll-behavior: auto;
      overscroll-behavior-y: contain;
      scrollbar-width: none;
      -webkit-overflow-scrolling: touch;
      touch-action: pan-y;
    }}
    .carousel-track::-webkit-scrollbar {{ display: none; }}
    .carousel-slide {{
      position: relative;
      flex: 0 0 100%;
      width: 100%;
      height: 100%;
      min-height: 100%;
      scroll-snap-align: start;
      scroll-snap-stop: always;
      display: flex;
      align-items: center;
      justify-content: center;
      background: #050506;
      overflow: hidden;
    }}
    .carousel-slide img {{
      max-width: 100%;
      max-height: 100%;
      width: 100%;
      height: 100%;
      object-fit: contain;
      display: block;
    }}
    .carousel-slide video {{
      max-width: 100%;
      max-height: 62dvh;
      width: 100%;
      background: #000;
      display: block;
    }}
    .lightbox .carousel-slide {{
      min-height: 100dvh;
      max-height: 100dvh;
      background: #000;
    }}
    .lightbox .carousel-slide img,
    .lightbox .carousel-slide video {{
      width: 100%;
      height: 100%;
      max-width: 100vw;
      max-height: 100dvh;
      object-fit: contain;
      background: #000;
    }}
    .video-sound-btn {{
      position: absolute;
      top: 12px;
      left: 12px;
      z-index: 8;
      width: 38px;
      height: 38px;
      border-radius: 50%;
      border: 1px solid rgba(255, 255, 255, 0.22);
      background: rgba(12, 12, 14, 0.74);
      color: #fff;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      backdrop-filter: blur(8px);
      transition: transform 0.14s ease, background 0.14s ease;
    }}
    .video-sound-btn:active {{ transform: scale(0.92); }}
    .fp-video-wrap {{
      position: relative;
      width: 100%;
      height: 100%;
      display: flex;
      align-items: center;
      justify-content: center;
      background: #000;
      overflow: hidden;
    }}
    .fp-video-wrap video {{
      width: 100%;
      height: 100%;
      max-height: 62dvh;
      object-fit: contain;
      display: block;
      background: #000;
    }}
    .lightbox .fp-video-wrap video {{
      max-height: 100dvh;
    }}
    .fp-video-center-btn {{
      position: absolute;
      left: 50%;
      top: 50%;
      transform: translate(-50%, -50%);
      width: 58px;
      height: 58px;
      border-radius: 50%;
      border: 1px solid rgba(255, 255, 255, 0.28);
      background: rgba(14, 14, 18, 0.72);
      color: #fff;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      backdrop-filter: blur(8px);
      z-index: 6;
      transition: opacity 0.18s ease, transform 0.14s ease;
    }}
    .fp-video-wrap.is-playing .fp-video-center-btn {{
      opacity: 0;
      pointer-events: none;
    }}
    .fp-video-bar {{
      position: absolute;
      left: 8px;
      right: 8px;
      bottom: 8px;
      z-index: 8;
      display: flex;
      align-items: center;
      gap: 8px;
      padding: 6px 10px;
      border-radius: 12px;
      background: rgba(12, 12, 16, 0.76);
      border: 1px solid rgba(255, 255, 255, 0.14);
      backdrop-filter: blur(10px);
      color: #fff;
    }}
    .fp-video-btn {{
      width: 30px;
      height: 30px;
      border-radius: 50%;
      border: none;
      background: transparent;
      color: #fff;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      padding: 0;
      flex-shrink: 0;
    }}
    .fp-video-btn:active {{ transform: scale(0.9); }}
    .fp-video-time {{
      font-size: 11.5px;
      font-variant-numeric: tabular-nums;
      color: rgba(255, 255, 255, 0.88);
      white-space: nowrap;
      flex-shrink: 0;
    }}
    .fp-video-seek {{
      flex: 1;
      min-width: 60px;
      height: 4px;
      accent-color: #ffffff;
      cursor: pointer;
    }}
    .fp-video-btn.no-audio {{
      opacity: 0.42;
    }}
    .fs-toggle-btn {{
      position: absolute;
      top: 10px;
      left: 10px;
      z-index: 15;
      width: 38px;
      height: 38px;
      border-radius: 999px;
      border: 1px solid rgba(255, 255, 255, 0.26);
      background: rgba(14, 14, 18, 0.78);
      color: #fff;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      backdrop-filter: blur(8px);
      padding: 0;
    }}
    .fs-toggle-btn:active {{ transform: scale(0.92); }}
    .lightbox .fs-toggle-btn {{
      position: fixed;
      top: calc(14px + env(safe-area-inset-top) + var(--tg-content-safe-area-inset-top, 0px));
      right: 16px;
      left: auto;
      z-index: 230;
    }}
    .lightbox-counter {{
      top: calc(16px + env(safe-area-inset-top) + var(--tg-content-safe-area-inset-top, 0px)) !important;
    }}
    .fp-video-bar {{
      touch-action: pan-x;
    }}
    .swipe-hint-pill {{
      position: absolute;
      left: 50%;
      top: 10px;
      transform: translateX(-50%);
      z-index: 9;
      padding: 3px 10px;
      border-radius: 999px;
      background: rgba(11, 11, 14, 0.65);
      border: 1px solid rgba(255, 255, 255, 0.16);
      color: rgba(255, 255, 255, 0.85);
      font-size: 11px;
      pointer-events: none;
      opacity: 0;
      transition: opacity 0.2s ease;
    }}
    .swipe-hint-pill.show {{ opacity: 1; }}
    .card-cover video.card-video-thumb {{
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
      background: #0d0d10;
      pointer-events: none;
    }}
    .video-play-badge {{
      position: absolute;
      left: 8px;
      bottom: 8px;
      z-index: 4;
      width: 28px;
      height: 28px;
      border-radius: 50%;
      background: rgba(11, 11, 14, 0.72);
      border: 1px solid rgba(255, 255, 255, 0.22);
      color: #fff;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      backdrop-filter: blur(6px);
      pointer-events: none;
    }}
    .thumb-btn {{ position: relative; }}
    .thumb-btn video.thumb-video-preview {{
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
      pointer-events: none;
    }}
    .thumb-play-dot {{
      position: absolute;
      right: 4px;
      bottom: 4px;
      width: 18px;
      height: 18px;
      border-radius: 50%;
      background: rgba(11, 11, 14, 0.76);
      color: #fff;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      pointer-events: none;
    }}
    .upload-play-btn {{
      position: absolute;
      left: 50%;
      top: 50%;
      transform: translate(-50%, -50%);
      width: 40px;
      height: 40px;
      border-radius: 50%;
      border: 1px solid rgba(255, 255, 255, 0.35);
      background: rgba(11, 11, 14, 0.76);
      color: #fff;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      backdrop-filter: blur(6px);
      z-index: 3;
    }}
    .upload-thumb-err {{
      position: absolute;
      inset: 0;
      background: rgba(12, 12, 16, 0.84);
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 6px;
      padding: 8px;
      text-align: center;
      font-size: 11px;
      color: #f87171;
      z-index: 4;
    }}
    .upload-thumb-retry {{
      border: 1px solid rgba(255,255,255,0.22);
      background: rgba(255,255,255,0.12);
      color: #fff;
      border-radius: 8px;
      padding: 4px 8px;
      font-size: 11px;
      cursor: pointer;
    }}
    .upload-thumb-status {{
      position: absolute;
      left: 6px;
      bottom: 6px;
      padding: 2px 7px;
      border-radius: 999px;
      background: rgba(11, 11, 14, 0.76);
      color: #e4e4e7;
      font-size: 10.5px;
      z-index: 3;
    }}
    .card-stats {{
      display: inline-flex;
      align-items: center;
      gap: 7px;
      flex-wrap: wrap;
    }}
    .album-stats-inline {{
      display: inline-flex;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
      font-size: 12.5px;
      color: var(--muted);
    }}
    .dots-bar {{
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 6px;
      padding: 8px 0 2px;
    }}
    .dot {{
      width: 7px;
      height: 7px;
      border-radius: 999px;
      background: var(--border-strong);
      opacity: 0.55;
      transform: scaleX(1);
      transition: transform 0.18s cubic-bezier(0.22, 1, 0.36, 1), opacity 0.18s ease;
      cursor: pointer;
    }}
    .dot.active {{
      opacity: 1;
      background: var(--accent);
      transform: scaleX(2.1);
    }}
    .upload-video-preview {{
      width: 100%;
      aspect-ratio: 1 / 1;
      object-fit: cover;
      display: block;
      background: #000;
    }}

    .album-stage img {{
      width: auto;
      height: auto;
      max-width: 100%;
      max-height: 100%;
      object-fit: contain;
      object-position: center;
      display: block;
      cursor: zoom-in;
    }}

    .stage-counter {{
      position: absolute;
      top: 10px;
      right: 10px;
      padding: 4px 10px;
      border-radius: 999px;
      background: rgba(11, 11, 13, 0.78);
      color: #fff;
      border: 1px solid rgba(255, 255, 255, 0.22);
      font-size: 12px;
      font-variant-numeric: tabular-nums;
    }}

    .stage-nav {{
      position: absolute;
      top: 50%;
      transform: translateY(-50%);
      width: 38px;
      height: 38px;
      border-radius: 999px;
      border: 1px solid rgba(255, 255, 255, 0.26);
      background: rgba(20, 20, 24, 0.78);
      color: #fff;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      padding: 0;
    }}

    .stage-prev {{ left: 10px; }}
    .stage-next {{ right: 10px; }}

    .thumbs-row {{
      display: flex;
      gap: 8px;
      overflow-x: auto;
      padding: 10px 2px 4px;
      scrollbar-width: none;
    }}
    .thumbs-row::-webkit-scrollbar {{ display: none; }}

    .thumb-wrap {{ position: relative; flex: 0 0 auto; }}

    .thumb-btn {{
      width: 58px;
      height: 58px;
      border-radius: 10px;
      overflow: hidden;
      border: 2px solid transparent;
      padding: 0;
      background: var(--surface);
      opacity: 0.58;
      cursor: pointer;
    }}

    .thumb-btn.active {{ opacity: 1; border-color: var(--accent); }}
    .thumb-btn img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}

    .thumb-del-x {{
      position: absolute;
      top: -5px;
      right: -5px;
      width: 22px;
      height: 22px;
      border-radius: 999px;
      border: 1px solid rgba(255, 255, 255, 0.3);
      background: #1b1b20;
      color: #fff;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      padding: 0;
    }}

    .album-info, .comments-box, .panel {{
      margin-top: 12px;
      padding: 14px;
      border-radius: var(--radius);
      background: var(--surface);
      border: 1px solid var(--border);
    }}

    .panel {{
      margin-top: 0;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }}

    .album-info-head {{
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 10px;
    }}

    .album-name {{ margin: 0; font-size: 18px; font-weight: 600; }}
    .album-desc {{ margin: 8px 0 0; font-size: 14px; color: var(--muted); line-height: 1.45; white-space: pre-wrap; }}

    .album-author-row {{
      margin-top: 10px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      font-size: 12.5px;
      color: var(--muted);
    }}

    .actions-row {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 12px;
    }}

    .btn {{
      appearance: none;
      border: 1px solid var(--border-strong);
      background: var(--surface-2);
      color: var(--text);
      border-radius: 999px;
      padding: 8px 14px;
      font-size: 13px;
      font-weight: 500;
      cursor: pointer;
      text-decoration: none;
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }}

    .btn.primary {{
      background: var(--accent);
      color: var(--accent-fg);
      border-color: var(--accent);
    }}

    .btn.danger {{
      border-color: rgba(255, 90, 95, 0.45);
      color: var(--danger);
    }}

    /* Реакции (единый стиль SVG-иконок) */
    .reactions-bar {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 12px;
    }}

    .react-pill {{
      border: 1px solid var(--border);
      background: var(--surface-2);
      color: var(--text);
      border-radius: 999px;
      padding: 6px 11px;
      font-size: 13px;
      display: inline-flex;
      align-items: center;
      gap: 5px;
      cursor: pointer;
      font-variant-numeric: tabular-nums;
      transition: border-color 0.15s ease, background 0.15s ease;
    }}

    .react-pill.active {{
      border-color: var(--accent);
      background: var(--accent);
      color: var(--accent-fg);
    }}

    /* Комментарии */
    .comments-title {{
      margin: 0 0 10px;
      font-size: 15px;
      font-weight: 600;
      display: flex;
      align-items: center;
      gap: 7px;
    }}

    .comment-form {{ display: flex; flex-direction: column; gap: 8px; margin-bottom: 12px; }}
    .comment-mode-trigger {{ display:flex; align-items:center; gap:8px; width:max-content; max-width:100%; padding:7px 11px; border:1px solid var(--border); border-radius:999px; background:var(--surface-2); color:var(--text); font-size:12px; cursor:pointer; }}
    .comment-mode-trigger .mode-sub {{ color:var(--muted); }}
    .comment-mode-overlay {{ position:fixed; inset:0; z-index:10000; display:none; align-items:flex-end; background:rgba(0,0,0,.62); backdrop-filter:blur(5px); isolation:isolate; }}
    .comment-mode-overlay.open {{ z-index:10000; }}
    .comment-mode-trigger-avatar {{ width:24px; height:24px; min-width:24px; border-radius:50%; overflow:hidden; display:grid; place-items:center; background:var(--bg); font-size:12px; }}
    .comment-mode-trigger-avatar img,.comment-mode-account-avatar img {{ width:100%; height:100%; object-fit:cover; border-radius:50%; }}
    .comment-mode-account-avatar {{ width:42px; height:42px; min-width:42px; border-radius:50%; overflow:hidden; display:grid; place-items:center; background:var(--bg); font-size:18px; }}
    .comment-mode-overlay.open {{ display:flex; }}
    .comment-mode-sheet {{ width:100%; padding:10px 18px calc(22px + env(safe-area-inset-bottom)); border:1px solid var(--border-strong); border-bottom:0; border-radius:24px 24px 0 0; background:var(--surface); box-shadow:0 -16px 50px rgba(0,0,0,.35); }}
    .comment-mode-handle {{ width:42px; height:4px; border-radius:99px; background:var(--muted); opacity:.65; margin:0 auto 18px; }}
    .comment-mode-title {{ font-size:17px; font-weight:700; margin-bottom:4px; }}
    .comment-mode-desc {{ color:var(--muted); font-size:12.5px; margin-bottom:16px; }}
    .comment-mode-option {{ display:flex; align-items:center; gap:12px; width:100%; padding:13px 12px; margin:8px 0; border:1px solid var(--border); border-radius:17px; background:var(--surface-2); color:var(--text); text-align:left; cursor:pointer; }}
    .comment-mode-option.selected {{ border-color:var(--accent); box-shadow:inset 0 0 0 1px var(--accent); }}
    .comment-mode-icon {{ width:42px; height:42px; border-radius:50%; display:grid; place-items:center; flex-shrink:0; background:var(--bg); font-size:20px; }}
    .comment-mode-copy {{ flex:1; min-width:0; }}
    .comment-mode-copy strong {{ display:block; font-size:14px; }}
    .comment-mode-copy small {{ display:block; color:var(--muted); font-size:11.5px; line-height:1.35; margin-top:3px; }}
    .comment-mode-check {{ width:22px; height:22px; border-radius:50%; border:2px solid var(--muted); display:grid; place-items:center; font-size:13px; }}
    .comment-mode-option.selected .comment-mode-check {{ background:var(--accent); color:var(--accent-fg); border-color:var(--accent); }}
    .comment-mode-done {{ width:100%; margin-top:12px; }}

    .reply-banner {{
      display: none;
      align-items: center;
      justify-content: space-between;
      padding: 6px 10px;
      border-radius: 10px;
      background: var(--surface-2);
      font-size: 12px;
      color: var(--muted);
    }}
    .reply-banner.open {{ display: flex; }}

    .comment-input-row {{ display:flex; align-items:center; gap:7px; }}
    .comment-tool-btn {{ width:40px; min-width:40px; height:40px; border:1px solid var(--border); border-radius:50%; background:var(--surface-2); color:var(--text); display:grid; place-items:center; cursor:pointer; }}
    .comment-tool-btn.active {{ background:var(--accent); color:var(--accent-fg); border-color:var(--accent); }}
    .comment-input-row .input {{ min-width:0; flex:1; }}
    .comment-picker {{ display:none; border:1px solid var(--border); border-radius:16px; background:var(--surface); padding:12px; box-shadow:0 12px 32px rgba(0,0,0,.24); }}
    .comment-picker.open {{ display:block; }}
    #commentEmojiPanel[hidden],#commentStickerPanel[hidden],#commentGifPanel[hidden] {{ display:none !important; }}
    .comment-picker-tabs {{ display:flex; gap:6px; margin-bottom:10px; }}
    .comment-picker-tab {{ border:1px solid var(--border); background:var(--surface-2); color:var(--text); border-radius:999px; padding:7px 12px; font-size:12px; }}
    .comment-picker-tab.active {{ background:var(--accent); color:var(--accent-fg); border-color:var(--accent); }}
    .comment-emoji-grid {{ display:grid; grid-template-columns:repeat(8,minmax(0,1fr)); gap:5px; max-height:190px; overflow:auto; }}
    .comment-emoji {{ border:0; background:transparent; font-size:23px; padding:5px 0; border-radius:8px; }}
    .comment-picker-empty {{ color:var(--muted); font-size:12px; padding:12px 4px; }}
    .comment-attach-menu {{ display:none; grid-template-columns:repeat(4,minmax(0,1fr)); gap:8px; border:1px solid var(--border); border-radius:16px; background:var(--surface); padding:10px; }}
    .comment-attach-menu.open {{ display:grid; }}
    .comment-attach-choice {{ border:0; border-radius:12px; padding:11px 5px; background:var(--surface-2); color:var(--text); display:flex; flex-direction:column; align-items:center; gap:5px; font-size:11px; }}
    .comment-attach-choice svg {{ width:22px; height:22px; }}
    .comment-pending-files {{ display:none; flex-wrap:wrap; gap:6px; }}
    .comment-pending-files:not(:empty) {{ display:flex; }}
    .comment-pending-chip {{ font-size:11px; padding:5px 9px; border-radius:999px; background:var(--surface-2); color:var(--text); }}
    .comment-media-attachment {{ display:block; max-width:100%; width:auto; max-height:320px; margin-top:8px; border-radius:12px; background:#000; }}
    img.comment-media-attachment {{ object-fit:contain; }}

    .input, .textarea {{
      width: 100%;
      border-radius: 12px;
      border: 1px solid var(--border-strong);
      background: var(--bg);
      color: var(--text);
      padding: 10px 12px;
      font-size: 14px;
      font-family: inherit;
      outline: none;
    }}

    .textarea {{ min-height: 76px; resize: vertical; box-sizing: border-box; }}
    .textarea.auto-grow {{ overflow-y: hidden; resize: none; max-height: none; line-height: 1.45; }}

    .comment-item {{
      display: flex;
      gap: 10px;
      padding: 10px 0;
      border-top: 1px solid var(--border);
    }}

    .comment-body {{ flex: 1; min-width: 0; }}
    .comment-meta {{ display: flex; align-items: center; justify-content: space-between; gap: 8px; font-size: 12.5px; }}
    .comment-author {{ font-weight: 600; color: var(--text); }}
    .comment-reply-quote {{ margin-top: 3px; font-size: 11.5px; color: var(--muted); }}
    .comment-text {{ margin-top: 4px; font-size: 13.5px; line-height: 1.4; word-break: break-word; }}
    .comment-actions {{ margin-top: 5px; display: flex; gap: 12px; font-size: 12px; }}

    .link-btn {{
      background: none;
      border: none;
      color: var(--muted);
      padding: 0;
      font-size: 12px;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 4px;
    }}

    /* Загрузка */
    .field-label {{ font-size: 12.5px; color: var(--muted); margin-bottom: 5px; display: block; }}

    .upload-drop {{
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 8px;
      padding: 24px 14px;
      border-radius: 14px;
      border: 1.5px dashed var(--border-strong);
      background: var(--bg);
      cursor: pointer;
      text-align: center;
    }}

    .upload-list {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 10px;
    }}

    .upload-item {{
      position: relative;
      border-radius: 12px;
      overflow: hidden;
      border: 1px solid var(--border);
      background: var(--bg);
    }}

    .upload-item img {{ width: 100%; aspect-ratio: 1 / 1; object-fit: cover; display: block; }}

    .upload-item-bar {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 6px;
      gap: 4px;
      background: var(--surface-2);
    }}

    .mini-btn {{
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      border-radius: 8px;
      padding: 4px 7px;
      font-size: 11px;
      display: inline-flex;
      align-items: center;
      gap: 4px;
      cursor: pointer;
    }}

    .mini-btn.active {{
      background: var(--accent);
      color: var(--accent-fg);
      border-color: var(--accent);
    }}

    /* Нижняя навигация */
    .tabbar {{
      position: fixed;
      left: 0;
      right: 0;
      bottom: 0;
      z-index: 40;
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      padding: 8px 8px calc(8px + env(safe-area-inset-bottom));
      background: var(--overlay);
      backdrop-filter: blur(14px);
      border-top: 1px solid var(--border);
    }}

    .tab-btn {{
      background: none;
      border: none;
      color: var(--muted);
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 4px;
      font-size: 11px;
      padding: 2px 0;
      cursor: pointer;
    }}

    .tab-btn.active {{ color: var(--text); font-weight: 600; }}

    /* Настройки в профиле */
    .setting-row {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 10px 0;
      border-top: 1px solid var(--border);
    }}

    /* Модалки и Lightbox */
    .modal-backdrop {{
      position: fixed;
      inset: 0;
      z-index: 100;
      background: rgba(0, 0, 0, 0.72);
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 16px;
      opacity: 0;
      pointer-events: none;
      visibility: hidden;
      transition: opacity 0.16s cubic-bezier(0.22, 1, 0.36, 1), visibility 0.16s ease;
    }}
    .modal-backdrop.open {{
      opacity: 1;
      pointer-events: auto;
      visibility: visible;
    }}

    .modal-card {{
      width: 100%;
      max-width: 400px;
      border-radius: 18px;
      background: var(--surface);
      border: 1px solid var(--border-strong);
      padding: 18px;
      display: flex;
      flex-direction: column;
      gap: 12px;
      transform: scale(0.96) translateY(6px);
      transition: transform 0.18s cubic-bezier(0.22, 1, 0.36, 1);
    }}
    .modal-backdrop.open .modal-card {{
      transform: scale(1) translateY(0);
    }}

    body.lightbox-open {{
      overflow: hidden !important;
      touch-action: none;
    }}
    .lightbox {{
      position: fixed;
      inset: 0;
      width: 100vw;
      height: 100dvh;
      z-index: 200;
      background: #000000;
      display: none;
      align-items: center;
      justify-content: center;
      overflow: hidden;
      padding: env(safe-area-inset-top) env(safe-area-inset-right) env(safe-area-inset-bottom) env(safe-area-inset-left);
    }}
    .lightbox.open {{ display: flex; }}
    .lightbox img {{
      width: 100%;
      height: 100%;
      max-width: 100vw;
      max-height: 100dvh;
      object-fit: contain;
      display: block;
      user-select: none;
    }}
    @media (orientation: landscape) {{
      .lightbox {{
        padding: 0 env(safe-area-inset-right) 0 env(safe-area-inset-left);
      }}
      .lightbox-counter {{
        top: max(10px, env(safe-area-inset-top));
        left: max(14px, env(safe-area-inset-left));
      }}
      #lightboxClose {{
        top: max(10px, env(safe-area-inset-top)) !important;
        right: max(14px, env(safe-area-inset-right)) !important;
      }}
    }}
    .lightbox-counter {{
      position: fixed;
      top: max(18px, env(safe-area-inset-top));
      left: 16px;
      z-index: 130;
      padding: 5px 12px;
      border-radius: 999px;
      background: rgba(15, 15, 18, 0.82);
      color: #fff;
      border: 1px solid rgba(255, 255, 255, 0.25);
      font-size: 13px;
      font-variant-numeric: tabular-nums;
    }}
    .comment-reactions {{
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      margin-top: 6px;
    }}
    .comment-react-pill {{
      border: 1px solid var(--border);
      background: var(--surface-2);
      color: var(--muted);
      border-radius: 999px;
      padding: 3px 8px;
      font-size: 11.5px;
      display: inline-flex;
      align-items: center;
      gap: 4px;
      cursor: pointer;
      font-variant-numeric: tabular-nums;
    }}
    .comment-react-pill.active {{
      border-color: var(--accent);
      background: var(--accent);
      color: var(--accent-fg);
    }}

    .toast {{
      position: fixed;
      bottom: 84px;
      left: 50%;
      transform: translateX(-50%) translateY(10px);
      background: var(--accent);
      color: var(--accent-fg);
      padding: 8px 16px;
      border-radius: 999px;
      font-size: 13px;
      font-weight: 500;
      opacity: 0;
      pointer-events: none;
      transition: opacity 0.2s ease, transform 0.2s ease;
      z-index: 150;
    }}
    .toast.show {{ opacity: 1; transform: translateX(-50%) translateY(0); }}
    .header-right {{ display: flex; align-items: center; gap: 8px; }}
    .bell-wrap {{ position: relative; }}
    .bell-badge {{
      position: absolute;
      top: -3px;
      right: -3px;
      min-width: 17px;
      height: 17px;
      padding: 0 4px;
      border-radius: 999px;
      background: var(--danger);
      color: #fff;
      font-size: 10px;
      font-weight: 700;
      display: none;
      align-items: center;
      justify-content: center;
    }}
    .bell-badge.show {{ display: inline-flex; }}
    .toggle-row {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      padding: 8px 10px;
      border-radius: 12px;
      border: 1px solid var(--border);
      background: var(--bg);
      font-size: 13.5px;
    }}
    .seg-row {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 8px;
    }}
    .seg-btn {{
      border: 1px solid var(--border-strong);
      background: var(--bg);
      color: var(--muted);
      border-radius: 12px;
      padding: 9px 10px;
      font-size: 13px;
      font-weight: 500;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 6px;
      cursor: pointer;
    }}
    .seg-btn.active {{
      background: var(--accent);
      color: var(--accent-fg);
      border-color: var(--accent);
    }}
    .protected-img {{
      -webkit-touch-callout: none !important;
      -webkit-user-select: none !important;
      user-select: none !important;
      pointer-events: none !important;
    }}
    .stage-shield {{
      position: absolute;
      inset: 0;
      z-index: 4;
      background: transparent;
      display: none;
      cursor: zoom-in;
    }}
    .stage-shield.active {{
      display: block;
    }}
    .rich-link {{
      color: #5ea8ff;
      text-decoration: underline;
      word-break: break-all;
    }}
    .edit-photos-grid {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 8px;
      margin-top: 6px;
    }}
    .edit-photo-tile {{
      position: relative;
      border-radius: 10px;
      overflow: hidden;
      aspect-ratio: 1 / 1;
      background: var(--bg);
      border: 1px solid var(--border);
    }}
    .stage-video {{
      max-width: 100%;
      max-height: 100%;
      width: 100%;
      background: #000;
      display: none;
    }}
    .audio-list {{
      display: flex;
      flex-direction: column;
      gap: 8px;
      margin-top: 10px;
    }}
    .audio-card {{
      padding: 10px 12px;
      border-radius: 12px;
      background: var(--surface);
      border: 1px solid var(--border);
      display: flex;
      flex-direction: column;
      gap: 6px;
    }}
    .audio-card-head {{
      display: flex;
      align-items: center;
      gap: 8px;
      font-size: 13px;
      font-weight: 500;
    }}
    .audio-card audio {{
      width: 100%;
      height: 36px;
    }}
    .media-placeholder {{
      width: 100%;
      height: 100%;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 6px;
      background: var(--surface-2);
      color: var(--muted);
      font-size: 12px;
      padding: 8px;
      text-align: center;
    }}
    .edit-photo-tile img {{
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
    }}
    .notif-item {{
      padding: 10px 0;
      border-top: 1px solid var(--border);
      cursor: pointer;
    }}
    .notif-item.unread {{ font-weight: 600; }}
    .notif-date {{ font-size: 11px; color: var(--muted); margin-top: 3px; }}
    .badge-vis {{
      position: absolute;
      left: 8px;
      top: 8px;
      padding: 3px 7px;
      border-radius: 999px;
      background: rgba(11, 11, 13, 0.78);
      color: #fff;
      font-size: 11px;
      display: inline-flex;
      align-items: center;
      gap: 4px;
    }}

    .empty {{
      text-align: center;
      padding: 44px 16px;
      color: var(--muted);
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 10px;
    }}

    /* === v17: 3-mode UX (Галерея / Вертикальная Лента TikTok / Альбомы) === */
    .sort-bar {{
      display: flex;
      gap: 6px;
      margin-bottom: 12px;
      overflow-x: auto;
      scrollbar-width: none;
    }}
    .sort-bar::-webkit-scrollbar {{ display: none; }}
    .sort-chip {{
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--muted);
      border-radius: 999px;
      padding: 6px 12px;
      font-size: 12.5px;
      font-weight: 500;
      cursor: pointer;
      white-space: nowrap;
      transition: background 0.15s ease, color 0.15s ease, border-color 0.15s ease;
    }}
    .sort-chip.active {{
      background: var(--accent);
      color: var(--accent-fg);
      border-color: var(--accent);
    }}
    .gallery-grid {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 6px;
    }}
    @media (min-width: 680px) {{
      .gallery-grid {{
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 10px;
      }}
    }}
    @media (min-width: 1024px) {{
      .gallery-grid {{
        grid-template-columns: repeat(5, minmax(0, 1fr));
      }}
    }}
    .gallery-tile {{
      position: relative;
      aspect-ratio: 1 / 1;
      border-radius: 10px;
      overflow: hidden;
      background: var(--surface-2);
      border: 1px solid var(--border);
      cursor: pointer;
    }}
    .gallery-tile img {{
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
      transition: transform 0.2s ease;
    }}
    .gallery-tile:active img {{ transform: scale(0.97); }}
    .gallery-tile-game {{
      position: absolute;
      left: 6px;
      bottom: 6px;
      max-width: calc(100% - 12px);
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
      font-size: 10.5px;
      font-weight: 500;
      padding: 2px 6px;
      border-radius: 6px;
      background: rgba(11, 11, 13, 0.72);
      color: #fff;
    }}
    .card-game-tag {{
      display: inline-flex;
      align-items: center;
      gap: 4px;
      font-size: 11px;
      color: var(--muted);
      background: var(--surface-2);
      border: 1px solid var(--border);
      border-radius: 999px;
      padding: 2px 8px;
      margin-bottom: 5px;
      max-width: 100%;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }}
    @keyframes fadeIn {{
      from {{ opacity: 0; }}
      to {{ opacity: 1; }}
    }}

    /* Поиск */
    .search-box {{
      position: relative;
      margin-bottom: 12px;
    }}

    .search-box .search-ic {{
      position: absolute;
      left: 12px;
      top: 50%;
      transform: translateY(-50%);
      color: var(--muted);
      pointer-events: none;
    }}

    .search-input {{
      width: 100%;
      border-radius: 12px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      padding: 10px 12px 10px 38px;
      font-size: 14px;
      outline: none;
    }}

    .search-input:focus {{
      border-color: var(--border-strong);
    }}

    /* Сетка карточек */
    .grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 12px;
    }}

    @media (min-width: 640px) {{
      .grid {{ grid-template-columns: repeat(3, minmax(0, 1fr)); }}
    }}

    .card {{
      position: relative;
      border-radius: var(--radius);
      background: var(--surface);
      border: 1px solid var(--border);
      overflow: hidden;
      cursor: pointer;
      transition: transform 0.14s ease, border-color 0.14s ease;
    }}

    .card:active {{ transform: scale(0.985); }}

    .card-cover {{
      position: relative;
      aspect-ratio: 4 / 5;
      background: var(--surface-2);
      overflow: hidden;
    }}

    .card-cover img {{
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
    }}

    .badge-count {{
      position: absolute;
      right: 8px;
      bottom: 8px;
      padding: 3px 8px;
      border-radius: 999px;
      background: rgba(11, 11, 13, 0.78);
      color: #fff;
      border: 1px solid rgba(255, 255, 255, 0.16);
      font-size: 11px;
      font-weight: 500;
    }}

    .card-delete-x {{
      position: absolute;
      top: 8px;
      right: 8px;
      z-index: 5;
      width: 28px;
      height: 28px;
      border-radius: 999px;
      border: 1px solid rgba(255, 255, 255, 0.28);
      background: rgba(15, 15, 18, 0.84);
      color: #fff;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      padding: 0;
    }}

    .card-body {{ padding: 10px 11px 11px; }}

    .card-title {{
      margin: 0;
      font-size: 13.5px;
      font-weight: 600;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }}

    .card-sub {{
      margin-top: 5px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 6px;
      font-size: 11.5px;
      color: var(--muted);
    }}

    .card-author {{
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }}

    .card-stats {{
      display: inline-flex;
      align-items: center;
      gap: 8px;
      flex-shrink: 0;
    }}

    .stat-pair {{
      display: inline-flex;
      align-items: center;
      gap: 3px;
    }}

    /* Страница альбома */
    .album-stage {{
      position: relative;
      background: #050506;
      border: 1px solid var(--border);
      border-radius: var(--radius);
      overflow: hidden;
      height: 62dvh;
      min-height: 300px;
    }}
    .carousel-track {{
      display: flex;
      flex-direction: column;
      width: 100%;
      height: 100%;
      overflow-y: auto;
      overflow-x: hidden;
      scroll-snap-type: y mandatory;
      scroll-behavior: auto;
      overscroll-behavior-y: contain;
      scrollbar-width: none;
      -webkit-overflow-scrolling: touch;
      touch-action: pan-y;
    }}
    .carousel-track::-webkit-scrollbar {{ display: none; }}
    .carousel-slide {{
      position: relative;
      flex: 0 0 100%;
      width: 100%;
      height: 100%;
      min-height: 100%;
      scroll-snap-align: start;
      scroll-snap-stop: always;
      display: flex;
      align-items: center;
      justify-content: center;
      background: #050506;
      overflow: hidden;
    }}
    .carousel-slide img {{
      max-width: 100%;
      max-height: 100%;
      width: 100%;
      height: 100%;
      object-fit: contain;
      display: block;
    }}
    .carousel-slide video {{
      max-width: 100%;
      max-height: 62dvh;
      width: 100%;
      background: #000;
      display: block;
    }}
    .lightbox .carousel-slide {{
      min-height: 100dvh;
      max-height: 100dvh;
      background: #000;
    }}
    .lightbox .carousel-slide img,
    .lightbox .carousel-slide video {{
      width: 100%;
      height: 100%;
      max-width: 100vw;
      max-height: 100dvh;
      object-fit: contain;
      background: #000;
    }}
    .video-sound-btn {{
      position: absolute;
      top: 12px;
      left: 12px;
      z-index: 8;
      width: 38px;
      height: 38px;
      border-radius: 50%;
      border: 1px solid rgba(255, 255, 255, 0.22);
      background: rgba(12, 12, 14, 0.74);
      color: #fff;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      backdrop-filter: blur(8px);
      transition: transform 0.14s ease, background 0.14s ease;
    }}
    .video-sound-btn:active {{ transform: scale(0.92); }}
    .card-cover video.card-video-thumb {{
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
      background: #0d0d10;
      pointer-events: none;
    }}
    .video-play-badge {{
      position: absolute;
      left: 8px;
      bottom: 8px;
      z-index: 4;
      width: 28px;
      height: 28px;
      border-radius: 50%;
      background: rgba(11, 11, 14, 0.72);
      border: 1px solid rgba(255, 255, 255, 0.22);
      color: #fff;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      backdrop-filter: blur(6px);
      pointer-events: none;
    }}
    .thumb-btn {{ position: relative; }}
    .thumb-btn video.thumb-video-preview {{
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
      pointer-events: none;
    }}
    .thumb-play-dot {{
      position: absolute;
      right: 4px;
      bottom: 4px;
      width: 18px;
      height: 18px;
      border-radius: 50%;
      background: rgba(11, 11, 14, 0.76);
      color: #fff;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      pointer-events: none;
    }}
    .upload-play-btn {{
      position: absolute;
      left: 50%;
      top: 50%;
      transform: translate(-50%, -50%);
      width: 40px;
      height: 40px;
      border-radius: 50%;
      border: 1px solid rgba(255, 255, 255, 0.35);
      background: rgba(11, 11, 14, 0.76);
      color: #fff;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      backdrop-filter: blur(6px);
      z-index: 3;
    }}
    .upload-thumb-err {{
      position: absolute;
      inset: 0;
      background: rgba(12, 12, 16, 0.84);
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 6px;
      padding: 8px;
      text-align: center;
      font-size: 11px;
      color: #f87171;
      z-index: 4;
    }}
    .upload-thumb-retry {{
      border: 1px solid rgba(255,255,255,0.22);
      background: rgba(255,255,255,0.12);
      color: #fff;
      border-radius: 8px;
      padding: 4px 8px;
      font-size: 11px;
      cursor: pointer;
    }}
    .upload-thumb-status {{
      position: absolute;
      left: 6px;
      bottom: 6px;
      padding: 2px 7px;
      border-radius: 999px;
      background: rgba(11, 11, 14, 0.76);
      color: #e4e4e7;
      font-size: 10.5px;
      z-index: 3;
    }}
    .card-stats {{
      display: inline-flex;
      align-items: center;
      gap: 7px;
      flex-wrap: wrap;
    }}
    .album-stats-inline {{
      display: inline-flex;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
      font-size: 12.5px;
      color: var(--muted);
    }}
    .dots-bar {{
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 6px;
      padding: 8px 0 2px;
    }}
    .dot {{
      width: 7px;
      height: 7px;
      border-radius: 999px;
      background: var(--border-strong);
      opacity: 0.55;
      transform: scaleX(1);
      transition: transform 0.18s cubic-bezier(0.22, 1, 0.36, 1), opacity 0.18s ease;
      cursor: pointer;
    }}
    .dot.active {{
      opacity: 1;
      background: var(--accent);
      transform: scaleX(2.1);
    }}
    .upload-video-preview {{
      width: 100%;
      aspect-ratio: 1 / 1;
      object-fit: cover;
      display: block;
      background: #000;
    }}

    .album-stage img {{
      width: auto;
      height: auto;
      max-width: 100%;
      max-height: 100%;
      object-fit: contain;
      object-position: center;
      display: block;
      cursor: zoom-in;
    }}

    .stage-counter {{
      position: absolute;
      top: 10px;
      right: 10px;
      padding: 4px 10px;
      border-radius: 999px;
      background: rgba(11, 11, 13, 0.78);
      color: #fff;
      border: 1px solid rgba(255, 255, 255, 0.22);
      font-size: 12px;
      font-variant-numeric: tabular-nums;
    }}

    .stage-nav {{
      position: absolute;
      top: 50%;
      transform: translateY(-50%);
      width: 38px;
      height: 38px;
      border-radius: 999px;
      border: 1px solid rgba(255, 255, 255, 0.26);
      background: rgba(20, 20, 24, 0.78);
      color: #fff;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      padding: 0;
    }}

    .stage-prev {{ left: 10px; }}
    .stage-next {{ right: 10px; }}

    .thumbs-row {{
      display: flex;
      gap: 8px;
      overflow-x: auto;
      padding: 10px 2px 4px;
      scrollbar-width: none;
    }}
    .thumbs-row::-webkit-scrollbar {{ display: none; }}

    .thumb-wrap {{ position: relative; flex: 0 0 auto; }}

    .thumb-btn {{
      width: 58px;
      height: 58px;
      border-radius: 10px;
      overflow: hidden;
      border: 2px solid transparent;
      padding: 0;
      background: var(--surface);
      opacity: 0.58;
      cursor: pointer;
    }}

    .thumb-btn.active {{ opacity: 1; border-color: var(--accent); }}
    .thumb-btn img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}

    .thumb-del-x {{
      position: absolute;
      top: -5px;
      right: -5px;
      width: 22px;
      height: 22px;
      border-radius: 999px;
      border: 1px solid rgba(255, 255, 255, 0.3);
      background: #1b1b20;
      color: #fff;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      padding: 0;
    }}

    .album-info, .comments-box, .panel {{
      margin-top: 12px;
      padding: 14px;
      border-radius: var(--radius);
      background: var(--surface);
      border: 1px solid var(--border);
    }}

    .panel {{
      margin-top: 0;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }}

    .album-info-head {{
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 10px;
    }}

    .album-name {{ margin: 0; font-size: 18px; font-weight: 600; }}
    .album-desc {{ margin: 8px 0 0; font-size: 14px; color: var(--muted); line-height: 1.45; white-space: pre-wrap; }}

    .album-author-row {{
      margin-top: 10px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      font-size: 12.5px;
      color: var(--muted);
    }}

    .actions-row {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 12px;
    }}

    .btn {{
      appearance: none;
      border: 1px solid var(--border-strong);
      background: var(--surface-2);
      color: var(--text);
      border-radius: 999px;
      padding: 8px 14px;
      font-size: 13px;
      font-weight: 500;
      cursor: pointer;
      text-decoration: none;
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }}

    .btn.primary {{
      background: var(--accent);
      color: var(--accent-fg);
      border-color: var(--accent);
    }}

    .btn.danger {{
      border-color: rgba(255, 90, 95, 0.45);
      color: var(--danger);
    }}

    /* Реакции (единый стиль SVG-иконок) */
    .reactions-bar {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 12px;
    }}

    .react-pill {{
      border: 1px solid var(--border);
      background: var(--surface-2);
      color: var(--text);
      border-radius: 999px;
      padding: 6px 11px;
      font-size: 13px;
      display: inline-flex;
      align-items: center;
      gap: 5px;
      cursor: pointer;
      font-variant-numeric: tabular-nums;
      transition: border-color 0.15s ease, background 0.15s ease;
    }}

    .react-pill.active {{
      border-color: var(--accent);
      background: var(--accent);
      color: var(--accent-fg);
    }}

    /* Комментарии */
    .comments-title {{
      margin: 0 0 10px;
      font-size: 15px;
      font-weight: 600;
      display: flex;
      align-items: center;
      gap: 7px;
    }}

    .comment-form {{ display: flex; flex-direction: column; gap: 8px; margin-bottom: 12px; }}
    .comment-mode-trigger {{ display:flex; align-items:center; gap:8px; width:max-content; max-width:100%; padding:7px 11px; border:1px solid var(--border); border-radius:999px; background:var(--surface-2); color:var(--text); font-size:12px; cursor:pointer; }}
    .comment-mode-trigger .mode-sub {{ color:var(--muted); }}
    .comment-mode-overlay {{ position:fixed; inset:0; z-index:10000; display:none; align-items:flex-end; background:rgba(0,0,0,.62); backdrop-filter:blur(5px); isolation:isolate; }}
    .comment-mode-overlay.open {{ z-index:10000; }}
    .comment-mode-trigger-avatar {{ width:24px; height:24px; min-width:24px; border-radius:50%; overflow:hidden; display:grid; place-items:center; background:var(--bg); font-size:12px; }}
    .comment-mode-trigger-avatar img,.comment-mode-account-avatar img {{ width:100%; height:100%; object-fit:cover; border-radius:50%; }}
    .comment-mode-account-avatar {{ width:42px; height:42px; min-width:42px; border-radius:50%; overflow:hidden; display:grid; place-items:center; background:var(--bg); font-size:18px; }}
    .comment-mode-overlay.open {{ display:flex; }}
    .comment-mode-sheet {{ width:100%; padding:10px 18px calc(22px + env(safe-area-inset-bottom)); border:1px solid var(--border-strong); border-bottom:0; border-radius:24px 24px 0 0; background:var(--surface); box-shadow:0 -16px 50px rgba(0,0,0,.35); }}
    .comment-mode-handle {{ width:42px; height:4px; border-radius:99px; background:var(--muted); opacity:.65; margin:0 auto 18px; }}
    .comment-mode-title {{ font-size:17px; font-weight:700; margin-bottom:4px; }}
    .comment-mode-desc {{ color:var(--muted); font-size:12.5px; margin-bottom:16px; }}
    .comment-mode-option {{ display:flex; align-items:center; gap:12px; width:100%; padding:13px 12px; margin:8px 0; border:1px solid var(--border); border-radius:17px; background:var(--surface-2); color:var(--text); text-align:left; cursor:pointer; }}
    .comment-mode-option.selected {{ border-color:var(--accent); box-shadow:inset 0 0 0 1px var(--accent); }}
    .comment-mode-icon {{ width:42px; height:42px; border-radius:50%; display:grid; place-items:center; flex-shrink:0; background:var(--bg); font-size:20px; }}
    .comment-mode-copy {{ flex:1; min-width:0; }}
    .comment-mode-copy strong {{ display:block; font-size:14px; }}
    .comment-mode-copy small {{ display:block; color:var(--muted); font-size:11.5px; line-height:1.35; margin-top:3px; }}
    .comment-mode-check {{ width:22px; height:22px; border-radius:50%; border:2px solid var(--muted); display:grid; place-items:center; font-size:13px; }}
    .comment-mode-option.selected .comment-mode-check {{ background:var(--accent); color:var(--accent-fg); border-color:var(--accent); }}
    .comment-mode-done {{ width:100%; margin-top:12px; }}

    .reply-banner {{
      display: none;
      align-items: center;
      justify-content: space-between;
      padding: 6px 10px;
      border-radius: 10px;
      background: var(--surface-2);
      font-size: 12px;
      color: var(--muted);
    }}
    .reply-banner.open {{ display: flex; }}

    .comment-input-row {{ display:flex; align-items:center; gap:7px; }}
    .comment-tool-btn {{ width:40px; min-width:40px; height:40px; border:1px solid var(--border); border-radius:50%; background:var(--surface-2); color:var(--text); display:grid; place-items:center; cursor:pointer; }}
    .comment-tool-btn.active {{ background:var(--accent); color:var(--accent-fg); border-color:var(--accent); }}
    .comment-input-row .input {{ min-width:0; flex:1; }}
    .comment-picker {{ display:none; border:1px solid var(--border); border-radius:16px; background:var(--surface); padding:12px; box-shadow:0 12px 32px rgba(0,0,0,.24); }}
    .comment-picker.open {{ display:block; }}
    #commentEmojiPanel[hidden],#commentStickerPanel[hidden],#commentGifPanel[hidden] {{ display:none !important; }}
    .comment-picker-tabs {{ display:flex; gap:6px; margin-bottom:10px; }}
    .comment-picker-tab {{ border:1px solid var(--border); background:var(--surface-2); color:var(--text); border-radius:999px; padding:7px 12px; font-size:12px; }}
    .comment-picker-tab.active {{ background:var(--accent); color:var(--accent-fg); border-color:var(--accent); }}
    .comment-emoji-grid {{ display:grid; grid-template-columns:repeat(8,minmax(0,1fr)); gap:5px; max-height:190px; overflow:auto; }}
    .comment-emoji {{ border:0; background:transparent; font-size:23px; padding:5px 0; border-radius:8px; }}
    .comment-picker-empty {{ color:var(--muted); font-size:12px; padding:12px 4px; }}
    .comment-attach-menu {{ display:none; grid-template-columns:repeat(4,minmax(0,1fr)); gap:8px; border:1px solid var(--border); border-radius:16px; background:var(--surface); padding:10px; }}
    .comment-attach-menu.open {{ display:grid; }}
    .comment-attach-choice {{ border:0; border-radius:12px; padding:11px 5px; background:var(--surface-2); color:var(--text); display:flex; flex-direction:column; align-items:center; gap:5px; font-size:11px; }}
    .comment-attach-choice svg {{ width:22px; height:22px; }}
    .comment-pending-files {{ display:none; flex-wrap:wrap; gap:6px; }}
    .comment-pending-files:not(:empty) {{ display:flex; }}
    .comment-pending-chip {{ font-size:11px; padding:5px 9px; border-radius:999px; background:var(--surface-2); color:var(--text); }}
    .comment-media-attachment {{ display:block; max-width:100%; width:auto; max-height:320px; margin-top:8px; border-radius:12px; background:#000; }}
    img.comment-media-attachment {{ object-fit:contain; }}

    .input, .textarea {{
      width: 100%;
      border-radius: 12px;
      border: 1px solid var(--border-strong);
      background: var(--bg);
      color: var(--text);
      padding: 10px 12px;
      font-size: 14px;
      font-family: inherit;
      outline: none;
    }}

    .textarea {{ min-height: 76px; resize: vertical; box-sizing: border-box; }}
    .textarea.auto-grow {{ overflow-y: hidden; resize: none; max-height: none; line-height: 1.45; }}

    .comment-item {{
      display: flex;
      gap: 10px;
      padding: 10px 0;
      border-top: 1px solid var(--border);
    }}

    .comment-body {{ flex: 1; min-width: 0; }}
    .comment-meta {{ display: flex; align-items: center; justify-content: space-between; gap: 8px; font-size: 12.5px; }}
    .comment-author {{ font-weight: 600; color: var(--text); }}
    .comment-reply-quote {{ margin-top: 3px; font-size: 11.5px; color: var(--muted); }}
    .comment-text {{ margin-top: 4px; font-size: 13.5px; line-height: 1.4; word-break: break-word; }}
    .comment-actions {{ margin-top: 5px; display: flex; gap: 12px; font-size: 12px; }}

    .link-btn {{
      background: none;
      border: none;
      color: var(--muted);
      padding: 0;
      font-size: 12px;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 4px;
    }}

    /* Загрузка */
    .field-label {{ font-size: 12.5px; color: var(--muted); margin-bottom: 5px; display: block; }}

    .upload-drop {{
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 8px;
      padding: 24px 14px;
      border-radius: 14px;
      border: 1.5px dashed var(--border-strong);
      background: var(--bg);
      cursor: pointer;
      text-align: center;
    }}

    .upload-list {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 10px;
    }}

    .upload-item {{
      position: relative;
      border-radius: 12px;
      overflow: hidden;
      border: 1px solid var(--border);
      background: var(--bg);
    }}

    .upload-item img {{ width: 100%; aspect-ratio: 1 / 1; object-fit: cover; display: block; }}

    .upload-item-bar {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 6px;
      gap: 4px;
      background: var(--surface-2);
    }}

    .mini-btn {{
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      border-radius: 8px;
      padding: 4px 7px;
      font-size: 11px;
      display: inline-flex;
      align-items: center;
      gap: 4px;
      cursor: pointer;
    }}

    .mini-btn.active {{
      background: var(--accent);
      color: var(--accent-fg);
      border-color: var(--accent);
    }}

    /* Нижняя навигация */
    .tabbar {{
      position: fixed;
      left: 0;
      right: 0;
      bottom: 0;
      z-index: 40;
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      padding: 8px 8px calc(8px + env(safe-area-inset-bottom));
      background: var(--overlay);
      backdrop-filter: blur(14px);
      border-top: 1px solid var(--border);
    }}

    .tab-btn {{
      background: none;
      border: none;
      color: var(--muted);
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 4px;
      font-size: 11px;
      padding: 2px 0;
      cursor: pointer;
    }}

    .tab-btn.active {{ color: var(--text); font-weight: 600; }}

    /* Настройки в профиле */
    .setting-row {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 10px 0;
      border-top: 1px solid var(--border);
    }}

    /* Модалки и Lightbox */
    .modal-backdrop {{
      position: fixed;
      inset: 0;
      z-index: 100;
      background: rgba(0, 0, 0, 0.72);
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 16px;
      opacity: 0;
      pointer-events: none;
      visibility: hidden;
      transition: opacity 0.16s cubic-bezier(0.22, 1, 0.36, 1), visibility 0.16s ease;
    }}
    .modal-backdrop.open {{
      opacity: 1;
      pointer-events: auto;
      visibility: visible;
    }}

    .modal-card {{
      width: 100%;
      max-width: 400px;
      border-radius: 18px;
      background: var(--surface);
      border: 1px solid var(--border-strong);
      padding: 18px;
      display: flex;
      flex-direction: column;
      gap: 12px;
      transform: scale(0.96) translateY(6px);
      transition: transform 0.18s cubic-bezier(0.22, 1, 0.36, 1);
    }}
    .modal-backdrop.open .modal-card {{
      transform: scale(1) translateY(0);
    }}

    body.lightbox-open {{
      overflow: hidden !important;
      touch-action: none;
    }}
    .lightbox {{
      position: fixed;
      inset: 0;
      width: 100vw;
      height: 100dvh;
      z-index: 200;
      background: #000000;
      display: none;
      align-items: center;
      justify-content: center;
      overflow: hidden;
      padding: env(safe-area-inset-top) env(safe-area-inset-right) env(safe-area-inset-bottom) env(safe-area-inset-left);
    }}
    .lightbox.open {{ display: flex; }}
    .lightbox img {{
      width: 100%;
      height: 100%;
      max-width: 100vw;
      max-height: 100dvh;
      object-fit: contain;
      display: block;
      user-select: none;
    }}
    @media (orientation: landscape) {{
      .lightbox {{
        padding: 0 env(safe-area-inset-right) 0 env(safe-area-inset-left);
      }}
      .lightbox-counter {{
        top: max(10px, env(safe-area-inset-top));
        left: max(14px, env(safe-area-inset-left));
      }}
      #lightboxClose {{
        top: max(10px, env(safe-area-inset-top)) !important;
        right: max(14px, env(safe-area-inset-right)) !important;
      }}
    }}
    .lightbox-counter {{
      position: fixed;
      top: max(18px, env(safe-area-inset-top));
      left: 16px;
      z-index: 130;
      padding: 5px 12px;
      border-radius: 999px;
      background: rgba(15, 15, 18, 0.82);
      color: #fff;
      border: 1px solid rgba(255, 255, 255, 0.25);
      font-size: 13px;
      font-variant-numeric: tabular-nums;
    }}
    .comment-reactions {{
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      margin-top: 6px;
    }}
    .comment-react-pill {{
      border: 1px solid var(--border);
      background: var(--surface-2);
      color: var(--muted);
      border-radius: 999px;
      padding: 3px 8px;
      font-size: 11.5px;
      display: inline-flex;
      align-items: center;
      gap: 4px;
      cursor: pointer;
      font-variant-numeric: tabular-nums;
    }}
    .comment-react-pill.active {{
      border-color: var(--accent);
      background: var(--accent);
      color: var(--accent-fg);
    }}

    .toast {{
      position: fixed;
      bottom: 84px;
      left: 50%;
      transform: translateX(-50%) translateY(10px);
      background: var(--accent);
      color: var(--accent-fg);
      padding: 8px 16px;
      border-radius: 999px;
      font-size: 13px;
      font-weight: 500;
      opacity: 0;
      pointer-events: none;
      transition: opacity 0.2s ease, transform 0.2s ease;
      z-index: 150;
    }}
    .toast.show {{ opacity: 1; transform: translateX(-50%) translateY(0); }}
    .header-right {{ display: flex; align-items: center; gap: 8px; }}
    .bell-wrap {{ position: relative; }}
    .bell-badge {{
      position: absolute;
      top: -3px;
      right: -3px;
      min-width: 17px;
      height: 17px;
      padding: 0 4px;
      border-radius: 999px;
      background: var(--danger);
      color: #fff;
      font-size: 10px;
      font-weight: 700;
      display: none;
      align-items: center;
      justify-content: center;
    }}
    .bell-badge.show {{ display: inline-flex; }}
    .toggle-row {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      padding: 8px 10px;
      border-radius: 12px;
      border: 1px solid var(--border);
      background: var(--bg);
      font-size: 13.5px;
    }}
    .seg-row {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 8px;
    }}
    .seg-btn {{
      border: 1px solid var(--border-strong);
      background: var(--bg);
      color: var(--muted);
      border-radius: 12px;
      padding: 9px 10px;
      font-size: 13px;
      font-weight: 500;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 6px;
      cursor: pointer;
    }}
    .seg-btn.active {{
      background: var(--accent);
      color: var(--accent-fg);
      border-color: var(--accent);
    }}
    .protected-img {{
      -webkit-touch-callout: none !important;
      -webkit-user-select: none !important;
      user-select: none !important;
      pointer-events: none !important;
    }}
    .stage-shield {{
      position: absolute;
      inset: 0;
      z-index: 4;
      background: transparent;
      display: none;
      cursor: zoom-in;
    }}
    .stage-shield.active {{
      display: block;
    }}
    .rich-link {{
      color: #5ea8ff;
      text-decoration: underline;
      word-break: break-all;
    }}
    .edit-photos-grid {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 8px;
      margin-top: 6px;
    }}
    .edit-photo-tile {{
      position: relative;
      border-radius: 10px;
      overflow: hidden;
      aspect-ratio: 1 / 1;
      background: var(--bg);
      border: 1px solid var(--border);
    }}
    .stage-video {{
      max-width: 100%;
      max-height: 100%;
      width: 100%;
      background: #000;
      display: none;
    }}
    .audio-list {{
      display: flex;
      flex-direction: column;
      gap: 8px;
      margin-top: 10px;
    }}
    .audio-card {{
      padding: 10px 12px;
      border-radius: 12px;
      background: var(--surface);
      border: 1px solid var(--border);
      display: flex;
      flex-direction: column;
      gap: 6px;
    }}
    .audio-card-head {{
      display: flex;
      align-items: center;
      gap: 8px;
      font-size: 13px;
      font-weight: 500;
    }}
    .audio-card audio {{
      width: 100%;
      height: 36px;
    }}
    .media-placeholder {{
      width: 100%;
      height: 100%;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 6px;
      background: var(--surface-2);
      color: var(--muted);
      font-size: 12px;
      padding: 8px;
      text-align: center;
    }}
    .edit-photo-tile img {{
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
    }}
    .notif-item {{
      padding: 10px 0;
      border-top: 1px solid var(--border);
      cursor: pointer;
    }}
    .notif-item.unread {{ font-weight: 600; }}
    .notif-date {{ font-size: 11px; color: var(--muted); margin-top: 3px; }}
    .badge-vis {{
      position: absolute;
      left: 8px;
      top: 8px;
      padding: 3px 7px;
      border-radius: 999px;
      background: rgba(11, 11, 13, 0.78);
      color: #fff;
      font-size: 11px;
      display: inline-flex;
      align-items: center;
      gap: 4px;
    }}

    .empty {{
      text-align: center;
      padding: 44px 16px;
      color: var(--muted);
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 10px;
    }}

    /* === v17: 3-mode UX (Галерея / Вертикальная Лента TikTok / Альбомы) === */
    .sort-bar {{
      display: flex;
      gap: 6px;
      margin-bottom: 12px;
      overflow-x: auto;
      scrollbar-width: none;
    }}
    .sort-bar::-webkit-scrollbar {{ display: none; }}
    .sort-chip {{
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--muted);
      border-radius: 999px;
      padding: 6px 12px;
      font-size: 12.5px;
      font-weight: 500;
      cursor: pointer;
      white-space: nowrap;
      transition: background 0.15s ease, color 0.15s ease, border-color 0.15s ease;
    }}
    .sort-chip.active {{
      background: var(--accent);
      color: var(--accent-fg);
      border-color: var(--accent);
    }}
    .gallery-grid {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 6px;
    }}
    @media (min-width: 680px) {{
      .gallery-grid {{
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 10px;
      }}
    }}
    @media (min-width: 1024px) {{
      .gallery-grid {{
        grid-template-columns: repeat(5, minmax(0, 1fr));
      }}
    }}
    .gallery-tile {{
      position: relative;
      aspect-ratio: 1 / 1;
      border-radius: 10px;
      overflow: hidden;
      background: var(--surface-2);
      border: 1px solid var(--border);
      cursor: pointer;
    }}
    .gallery-tile img {{
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
      transition: transform 0.2s ease;
    }}
    .gallery-tile:active img {{ transform: scale(0.97); }}
    .gallery-tile-game {{
      position: absolute;
      left: 6px;
      bottom: 6px;
      max-width: calc(100% - 12px);
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
      font-size: 10.5px;
      font-weight: 500;
      padding: 2px 6px;
      border-radius: 6px;
      background: rgba(11, 11, 13, 0.72);
      color: #fff;
    }}
    .card-game-tag {{
      display: inline-flex;
      align-items: center;
      gap: 4px;
      font-size: 11px;
      color: var(--muted);
      background: var(--surface-2);
      border: 1px solid var(--border);
      border-radius: 999px;
      padding: 2px 8px;
      margin-bottom: 5px;
      max-width: 100%;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }}
    .move-photo-btn {{
      position: absolute;
      left: 4px;
      bottom: 4px;
      width: 24px;
      height: 24px;
      border-radius: 50%;
      border: 1px solid rgba(255, 255, 255, 0.25);
      background: rgba(11, 11, 13, 0.78);
      color: #fff;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
    }}
    .move-album-opt {{
      width: 100%;
      text-align: left;
      padding: 10px 12px;
      border-radius: 12px;
      border: 1px solid var(--border);
      background: var(--surface-2);
      color: var(--text);
      display: flex;
      align-items: center;
      justify-content: space-between;
      cursor: pointer;
      font-size: 13.5px;
    }}
    .move-album-opt:hover {{ border-color: var(--border-strong); }}

    /* === v28: Рекомендации, хештеги, профиль автора и аналитика === */
    .tags-bar {{
      display: flex;
      gap: 6px;
      margin: 0 0 10px;
      overflow-x: auto;
      scrollbar-width: none;
    }}
    .tags-bar::-webkit-scrollbar {{ display: none; }}
    .tag-pill {{
      display: inline-flex;
      align-items: center;
      gap: 3px;
      border: 1px solid var(--border);
      background: var(--surface-2);
      color: var(--text);
      border-radius: 999px;
      padding: 4px 10px;
      font-size: 12px;
      font-weight: 500;
      cursor: pointer;
      white-space: nowrap;
      transition: background 0.14s ease, color 0.14s ease, border-color 0.14s ease;
    }}
    .tag-pill.active {{
      background: var(--accent);
      color: var(--accent-fg);
      border-color: var(--accent);
    }}
    .tag-suggest-row {{
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      margin-top: 6px;
    }}
    .active-tag-banner {{
      display: none;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      padding: 8px 12px;
      margin-bottom: 10px;
      border-radius: 12px;
      background: var(--surface);
      border: 1px solid var(--border-strong);
      font-size: 13px;
    }}
    .active-tag-banner.open {{ display: flex; }}
    .analytics-grid {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 8px;
    }}
    .stat-tile {{
      padding: 10px 8px;
      border-radius: 12px;
      background: var(--surface-2);
      border: 1px solid var(--border);
      text-align: center;
    }}
    .stat-tile-val {{ font-size: 16px; font-weight: 700; color: var(--text); }}
    .stat-tile-lbl {{ font-size: 11px; color: var(--muted); margin-top: 2px; }}
    .author-link-btn {{
      background: none;
      border: none;
      padding: 0;
      color: var(--text);
      font-size: 12.5px;
      font-weight: 600;
      cursor: pointer;
      text-decoration: underline;
      text-underline-offset: 2px;
    }}
    .similar-box {{
      margin-top: 14px;
    }}
    .similar-title {{
      font-size: 15px;
      font-weight: 600;
      margin: 0 0 10px;
    }}

    /* ===== v35: Режимы альбома, авто-ориентация видео и плеер уровня YouTube ===== */
    /* Обычный режим альбома: свайпы отключены, только стрелки и горизонтальная анимация */
    #stageTrack.carousel-track {{
      display: block !important;
      position: relative !important;
      width: 100% !important;
      height: 100% !important;
      overflow: hidden !important;
      scroll-snap-type: none !important;
      overscroll-behavior: auto !important;
      touch-action: pan-y !important;
    }}
    #stageTrack .carousel-slide {{
      position: absolute !important;
      inset: 0 !important;
      width: 100% !important;
      height: 100% !important;
      min-height: 100% !important;
      scroll-snap-align: none !important;
      scroll-snap-stop: normal !important;
      opacity: 0;
      visibility: hidden;
      pointer-events: none;
      transform: translate3d(0, 0, 0) scale(0.985);
      will-change: transform, opacity;
      z-index: 0;
    }}
    #stageTrack .carousel-slide.is-active {{
      opacity: 1;
      visibility: visible;
      pointer-events: auto;
      transform: translate3d(0, 0, 0) scale(1);
      z-index: 2;
    }}
    #stageTrack .carousel-slide.is-drag-preview {{
      visibility: visible !important;
      pointer-events: none;
    }}
    #stageTrack .carousel-slide.is-leaving {{
      opacity: 0;
      visibility: visible;
      pointer-events: none;
      z-index: 1;
    }}
    #stageTrack .carousel-slide.is-animating {{
      transition: transform 200ms cubic-bezier(0.22, 1, 0.36, 1), opacity 200ms cubic-bezier(0.22, 1, 0.36, 1);
    }}

    /* Полноэкранный режим альбома: изолированный вертикальный свайп внутри текущего альбома */
    #lightboxTrack.carousel-track {{
      display: flex !important;
      flex-direction: column !important;
      width: 100% !important;
      height: 100% !important;
      overflow-y: auto !important;
      overflow-x: hidden !important;
      scroll-snap-type: y mandatory !important;
      overscroll-behavior-y: contain !important;
      touch-action: pan-y !important;
    }}
    #lightboxTrack .carousel-slide {{
      position: relative !important;
      flex: 0 0 100% !important;
      width: 100% !important;
      height: 100% !important;
      min-height: 100dvh !important;
      max-height: 100dvh !important;
      scroll-snap-align: start !important;
      scroll-snap-stop: always !important;
      background: #000 !important;
    }}
    #lightbox .fp-video-wrap {{
      width: 100% !important;
      height: 100% !important;
      max-width: 100vw !important;
      max-height: 100dvh !important;
    }}
    #lightbox .fp-video-wrap video {{
      width: 100% !important;
      height: 100% !important;
      max-width: 100vw !important;
      max-height: 100dvh !important;
      object-fit: contain !important;
    }}

    /* Горизонтальный полноэкранный режим видео (как на YouTube) */
    body.landscape-video-fs .app-header,
    body.landscape-video-fs .bottom-nav,
    body.landscape-video-fs .toast {{
      opacity: 0;
      pointer-events: none;
    }}
    body.landscape-video-fs #lightbox {{
      position: fixed !important;
      inset: 0 !important;
      width: 100vw !important;
      height: 100dvh !important;
      padding: 0 !important;
      background: #000 !important;
      z-index: 260 !important;
    }}
    body.landscape-video-fs #lightboxTrack.carousel-track {{
      overflow-y: auto !important;
      touch-action: pan-y !important;
    }}
    body.landscape-video-fs #lightbox .lightbox-counter {{
      display: none !important;
    }}
    body.landscape-video-fs #lightbox .fp-video-bar {{
      left: max(12px, env(safe-area-inset-left));
      right: max(12px, env(safe-area-inset-right));
      bottom: max(10px, env(safe-area-inset-bottom));
    }}
    body.landscape-video-fs #lightbox .fs-toggle-btn {{
      top: max(10px, env(safe-area-inset-top));
      right: max(14px, env(safe-area-inset-right));
    }}

    /* Субтитры поверх видео (синхронизированы с currentTime) */
    .fp-sub-overlay {{
      position: absolute;
      left: 12px;
      right: 12px;
      bottom: 58px;
      z-index: 7;
      display: flex;
      justify-content: center;
      pointer-events: none;
      padding: 0 8px;
    }}
    .fp-sub-cue {{
      display: none;
      max-width: 92%;
      text-align: center;
      color: #ffffff;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Noto Sans", Inter, Arial, sans-serif;
      font-weight: 500;
      line-height: 1.44;
      padding: 5px 12px;
      border-radius: 8px;
      white-space: pre-wrap;
      overflow-wrap: break-word;
      word-break: normal;
      overflow: visible;
      text-shadow: 0 1px 3px rgba(0, 0, 0, 0.92);
    }}
    .fp-sub-cue.visible {{
      display: inline-block;
    }}
    .fp-sub-status-pill {{
      position: absolute;
      top: 12px;
      left: 50%;
      transform: translateX(-50%);
      z-index: 9;
      display: none;
      align-items: center;
      gap: 6px;
      padding: 4px 10px;
      border-radius: 999px;
      background: rgba(14, 14, 18, 0.82);
      border: 1px solid rgba(255, 255, 255, 0.18);
      color: #fff;
      font-size: 11.5px;
      pointer-events: none;
      backdrop-filter: blur(8px);
      white-space: nowrap;
      max-width: 82%;
      overflow: hidden;
      text-overflow: ellipsis;
    }}
    .fp-sub-status-pill.visible {{
      display: inline-flex;
    }}
    .fp-video-btn.has-badge {{
      position: relative;
    }}
    .fp-video-btn.has-badge::after {{
      content: "";
      position: absolute;
      top: 4px;
      right: 4px;
      width: 6px;
      height: 6px;
      border-radius: 50%;
      background: #ef4444;
    }}

    /* Панель настроек видеоплеера (в стиле YouTube) */
    .yt-sheet-backdrop {{
      position: fixed;
      inset: 0;
      z-index: 340;
      display: none;
      align-items: flex-end;
      justify-content: center;
      background: rgba(0, 0, 0, 0.56);
      backdrop-filter: blur(4px);
      padding: 12px;
    }}
    .yt-sheet-backdrop.open {{
      display: flex;
    }}
    .yt-sheet-card {{
      width: 100%;
      max-width: 460px;
      max-height: 82dvh;
      overflow-y: auto;
      background: #141418;
      color: #f4f4f6;
      border: 1px solid rgba(255, 255, 255, 0.14);
      border-radius: 16px;
      padding: 10px 0 12px;
      box-shadow: 0 18px 48px rgba(0, 0, 0, 0.65);
    }}
    @media (orientation: landscape) {{
      .yt-sheet-backdrop {{
        align-items: center;
        justify-content: flex-end;
        padding: 12px max(14px, env(safe-area-inset-right));
      }}
      .yt-sheet-card {{
        max-width: 360px;
        max-height: 88dvh;
      }}
    }}
    .yt-sheet-head {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      padding: 4px 14px 10px;
      border-bottom: 1px solid rgba(255, 255, 255, 0.1);
    }}
    .yt-sheet-title {{
      display: inline-flex;
      align-items: center;
      gap: 8px;
      font-size: 14.5px;
      font-weight: 600;
      color: #fff;
    }}
    .yt-sheet-back {{
      background: transparent;
      border: none;
      color: #fff;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 28px;
      height: 28px;
      border-radius: 50%;
      cursor: pointer;
      padding: 0;
    }}
    .yt-sheet-row {{
      width: 100%;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      padding: 11px 16px;
      background: transparent;
      border: none;
      color: #f4f4f6;
      font-size: 14px;
      text-align: left;
      cursor: pointer;
    }}
    .yt-sheet-row:hover,
    .yt-sheet-row:active {{
      background: rgba(255, 255, 255, 0.08);
    }}
    .yt-sheet-row-sub {{
      font-size: 12.5px;
      color: rgba(255, 255, 255, 0.65);
      display: inline-flex;
      align-items: center;
      gap: 6px;
      flex-shrink: 0;
    }}
    .yt-sheet-note {{
      margin: 8px 16px;
      padding: 9px 11px;
      border-radius: 10px;
      background: rgba(255, 255, 255, 0.06);
      border: 1px solid rgba(255, 255, 255, 0.1);
      font-size: 12.5px;
      line-height: 1.4;
      color: rgba(255, 255, 255, 0.82);
    }}
    .yt-sheet-note.warn {{
      border-color: rgba(251, 191, 36, 0.35);
      background: rgba(251, 191, 36, 0.09);
      color: #fde68a;
    }}
    .yt-sheet-note.err {{
      border-color: rgba(248, 113, 113, 0.38);
      background: rgba(248, 113, 113, 0.1);
      color: #fecaca;
    }}
    .yt-sheet-note.ok {{
      border-color: rgba(52, 211, 153, 0.35);
      background: rgba(52, 211, 153, 0.1);
      color: #a7f3d0;
    }}
    .yt-sheet-field {{
      padding: 8px 16px;
      display: flex;
      flex-direction: column;
      gap: 6px;
    }}
    .yt-sheet-field label {{
      font-size: 12.5px;
      color: rgba(255, 255, 255, 0.72);
    }}
    .yt-sheet-select {{
      width: 100%;
      padding: 8px 10px;
      border-radius: 10px;
      background: #1f1f26;
      color: #fff;
      border: 1px solid rgba(255, 255, 255, 0.16);
      font-size: 13.5px;
    }}
    .yt-sheet-pills {{
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
    }}
    .yt-pill {{
      padding: 6px 10px;
      border-radius: 999px;
      border: 1px solid rgba(255, 255, 255, 0.18);
      background: rgba(255, 255, 255, 0.05);
      color: #fff;
      font-size: 12.5px;
      cursor: pointer;
    }}
    .yt-pill.active {{
      background: #ffffff;
      color: #0b0b0e;
      border-color: #ffffff;
      font-weight: 600;
    }}
    .yt-toggle-row {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      padding: 10px 16px;
    }}
    .yt-switch {{
      position: relative;
      width: 42px;
      height: 24px;
      border-radius: 999px;
      background: rgba(255, 255, 255, 0.2);
      border: none;
      cursor: pointer;
      padding: 0;
      flex-shrink: 0;
      transition: background 0.16s ease;
    }}
    .yt-switch.on {{
      background: #22c55e;
    }}
    .yt-switch::after {{
      content: "";
      position: absolute;
      top: 3px;
      left: 3px;
      width: 18px;
      height: 18px;
      border-radius: 50%;
      background: #fff;
      transition: transform 0.16s ease;
    }}
    .yt-switch.on::after {{
      transform: translateX(18px);
    }}

    /* ===== v38: Pinterest Masonry лента и локальный WebGL-улучшитель видео до 4K ===== */
    .grid.masonry-grid {{
      display: flex !important;
      align-items: flex-start;
      gap: 10px;
      width: 100%;
    }}
    .masonry-col {{
      flex: 1 1 0;
      min-width: 0;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }}
    .grid.masonry-grid .card {{
      border-radius: 16px;
      border: 1px solid rgba(255, 255, 255, 0.07);
      background: var(--surface);
      box-shadow: none;
      overflow: hidden;
      animation: fpCardIn 0.24s cubic-bezier(0.22, 1, 0.36, 1) both;
      contain: layout style;
    }}
    [data-theme="light"] .grid.masonry-grid .card {{
      border-color: rgba(15, 18, 25, 0.08);
    }}
    @keyframes fpCardIn {{
      from {{ opacity: 0; transform: translateY(8px); }}
      to {{ opacity: 1; transform: translateY(0); }}
    }}
    .grid.masonry-grid .card-cover {{
      position: relative;
      width: 100%;
      aspect-ratio: var(--card-aspect, 4 / 5);
      background: var(--surface-2);
      overflow: hidden;
      border-radius: 16px 16px 0 0;
    }}
    .grid.masonry-grid .card-cover img,
    .grid.masonry-grid .card-cover video.card-video-thumb {{
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
      opacity: 0;
      transition: opacity 0.26s ease;
    }}
    .grid.masonry-grid .card-cover img.is-loaded,
    .grid.masonry-grid .card-cover video.card-video-thumb.is-loaded {{
      opacity: 1;
    }}
    .grid.masonry-grid .card-body {{
      padding: 8px 10px 10px;
    }}
    .grid.masonry-grid .card-title {{
      font-size: 13px;
      font-weight: 600;
      line-height: 1.25;
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
      white-space: normal;
      overflow: hidden;
    }}
    .grid.masonry-grid .card-sub {{
      margin-top: 5px;
      font-size: 11px;
    }}
    .grid.masonry-grid .card-stats {{
      gap: 6px;
    }}

    /* Локальный WebGL canvas поверх видео (оригинальный звук не затрагивается) */
    .fp-video-enhance-canvas {{
      position: absolute;
      inset: 0;
      width: 100%;
      height: 100%;
      object-fit: contain;
      pointer-events: none;
      z-index: 2;
      display: none;
      background: transparent;
    }}
    .fp-video-enhance-canvas.active {{
      display: block;
    }}
    .fp-video-wrap.is-enhanced video {{
      opacity: 0.001;
    }}
    .fp-enhance-badge {{
      position: absolute;
      top: 10px;
      left: 56px;
      z-index: 8;
      display: none;
      padding: 3px 8px;
      border-radius: 999px;
      background: rgba(14, 14, 18, 0.72);
      border: 1px solid rgba(255, 255, 255, 0.18);
      color: #a7f3d0;
      font-size: 10.5px;
      font-weight: 600;
      letter-spacing: 0.02em;
      pointer-events: none;
      backdrop-filter: blur(6px);
    }}
    .fp-enhance-badge.visible {{
      display: inline-flex;
    }}

    /* ===== v45: Чистый Fullscreen Telegram Mini App + официальные Safe Area переменные ===== */
    :root {{
      --fp-vh: var(--tg-viewport-stable-height, 100dvh);
      --fp-safe-top: calc(var(--tg-safe-area-inset-top, env(safe-area-inset-top, 0px)) + var(--tg-content-safe-area-inset-top, 0px));
      --fp-safe-bottom: max(var(--tg-safe-area-inset-bottom, env(safe-area-inset-bottom, 0px)), var(--tg-content-safe-area-inset-bottom, 0px));
      --fp-safe-left: max(var(--tg-safe-area-inset-left, env(safe-area-inset-left, 0px)), var(--tg-content-safe-area-inset-left, 0px));
      --fp-safe-right: max(var(--tg-safe-area-inset-right, env(safe-area-inset-right, 0px)), var(--tg-content-safe-area-inset-right, 0px));
    }}
    html {{
      height: auto;
      overflow-y: auto;
      overflow-x: clip;
      -webkit-overflow-scrolling: touch;
      background: var(--bg);
    }}
    body {{
      height: auto;
      min-height: var(--fp-vh, 100dvh);
      max-width: 100vw;
      overflow-y: visible;
      overflow-x: clip;
      touch-action: pan-y;
      padding-bottom: calc(96px + var(--fp-safe-bottom, 0px));
    }}
    .container {{
      padding-bottom: calc(36px + var(--fp-safe-bottom, 0px));
      overflow-x: clip;
    }}
    #viewUpload .panel {{
      margin-bottom: 16px;
    }}
    .header {{
      padding-top: calc(10px + var(--fp-safe-top, 0px));
      padding-left: calc(14px + var(--fp-safe-left, 0px));
      padding-right: calc(14px + var(--fp-safe-right, 0px));
    }}
    body.tg-fullscreen .header {{
      padding-top: calc(6px + var(--fp-safe-top, 0px));
    }}
    /* v45: Полноэкранный видеоплеер без лишних внешних рамок и без перекрытий системными кнопками Telegram */
    #lightbox.open {{
      padding: 0 !important;
      height: var(--fp-vh, 100dvh) !important;
    }}
    #lightbox.open .carousel-slide {{
      min-height: var(--fp-vh, 100dvh) !important;
      max-height: var(--fp-vh, 100dvh) !important;
    }}
    #lightbox.open .fp-video-wrap,
    #lightbox.open .fp-video-wrap video {{
      max-height: var(--fp-vh, 100dvh) !important;
    }}
    #lightbox.open .lightbox-counter {{
      top: calc(12px + var(--fp-safe-top, 0px)) !important;
      left: calc(14px + var(--fp-safe-left, 0px)) !important;
    }}
    #lightbox.open .fs-toggle-btn {{
      top: calc(10px + var(--fp-safe-top, 0px)) !important;
      right: calc(14px + var(--fp-safe-right, 0px)) !important;
    }}
    #lightbox.open .fp-enhance-badge {{
      top: calc(54px + var(--fp-safe-top, 0px));
      left: calc(14px + var(--fp-safe-left, 0px));
    }}
    #lightbox.open .fp-sub-status-pill {{
      top: calc(54px + var(--fp-safe-top, 0px));
    }}
    #lightbox.open .fp-video-bar {{
      left: calc(10px + var(--fp-safe-left, 0px));
      right: calc(10px + var(--fp-safe-right, 0px));
      bottom: calc(10px + var(--fp-safe-bottom, 0px));
    }}
    #lightbox.open .fp-sub-overlay {{
      bottom: calc(64px + var(--fp-safe-bottom, 0px));
      left: calc(12px + var(--fp-safe-left, 0px));
      right: calc(12px + var(--fp-safe-right, 0px));
    }}
    #lightbox.open .fp-video-wrap.controls-hidden .fp-sub-overlay {{
      bottom: calc(20px + var(--fp-safe-bottom, 0px));
    }}
    body.landscape-video-fs #lightbox.open .lightbox-counter {{
      display: none !important;
    }}
    body.landscape-video-fs #lightbox.open .fs-toggle-btn {{
      top: max(10px, var(--fp-safe-top, 0px)) !important;
      right: max(14px, var(--fp-safe-right, 0px)) !important;
    }}
    body.landscape-video-fs #lightbox.open .fp-video-bar {{
      left: max(12px, var(--fp-safe-left, 0px));
      right: max(12px, var(--fp-safe-right, 0px));
      bottom: max(10px, var(--fp-safe-bottom, 0px));
    }}
    .card-cover .video-fallback-poster {{
      width: 100%;
      height: 100%;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 6px;
      padding: 12px;
      text-align: center;
      background: linear-gradient(145deg, #1b2234 0%, #10131c 55%, #1d1829 100%);
      color: rgba(255, 255, 255, 0.82);
      font-size: 12px;
      font-weight: 600;
    }}
    .tabbar {{
      padding-bottom: calc(8px + var(--fp-safe-bottom, 0px));
      padding-left: calc(8px + var(--fp-safe-left, 0px));
      padding-right: calc(8px + var(--fp-safe-right, 0px));
    }}
    body.tg-native-back #headerBackBtn {{
      display: none !important;
    }}

    /* ===== v42: YouTube-плеер (автоскрытие контролов, плавная полоса перемотки, точный аспект GPU-канваса) ===== */
    .fp-video-enhance-canvas {{
      position: absolute;
      inset: 0;
      margin: auto;
      max-width: 100%;
      max-height: 100%;
      width: auto;
      height: auto;
      object-fit: contain;
      pointer-events: none;
      z-index: 2;
      display: none;
      background: transparent;
    }}
    .fp-video-bar {{
      transition: opacity 0.24s ease, transform 0.24s ease;
    }}
    .fp-enhance-badge {{
      transition: opacity 0.24s ease;
    }}
    .fp-video-wrap.controls-hidden .fp-video-bar {{
      opacity: 0;
      transform: translateY(8px);
      pointer-events: none;
    }}
    .fp-video-wrap.controls-hidden .fp-video-center-btn {{
      opacity: 0;
      pointer-events: none;
    }}
    .fp-video-wrap.controls-hidden .fp-enhance-badge {{
      opacity: 0;
    }}
    .fp-video-wrap.controls-hidden .fp-sub-overlay {{
      bottom: 18px;
    }}
    .fp-sub-overlay {{
      transition: bottom 0.24s ease;
    }}
    body.yt-controls-hidden #lightbox .fs-toggle-btn,
    body.yt-controls-hidden #lightbox .lightbox-counter {{
      opacity: 0;
      pointer-events: none;
    }}
    #lightbox .fs-toggle-btn,
    #lightbox .lightbox-counter {{
      transition: opacity 0.24s ease;
    }}

    /* Плавная полоса перемотки в стиле YouTube */
    .fp-scrub {{
      position: relative;
      flex: 1;
      min-width: 64px;
      height: 28px;
      display: flex;
      align-items: center;
      cursor: pointer;
      touch-action: none;
      user-select: none;
      -webkit-user-select: none;
    }}
    .fp-scrub-track {{
      position: relative;
      width: 100%;
      height: 3.5px;
      border-radius: 999px;
      background: rgba(255, 255, 255, 0.24);
      overflow: hidden;
      transition: height 0.14s ease;
    }}
    .fp-scrub.is-scrubbing .fp-scrub-track {{
      height: 5.5px;
    }}
    .fp-scrub-buf,
    .fp-scrub-fill {{
      position: absolute;
      inset: 0;
      transform-origin: left center;
      transform: scaleX(0);
      will-change: transform;
      border-radius: 999px;
    }}
    .fp-scrub-buf {{
      background: rgba(255, 255, 255, 0.34);
    }}
    .fp-scrub-fill {{
      background: #ff0033;
    }}
    .fp-scrub-thumb {{
      position: absolute;
      top: 50%;
      left: 0%;
      width: 12px;
      height: 12px;
      border-radius: 50%;
      background: #ff0033;
      box-shadow: 0 0 0 2px rgba(255, 255, 255, 0.9);
      transform: translate(-50%, -50%) scale(0.82);
      transition: transform 0.14s ease;
      pointer-events: none;
    }}
    .fp-scrub.is-scrubbing .fp-scrub-thumb {{
      transform: translate(-50%, -50%) scale(1.22);
    }}
    .fp-scrub-tooltip {{
      position: absolute;
      bottom: 28px;
      left: 0%;
      transform: translateX(-50%);
      padding: 3px 8px;
      border-radius: 6px;
      background: rgba(14, 14, 18, 0.92);
      border: 1px solid rgba(255, 255, 255, 0.18);
      color: #fff;
      font-size: 11px;
      font-weight: 600;
      font-variant-numeric: tabular-nums;
      white-space: nowrap;
      pointer-events: none;
      opacity: 0;
      transition: opacity 0.14s ease;
    }}
    .fp-scrub.is-scrubbing .fp-scrub-tooltip {{
      opacity: 1;
    }}

    /* ===== v50: Профили в стиле TikTok, рамки аватаров, кастомные эмодзи, обложки, ссылки и комментарии профиля ===== */
    .fp-av-wrap {{
      position: relative;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
      border-radius: 999px;
    }}
    .fp-av-wrap .avatar {{
      position: relative;
      z-index: 1;
      overflow: hidden;
    }}
    .fp-av-wrap .avatar img {{
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
    }}
    .fp-av-frame {{
      position: absolute;
      inset: -4px;
      border-radius: 999px;
      pointer-events: none;
      z-index: 2;
      box-sizing: border-box;
    }}
    .fp-av-frame.frame-neon_cyan {{
      border: 2.5px solid #22d3ee;
      box-shadow: 0 0 12px rgba(34, 211, 238, 0.72), inset 0 0 6px rgba(34, 211, 238, 0.35);
    }}
    .fp-av-frame.frame-gold_crown {{
      border: 2.5px solid #fbbf24;
      box-shadow: 0 0 12px rgba(251, 191, 36, 0.65);
    }}
    .fp-av-frame.frame-fire_ring {{
      border: 2.5px solid #f97316;
      box-shadow: 0 0 14px rgba(239, 68, 68, 0.75);
    }}
    .fp-av-frame.frame-cyber_rgb {{
      padding: 2.5px;
      background: conic-gradient(#22d3ee, #a855f7, #ec4899, #f59e0b, #22d3ee);
      -webkit-mask: radial-gradient(farthest-side, transparent calc(100% - 3px), #000 calc(100% - 2px));
      mask: radial-gradient(farthest-side, transparent calc(100% - 3px), #000 calc(100% - 2px));
      animation: fpSpinFrame 6s linear infinite;
    }}
    .fp-av-frame.frame-crystal_ice {{
      border: 2.5px solid #93c5fd;
      box-shadow: 0 0 14px rgba(147, 197, 253, 0.75);
    }}
    .fp-av-frame.frame-sakura {{
      border: 2.5px solid #f472b6;
      box-shadow: 0 0 12px rgba(244, 114, 182, 0.7);
    }}
    .fp-av-frame-img {{
      position: absolute;
      inset: -6px;
      width: calc(100% + 12px);
      height: calc(100% + 12px);
      object-fit: contain;
      pointer-events: none;
      z-index: 3;
    }}
    @keyframes fpSpinFrame {{
      to {{ transform: rotate(360deg); }}
    }}
    @keyframes fpEmojiPulse {{
      0%, 100% {{ transform: scale(1) rotate(0deg); }}
      50% {{ transform: scale(1.12) rotate(4deg); }}
    }}
    .fp-cemoji {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      vertical-align: -0.18em;
      width: 1.25em;
      height: 1.25em;
      margin: 0 2px;
      flex-shrink: 0;
    }}
    .fp-cemoji.is-anim {{
      animation: fpEmojiPulse 2.6s ease-in-out infinite;
    }}
    @media (prefers-reduced-motion: reduce) {{
      .fp-av-frame.frame-cyber_rgb, .fp-cemoji.is-anim {{ animation: none !important; }}
    }}

    /* Профиль-герой с обложкой, фоном, декоративными эмодзи и акцентом */
    .prof-shell {{
      position: relative;
      border-radius: 18px;
      overflow: hidden;
      border: 1px solid var(--border);
      background: var(--surface);
      margin-bottom: 12px;
    }}
    .prof-bg-layer {{
      position: absolute;
      inset: 0;
      background-size: cover;
      background-position: center;
      opacity: 0.24;
      pointer-events: none;
      z-index: 0;
    }}
    .prof-banner {{
      position: absolute;
      inset: 0;
      width: 100%;
      height: 100%;
      background: linear-gradient(135deg, #1b2234 0%, #14141c 55%, #241935 100%);
      background-size: cover;
      background-position: center 50%;
      overflow: hidden;
      z-index: 1;
    }}
    .prof-banner-media {{
      position: absolute;
      inset: 0;
      width: 100%;
      height: 100%;
      object-fit: cover;
      object-position: center 50%;
      display: block;
      pointer-events: none;
      z-index: 0;
    }}
    .prof-banner::after {{
      content: "";
      position: absolute;
      inset: 0;
      z-index: 1;
      pointer-events: none;
      background: linear-gradient(
        to bottom,
        rgba(8, 8, 12, 0.10) 0%,
        rgba(10, 10, 14, 0.38) 44%,
        rgba(11, 11, 15, 0.84) 100%
      );
    }}
    .prof-deco-row {{
      position: absolute;
      right: 10px;
      top: 10px;
      z-index: 3;
      display: flex;
      gap: 6px;
      font-size: 17px;
      padding: 4px 8px;
      border-radius: 999px;
      background: rgba(11, 11, 14, 0.56);
      backdrop-filter: blur(8px);
      border: 1px solid rgba(255, 255, 255, 0.14);
    }}
    .prof-body {{
      position: relative;
      z-index: 2;
      padding: clamp(88px, 23vw, 138px) 14px 16px;
      margin-top: 0;
    }}
    .prof-head-row {{
      display: flex;
      align-items: flex-end;
      justify-content: space-between;
      gap: 10px;
    }}
    .prof-name-line {{
      margin-top: 8px;
      display: flex;
      align-items: center;
      flex-wrap: wrap;
      gap: 6px;
      font-size: 19px;
      font-weight: 700;
      color: var(--text);
    }}
    .prof-handle {{
      font-size: 13px;
      color: var(--muted);
      margin-top: 2px;
    }}
    .prof-bio {{
      margin-top: 8px;
      font-size: 13.5px;
      line-height: 1.45;
      color: var(--text);
      white-space: pre-wrap;
      word-break: break-word;
    }}
    .prof-stats-bar {{
      margin-top: 10px;
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 8px;
    }}
    .prof-stat-pill {{
      background: rgba(255, 255, 255, 0.04);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 8px 6px;
      text-align: center;
    }}
    .prof-stat-num {{
      font-size: 15px;
      font-weight: 700;
      color: var(--prof-accent, var(--text));
    }}
    .prof-stat-lbl {{
      font-size: 11px;
      color: var(--muted);
      margin-top: 2px;
    }}
    .prof-links-row {{
      margin-top: 10px;
      display: flex;
      flex-wrap: wrap;
      gap: 7px;
    }}
    .prof-link-card {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 6px 11px;
      border-radius: 999px;
      background: rgba(255, 255, 255, 0.06);
      border: 1px solid var(--border-strong);
      color: var(--text);
      font-size: 12.5px;
      font-weight: 500;
      text-decoration: none;
      cursor: pointer;
    }}
    .prof-link-card:active {{ transform: scale(0.97); }}

    /* Единая сетка публикаций в стиле TikTok */
    .tiktok-grid {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 4px;
    }}
    @media (min-width: 640px) {{
      .tiktok-grid {{ grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 6px; }}
    }}
    .tiktok-tile {{
      position: relative;
      aspect-ratio: 3 / 4;
      border-radius: 8px;
      overflow: hidden;
      background: var(--surface-2);
      border: 1px solid var(--border);
      cursor: pointer;
    }}
    .tiktok-tile img,
    .tiktok-tile video {{
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
    }}
    .tiktok-tile-top {{
      position: absolute;
      top: 6px;
      right: 6px;
      display: inline-flex;
      align-items: center;
      gap: 3px;
      padding: 2px 6px;
      border-radius: 999px;
      background: rgba(11, 11, 14, 0.72);
      color: #fff;
      font-size: 10.5px;
      font-weight: 600;
      backdrop-filter: blur(4px);
    }}
    .tiktok-tile-views {{
      position: absolute;
      left: 6px;
      bottom: 6px;
      display: inline-flex;
      align-items: center;
      gap: 3px;
      padding: 2px 6px;
      border-radius: 999px;
      background: rgba(11, 11, 14, 0.66);
      color: #fff;
      font-size: 11px;
      font-weight: 600;
    }}

    /* Модалка редактора профиля */
    .pe-section {{
      border-top: 1px solid var(--border);
      padding-top: 10px;
      display: flex;
      flex-direction: column;
      gap: 8px;
    }}
    .pe-title {{
      font-size: 13px;
      font-weight: 600;
      color: var(--text);
    }}
    .pe-pills {{
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
    }}
    .pe-swatch {{
      width: 28px;
      height: 28px;
      border-radius: 999px;
      border: 2px solid transparent;
      cursor: pointer;
      padding: 0;
    }}
    .pe-swatch.active {{ border-color: #fff; transform: scale(1.1); }}
    .pe-link-item {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      padding: 7px 10px;
      border-radius: 10px;
      background: var(--bg);
      border: 1px solid var(--border);
      font-size: 12.5px;
    }}
    .pe-range-row {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      font-size: 12px;
      color: var(--muted);
    }}
    .pe-range-row input[type="range"] {{ flex: 1; }}

    /* ===== v52: Единая система премиальных анимаций, улучшенные субтитры и режим reduced-motion ===== */
    :root {{
      --ease-spring: cubic-bezier(0.22, 1, 0.36, 1);
      --dur-fast: 150ms;
      --dur-med: 240ms;
    }}
    .btn, .icon-btn, .sort-chip, .tag-pill, .tab-btn, .react-pill, .mini-btn, .prof-link-card, .tiktok-tile {{
      transition: transform var(--dur-fast) var(--ease-spring), background-color var(--dur-fast) ease, border-color var(--dur-fast) ease, opacity var(--dur-fast) ease;
    }}
    .btn:active, .icon-btn:active, .sort-chip:active, .tag-pill:active, .tab-btn:active, .mini-btn:active {{
      transform: scale(0.95);
    }}
    .tiktok-tile:active {{
      transform: scale(0.975);
    }}
    @keyframes fpPop {{
      0% {{ transform: scale(1); }}
      45% {{ transform: scale(1.14); }}
      100% {{ transform: scale(1); }}
    }}
    .react-pill.active, #saveAlbumBtn.primary {{
      animation: fpPop 260ms var(--ease-spring);
    }}
    @keyframes fpViewIn {{
      from {{ opacity: 0; transform: translateY(6px); }}
      to {{ opacity: 1; transform: translateY(0); }}
    }}
    .view.active {{
      animation: fpViewIn var(--dur-med) var(--ease-spring);
    }}
    @keyframes fpSheetUp {{
      from {{ opacity: 0; transform: translateY(18px) scale(0.98); }}
      to {{ opacity: 1; transform: translateY(0) scale(1); }}
    }}
    .yt-sheet-backdrop.open .yt-sheet-card {{
      animation: fpSheetUp var(--dur-med) var(--ease-spring);
    }}
    /* Премиальные анимированные субтитры */
    .fp-sub-cue {{
      display: inline-block !important;
      opacity: 0;
      transform: translateY(6px) scale(0.98);
      pointer-events: none;
      backdrop-filter: blur(10px);
      -webkit-backdrop-filter: blur(10px);
      border: 1px solid rgba(255, 255, 255, 0.1);
      box-shadow: 0 6px 20px rgba(0, 0, 0, 0.45);
      letter-spacing: 0.01em;
      font-size: clamp(13px, 3.6vw, 19px);
      transition: opacity 180ms var(--ease-spring), transform 180ms var(--ease-spring);
    }}
    .fp-sub-cue.visible {{
      opacity: 1;
      transform: translateY(0) scale(1);
    }}
    /* Плавный double-tap зум фотографий */
    .carousel-slide img.fp-zoomable {{
      transition: transform var(--dur-med) var(--ease-spring);
      transform-origin: center center;
    }}
    .carousel-slide img.fp-zoomed {{
      transform: scale(2.05);
      cursor: zoom-out;
    }}
    /* Режим пониженного движения (системный или ручной переключатель для слабых Android) */
    body.reduced-motion *,
    body.reduced-motion *::before,
    body.reduced-motion *::after {{
      animation-duration: 0.01ms !important;
      animation-iteration-count: 1 !important;
      transition-duration: 0.01ms !important;
      scroll-behavior: auto !important;
    }}
    @media (prefers-reduced-motion: reduce) {{
      *, *::before, *::after {{
        animation-duration: 0.01ms !important;
        animation-iteration-count: 1 !important;
        transition-duration: 0.01ms !important;
      }}
    }}

    /* ===== v57 (FRANK 2.0): Крупная галерея без лишних рамок, строгий z-index / Safe Area, редакторы аватара, обложки и палитры ===== */
    .header {{
      z-index: 40 !important;
      padding-top: calc(10px + var(--fp-safe-top, 0px)) !important;
      padding-left: calc(14px + var(--fp-safe-left, 0px)) !important;
      padding-right: calc(14px + var(--fp-safe-right, 0px)) !important;
    }}
    .tabbar {{
      z-index: 60 !important;
      padding-bottom: calc(8px + var(--fp-safe-bottom, 0px)) !important;
      padding-left: calc(8px + var(--fp-safe-left, 0px)) !important;
      padding-right: calc(8px + var(--fp-safe-right, 0px)) !important;
    }}
    .lightbox {{
      z-index: 160 !important;
    }}
    .modal-backdrop {{
      z-index: 220 !important;
      padding: calc(12px + var(--fp-safe-top, 0px)) calc(12px + var(--fp-safe-right, 0px)) calc(12px + var(--fp-safe-bottom, 0px)) calc(12px + var(--fp-safe-left, 0px)) !important;
    }}
    .modal-card {{
      max-height: calc(var(--fp-vh, 100dvh) - var(--fp-safe-top, 0px) - var(--fp-safe-bottom, 0px) - 28px) !important;
    }}
    #avatarCropModal,
    #bannerCropModal {{
      z-index: 260 !important;
    }}
    #confirmModal {{
      z-index: 300 !important;
    }}
    .yt-sheet-backdrop {{
      z-index: 320 !important;
      padding: calc(10px + var(--fp-safe-top, 0px)) calc(10px + var(--fp-safe-right, 0px)) calc(10px + var(--fp-safe-bottom, 0px)) calc(10px + var(--fp-safe-left, 0px)) !important;
    }}
    .yt-sheet-card {{
      max-height: calc(var(--fp-vh, 100dvh) - var(--fp-safe-top, 0px) - var(--fp-safe-bottom, 0px) - 24px) !important;
      padding-bottom: calc(16px + var(--fp-safe-bottom, 0px)) !important;
    }}
    .toast {{
      z-index: 400 !important;
      bottom: calc(82px + var(--fp-safe-bottom, 0px)) !important;
    }}

    /* Не позволяем браузеру восстанавливать старую позицию ленты внутри открытой публикации. */
    html, body {{ overflow-anchor: none; }}
    #viewAlbum {{ overflow-anchor: none; }}
    #viewAlbum #albumContentWrap {{ overflow-anchor: none; }}
    .fp-img-retry-box {{
      position: absolute;
      inset: 0;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 8px;
      padding: 14px;
      text-align: center;
      background: rgba(10, 12, 18, 0.88);
      color: var(--muted, #9aa4b2);
      font-size: 12px;
      z-index: 4;
    }}

    /* 1. Галерея (v58): адаптивная высота контейнера под пропорции фото/видео — без пустых чёрных полос сверху и снизу */
    #viewAlbum .album-stage {{
      margin: 0 -10px;
      width: calc(100% + 20px);
      border: none;
      border-radius: 12px;
      height: auto;
      min-height: 160px;
      max-height: min(78dvh, calc(var(--fp-vh, 100dvh) - 165px));
      background: #050506;
      transition: height 220ms cubic-bezier(0.22, 1, 0.36, 1);
    }}
    #viewAlbum .album-stage.no-height-anim {{
      transition: none !important;
    }}
    #viewAlbum .carousel-slide img {{
      width: 100%;
      height: 100%;
      max-width: 100%;
      max-height: 100%;
      object-fit: contain;
      object-position: center;
      padding: 0;
      margin: 0 auto;
      user-select: none;
      -webkit-user-drag: none;
    }}
    #viewAlbum .carousel-slide video {{
      max-width: 100%;
      max-height: 100%;
      width: 100%;
      height: 100%;
      object-fit: contain;
    }}
    #viewAlbum .dots-bar {{
      padding: 6px 0 0;
    }}
    #viewAlbum .thumbs-row {{
      padding: 8px 0 2px;
      gap: 6px;
    }}
    #viewAlbum .thumb-btn {{
      width: 50px;
      height: 50px;
      border-radius: 8px;
    }}
    #lightbox.open .carousel-slide img {{
      width: 100%;
      height: 100%;
      max-width: 100vw;
      max-height: var(--fp-vh, 100dvh);
      object-fit: contain;
      object-position: center;
    }}
    #stagePrev,
    #stageNext {{
      display: none !important;
    }}
    #stageTrack .carousel-slide {{
      contain: layout paint style;
    }}
    #lightboxTrack.carousel-track {{
      scroll-behavior: auto !important;
      -webkit-overflow-scrolling: touch;
      overscroll-behavior-y: contain !important;
      will-change: scroll-position;
    }}
    #lightboxTrack .carousel-slide {{
      contain: layout paint style;
      transform: translate3d(0, 0, 0);
      backface-visibility: hidden;
    }}
    #lightboxTrack .carousel-slide img {{
      transform: translate3d(0, 0, 0);
      backface-visibility: hidden;
    }}

    /* Ненавязчивые подсказки направления и короткое размытие при перелистывании. */
    .media-swipe-hint {{
      position: absolute; z-index: 18; display: flex; align-items: center; justify-content: center;
      gap: 9px; padding: 7px 11px; border: 1px solid rgba(255,255,255,.12);
      border-radius: 999px; background: rgba(12,13,17,.34); color: rgba(255,255,255,.58);
      font-size: 11px; font-weight: 500; opacity: 0; pointer-events: none;
      transition: opacity 260ms ease; backdrop-filter: blur(7px); -webkit-backdrop-filter: blur(7px);
    }}
    .media-swipe-hint.is-visible {{ opacity: 1; }}
    .stage-swipe-hint {{ left: 50%; bottom: 13px; transform: translateX(-50%); }}
    .lightbox-swipe-hint {{ left: 50%; top: 50%; transform: translate(-50%,-50%); }}
    .swipe-hint-arrows {{ display: inline-flex; align-items: center; gap: 7px; font-size: 23px; line-height: .8; font-weight: 400; color: rgba(255,255,255,.62); }}
    .swipe-hint-arrows i {{ font-style: normal; opacity: .7; }}
    .swipe-hint-arrows.vertical {{ flex-direction: column; gap: 2px; font-size: 18px; }}
    #stageTrack .carousel-slide, #lightboxTrack .carousel-slide {{ transition: filter 90ms cubic-bezier(.2,.8,.2,1), opacity 90ms cubic-bezier(.2,.8,.2,1); }}
    #stageTrack.is-swiping .carousel-slide,
    #lightboxTrack.is-swiping .carousel-slide {{ filter: blur(1.6px); opacity: .84; }}
    #stageTrack.is-swiping .carousel-slide img,
    #stageTrack.is-swiping .carousel-slide video,
    #lightboxTrack.is-swiping .carousel-slide img,
    #lightboxTrack.is-swiping .carousel-slide video,
    #lightboxTrack.is-swiping .carousel-slide .fp-video-wrap {{
      filter: blur(1.6px); opacity: .86;
      transition: filter 90ms cubic-bezier(.2,.8,.2,1), opacity 90ms cubic-bezier(.2,.8,.2,1);
    }}
    #stageTrack .carousel-slide img,
    #stageTrack .carousel-slide video,
    #lightboxTrack .carousel-slide img,
    #lightboxTrack .carousel-slide video,
    #lightboxTrack .carousel-slide .fp-video-wrap {{
      transition: filter 90ms cubic-bezier(.2,.8,.2,1), opacity 90ms cubic-bezier(.2,.8,.2,1);
    }}
    /* Кастомная цветовая палитра профиля */
    .prof-shell {{
      background: var(--prof-bg, var(--surface));
      color: var(--prof-text, var(--text));
    }}
    .prof-shell .prof-name-line,
    .prof-shell .prof-bio {{
      color: var(--prof-text, var(--text));
    }}
    .prof-shell .prof-stat-pill,
    .prof-shell .prof-link-card {{
      background: var(--prof-card, rgba(255, 255, 255, 0.05));
    }}
    .prof-shell .fp-av-wrap .avatar {{
      border-color: var(--prof-avatar, var(--surface)) !important;
    }}
    .prof-shell .fp-av-frame {{
      border-color: var(--prof-frame, currentColor);
    }}
    .prof-shell .prof-deco-row {{
      border-color: var(--prof-avatar, rgba(255, 255, 255, 0.14));
    }}

    /* Редактор палитры (color picker + HEX + RGB/HSL) */
    .pal-editor-box {{
      display: flex;
      flex-direction: column;
      gap: 8px;
      padding: 10px;
      border-radius: 12px;
      background: var(--bg);
      border: 1px solid var(--border);
    }}
    .pal-controls-row {{
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }}
    .pal-color-input {{
      width: 44px;
      height: 36px;
      padding: 2px;
      border-radius: 10px;
      border: 1px solid var(--border-strong);
      background: var(--surface);
      cursor: pointer;
    }}
    .pal-hex-input {{
      width: 108px;
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      text-transform: uppercase;
      font-size: 13px;
    }}
    .pal-meta-readout {{
      font-size: 11.5px;
      color: var(--muted);
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    }}

    /* Редактор аватарки в стиле TikTok */
    .crop-stage-wrap {{
      position: relative;
      width: 264px;
      height: 264px;
      margin: 4px auto;
      border-radius: 16px;
      overflow: hidden;
      background: #09090c;
      touch-action: none;
      user-select: none;
      cursor: grab;
      border: 1px solid var(--border-strong);
    }}
    .crop-stage-wrap:active {{ cursor: grabbing; }}
    .crop-stage-img {{
      position: absolute;
      left: 50%;
      top: 50%;
      max-width: none;
      max-height: none;
      pointer-events: none;
      transform-origin: center center;
      will-change: transform;
    }}
    .crop-circle-mask {{
      position: absolute;
      inset: 0;
      pointer-events: none;
      background: radial-gradient(circle 106px at 50% 50%, transparent 105px, rgba(0, 0, 0, 0.68) 107px);
    }}
    .crop-circle-ring {{
      position: absolute;
      left: 50%;
      top: 50%;
      width: 212px;
      height: 212px;
      transform: translate(-50%, -50%);
      border-radius: 50%;
      border: 2px solid rgba(255, 255, 255, 0.92);
      box-shadow: 0 0 0 1px rgba(0, 0, 0, 0.45);
      pointer-events: none;
    }}

    /* Редактор обложки профиля с безопасной областью */
    .banner-crop-stage {{
      position: relative;
      width: 100%;
      height: 156px;
      border-radius: 14px;
      overflow: hidden;
      background: #09090c;
      touch-action: none;
      user-select: none;
      cursor: grab;
      border: 1px solid var(--border-strong);
    }}
    .banner-crop-stage:active {{ cursor: grabbing; }}
    .banner-safe-zone {{
      position: absolute;
      left: 12%;
      right: 12%;
      top: 14%;
      bottom: 22%;
      border: 1.5px dashed rgba(255, 255, 255, 0.78);
      border-radius: 10px;
      pointer-events: none;
      display: flex;
      align-items: flex-start;
      justify-content: flex-end;
      padding: 4px 7px;
    }}
    .banner-safe-zone span {{
      font-size: 10px;
      font-weight: 600;
      color: rgba(255, 255, 255, 0.88);
      background: rgba(0, 0, 0, 0.56);
      padding: 2px 6px;
      border-radius: 999px;
    }}
    .banner-avatar-ghost {{
      position: absolute;
      left: 14px;
      bottom: -18px;
      width: 56px;
      height: 56px;
      border-radius: 50%;
      background: rgba(20, 22, 28, 0.85);
      border: 3px solid var(--surface);
      pointer-events: none;
    }}

    /* ===== v61: Настоящий Immersive Fullscreen (скрытие системных панелей и баров приложения, плавное открытие/закрытие) ===== */
    body.lightbox-open .header,
    body.lightbox-open .tabbar {{
      display: none !important;
    }}
    body.lightbox-open {{
      overflow: hidden !important;
      padding-bottom: 0 !important;
      background: #000 !important;
    }}
    #lightbox {{
      opacity: 0;
      transform: scale(0.985);
      transition: opacity 180ms ease, transform 200ms cubic-bezier(0.22, 1, 0.36, 1);
      pointer-events: none;
    }}
    #lightbox.open {{
      opacity: 1;
      transform: scale(1);
      pointer-events: auto;
      background: #000 !important;
      inset: 0 !important;
      width: 100vw !important;
      height: 100dvh !important;
    }}

    /* ===== v60: Полноценный зум фото (pinch + double-tap + pan), 18+ настройки и Сохранённые в профиле ===== */
    #lightboxTrack.is-photo-zoomed {{
      overflow-y: hidden !important;
      touch-action: none !important;
    }}
    .carousel-slide img.fp-zoomable {{
      touch-action: pan-y;
      will-change: transform;
      transform-origin: center center;
    }}
    .carousel-slide img.fp-zoomable.is-zoomed {{
      touch-action: none !important;
      cursor: grab;
    }}
    .carousel-slide img.fp-zoomable.is-zoomed:active {{
      cursor: grabbing;
    }}
    .carousel-slide img.fp-zoomable.is-zoom-anim {{
      transition: transform 200ms cubic-bezier(0.22, 1, 0.36, 1);
    }}
    .tiktok-tile-unsave {{
      position: absolute;
      top: 6px;
      left: 6px;
      z-index: 4;
      width: 26px;
      height: 26px;
      border-radius: 999px;
      border: 1px solid rgba(255, 255, 255, 0.24);
      background: rgba(11, 11, 14, 0.78);
      color: #fff;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      padding: 0;
      backdrop-filter: blur(4px);
    }}
    .tiktok-tile-unsave:active {{ transform: scale(0.9); }}
    .nsfw-badge {{
      display: inline-flex;
      align-items: center;
      padding: 2px 7px;
      border-radius: 999px;
      background: rgba(239, 68, 68, 0.18);
      border: 1px solid rgba(239, 68, 68, 0.45);
      color: #fca5a5;
      font-size: 11px;
      font-weight: 700;
    }}

    /* ===== v62: Верхнее меню-гамбургер возле уведомлений ===== */
    .top-menu-wrap {{
      position: relative;
      display: inline-flex;
      align-items: center;
    }}
    .top-menu-dropdown {{
      position: fixed;
      top: calc(54px + var(--fp-safe-top, 0px));
      right: calc(12px + var(--fp-safe-right, 0px));
      width: min(256px, calc(100vw - 24px));
      background: var(--surface);
      border: 1px solid var(--border-strong);
      border-radius: 14px;
      padding: 6px;
      box-shadow: 0 14px 36px rgba(0, 0, 0, 0.48);
      z-index: 190;
      display: flex;
      flex-direction: column;
      gap: 2px;
      opacity: 0;
      visibility: hidden;
      pointer-events: none;
      transform: translateY(-6px) scale(0.97);
      transform-origin: top right;
      transition: opacity 160ms ease, transform 180ms cubic-bezier(0.22, 1, 0.36, 1), visibility 160ms ease;
    }}
    .top-menu-dropdown.open {{
      opacity: 1;
      visibility: visible;
      pointer-events: auto;
      transform: translateY(0) scale(1);
    }}
    .top-menu-item {{
      width: 100%;
      display: flex;
      align-items: center;
      gap: 10px;
      padding: 10px 12px;
      border: none;
      border-radius: 10px;
      background: transparent;
      color: var(--text);
      font-size: 14px;
      font-weight: 500;
      text-align: left;
      cursor: pointer;
      transition: background-color 140ms ease;
    }}
    .top-menu-item:hover,
    .top-menu-item:active {{
      background: var(--surface-2);
    }}
    .top-menu-backdrop {{
      position: fixed;
      inset: 0;
      z-index: 185;
      display: none;
      background: transparent;
    }}
    .top-menu-backdrop.open {{
      display: block;
    }}

    /* ===== v63: Нижняя навигация (3 равные кнопки), 4 иконки вкладок профиля, страница настроек ===== */
    .tabbar {{
      display: grid !important;
      grid-template-columns: repeat(3, minmax(0, 1fr)) !important;
      width: 100% !important;
      left: 0 !important;
      right: 0 !important;
      box-sizing: border-box !important;
      gap: 4px;
      padding: 6px calc(6px + var(--fp-safe-right, 0px)) calc(8px + max(env(safe-area-inset-bottom), var(--fp-safe-bottom, 0px))) calc(6px + var(--fp-safe-left, 0px)) !important;
    }}
    .tab-btn {{
      width: 100% !important;
      min-width: 0 !important;
      min-height: 50px;
      justify-content: center;
      align-items: center;
      gap: 4px;
      font-size: 11.5px;
      padding: 6px 4px;
      border-radius: 12px;
      box-sizing: border-box;
    }}
    .tab-btn .ic {{
      width: 24px !important;
      height: 24px !important;
    }}
    .tab-btn.active {{
      color: var(--text) !important;
      font-weight: 600;
      background: rgba(255, 255, 255, 0.08);
    }}
    [data-theme="light"] .tab-btn.active {{
      background: rgba(0, 0, 0, 0.06);
    }}
    .prof-icon-tabs {{
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      width: 100%;
      gap: 6px;
      padding: 4px;
      margin: 12px 0 10px;
      border-radius: 14px;
      background: var(--surface);
      border: 1px solid var(--border);
      box-sizing: border-box;
    }}
    .prof-icon-tab {{
      display: flex;
      align-items: center;
      justify-content: center;
      width: 100%;
      min-width: 0;
      min-height: 44px;
      padding: 8px 0;
      border: none;
      border-radius: 10px;
      background: transparent;
      color: var(--muted);
      cursor: pointer;
      transition: background-color 180ms ease, color 180ms ease, transform 160ms ease, box-shadow 180ms ease;
    }}
    .prof-icon-tab .ic {{
      width: 22px;
      height: 22px;
    }}
    .prof-icon-tab.active {{
      background: var(--text);
      color: var(--bg);
      box-shadow: 0 2px 8px rgba(0, 0, 0, 0.18);
    }}
    .prof-icon-tab:active {{
      transform: scale(0.95);
    }}
    @keyframes fpTabFade {{
      from {{ opacity: 0; transform: translateY(4px); }}
      to {{ opacity: 1; transform: translateY(0); }}
    }}
    .prof-tab-pane {{
      animation: fpTabFade 180ms ease;
    }}

    /* ===== v64: Интерактивный стек медиа + «+», иконки в карточке профиля, 2-кнопочная навигация, immersive lightbox ===== */
    .tabbar {{
      grid-template-columns: repeat(3, minmax(0, 1fr)) !important;
    }}
    .prof-head-row {{
      display: flex;
      align-items: flex-end;
      justify-content: space-between;
      gap: 10px;
      width: 100%;
    }}
    .prof-card-actions {{
      display: inline-flex;
      align-items: center;
      gap: 8px;
      flex-shrink: 0;
      margin-bottom: 4px;
    }}
    .prof-card-icon-btn {{
      width: 38px;
      height: 38px;
      border-radius: 12px;
      border: 1px solid var(--border-strong);
      background: var(--surface);
      color: var(--text);
      display: inline-flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      padding: 0;
      transition: transform 160ms var(--ease-spring), background-color 160ms ease, border-color 160ms ease;
    }}
    .prof-card-icon-btn .ic {{
      width: 18px;
      height: 18px;
    }}
    .prof-card-icon-btn:active {{
      transform: scale(0.92);
    }}
    @media (max-width: 370px) {{
      .prof-card-icon-btn {{
        width: 34px;
        height: 34px;
        border-radius: 10px;
      }}
      .prof-card-actions {{
        gap: 6px;
      }}
    }}

    /* Компактный блок галереи со стеком карточек и минималистичной кнопкой «+» */
    .gallery-stack-dock {{
      display: flex;
      flex-direction: column;
      gap: 10px;
      margin-bottom: 12px;
      padding: 12px;
      border-radius: 16px;
      background: var(--surface);
      border: 1px solid var(--border);
    }}
    .gallery-stack-bar {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }}
    .gallery-stack-left {{
      display: flex;
      align-items: center;
      gap: 14px;
      min-width: 0;
      flex: 1;
      cursor: pointer;
      -webkit-tap-highlight-color: transparent;
    }}
    .media-stack-btn {{
      position: relative;
      width: 72px;
      height: 72px;
      flex-shrink: 0;
      border: none;
      background: transparent;
      padding: 0;
      cursor: pointer;
    }}
    .media-stack-card {{
      position: absolute;
      inset: 4px;
      border-radius: 12px;
      overflow: hidden;
      background: var(--bg);
      border: 1.5px solid rgba(255, 255, 255, 0.14);
      box-shadow: 0 6px 16px rgba(0, 0, 0, 0.36);
      transform-origin: center center;
      transition: transform 320ms cubic-bezier(0.22, 1, 0.36, 1), opacity 260ms ease, box-shadow 260ms ease;
      will-change: transform, opacity;
    }}
    .media-stack-card img,
    .media-stack-card video {{
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
    }}
    .media-stack-card.layer-0 {{ z-index: 4; transform: translate3d(0, 0, 0) rotate(0deg) scale(1); }}
    .media-stack-card.layer-1 {{ z-index: 3; transform: translate3d(7px, -3px, 0) rotate(5deg) scale(0.95); opacity: 0.92; }}
    .media-stack-card.layer-2 {{ z-index: 2; transform: translate3d(-6px, -4px, 0) rotate(-6deg) scale(0.90); opacity: 0.82; }}
    .media-stack-card.layer-3 {{ z-index: 1; transform: translate3d(3px, -7px, 0) rotate(9deg) scale(0.85); opacity: 0.68; }}
    .media-stack-btn.is-expanded .media-stack-card.layer-0 {{ transform: translate3d(-3px, 2px, 0) rotate(-3deg) scale(1.03); box-shadow: 0 10px 22px rgba(0,0,0,0.45); }}
    .media-stack-btn.is-expanded .media-stack-card.layer-1 {{ transform: translate3d(12px, -6px, 0) rotate(10deg) scale(0.96); }}
    .media-stack-btn.is-expanded .media-stack-card.layer-2 {{ transform: translate3d(-11px, -6px, 0) rotate(-11deg) scale(0.92); }}
    .media-stack-badge {{
      position: absolute;
      right: -2px;
      bottom: -2px;
      z-index: 6;
      min-width: 22px;
      height: 22px;
      padding: 0 6px;
      border-radius: 999px;
      background: var(--text);
      color: var(--bg);
      font-size: 11px;
      font-weight: 700;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      box-shadow: 0 2px 8px rgba(0, 0, 0, 0.35);
    }}
    .media-stack-empty-card {{
      position: absolute;
      inset: 4px;
      border-radius: 12px;
      border: 1.5px dashed var(--border-strong);
      background: rgba(255, 255, 255, 0.03);
      color: var(--muted);
      display: flex;
      align-items: center;
      justify-content: center;
    }}
    .gallery-stack-meta {{
      min-width: 0;
      display: flex;
      flex-direction: column;
      gap: 2px;
    }}
    .gallery-stack-title {{
      font-size: 14px;
      font-weight: 600;
      color: var(--text);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }}
    .gallery-stack-sub {{
      font-size: 12px;
      color: var(--muted);
    }}
    .gallery-add-plus-btn {{
      width: 44px;
      height: 44px;
      flex-shrink: 0;
      border-radius: 14px;
      border: 1px solid var(--border-strong);
      background: var(--text);
      color: var(--bg);
      display: inline-flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      padding: 0;
      box-shadow: 0 4px 12px rgba(0, 0, 0, 0.25);
      transition: transform 160ms var(--ease-spring), opacity 160ms ease;
    }}
    .gallery-add-plus-btn .ic {{
      width: 22px;
      height: 22px;
    }}
    .gallery-add-plus-btn:active {{
      transform: scale(0.92);
    }}
    .stack-expand-drawer {{
      display: grid;
      grid-template-rows: 0fr;
      opacity: 0;
      transition: grid-template-rows 300ms cubic-bezier(0.22, 1, 0.36, 1), opacity 240ms ease;
    }}
    .stack-expand-drawer.is-open {{
      grid-template-rows: 1fr;
      opacity: 1;
    }}
    .stack-expand-inner {{
      overflow: hidden;
    }}
    .stack-expand-head {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 4px 0 8px;
      border-top: 1px solid var(--border);
      font-size: 12.5px;
      color: var(--muted);
    }}
    .stack-expanded-grid {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 6px;
      padding-bottom: 4px;
    }}
    .stack-expanded-tile {{
      position: relative;
      aspect-ratio: 1 / 1;
      border-radius: 10px;
      overflow: hidden;
      background: var(--bg);
      border: 1px solid var(--border);
      cursor: pointer;
      transform: scale(0.94);
      opacity: 0;
      transition: transform 280ms cubic-bezier(0.22, 1, 0.36, 1), opacity 240ms ease;
    }}
    .stack-expand-drawer.is-open .stack-expanded-tile {{
      transform: scale(1);
      opacity: 1;
    }}
    .stack-expanded-tile img {{
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
    }}

    /* True edge-to-edge immersive fullscreen */
    body.lightbox-open {{
      padding: 0 !important;
      margin: 0 !important;
    }}
    #lightbox.open {{
      position: fixed !important;
      inset: 0 !important;
      width: 100vw !important;
      height: 100dvh !important;
      padding: 0 !important;
      margin: 0 !important;
      background: #000 !important;
    }}

    /* ===== v68: Индикатор буферизации и состояния ошибки видеоплеера ===== */
    @keyframes fpSpin {{
      to {{ transform: rotate(360deg); }}
    }}
    .fp-spin {{
      width: 20px;
      height: 20px;
      border-radius: 50%;
      border: 2.5px solid rgba(255, 255, 255, 0.28);
      border-top-color: #ffffff;
      animation: fpSpin 0.75s linear infinite;
      display: inline-block;
    }}
    .fp-video-wrap.is-loading .fp-video-center-btn {{
      opacity: 1 !important;
      pointer-events: auto !important;
    }}
    .fp-video-err-pill {{
      position: absolute;
      left: 50%;
      top: 50%;
      transform: translate(-50%, calc(-50% + 44px));
      z-index: 12;
      max-width: 86%;
      padding: 6px 12px;
      border-radius: 10px;
      background: rgba(185, 28, 28, 0.88);
      color: #ffffff;
      font-size: 12px;
      font-weight: 500;
      text-align: center;
      display: none;
      pointer-events: none;
    }}
    .fp-video-wrap.is-error .fp-video-err-pill {{
      display: block;
    }}

    /* ===== v69: Компактная верхняя панель загрузки с плюсиком «+» вместо большой плашки ===== */
    .upload-top-media-bar {{
      display: flex;
      align-items: center;
      gap: 10px;
      padding: 10px;
      border-radius: 14px;
      background: rgba(255, 255, 255, 0.03);
      border: 1px solid var(--border);
      overflow-x: auto;
      scrollbar-width: none;
    }}
    .upload-top-media-bar::-webkit-scrollbar {{
      display: none;
    }}
    .upload-top-plus-btn {{
      width: 78px;
      height: 168px;
      flex-shrink: 0;
      border-radius: 14px;
      border: 1.5px dashed var(--border-strong);
      background: rgba(255, 255, 255, 0.05);
      color: var(--text);
      display: inline-flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      padding: 0;
      transition: transform 150ms ease, background-color 150ms ease, border-color 150ms ease;
    }}
    .upload-top-plus-btn .ic {{
      width: 26px;
      height: 26px;
    }}
    .upload-top-plus-btn:active {{
      transform: scale(0.93);
    }}
    .upload-top-media-bar .upload-list {{
      display: flex;
      flex-wrap: nowrap;
      gap: 8px;
      margin: 0;
    }}
    .upload-top-media-bar .upload-item {{
      width: 168px;
      height: 168px;
      flex-shrink: 0;
      border-radius: 14px;
    }}

    /* v108: Премиальный музыкальный блок профиля, единые SVG-иконки и страница композиции */
    @keyframes fpEqBar {{
      0%, 100% {{ transform: scaleY(0.24); }}
      50% {{ transform: scaleY(1); }}
    }}
    @keyframes fpCoverBreath {{
      0%, 100% {{ transform: scale(1.035); }}
      50% {{ transform: scale(1.065); }}
    }}
    .prof-music-card {{
      margin-top: 10px;
      padding: 11px 13px;
      border-radius: 16px;
      background: rgba(255,255,255,0.045);
      backdrop-filter: blur(12px);
      -webkit-backdrop-filter: blur(12px);
      border: 1px solid var(--border);
      display: flex;
      flex-direction: column;
      gap: 9px;
      cursor: pointer;
      transition: border-color 0.28s cubic-bezier(0.22, 1, 0.36, 1),
                  background 0.28s cubic-bezier(0.22, 1, 0.36, 1),
                  box-shadow 0.32s cubic-bezier(0.22, 1, 0.36, 1),
                  transform 0.18s ease;
    }}
    .prof-music-card:active {{
      transform: scale(0.992);
    }}
    .prof-music-card.is-playing {{
      border-color: color-mix(in srgb, var(--prof-accent, var(--accent, #38bdf8)) 52%, var(--border));
      background: linear-gradient(135deg, rgba(255,255,255,0.065), rgba(255,255,255,0.03));
      box-shadow: 0 8px 26px rgba(0,0,0,0.28), 0 0 0 1px rgba(255,255,255,0.04) inset;
    }}
    .prof-music-top {{
      display: flex;
      align-items: center;
      gap: 11px;
      min-width: 0;
    }}
    .prof-music-cover {{
      position: relative;
      width: 46px;
      height: 46px;
      border-radius: 12px;
      flex: 0 0 46px;
      overflow: hidden;
      background: linear-gradient(135deg, rgba(56,189,248,0.20), rgba(168,85,247,0.24));
      border: 1px solid rgba(255,255,255,0.10);
      display: flex;
      align-items: center;
      justify-content: center;
      color: var(--text);
      transition: transform 0.35s cubic-bezier(0.22, 1, 0.36, 1),
                  box-shadow 0.35s cubic-bezier(0.22, 1, 0.36, 1);
      will-change: transform;
    }}
    .prof-music-card.is-playing .prof-music-cover {{
      animation: fpCoverBreath 3.2s ease-in-out infinite;
      box-shadow: 0 4px 18px color-mix(in srgb, var(--prof-accent, var(--accent, #38bdf8)) 38%, transparent);
    }}
    .prof-music-cover img {{
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
    }}
    .prof-music-cover-eq {{
      position: absolute;
      inset: 0;
      background: rgba(8, 10, 16, 0.42);
      display: flex;
      align-items: center;
      justify-content: center;
      opacity: 0;
      transition: opacity 0.25s ease;
      pointer-events: none;
    }}
    .prof-music-card.is-playing .prof-music-cover-eq {{
      opacity: 1;
    }}
    .fp-eq-bars {{
      display: inline-flex;
      align-items: flex-end;
      gap: 2.5px;
      height: 14px;
    }}
    .fp-eq-bars span {{
      width: 2.5px;
      height: 100%;
      border-radius: 2px;
      background: #fff;
      transform-origin: bottom center;
      transform: scaleY(0.26);
      animation: fpEqBar 0.85s ease-in-out infinite;
      animation-play-state: paused;
      will-change: transform;
    }}
    .fp-eq-bars span:nth-child(2) {{ animation-delay: 0.16s; animation-duration: 0.72s; }}
    .fp-eq-bars span:nth-child(3) {{ animation-delay: 0.32s; animation-duration: 0.94s; }}
    .fp-eq-bars span:nth-child(4) {{ animation-delay: 0.08s; animation-duration: 0.78s; }}
    .is-playing .fp-eq-bars span {{
      animation-play-state: running;
    }}
    .prof-music-meta {{
      flex: 1 1 auto;
      min-width: 0;
    }}
    .prof-music-title-row {{
      display: flex;
      align-items: center;
      gap: 6px;
      min-width: 0;
    }}
    .prof-music-title {{
      font-size: 13.5px;
      font-weight: 700;
      color: var(--text);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }}
    .prof-music-artist {{
      font-size: 11.5px;
      color: var(--muted);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      margin-top: 2px;
    }}
    .prof-music-nav {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      flex: 0 0 auto;
    }}
    .prof-music-btn {{
      width: 32px;
      height: 32px;
      border-radius: 999px;
      border: 1px solid rgba(255,255,255,0.10);
      background: rgba(255,255,255,0.06);
      color: var(--text);
      display: inline-flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      padding: 0;
      transition: transform 0.16s cubic-bezier(0.22, 1, 0.36, 1), background 0.2s ease, border-color 0.2s ease;
    }}
    .prof-music-btn:active {{
      transform: scale(0.9);
    }}
    .prof-music-btn.play {{
      position: relative;
      width: 38px;
      height: 38px;
      background: var(--prof-accent, var(--accent, #fff));
      color: #0b0b0d;
      border-color: transparent;
      box-shadow: 0 4px 14px rgba(0,0,0,0.28);
    }}
    .fp-play-morph {{
      position: relative;
      width: 18px;
      height: 18px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
    }}
    .fp-play-morph svg {{
      position: absolute;
      inset: 0;
      width: 100%;
      height: 100%;
      transition: opacity 0.22s cubic-bezier(0.22, 1, 0.36, 1),
                  transform 0.26s cubic-bezier(0.22, 1, 0.36, 1);
    }}
    .fp-play-morph .ic-play {{ opacity: 1; transform: scale(1) rotate(0deg); }}
    .fp-play-morph .ic-pause {{ opacity: 0; transform: scale(0.65) rotate(-25deg); }}
    .is-playing .fp-play-morph .ic-play {{ opacity: 0; transform: scale(0.65) rotate(25deg); }}
    .is-playing .fp-play-morph .ic-pause {{ opacity: 1; transform: scale(1) rotate(0deg); }}

    .prof-music-controls {{
      display: flex;
      align-items: center;
      gap: 9px;
      font-size: 11px;
      font-variant-numeric: tabular-nums;
      color: var(--muted);
    }}
    .prof-music-seek {{
      -webkit-appearance: none;
      appearance: none;
      flex: 1 1 auto;
      height: 4px;
      border-radius: 999px;
      background: linear-gradient(
        to right,
        var(--prof-accent, var(--accent, #38bdf8)) 0%,
        var(--prof-accent, var(--accent, #38bdf8)) var(--seek-pct, 0%),
        rgba(255,255,255,0.14) var(--seek-pct, 0%),
        rgba(255,255,255,0.14) 100%
      );
      outline: none;
      cursor: pointer;
    }}
    .prof-music-seek::-webkit-slider-thumb {{
      -webkit-appearance: none;
      appearance: none;
      width: 12px;
      height: 12px;
      border-radius: 50%;
      background: #fff;
      box-shadow: 0 1px 6px rgba(0,0,0,0.45);
      transition: transform 0.16s ease;
    }}
    .prof-music-seek:active::-webkit-slider-thumb {{
      transform: scale(1.25);
    }}

    /* Полноэкранная страница композиции (v108) */
    .track-modal-card {{
      max-width: 430px;
      width: 100%;
      padding: 18px 18px 22px;
      border-radius: 24px;
      background: rgba(16, 17, 23, 0.94);
      backdrop-filter: blur(24px);
      -webkit-backdrop-filter: blur(24px);
      border: 1px solid rgba(255,255,255,0.10);
      display: flex;
      flex-direction: column;
      gap: 16px;
      position: relative;
      overflow: hidden;
    }}
    .track-modal-head {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
    }}
    .track-modal-art-wrap {{
      position: relative;
      width: 220px;
      height: 220px;
      margin: 4px auto 2px;
      border-radius: 22px;
      overflow: hidden;
      background: linear-gradient(135deg, rgba(56,189,248,0.22), rgba(168,85,247,0.28));
      border: 1px solid rgba(255,255,255,0.12);
      display: flex;
      align-items: center;
      justify-content: center;
      color: var(--text);
      box-shadow: 0 18px 44px rgba(0,0,0,0.48);
      transition: transform 0.4s cubic-bezier(0.22, 1, 0.36, 1),
                  box-shadow 0.4s cubic-bezier(0.22, 1, 0.36, 1);
      will-change: transform;
    }}
    .track-modal-card.is-playing .track-modal-art-wrap {{
      animation: fpCoverBreath 3.4s ease-in-out infinite;
      box-shadow: 0 22px 54px color-mix(in srgb, var(--prof-accent, var(--accent, #38bdf8)) 32%, rgba(0,0,0,0.65));
    }}
    .track-modal-art-wrap img {{
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
    }}
    .track-modal-info {{
      text-align: center;
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 4px;
    }}
    .track-modal-title {{
      font-size: 19px;
      font-weight: 800;
      letter-spacing: -0.02em;
      color: var(--text);
      max-width: 100%;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }}
    .track-modal-artist {{
      font-size: 13.5px;
      color: var(--muted);
    }}
    .track-modal-badges {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 6px;
      flex-wrap: wrap;
      margin-top: 4px;
    }}
    .track-meta-pill {{
      font-size: 11px;
      color: var(--muted);
      padding: 3px 8px;
      border-radius: 999px;
      background: rgba(255,255,255,0.06);
      border: 1px solid rgba(255,255,255,0.08);
    }}
    .track-modal-controls {{
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 18px;
      margin-top: 2px;
    }}
    .track-modal-controls .prof-music-btn {{
      width: 44px;
      height: 44px;
    }}
    .track-modal-controls .prof-music-btn.play {{
      width: 58px;
      height: 58px;
    }}
    .track-modal-controls .fp-play-morph {{
      width: 24px;
      height: 24px;
    }}
    .track-modal-actions {{
      display: flex;
      align-items: center;
      gap: 8px;
    }}
    .track-playlist-mini {{
      display: flex;
      flex-direction: column;
      gap: 6px;
      max-height: 148px;
      overflow-y: auto;
      padding-top: 4px;
      border-top: 1px solid rgba(255,255,255,0.08);
    }}
    .track-playlist-row {{
      display: flex;
      align-items: center;
      gap: 9px;
      padding: 7px 9px;
      border-radius: 11px;
      background: rgba(255,255,255,0.03);
      border: 1px solid transparent;
      cursor: pointer;
      transition: background 0.18s ease, border-color 0.18s ease;
    }}
    .track-playlist-row.active {{
      background: rgba(255,255,255,0.08);
      border-color: color-mix(in srgb, var(--prof-accent, var(--accent, #38bdf8)) 48%, transparent);
    }}
    .comment-author-link {{
      cursor: pointer;
      transition: opacity 0.15s ease;
    }}
    .comment-author-link:hover {{
      opacity: 0.8;
      text-decoration: underline;
    }}
    .comment-handle {{
      font-size: 11px;
      color: var(--muted);
      font-weight: 400;
    }}
    .comment-edited-tag {{
      font-size: 10.5px;
      color: var(--muted);
      font-style: italic;
    }}
    .comment-edit-box {{
      display: flex;
      flex-direction: column;
      gap: 6px;
      margin-top: 6px;
    }}
    .pe-track-item {{
      display: flex;
      align-items: center;
      gap: 8px;
      padding: 8px;
      border-radius: 12px;
      background: rgba(255,255,255,0.035);
      border: 1px solid var(--border);
    }}
    .pe-track-item.primary {{
      border-color: var(--accent, #38bdf8);
    }}
    .pe-track-info {{
      flex: 1 1 auto;
      min-width: 0;
    }}
    .pe-track-actions {{
      display: inline-flex;
      align-items: center;
      gap: 4px;
      flex-shrink: 0;
    }}
  
    /* FrankPhoto snow layers */
    .snow-canvas {{ position:fixed; inset:0; width:100%; height:100%; pointer-events:none; display:none; }}
    #snowBackgroundCanvas {{ z-index:0; }} #snowOverlayCanvas {{ z-index:2; }}
    .snow-canvas.is-active {{ display:block; }}
    .header, .tabbar {{ z-index:3; }} .container {{ position:relative; z-index:1; }}
    .snow-settings-card {{ margin-top:12px; padding:14px; border:1px solid var(--border); border-radius:14px; background:var(--surface); }}
    .snow-settings-title {{ font-size:14px; font-weight:600; margin-bottom:12px; }}
    .snow-settings-row {{ display:flex; align-items:center; justify-content:space-between; gap:12px; }}
    .snow-switch {{ position:relative; width:46px; height:26px; border:0; border-radius:999px; padding:3px; background:var(--surface-2); cursor:pointer; }}
    .snow-switch::after {{ content:""; display:block; width:20px; height:20px; border-radius:50%; background:#fff; transition:transform .18s ease; }}
    .snow-switch[aria-checked="true"] {{ background:#38aee8; }} .snow-switch[aria-checked="true"]::after {{ transform:translateX(20px); }}
    .snow-mode-group {{ display:grid; gap:8px; margin-top:14px; }}
    .snow-mode-option {{ width:100%; display:flex; align-items:center; justify-content:space-between; border:1px solid var(--border); border-radius:11px; padding:11px 12px; color:var(--text); background:var(--surface-2); font:inherit; font-size:13px; cursor:pointer; }}
    .snow-mode-option[aria-pressed="true"] {{ border-color:var(--border-strong); background:rgba(120,180,220,.12); }}
    .snow-mode-option:disabled {{ opacity:.42; cursor:default; }}
    .snow-mode-dot {{ width:15px; height:15px; border:1.5px solid var(--muted); border-radius:50%; flex:0 0 auto; }}
    .snow-mode-option[aria-pressed="true"] .snow-mode-dot {{ border:4px solid #65bde8; }}
</style>
</head>
<body>
  {sprite}

  <canvas id="snowBackgroundCanvas" class="snow-canvas" aria-hidden="true"></canvas>
  <canvas id="snowOverlayCanvas" class="snow-canvas" aria-hidden="true"></canvas>
  <header class="header">
    <div class="header-left">
      <button id="headerBackBtn" class="icon-btn" style="display:none;" aria-label="Назад">{ic_arrow_left}</button>
      <h1 id="headerTitle" class="header-title">Лента</h1>
    </div>
    <div class="header-right">
      <div class="bell-wrap">
        <button id="notifBtn" class="icon-btn" type="button" aria-label="Уведомления">{ic_bell}</button>
        <span id="notifBadge" class="bell-badge">0</span>
      </div>
      <div class="top-menu-wrap">
        <button id="topSettingsBtn" class="icon-btn" type="button" aria-label="Настройки" title="Настройки">{ic_settings}</button>
      </div>

      <div id="userChip" class="user-chip">
        <div id="userAvatar" class="avatar">?</div>
        <span id="userName">Вход…</span>
      </div>
    </div>
  </header>

  <main class="container">
    <!-- 1. Персональная рекомендательная лента -->
    <section id="viewFeed" class="view active">
      <div class="search-box">
        <span class="search-ic">{ic_search}</span>
        <input id="feedSearch" class="search-input" type="search" placeholder="Поиск по #хештегам, играм, названию или автору…" />
      </div>
      <div class="sort-bar" id="feedTabBar">
        <button type="button" class="sort-chip active" data-feed-tab="for_you">Для тебя</button>
        <button type="button" class="sort-chip" data-feed-tab="following">Подписки</button>
        <button type="button" class="sort-chip" data-feed-tab="trending">Популярное</button>
        <button type="button" class="sort-chip" data-feed-tab="fresh">Свежие</button>
      </div>
      <div class="sort-bar" id="trendWindowBar" style="display:none;margin-top:-4px;">
        <button type="button" class="sort-chip" data-window="1h">За час</button>
        <button type="button" class="sort-chip active" data-window="24h">За сутки</button>
        <button type="button" class="sort-chip" data-window="7d">За неделю</button>
      </div>
      <div id="activeTagBanner" class="active-tag-banner">
        <span id="activeTagLabel" style="font-weight:600;"></span>
        <button id="clearTagFilterBtn" class="mini-btn" type="button">{ic_close} Сбросить</button>
      </div>
      <div id="popularTagsBar" class="tags-bar"></div>
      <div id="feedGrid" class="grid"></div>
      <div style="text-align:center;margin-top:14px;">
        <button id="loadMoreFeedBtn" class="btn" type="button" style="display:none;">Загрузить ещё</button>
      </div>
      <div id="feedEmpty" class="empty" style="display:none;">
        {ic_empty}
        <div id="feedEmptyText">Пока нет публикаций. Нажмите «Загрузить», чтобы добавить первую.</div>
      </div>
    </section>

    <!-- Профиль другого автора (TikTok-стиль + кастомизация + комментарии профиля) -->
    <section id="viewAuthor" class="view">
      <div id="authorShell" class="prof-shell">
        <div id="authorBgLayer" class="prof-bg-layer"></div>
        <div id="authorBanner" class="prof-banner">
          <div id="authorDecoRow" class="prof-deco-row" style="display:none;"></div>
        </div>
        <div class="prof-body">
          <div class="prof-head-row">
            <div id="authorAvWrap" class="fp-av-wrap">
              <div id="authorViewAvatar" class="avatar" style="width:72px;height:72px;font-size:26px;border:3px solid var(--surface);">?</div>
            </div>
            <button id="authorFollowBtn" class="btn primary" type="button">{ic_user_plus} Подписаться</button>
          </div>
          <div id="authorViewName" class="prof-name-line">—</div>
          <div id="authorViewHandle" class="prof-handle"></div>
          <div id="authorViewBio" class="prof-bio" style="display:none;"></div>
          <div id="authorViewLinks" class="prof-links-row" style="display:none;"></div>
          <div id="authorViewStats" class="prof-stats-bar"></div>
          <div id="authorProfileMusicBox" style="display:none;"></div>
        </div>
      </div>
      <div class="seg-row" style="margin-bottom:10px;">
        <button id="authorTabPosts" class="seg-btn active" type="button">Публикации</button>
        <button id="authorTabComments" class="seg-btn" type="button">Комментарии профиля</button>
      </div>
      <div id="authorPostsPane">
        <div id="authorPostsGrid" class="tiktok-grid"></div>
        <div style="text-align:center;margin-top:12px;">
          <button id="authorLoadMoreBtn" class="btn" type="button" style="display:none;">Показать ещё</button>
        </div>
        <div id="authorPostsEmpty" class="empty" style="display:none;">
          {ic_empty}
          <div>У этого автора пока нет публичных публикаций.</div>
        </div>
      </div>
      <div id="authorCommentsPane" class="comments-box" style="display:none;margin-top:0;">
        <h3 id="authorCommentsHeading" class="comments-title">Комментарии профиля</h3>
        <div id="authorCommentsDisabledNote" style="display:none;font-size:13px;color:var(--muted);padding:6px 0;">Владелец отключил комментарии в профиле.</div>
        <form id="authorCommentForm" class="comment-form">
          <div id="authorReplyBanner" class="reply-banner">
            <span id="authorReplyText"></span>
            <button id="authorCancelReplyBtn" type="button" class="link-btn">Отмена</button>
          </div>
          <div class="comment-input-row">
            <input id="authorCommentInput" class="input" type="text" maxlength="500" placeholder="Написать комментарий в профиль…" />
            <button class="btn primary" type="submit">Отправить</button>
          </div>
        </form>
        <div id="authorCommentsList"></div>
      </div>
    </section>


    <!-- 3. Мои публикации -->
    <section id="viewMine" class="view">
      <div id="mineGrid" class="grid"></div>
      <div id="mineEmpty" class="empty" style="display:none;">
        {ic_empty}
        <div id="mineEmptyText">У вас пока нет публикаций. Нажмите «Загрузить» внизу.</div>
      </div>
    </section>

    <!-- 3. Загрузка нового альбома -->
    <section id="viewUpload" class="view">
      <div class="panel">
        <div class="upload-top-media-bar" id="uploadTopMediaBar">
          <input id="fileInput" type="file" accept="image/*,video/*,audio/*" multiple hidden />
          <button id="uploadAddPlusBtn" class="upload-top-plus-btn" type="button" aria-label="Добавить фото или видео" title="Добавить фото или видео">{ic_plus}</button>
          <div id="uploadPreviewList" class="upload-list"></div>
        </div>

        <div>
          <label class="field-label" for="uploadTitle">Название публикации</label>
          <input id="uploadTitle" class="input" type="text" maxlength="120" placeholder="Например: Ночной город в Cyberpunk" />
        </div>
        <div>
          <label class="field-label" for="uploadGame">Игра или тема (необязательно)</label>
          <input id="uploadGame" class="input" type="text" maxlength="80" placeholder="Например: Fallout, S.T.A.L.K.E.R., GTA…" />
        </div>
        <div>
          <label class="field-label" for="uploadHashtags">Хештеги (до 10 штук, через пробел)</label>
          <input id="uploadHashtags" class="input" type="text" maxlength="220" placeholder="#GTA5 #Photomode #Cars #Screenshots" />
          <div id="uploadTagSuggest" class="tag-suggest-row"></div>
        </div>

        <div>
          <label class="field-label" for="uploadDesc">Описание</label>
          <textarea id="uploadDesc" class="textarea auto-grow" rows="3" maxlength="900" placeholder="Пара слов об альбоме (необязательно)"></textarea>
        </div>

        <div>
          <input id="coverFileInput" type="file" accept="image/jpeg,image/png,image/webp" hidden />
          <button id="setCoverBtn" class="btn" type="button" style="width:100%;justify-content:center;">
            {ic_upload} Поставить обложку
          </button>
          <div id="coverPreviewWrap" style="display:none;position:relative;margin-top:10px;border-radius:14px;overflow:hidden;border:1px solid var(--border-strong);background:var(--bg);">
            <img id="coverPreviewImg" alt="Обложка альбома" style="width:100%;max-height:240px;object-fit:cover;display:block;" />
            <span class="badge-vis" style="left:10px;top:10px;">Обложка</span>
            <button id="clearCoverBtn" type="button" class="card-delete-x" title="Убрать обложку">{ic_close}</button>
          </div>
        </div>

        <div>
          <label class="field-label">Доступ к публикации</label>
          <div class="seg-row">
            <button id="visPublicBtn" class="seg-btn active" type="button">{ic_globe} Общий доступ</button>
            <button id="visLinkBtn" class="seg-btn" type="button">{ic_link} Только по ссылке</button>
          </div>
        </div>

        <label class="toggle-row">
          <span style="display:inline-flex;align-items:center;gap:6px;">{ic_lock} Разрешить скачивание фото</span>
          <input id="uploadAllowDownload" type="checkbox" checked />
        </label>

        <div class="actions-row" style="margin-top:4px;">
          <button id="publishBtn" class="btn primary" type="button">Опубликовать альбом</button>
          <button id="cancelUploadBtn" class="btn" type="button">Отменить</button>
        </div>
      </div>
    </section>

    <!-- 4. Страница альбома -->
    <section id="viewAlbum" class="view">
      <div id="albumLoading" class="empty" style="display:none;padding:64px 16px;">Загрузка публикации…</div>
      <div id="albumErrorBox" class="empty" style="display:none;padding:56px 16px;">
        <div id="albumErrorText" style="font-size:15px;color:var(--text);">Публикация не найдена или была удалена.</div>
        <button id="albumErrorHomeBtn" class="btn primary" type="button" style="margin-top:8px;">Открыть ленту</button>
      </div>
      <div id="albumContentWrap">
      <div id="albumStage" class="album-stage">
        <button id="stageFsToggleBtn" class="fs-toggle-btn" type="button" aria-label="Во весь экран">{ic_fullscreen}</button>
        <div id="stageSwipeHint" class="media-swipe-hint stage-swipe-hint" aria-hidden="true"><span class="swipe-hint-arrows">‹ <i>›</i></span><span>Листайте медиа</span></div>
        <button id="stagePrev" class="stage-nav stage-prev" style="z-index:10;display:none;" aria-label="Назад">{ic_arrow_left}</button>
        <div id="stageTrack" class="carousel-track"></div>
        <button id="stageNext" class="stage-nav stage-next" style="z-index:10;display:none;" aria-label="Вперёд">{ic_arrow_right}</button>
      </div>
      <div id="stageDots" class="dots-bar"></div>
      <div id="albumThumbs" class="thumbs-row"></div>
      <div id="albumAudioList" class="audio-list"></div>

      <div class="album-info">
        <div class="album-info-head">
          <div id="albumGameBadge" class="card-game-tag" style="display:none;"></div>
          <h2 id="albumTitle" class="album-name"></h2>
        </div>
        <p id="albumDesc" class="album-desc" style="display:none;"></p>
        <div id="albumTagsBar" class="tags-bar" style="margin-top:8px;margin-bottom:2px;"></div>
        <div class="album-author-row">
          <button id="albumAuthor" class="author-link-btn" type="button"></button>
          <span class="album-stats-inline">
            <span id="albumViews" class="stat-pair"></span>
            <span id="albumDownloads" class="stat-pair"></span>
            <span id="albumShares" class="stat-pair"></span>
            <span id="albumDate"></span>
          </span>
        </div>

        <div id="reactionsBar" class="reactions-bar"></div>

        <div class="actions-row">
          <button id="saveAlbumBtn" class="btn" type="button">{ic_bookmark} <span id="saveAlbumText">Сохранить</span></button>
          <a id="openOriginalBtn" class="btn primary" target="_blank" rel="noopener">{ic_download} Оригинал</a>
          <span id="noDownloadBadge" class="btn" style="display:none;opacity:0.7;cursor:default;">{ic_lock} Скачивание запрещено</span>
          <button id="shareAlbumBtn" class="btn" type="button">{ic_share} Поделиться</button>
          <button id="editAlbumBtn" class="btn" type="button" style="display:none;">{ic_edit} Редактировать</button>
          <button id="hideAlbumBtn" class="btn" type="button" style="display:none;">{ic_eye_off} Скрыть</button>
          <button id="reportAlbumBtn" class="btn" type="button" style="display:none;">{ic_flag} Жалоба</button>
        </div>
      </div>

      <div class="comments-box">
        <h3 id="commentsHeading" class="comments-title">Комментарии</h3>
        <form id="commentForm" class="comment-form">
          <div id="replyBanner" class="reply-banner">
            <span id="replyText"></span>
            <button id="cancelReplyBtn" type="button" class="link-btn">Отмена</button>
          </div>
          <div class="comment-input-row">
            <button id="commentEmojiToggle" class="comment-tool-btn" type="button" aria-label="Эмодзи, стикеры и GIF"><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M8 14s1.5 2 4 2 4-2 4-2M9 9h.01M15 9h.01"/></svg></button>
            <input id="commentInput" class="input" type="text" maxlength="500" placeholder="Написать комментарий…" />
            <button id="commentAttachToggle" class="comment-tool-btn" type="button" aria-label="Прикрепить фото, видео или файл"><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m21.4 11.1-8.9 9a5.5 5.5 0 0 1-7.8-7.8l9.2-9.2a3.7 3.7 0 0 1 5.2 5.2l-9.2 9.2a1.9 1.9 0 0 1-2.6-2.6l8.4-8.4"/></svg></button>
            <button class="btn primary" type="submit">Отправить</button>
          </div>
          <div id="commentEmojiPicker" class="comment-picker">
            <div class="comment-picker-tabs">
              <button type="button" class="comment-picker-tab active" data-comment-picker-tab="emoji">Эмодзи</button>
              <button type="button" class="comment-picker-tab" data-comment-picker-tab="stickers">Стикеры</button>
              <button type="button" class="comment-picker-tab" data-comment-picker-tab="gif">GIF</button>
            </div>
            <div id="commentEmojiPanel" class="comment-emoji-grid"></div>
            <div id="commentStickerPanel" class="comment-picker-empty" hidden>Выбери файл стикера WebP, PNG или GIF — он прикрепится к комментарию.<br/><button type="button" class="btn" data-comment-file-kind="sticker">Выбрать стикер</button></div>
            <div id="commentGifPanel" class="comment-picker-empty" hidden>Добавь GIF-файл с устройства. Он будет отправлен прямо в комментарий.<br/><button type="button" class="btn" data-comment-file-kind="gif">Выбрать GIF</button></div>
          </div>
          <div id="commentAttachMenu" class="comment-attach-menu">
            <button type="button" class="comment-attach-choice" data-comment-accept="image/*">Фото</button>
            <button type="button" class="comment-attach-choice" data-comment-accept="video/*">Видео</button>
            <button type="button" class="comment-attach-choice" data-comment-accept="audio/*">Музыка</button>
            <button type="button" class="comment-attach-choice" data-comment-accept="*/*">Файл</button>
          </div>
          <input id="commentFilesInput" type="file" accept="image/*,video/*,audio/*" multiple hidden />
          <div id="commentPendingFiles" class="comment-pending-files"></div>
          <button id="commentModeTrigger" class="comment-mode-trigger" type="button" aria-label="Выбрать режим комментария">
            <span id="commentModeIcon" class="comment-mode-trigger-avatar">?</span><strong id="commentModeLabel">Мой аккаунт</strong><span class="mode-sub">· изменить</span>
          </button>
        </form>
        <div id="commentsList"></div>
      </div>
      <div id="commentModeSheet" class="comment-mode-overlay" role="dialog" aria-modal="true" aria-labelledby="commentModeTitle">
        <div class="comment-mode-sheet">
          <div class="comment-mode-handle"></div>
          <div class="comment-mode-title" id="commentModeTitle">Режим комментария</div>
          <div class="comment-mode-desc">Выберите, как будет отображаться ваш профиль</div>
          <button type="button" class="comment-mode-option selected" data-comment-mode="account">
            <span id="commentModeOptionAvatar" class="comment-mode-account-avatar">?</span><span class="comment-mode-copy"><strong id="commentModeOptionName">Мой аккаунт</strong><small>Комментарий будет опубликован от вашего имени</small></span><span class="comment-mode-check">✓</span>
          </button>
          <button type="button" class="comment-mode-option" data-comment-mode="anonymous">
            <span class="comment-mode-icon">{ic_eye_off}</span><span class="comment-mode-copy"><strong>Анонимно</strong><small>Без имени, аватарки и ссылки на ваш профиль</small></span><span class="comment-mode-check"></span>
          </button>
          <button id="commentModeDone" type="button" class="btn primary comment-mode-done">Готово</button>
        </div>
      </div>
      <div id="similarSection" class="similar-box" style="display:none;">
        <h3 class="similar-title">Похожие публикации</h3>
        <div id="similarGrid" class="grid"></div>
      </div>
      </div>
    </section>

    <!-- 5. Профиль и настройки (TikTok-стиль + полный редактор + комментарии профиля) -->
    <section id="viewProfile" class="view">
      <div id="myProfileShell" class="prof-shell">
        <div id="myProfileBgLayer" class="prof-bg-layer"></div>
        <div id="myProfileBanner" class="prof-banner">
          <div id="myProfileDecoRow" class="prof-deco-row" style="display:none;"></div>
        </div>
        <div class="prof-body">
          <div class="prof-head-row">
            <div id="profileAvWrap" class="fp-av-wrap">
              <div id="profileAvatar" class="avatar" style="width:74px;height:74px;font-size:26px;border:3px solid var(--surface);">?</div>
            </div>
            <div id="profileCardActions" class="prof-card-actions">
              <button id="profileEditIconBtn" class="prof-card-icon-btn" type="button" aria-label="Редактировать профиль" title="Редактировать профиль">{ic_edit}</button>
            </div>
          </div>
          <div id="profileName" class="prof-name-line">—</div>
          <div id="profileUsername" class="prof-handle"></div>
          <div id="profileId" style="font-size:11.5px;color:var(--muted);margin-top:2px;"></div>
          <div id="profileBio" class="prof-bio" style="display:none;"></div>
          <div id="profileLinks" class="prof-links-row" style="display:none;"></div>
          <div id="myProfileStatsBar" class="prof-stats-bar" style="display:none;"></div>
          <div id="myProfileMusicBox" style="display:none;"></div>
          <button id="tgLoginBtn" class="btn primary" type="button" style="display:none;margin-top:10px;">{ic_profile} Войти / зарегистрироваться через Telegram</button>
        </div>
      </div>

      <div class="prof-icon-tabs" role="tablist" aria-label="Разделы профиля">
        <button id="myProfTabPosts" class="prof-icon-tab active" type="button" role="tab" aria-selected="true" aria-label="Публикации" title="Публикации">{ic_grid}</button>
        <button id="myProfTabLiked" class="prof-icon-tab" type="button" role="tab" aria-selected="false" aria-label="Лайки" title="Лайки">{ic_heart}</button>
        <button id="myProfTabSaved" class="prof-icon-tab" type="button" role="tab" aria-selected="false" aria-label="Сохранённое" title="Сохранённое">{ic_bookmark}</button>
        <button id="myProfTabComments" class="prof-icon-tab" type="button" role="tab" aria-selected="false" aria-label="Комментарии профиля" title="Комментарии профиля"><svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z"/></svg></button>
      </div>

      <div id="myProfPostsPane" class="prof-tab-pane">
        <div id="myProfileGrid" class="tiktok-grid"></div>
        <div style="text-align:center;margin-top:12px;">
          <button id="myProfLoadMoreBtn" class="btn" type="button" style="display:none;">Показать ещё</button>
        </div>
        <div id="myProfilePostsEmpty" class="empty" style="display:none;">
          {ic_grid_xl}
          <div>У вас пока нет публикаций. Нажмите «Загрузить» внизу.</div>
        </div>
      </div>

      <div id="myProfLikedPane" class="prof-tab-pane" style="display:none;">
        <div id="myProfileLikedGrid" class="tiktok-grid"></div>
        <div id="myProfileLikedEmpty" class="empty" style="display:none;">
          {ic_heart_xl}
          <div>Вы пока не поставили лайк ни одной публикации.</div>
        </div>
      </div>

      <div id="myProfSavedPane" class="prof-tab-pane" style="display:none;">
        <div id="myProfileSavedGrid" class="tiktok-grid"></div>
        <div id="myProfileSavedEmpty" class="empty" style="display:none;">
          {ic_bookmark_xl}
          <div>У вас пока нет сохранённых материалов. Нажмите «Сохранить» под любым фото или видео.</div>
        </div>
      </div>

      <div id="myProfCommentsPane" class="prof-tab-pane" style="display:none;">
        <div class="comments-box" style="margin-top:0;">
          <h3 id="myCommentsHeading" class="comments-title">Комментарии профиля</h3>
          <div id="myCommentsDisabledNote" style="display:none;font-size:12.5px;color:var(--muted);padding:4px 0 8px;">Комментарии от других пользователей отключены в настройках профиля.</div>
          <form id="myCommentForm" class="comment-form">
            <div id="myReplyBanner" class="reply-banner">
              <span id="myReplyText"></span>
              <button id="myCancelReplyBtn" type="button" class="link-btn">Отмена</button>
            </div>
            <div class="comment-input-row">
              <input id="myCommentInput" class="input" type="text" maxlength="500" placeholder="Написать комментарий в свой профиль…" />
              <button id="myCommentSubmitBtn" class="btn primary" type="submit">Отправить</button>
            </div>
          </form>
          <div id="myCommentsList"></div>
        </div>
      </div>
    </section>

    <!-- 6. Настройки приложения (открываются по шестерёнке в шапке, без «Сохранённое») -->
    <section id="viewSettings" class="view">
      <div id="myProfSettingsPane" class="panel" style="display:flex;">
        <div id="settingsEditProfileRow" class="setting-row" style="border-top:none;padding-top:0;">
          <span style="display:inline-flex;align-items:center;gap:8px;font-size:14px;font-weight:500;">
            {ic_edit} Редактировать профиль
          </span>
          <button id="openProfileEditorBtn" class="btn primary" type="button">Открыть</button>
        </div>
        <div class="setting-row">
          <span style="display:inline-flex;align-items:center;gap:8px;font-size:14px;font-weight:500;">
            {ic_bell} Уведомления
          </span>
          <button id="notifToggleBtn" class="btn" type="button">Включены</button>
        </div>
        <div class="setting-row">
          <span style="display:inline-flex;align-items:center;gap:8px;font-size:14px;font-weight:500;">
            {ic_settings} Тема оформления
          </span>
          <button id="themeToggleBtn" class="btn" type="button">{ic_sun} Светлая</button>
        </div>
        <div class="setting-row">
          <span style="display:inline-flex;align-items:center;gap:8px;font-size:14px;font-weight:500;">
            {ic_lock} Контент 18+
          </span>
          <button id="nsfwSettingBtn" class="btn" type="button">Выкл.</button>
        </div>
        <div class="setting-row">
          <span style="display:inline-flex;align-items:center;gap:8px;font-size:14px;font-weight:500;">
            {ic_settings} Упрощённые анимации
          </span>
          <button id="reducedMotionBtn" class="btn" type="button">Выкл.</button>
        </div>

        <div class="snow-settings-card" aria-label="Эффекты фона">
          <div class="snow-settings-title">Эффекты фона</div>
          <div class="snow-settings-row"><span style="font-size:13.5px;">Падающий снег</span>
            <button id="snowEnabledToggle" class="snow-switch" type="button" role="switch" aria-checked="true" aria-label="Падающий снег"></button>
          </div>
          <div id="snowModeGroup" class="snow-mode-group">
            <button id="snowModeBgOnly" class="snow-mode-option" type="button" aria-pressed="true"><span>Только на фоне</span><span class="snow-mode-dot"></span></button>
            <button id="snowModeOverlay" class="snow-mode-option" type="button" aria-pressed="false"><span>Фон + поверх фото</span><span class="snow-mode-dot"></span></button>
          </div>
        </div>
        <div class="setting-row">
          <span style="display:inline-flex;align-items:center;gap:8px;font-size:14px;font-weight:500;">
            {ic_eye_off} Заблокированные авторы
          </span>
          <button id="settingsBlockedAuthorsBtn" class="btn" type="button">Открыть</button>
        </div>
        <div class="setting-row">
          <span style="display:inline-flex;align-items:center;gap:8px;font-size:14px;font-weight:500;">
            {ic_lock} Заблокированные публикации
          </span>
          <button id="settingsHiddenPostsBtn" class="btn" type="button">Открыть</button>
        </div>

        <div id="authorAnalyticsCard" style="display:none;margin-top:6px;padding-top:10px;border-top:1px solid var(--border);">
          <div style="display:flex;align-items:center;gap:6px;font-size:14px;font-weight:600;margin-bottom:8px;">
            {ic_chart} Статистика ваших публикаций
          </div>
          <div id="analyticsSummaryGrid" class="analytics-grid"></div>
          <div id="analyticsSourcesBox" style="font-size:12px;color:var(--muted);margin-top:8px;line-height:1.5;"></div>
          <div id="analyticsTopTags" class="tags-bar" style="margin-top:8px;margin-bottom:0;"></div>
        </div>
        <div style="font-size:12px;color:var(--muted);text-align:right;margin-top:4px;">Версия: v110</div>
      </div>
    </section>
  </main>

  <nav class="tabbar">
    <button class="tab-btn active" data-tab="feed">{ic_home}<span>Лента</span></button>
    <button class="tab-btn" data-tab="upload">{ic_plus}<span>Загрузить</span></button>
    <button class="tab-btn" data-tab="profile">{ic_profile}<span>Профиль</span></button>
  </nav>

  <!-- Перемещение фото в другой альбом -->
  <div id="movePhotoModal" class="modal-backdrop" style="z-index:140;">
    <div class="modal-card">
      <h3 style="margin:0;font-size:17px;">Переместить в альбом</h3>
      <div id="movePhotoList" style="display:flex;flex-direction:column;gap:8px;max-height:50dvh;overflow-y:auto;"></div>
      <div class="actions-row" style="justify-content:flex-end;margin-top:4px;">
        <button id="movePhotoCancelBtn" class="btn" type="button">Отмена</button>
      </div>
    </div>
  </div>

  <!-- Подтверждение удаления -->
  <div id="confirmModal" class="modal-backdrop" style="z-index:160;">
    <div class="modal-card">
      <h3 id="confirmTitle" style="margin:0;font-size:17px;">Удалить?</h3>
      <div id="confirmText" style="font-size:14px;color:var(--muted);"></div>
      <div class="actions-row" style="justify-content:flex-end;margin-top:4px;">
        <button id="confirmCancelBtn" class="btn" type="button">Отмена</button>
        <button id="confirmOkBtn" class="btn danger" type="button">Удалить</button>
      </div>
    </div>
  </div>

  <!-- Режим редактирования поста (текст, фото, добавление, удаление фото и поста) -->
  <div id="editModal" class="modal-backdrop">
    <div class="modal-card" style="max-height:86dvh;overflow-y:auto;">
      <div style="display:flex;align-items:center;justify-content:space-between;">
        <h3 style="margin:0;font-size:17px;">Редактировать пост</h3>
        <button id="editCloseTopBtn" class="icon-btn" type="button">{ic_close}</button>
      </div>
      <div>
        <label class="field-label" for="editTitleInput">Название</label>
        <input id="editTitleInput" class="input" type="text" maxlength="120" />
        <label class="field-label" for="editGameInput">Игра или тема</label>
        <input id="editGameInput" class="input" type="text" maxlength="80" placeholder="Например: Fallout, GTA…" />
        <label class="field-label" for="editHashtagsInput">Хештеги (до 10 штук)</label>
        <input id="editHashtagsInput" class="input" type="text" maxlength="220" placeholder="#GTA5 #Photomode #Cars" />
        <div id="editTagSuggest" class="tag-suggest-row"></div>
      </div>
      <div>
        <label class="field-label" for="editDescInput">Описание</label>
        <textarea id="editDescInput" class="textarea auto-grow" rows="3" maxlength="900"></textarea>
      </div>
      <div>
        <label class="field-label">Доступ</label>
        <select id="editVisibilitySelect" class="input">
          <option value="public">Общий доступ (в главном меню)</option>
          <option value="link_only">Только по ссылке</option>
        </select>
      </div>
      <label class="toggle-row">
        <span>Разрешить скачивание фото</span>
        <input id="editAllowDownload" type="checkbox" checked />
      </label>
      <div>
        <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;">
          <label class="field-label" style="margin:0;">Фотографии в посте</label>
          <input id="editAddPhotosInput" type="file" accept="image/*,video/*,audio/*" multiple hidden />
          <input id="editCustomCoverInput" type="file" accept="image/jpeg,image/png,image/webp,image/gif" hidden />
          <button id="editCustomCoverBtn" class="mini-btn" type="button">{ic_upload} Своё превью</button>
          <button id="editAddPhotosBtn" class="mini-btn" type="button">{ic_plus} Добавить фото</button>
        </div>
        <div id="editPhotosGrid" class="edit-photos-grid"></div>
      </div>
      <div class="actions-row" style="justify-content:space-between;margin-top:6px;">
        <button id="editDeletePostBtn" class="btn danger" type="button">Удалить пост</button>
        <div style="display:flex;gap:8px;">
          <button id="editCancelBtn" class="btn" type="button">Отмена</button>
          <button id="editSaveBtn" class="btn primary" type="button">Сохранить</button>
        </div>
      </div>
    </div>
  </div>

  <!-- Полноэкранный просмотр в стиле TikTok (плавный свайп) -->
  <div id="lightbox" class="lightbox">
    <div id="lightboxSwipeHint" class="media-swipe-hint lightbox-swipe-hint" aria-hidden="true"><span class="swipe-hint-arrows vertical">⌃<i>⌄</i></span><span>Листайте медиа</span></div>
    <button id="lightboxClose" class="fs-toggle-btn" type="button" aria-label="Выйти из полноэкранного режима">{ic_fullscreen}</button>
    <button id="lightboxPrev" class="stage-nav stage-prev" style="display:none !important;" aria-label="Назад">{ic_arrow_left}</button>
    <div id="lightboxTrack" class="carousel-track"></div>
    <button id="lightboxNext" class="stage-nav stage-next" style="display:none !important;" aria-label="Вперёд">{ic_arrow_right}</button>
  </div>

  <!-- Меню настроек видеоплеера уровня YouTube (качество, скорость, субтитры, ИИ-перевод текста) -->
  <div id="videoSettingsSheet" class="yt-sheet-backdrop" role="dialog" aria-modal="true" aria-label="Настройки видео">
    <div class="yt-sheet-card" id="videoSettingsCard"></div>
  </div>

    <!-- Модальное окно уведомлений -->
  <div id="notifModal" class="modal-backdrop">
    <div class="modal-card" style="max-height:76dvh;overflow-y:auto;">
      <div style="display:flex;align-items:center;justify-content:space-between;">
        <h3 style="margin:0;font-size:17px;">Уведомления</h3>
        <button id="notifCloseBtn" class="icon-btn" type="button">{ic_close}</button>
      </div>
      <div id="notifList"></div>
    </div>
  </div>

  <!-- Предпросмотр выбранного видео перед публикацией -->
  <div id="uploadVideoModal" class="modal-backdrop" style="z-index:150;">
    <div class="modal-card" style="max-width:460px;">
      <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:10px;">
        <h3 class="modal-title" style="margin:0;">Проверка видео</h3>
        <button id="uploadVideoCloseBtn" class="icon-btn" type="button" aria-label="Закрыть">{ic_close}</button>
      </div>
      <video id="uploadVideoPlayer" controls playsinline style="width:100%;max-height:62dvh;border-radius:12px;background:#000;display:block;"></video>
    </div>
  </div>

  <!-- Полноценный редактор профиля FrankPhoto v50 -->
  <!-- Полноценная страница композиции профиля (v108) -->
  <div id="trackDetailModal" class="modal-backdrop" style="z-index:240;">
    <div id="trackDetailCard" class="modal-card track-modal-card">
      <div class="track-modal-head">
        <button id="tdBackBtn" class="icon-btn" type="button" aria-label="Назад в профиль" title="Назад в профиль">
          <svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><polyline points="15 18 9 12 15 6"/></svg>
        </button>
        <div style="text-align:center;min-width:0;">
          <div style="font-size:12px;font-weight:600;color:var(--muted);letter-spacing:0.03em;text-transform:uppercase;">Музыка профиля</div>
          <div id="tdCounter" style="font-size:11px;color:var(--muted);margin-top:1px;"></div>
        </div>
        <button id="tdCloseBtn" class="icon-btn" type="button" aria-label="Закрыть" title="Закрыть">
          <svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div id="tdArtWrap" class="track-modal-art-wrap"></div>
      <div class="track-modal-info">
        <div class="fp-eq-bars" style="height:16px;margin-bottom:4px;" aria-hidden="true"><span></span><span></span><span></span><span></span></div>
        <div id="tdTitle" class="track-modal-title">—</div>
        <div id="tdArtist" class="track-modal-artist"></div>
        <div id="tdBadges" class="track-modal-badges"></div>
      </div>
      <div class="prof-music-controls" style="gap:10px;font-size:12px;">
        <span id="tdCurTime">0:00</span>
        <input id="tdSeek" type="range" class="prof-music-seek" min="0" max="100" value="0" step="0.2" aria-label="Перемотка трека" />
        <span id="tdDurTime">0:00</span>
      </div>
      <div class="track-modal-controls">
        <button id="tdPrevBtn" type="button" class="prof-music-btn" aria-label="Предыдущий трек" title="Предыдущий трек">
          <svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><polygon points="19 20 9 12 19 4 19 20"/><line x1="5" y1="19" x2="5" y2="5"/></svg>
        </button>
        <button id="tdPlayBtn" type="button" class="prof-music-btn play" aria-label="Воспроизвести / Пауза" title="Воспроизвести / Пауза">
          <span class="fp-play-morph">
            <svg class="ic-play" viewBox="0 0 24 24" fill="currentColor" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><polygon points="6 4 20 12 6 20 6 4"/></svg>
            <svg class="ic-pause" viewBox="0 0 24 24" fill="currentColor" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="6" y="4" width="4" height="16" rx="1"/><rect x="14" y="4" width="4" height="16" rx="1"/></svg>
          </span>
        </button>
        <button id="tdNextBtn" type="button" class="prof-music-btn" aria-label="Следующий трек" title="Следующий трек">
          <svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><polygon points="5 4 15 12 5 20 5 4"/><line x1="19" y1="5" x2="19" y2="19"/></svg>
        </button>
      </div>
      <div class="track-modal-actions">
        <button id="tdDownloadBtn" type="button" class="btn primary" style="flex:1;justify-content:center;gap:8px;">
          <svg class="ic ic-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
          <span id="tdDownloadLabel">Скачать композицию</span>
        </button>
      </div>
      <div id="tdPlaylist" class="track-playlist-mini" style="display:none;"></div>
    </div>
  </div>

  <div id="profileEditorModal" class="modal-backdrop" style="z-index:180;">
    <div class="modal-card" style="max-width:460px;max-height:88dvh;overflow-y:auto;">
      <div style="display:flex;align-items:center;justify-content:space-between;">
        <h3 style="margin:0;font-size:17px;">Редактор профиля</h3>
        <button id="peCloseBtn" class="icon-btn" type="button" aria-label="Закрыть">{ic_close}</button>
      </div>

      <!-- Живое превью -->
      <div id="pePreviewShell" class="prof-shell" style="margin-bottom:0;">
        <div id="pePrevBg" class="prof-bg-layer"></div>
        <div id="pePrevBanner" class="prof-banner" style="height:86px;">
          <div id="pePrevDeco" class="prof-deco-row" style="display:none;"></div>
        </div>
        <div class="prof-body" style="margin-top:-28px;padding:0 12px 10px;">
          <div id="pePrevAvWrap" class="fp-av-wrap">
            <div id="pePrevAvatar" class="avatar" style="width:56px;height:56px;font-size:20px;border:2px solid var(--surface);">?</div>
          </div>
          <div id="pePrevName" class="prof-name-line" style="font-size:15.5px;margin-top:6px;">Имя</div>
          <div id="pePrevHandle" class="prof-handle" style="font-size:12px;"></div>
          <div id="pePrevBio" class="prof-bio" style="font-size:12px;margin-top:4px;"></div>
          <div id="pePrevLinks" class="prof-links-row" style="margin-top:6px;"></div>
        </div>
      </div>

      <!-- 1. Основное -->
      <div class="pe-section">
        <div class="pe-title">Основная информация</div>
        <input id="peDisplayName" class="input" type="text" maxlength="60" placeholder="Имя профиля" />
        <input id="peUsername" class="input" type="text" maxlength="33" placeholder="@username (англ. буквы и любые символы, от 1)" />
        <textarea id="peBio" class="textarea" maxlength="400" placeholder="О себе (поддерживает переносы, **жирный**, *курсив*, :spark: и ссылки)"></textarea>
        <label class="toggle-row">
          <span>Разрешить комментарии в профиле</span>
          <input id="peCommentsEnabled" type="checkbox" checked />
        </label>
      </div>

      <!-- 2. Аватар и рамка -->
      <div class="pe-section">
        <div class="pe-title">Аватар и рамка</div>
        <div style="display:flex;gap:8px;flex-wrap:wrap;">
          <input id="peAvatarFile" type="file" accept="image/jpeg,image/png,image/webp,image/gif,video/mp4,video/webm,video/quicktime" hidden />
          <input id="peVideoAvatarFile" type="file" accept="video/mp4,video/webm,video/quicktime,video/*" hidden />
          <button id="peUploadAvatarBtn" class="mini-btn" type="button">{ic_upload} Фото аватара</button>
          <button id="peUploadVideoAvatarBtn" class="mini-btn" type="button">{ic_upload} Видеоаватар</button>
          <button id="peEditAvatarPosBtn" class="mini-btn" type="button">{ic_edit} Настроить аватар</button>
          <button id="peResetAvatarBtn" class="mini-btn" type="button">Удалить</button>
          <input id="peCustomFrameFile" type="file" accept="image/png,image/webp,image/gif" hidden />
          <button id="peUploadFrameBtn" class="mini-btn" type="button">{ic_upload} Своя рамка (PNG)</button>
        </div>
        <div id="peFramesRow" class="pe-pills"></div>
      </div>

      <!-- 3. Обложка и фон -->
      <div class="pe-section">
        <div class="pe-title">Обложка и фон профиля</div>
        <div style="display:flex;gap:8px;flex-wrap:wrap;">
          <input id="peBannerFile" type="file" accept="image/jpeg,image/png,image/webp,image/gif,video/mp4,video/webm,video/quicktime" hidden />
          <input id="peVideoBannerFile" type="file" accept="video/mp4,video/webm,video/quicktime,video/*" hidden />
          <button id="peUploadBannerBtn" class="mini-btn" type="button">{ic_upload} Фото обложки</button>
          <button id="peUploadVideoBannerBtn" class="mini-btn" type="button">{ic_upload} Видеообложка</button>
          <button id="peEditBannerPosBtn" class="mini-btn" type="button">{ic_edit} Настроить обложку</button>
          <button id="peClearBannerBtn" class="mini-btn" type="button">Убрать обложку</button>
          <input id="peBgFile" type="file" accept="image/jpeg,image/png,image/webp,image/gif,video/mp4,video/webm,video/quicktime" hidden />
          <button id="peUploadBgBtn" class="mini-btn" type="button">{ic_upload} Загрузить фон</button>
          <button id="peClearBgBtn" class="mini-btn" type="button">Убрать фон</button>
        </div>
        <div style="font-size:12px;color:var(--muted);">Пресеты обложки:</div>
        <div id="peBannerPresets" class="pe-pills"></div>
        <div style="font-size:12px;color:var(--muted);">Пресеты фона:</div>
        <div id="peBgPresets" class="pe-pills"></div>
      </div>

      <!-- 3б. Единый редактор цветовой палитры и оформления -->
      <div class="pe-section">
        <div class="pe-title">Редактор оформления и палитры</div>
        <div id="pePalTargetsRow" class="pe-pills"></div>
        <div class="pal-editor-box">
          <div class="pal-controls-row">
            <input id="pePalPicker" class="pal-color-input" type="color" value="#38BDF8" aria-label="Выбор цвета" />
            <input id="pePalHex" class="input pal-hex-input" type="text" maxlength="7" placeholder="#38BDF8" aria-label="HEX цвет" />
            <button id="pePalClearTargetBtn" class="mini-btn" type="button">Авто</button>
          </div>
          <div id="pePalMeta" class="pal-meta-readout">RGB(56, 189, 248) · HSL(198°, 93%, 60%)</div>
          <div id="peThemeSwatches" class="pe-pills"></div>
          <div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:2px;">
            <button id="pePalSaveComboBtn" class="mini-btn" type="button">Сохранить комбинацию</button>
            <button id="pePalLoadComboBtn" class="mini-btn" type="button" style="display:none;">Применить сохранённую</button>
            <button id="pePalResetAllBtn" class="mini-btn" type="button">Сбросить к стандарту</button>
          </div>
        </div>
      </div>

      <!-- 4. Кастомные эмодзи -->
      <div class="pe-section">
        <div class="pe-title">Кастомный эмодзи у имени</div>
        <div id="peNameEmojiRow" class="pe-pills"></div>
        <div class="pe-title" style="margin-top:4px;">Декоративные эмодзи профиля (до 6)</div>
        <div id="peDecoEmojiRow" class="pe-pills"></div>
      </div>

      <!-- 5. Ссылки профиля -->
      <div class="pe-section">
        <div class="pe-title">Ссылки профиля (до 8)</div>
        <div id="peLinksList" style="display:flex;flex-direction:column;gap:6px;"></div>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:6px;">
          <input id="peNewLinkTitle" class="input" type="text" maxlength="40" placeholder="Название (YouTube, TG…)" />
          <select id="peNewLinkIcon" class="input">
            <option value="telegram">Telegram</option>
            <option value="youtube">YouTube</option>
            <option value="discord">Discord</option>
            <option value="tiktok">TikTok</option>
            <option value="instagram">Instagram</option>
            <option value="github">GitHub</option>
            <option value="vk">VK</option>
            <option value="globe">Сайт</option>
          </select>
        </div>
        <div class="comment-input-row">
          <input id="peNewLinkUrl" class="input" type="url" maxlength="300" placeholder="https://..." />
          <button id="peAddLinkBtn" class="btn" type="button">Добавить</button>
        </div>
      </div>

      <!-- 6. Музыка профиля (v105) -->
      <div class="pe-section">
        <div class="pe-title" style="display:flex;align-items:center;gap:6px;">
          <svg class="ic ic-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/></svg>
          Музыка профиля
        </div>
        <label class="toggle-row">
          <span>Показывать музыку в профиле</span>
          <input id="peMusicEnabled" type="checkbox" checked />
        </label>
        <div id="peTracksList" style="display:flex;flex-direction:column;gap:6px;"></div>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:6px;">
          <input id="peTrackTitle" class="input" type="text" maxlength="80" placeholder="Название трека" />
          <input id="peTrackArtist" class="input" type="text" maxlength="80" placeholder="Исполнитель" />
        </div>
        <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;">
          <input id="peTrackAudioFile" type="file" accept="audio/*,.mp3,.aac,.m4a,.ogg,.wav,.flac,.webm" hidden />
          <input id="peTrackCoverFile" type="file" accept="image/jpeg,image/png,image/webp,image/gif" hidden />
          <button id="pePickTrackAudioBtn" class="mini-btn" type="button">{ic_upload} Выбрать аудио</button>
          <button id="pePickTrackCoverBtn" class="mini-btn" type="button">{ic_upload} Обложка (опц.)</button>
          <button id="peUploadTrackBtn" class="btn primary" type="button" style="padding:7px 12px;font-size:12.5px;">Добавить трек</button>
        </div>
        <div id="peTrackFileInfo" style="font-size:11.5px;color:var(--muted);display:none;"></div>
      </div>

      <div class="actions-row" style="justify-content:flex-end;margin-top:6px;">
        <button id="peCancelBtn" class="btn" type="button">Отмена</button>
        <button id="peSaveBtn" class="btn primary" type="button">Сохранить профиль</button>
      </div>
    </div>
  </div>

  <!-- Редактор аватарки в стиле TikTok -->
  <div id="avatarCropModal" class="modal-backdrop">
    <div class="modal-card" style="max-width:400px;">
      <div style="display:flex;align-items:center;justify-content:space-between;">
        <h3 style="margin:0;font-size:17px;">Редактор аватара</h3>
        <button id="avCropCloseBtn" class="icon-btn" type="button" aria-label="Закрыть">{ic_close}</button>
      </div>
      <div style="font-size:12px;color:var(--muted);">Перемещайте фото пальцем и масштабируйте двумя пальцами или ползунком.</div>
      <div id="avCropStage" class="crop-stage-wrap">
        <img id="avCropImg" class="crop-stage-img" alt="" />
        <div class="crop-circle-mask"></div>
        <div class="crop-circle-ring"></div>
      </div>
      <div class="pe-range-row"><span>Масштаб</span><input id="avCropZoom" type="range" min="100" max="300" value="100" /><span id="avCropZoomVal">100%</span></div>
      <div class="pe-range-row"><span>Горизонталь</span><input id="avCropPosX" type="range" min="0" max="100" value="50" /></div>
      <div class="pe-range-row"><span>Вертикаль</span><input id="avCropPosY" type="range" min="0" max="100" value="50" /></div>
      <div class="actions-row" style="justify-content:space-between;margin-top:4px;">
        <button id="avCropResetBtn" class="btn" type="button">Сбросить</button>
        <div style="display:flex;gap:8px;">
          <button id="avCropCancelBtn" class="btn" type="button">Отмена</button>
          <button id="avCropSaveBtn" class="btn primary" type="button">Сохранить</button>
        </div>
      </div>
    </div>
  </div>

  <!-- Редактор обложки профиля -->
  <div id="bannerCropModal" class="modal-backdrop">
    <div class="modal-card" style="max-width:440px;">
      <div style="display:flex;align-items:center;justify-content:space-between;">
        <h3 style="margin:0;font-size:17px;">Редактор обложки</h3>
        <button id="bnCropCloseBtn" class="icon-btn" type="button" aria-label="Закрыть">{ic_close}</button>
      </div>
      <div style="font-size:12px;color:var(--muted);">Перетаскивайте обложку пальцем. Пунктир показывает безопасную область на всех экранах.</div>
      <div id="bnCropStage" class="banner-crop-stage">
        <img id="bnCropImg" class="crop-stage-img" alt="" />
        <div class="banner-safe-zone"><span>Безопасная область</span></div>
        <div class="banner-avatar-ghost"></div>
      </div>
      <div class="pe-range-row"><span>Масштаб</span><input id="bnCropZoom" type="range" min="100" max="250" value="100" /><span id="bnCropZoomVal">100%</span></div>
      <div class="pe-range-row"><span>Позиция X</span><input id="bnCropPosX" type="range" min="0" max="100" value="50" /></div>
      <div class="pe-range-row"><span>Позиция Y</span><input id="bnCropPosY" type="range" min="0" max="100" value="50" /></div>
      <div class="actions-row" style="justify-content:space-between;margin-top:4px;">
        <button id="bnCropResetBtn" class="btn" type="button">Сбросить</button>
        <div style="display:flex;gap:8px;">
          <button id="bnCropCancelBtn" class="btn" type="button">Отмена</button>
          <button id="bnCropSaveBtn" class="btn primary" type="button">Сохранить</button>
        </div>
      </div>
    </div>
  </div>

  <!-- Компактное окно настроек контента 18+ (показывается один раз при регистрации или из Настроек) -->
  <div id="contentSettingsModal" class="modal-backdrop" style="z-index:280;">
    <div class="modal-card" style="max-width:380px;">
      <div style="display:flex;align-items:center;justify-content:space-between;">
        <h3 style="margin:0;font-size:17px;">Настройки контента</h3>
        <button id="csCloseBtn" class="icon-btn" type="button" aria-label="Закрыть">{ic_close}</button>
      </div>
      <div style="font-size:13.5px;line-height:1.45;color:var(--text);">
        В боте могут встречаться материалы для взрослых. Вы можете отключить их отображение в любое время в настройках профиля.
      </div>
      <div class="actions-row" style="justify-content:space-between;margin-top:8px;">
        <button id="csDisableNsfwBtn" class="btn primary" type="button" style="flex:1;justify-content:center;">Не показывать 18+</button>
        <button id="csAllowNsfwBtn" class="btn" type="button" style="flex:1;justify-content:center;">Разрешить 18+</button>
      </div>
    </div>
  </div>


  <!-- Модальное окно: Заблокированные авторы -->
  <div id="blockedAuthorsModal" class="modal-backdrop">
    <div class="modal-card" style="max-width:420px;max-height:76dvh;overflow-y:auto;">
      <div style="display:flex;align-items:center;justify-content:space-between;">
        <h3 style="margin:0;font-size:17px;">Заблокированные авторы</h3>
        <button id="blockedAuthorsCloseBtn" class="icon-btn" type="button" aria-label="Закрыть">{ic_close}</button>
      </div>
      <div id="blockedAuthorsList" style="display:flex;flex-direction:column;gap:8px;"></div>
    </div>
  </div>

  <!-- Модальное окно: Заблокированные публикации -->
  <div id="hiddenPostsModal" class="modal-backdrop">
    <div class="modal-card" style="max-width:420px;max-height:76dvh;overflow-y:auto;">
      <div style="display:flex;align-items:center;justify-content:space-between;">
        <h3 style="margin:0;font-size:17px;">Заблокированные публикации</h3>
        <button id="hiddenPostsCloseBtn" class="icon-btn" type="button" aria-label="Закрыть">{ic_close}</button>
      </div>
      <div id="hiddenPostsList" style="display:flex;flex-direction:column;gap:8px;"></div>
    </div>
  </div>

  <div id="toast" class="toast"></div>

  <script>
    (function () {{
      const INITIAL_CODE = "{safe_code}";
      const BOT_USERNAME = "{safe_bot}";
      const MINIAPP_SHORT_NAME = "{safe_short}";
      /**
       * PlatformBridge — адаптер платформы (Telegram Mini App / обычный браузер / будущая Android-оболочка).
       * Вся работа с window.Telegram.WebApp изолирована здесь, чтобы приложение работало и без Telegram.
       */
      const PlatformBridge = (() => {{
        let backHandler = null;
        let backBound = false;
        let fsAttempted = false;
        let fsUnsupported = false;
        let fsRetryBound = false;

        function tg() {{
          return window.Telegram && window.Telegram.WebApp ? window.Telegram.WebApp : null;
        }}
        function androidHost() {{
          return window.FrankPhotoAndroid || window.Android || null;
        }}
        let _tgFsBeforeLightbox = false;
        function isTelegram() {{
          const app = tg();
          return Boolean(app && (app.initData || (app.platform && app.platform !== "unknown")));
        }}
        function hasApiVersion(minVer) {{
          const app = tg();
          if (!app) return false;
          if (typeof app.isVersionAtLeast === "function") {{
            try {{ return Boolean(app.isVersionAtLeast(String(minVer))); }} catch (_) {{}}
          }}
          const cur = parseFloat(String(app.version || "0"));
          return Number.isFinite(cur) && cur >= parseFloat(String(minVer));
        }}
        function requestTelegramFullscreen(fromGesture = false) {{
          const app = tg();
          if (!app) {{
            console.info("[FrankPhoto Fullscreen] Telegram.WebApp SDK не обнаружен (обычный браузер).");
            return false;
          }}
          if (fsUnsupported) return false;
          if (app.isFullscreen) {{
            document.body.classList.add("tg-fullscreen");
            return true;
          }}
          if (fsAttempted && !fromGesture) return false;
          if (typeof app.requestFullscreen !== "function") {{
            fsUnsupported = true;
            console.warn("[FrankPhoto Fullscreen] Метод requestFullscreen не поддерживается текущей версией Telegram SDK; используется expand().", {{
              version: app.version || "unknown",
              platform: app.platform || "unknown",
            }});
            return false;
          }}
          fsAttempted = true;
          try {{
            app.requestFullscreen();
            console.info("[FrankPhoto Fullscreen] Запрошен полноэкранный режим Telegram Mini App.", {{
              version: app.version || "unknown",
              platform: app.platform || "unknown",
              fromGesture,
            }});
            return true;
          }} catch (err) {{
            fsUnsupported = true;
            console.warn("[FrankPhoto Fullscreen] Исключение при вызове requestFullscreen(); используется expand():", err);
            return false;
          }}
        }}
        function syncViewportVars() {{
          const root = document.documentElement;
          const app = tg();
          const vh = (app && Number(app.viewportStableHeight || app.viewportHeight)) || window.innerHeight || 0;
          if (vh > 100) root.style.setProperty("--fp-vh", `${{Math.round(vh)}}px`);

          if (app) {{
            const sa = app.safeAreaInset || {{}};
            const csa = app.contentSafeAreaInset || {{}};
            const saTop = Math.max(0, Number(sa.top) || 0);
            const saBottom = Math.max(0, Number(sa.bottom) || 0);
            const saLeft = Math.max(0, Number(sa.left) || 0);
            const saRight = Math.max(0, Number(sa.right) || 0);
            const csaTop = Math.max(0, Number(csa.top) || 0);
            const csaBottom = Math.max(0, Number(csa.bottom) || 0);
            const csaLeft = Math.max(0, Number(csa.left) || 0);
            const csaRight = Math.max(0, Number(csa.right) || 0);

            const hasObjInsets = (saTop + saBottom + saLeft + saRight + csaTop + csaBottom + csaLeft + csaRight) > 0;
            document.body.classList.toggle("tg-fullscreen", Boolean(app.isFullscreen));

            if (hasObjInsets) {{
              // Ограничиваем верхний отступ разумным пределом (на случай аномальных значений WebView)
              const topInset = Math.min(160, saTop + csaTop);
              const bottomInset = Math.min(96, Math.max(saBottom, csaBottom));
              const leftInset = Math.min(64, Math.max(saLeft, csaLeft));
              const rightInset = Math.min(64, Math.max(saRight, csaRight));
              root.style.setProperty("--fp-safe-top", `${{Math.round(topInset)}}px`);
              root.style.setProperty("--fp-safe-bottom", `${{Math.round(bottomInset)}}px`);
              root.style.setProperty("--fp-safe-left", `${{Math.round(leftInset)}}px`);
              root.style.setProperty("--fp-safe-right", `${{Math.round(rightInset)}}px`);
            }} else {{
              // Фолбэк на официальные CSS-переменные Telegram (--tg-safe-area-inset-* / --tg-content-safe-area-inset-*)
              root.style.removeProperty("--fp-safe-top");
              root.style.removeProperty("--fp-safe-bottom");
              root.style.removeProperty("--fp-safe-left");
              root.style.removeProperty("--fp-safe-right");
            }}
          }}
        }}
        function applyChromeColors(colorHex) {{
          const col = String(colorHex || "#0B0B0D");
          const metaTheme = document.querySelector('meta[name="theme-color"]');
          if (metaTheme) metaTheme.setAttribute("content", col);
          const app = tg();
          if (app) {{
            try {{ if (typeof app.setHeaderColor === "function") app.setHeaderColor(col); }} catch (_) {{}}
            try {{ if (typeof app.setBackgroundColor === "function") app.setBackgroundColor(col); }} catch (_) {{}}
            try {{
              if (typeof app.setBottomBarColor === "function" && hasApiVersion("7.10")) {{
                app.setBottomBarColor(col);
              }}
            }} catch (_) {{}}
          }}
          const ah = androidHost();
          if (ah && typeof ah.setSystemBarColor === "function") {{
            try {{ ah.setSystemBarColor(col); }} catch (_) {{}}
          }}
        }}
        function syncThemeColors(theme) {{
          const bg = theme === "light" ? "#F5F6F8" : "#0B0B0D";
          applyChromeColors(bg);
        }}
        function syncVerticalSwipes(lockSwipes) {{
          const app = tg();
          if (!app || !hasApiVersion("7.7")) return;
          try {{
            const fnName = lockSwipes ? "disableVerticalSwipes" : "enableVerticalSwipes";
            if (typeof app[fnName] === "function") app[fnName]();
          }} catch (_) {{}}
        }}
        function initApp() {{
          const app = tg();
          if (app) {{
            // 1. Сначала подписываемся на события fullscreenChanged / fullscreenFailed и safe-area, чтобы не пропустить мгновенный ответ SDK
            if (typeof app.onEvent === "function") {{
              ["viewportChanged", "safeAreaChanged", "contentSafeAreaChanged"].forEach((ev) => {{
                try {{ app.onEvent(ev, syncViewportVars); }} catch (_) {{}}
              }});
              try {{
                app.onEvent("fullscreenChanged", () => {{
                  const isFs = Boolean(app.isFullscreen);
                  document.body.classList.toggle("tg-fullscreen", isFs);
                  console.info("[FrankPhoto Fullscreen] fullscreenChanged:", {{ isFullscreen: isFs, version: app.version, platform: app.platform }});
                  syncViewportVars();
                }});
              }} catch (_) {{}}
              try {{
                app.onEvent("fullscreenFailed", (ev) => {{
                  const errCode = ev && ev.error ? String(ev.error) : "UNKNOWN";
                  if (errCode === "UNSUPPORTED" || errCode === "ALREADY_FULLSCREEN") {{
                    if (errCode === "UNSUPPORTED") fsUnsupported = true;
                  }}
                  console.warn("[FrankPhoto Fullscreen] Telegram отклонил requestFullscreen (fullscreenFailed):", {{
                    error: errCode,
                    version: app.version || "unknown",
                    platform: app.platform || "unknown",
                  }});
                  syncViewportVars();
                }});
              }} catch (_) {{}}
            }}
            // 2. Прямая инициализация Telegram WebApp: ready() -> expand() -> requestFullscreen()
            try {{ app.ready(); }} catch (err) {{ console.warn("[FrankPhoto Fullscreen] ready() error:", err); }}
            try {{ if (typeof app.expand === "function") app.expand(); }} catch (err) {{ console.warn("[FrankPhoto Fullscreen] expand() error:", err); }}
            syncThemeColors(document.documentElement.getAttribute("data-theme") || "dark");
            if (app.requestFullscreen) {{
              requestTelegramFullscreen(false);
            }} else {{
              fsUnsupported = true;
              console.warn("[FrankPhoto Fullscreen] app.requestFullscreen недоступен в Telegram SDK; активен fallback expand().", {{
                version: app.version || "unknown",
                platform: app.platform || "unknown",
              }});
            }}
            // Скрываем лишние системные кнопки Telegram, если они были активны
            try {{ if (app.MainButton && typeof app.MainButton.hide === "function") app.MainButton.hide(); }} catch (_) {{}}
            try {{ if (app.SecondaryButton && typeof app.SecondaryButton.hide === "function") app.SecondaryButton.hide(); }} catch (_) {{}}
            try {{ if (app.SettingsButton && typeof app.SettingsButton.hide === "function") app.SettingsButton.hide(); }} catch (_) {{}}
            try {{ if (typeof app.disableClosingConfirmation === "function") app.disableClosingConfirmation(); }} catch (_) {{}}
            // Однократная попытка войти в fullscreen по первому касанию, если Telegram требует user gesture
            if (!fsRetryBound && !fsUnsupported) {{
              fsRetryBound = true;
              const retryFsOnce = () => {{
                if (!app.isFullscreen && !fsUnsupported) {{
                  try {{ if (typeof app.expand === "function") app.expand(); }} catch (_) {{}}
                  requestTelegramFullscreen(true);
                }}
                syncViewportVars();
              }};
              window.addEventListener("pointerdown", retryFsOnce, {{ once: true, passive: true }});
            }}
          }} else {{
            console.info("[FrankPhoto Fullscreen] Запуск вне Telegram Mini App.");
          }}
          syncViewportVars();
          window.addEventListener("resize", syncViewportVars);
        }}
        function extractInitData() {{
          const app = tg();
          if (app && app.initData) return app.initData;
          try {{
            const hash = (window.location.hash || "").replace(/^#/, "");
            if (hash) {{
              const params = new URLSearchParams(hash);
              const raw = params.get("tgWebAppData");
              if (raw) return raw;
            }}
          }} catch (_) {{}}
          return "";
        }}
        function syncBackButton(needBack, onClickFn) {{
          backHandler = onClickFn || backHandler;
          const app = tg();
          if (app && app.BackButton && isTelegram()) {{
            try {{
              if (!backBound && typeof app.BackButton.onClick === "function") {{
                backBound = true;
                app.BackButton.onClick(() => {{ if (typeof backHandler === "function") backHandler(); }});
              }}
              if (needBack) {{
                app.BackButton.show();
                document.body.classList.add("tg-native-back");
              }} else {{
                app.BackButton.hide();
                document.body.classList.remove("tg-native-back");
              }}
              return;
            }} catch (_) {{}}
          }}
          document.body.classList.remove("tg-native-back");
        }}
        function openLink(url) {{
          const app = tg();
          if (app) {{
            if (url.startsWith("https://t.me/") && typeof app.openTelegramLink === "function") {{
              app.openTelegramLink(url);
              return;
            }}
            if (typeof app.openLink === "function") {{
              app.openLink(url);
              return;
            }}
          }}
          window.open(url, "_blank", "noopener");
        }}
        function setImmersiveFullscreen(enable) {{
          const on = Boolean(enable);
          const app = tg();
          const ah = androidHost();
          if (on) {{
            _tgFsBeforeLightbox = Boolean(app && app.isFullscreen);
            if (ah) {{
              try {{
                if (typeof ah.setImmersiveMode === "function") ah.setImmersiveMode(true);
                else if (typeof ah.enterImmersiveFullscreen === "function") ah.enterImmersiveFullscreen();
              }} catch (_) {{}}
            }}
            if (app) {{
              try {{ if (typeof app.expand === "function") app.expand(); }} catch (_) {{}}
              requestTelegramFullscreen(true);
              syncVerticalSwipes(true);
              applyChromeColors("#000000");
            }}
            const fsTarget = document.getElementById("lightbox") || document.documentElement;
            if (fsTarget && !document.fullscreenElement && !document.webkitFullscreenElement) {{
              try {{
                if (typeof fsTarget.requestFullscreen === "function") {{
                  const p = fsTarget.requestFullscreen({{ navigationUI: "hide" }});
                  if (p && typeof p.catch === "function") p.catch(() => {{}});
                }} else if (typeof fsTarget.webkitRequestFullscreen === "function") {{
                  fsTarget.webkitRequestFullscreen();
                }}
              }} catch (_) {{}}
            }}
          }} else {{
            if (ah) {{
              try {{
                if (typeof ah.setImmersiveMode === "function") ah.setImmersiveMode(false);
                else if (typeof ah.exitImmersiveFullscreen === "function") ah.exitImmersiveFullscreen();
              }} catch (_) {{}}
            }}
            try {{
              if (document.fullscreenElement && typeof document.exitFullscreen === "function") {{
                const p = document.exitFullscreen();
                if (p && typeof p.catch === "function") p.catch(() => {{}});
              }} else if (document.webkitFullscreenElement && typeof document.webkitExitFullscreen === "function") {{
                document.webkitExitFullscreen();
              }}
            }} catch (_) {{}}
            if (app && !_tgFsBeforeLightbox && typeof app.exitFullscreen === "function") {{
              try {{ app.exitFullscreen(); }} catch (_) {{}}
            }}
            syncVerticalSwipes(false);
            syncThemeColors(document.documentElement.getAttribute("data-theme") || "dark");
          }}
          syncViewportVars();
        }}
        ["fullscreenchange", "webkitfullscreenchange"].forEach((evName) => {{
          document.addEventListener(evName, () => {{
            const isNativeFs = Boolean(document.fullscreenElement || document.webkitFullscreenElement);
            const lb = document.getElementById("lightbox");
            if (!isNativeFs && lb && lb.classList.contains("open")) {{
              syncViewportVars();
            }}
          }});
        }});
        function getStartParam() {{
          const app = tg();
          if (app && app.initDataUnsafe && app.initDataUnsafe.start_param) {{
            return String(app.initDataUnsafe.start_param).trim();
          }}
          return "";
        }}
        return {{
          tg,
          isTelegram,
          initApp,
          syncViewportVars,
          syncThemeColors,
          applyChromeColors,
          requestTelegramFullscreen,
          setImmersiveFullscreen,
          syncVerticalSwipes,
          hasApiVersion,
          extractInitData,
          syncBackButton,
          openLink,
          getStartParam,
        }};
      }})();

      function getTelegramWebApp() {{
        return PlatformBridge.tg();
      }}

      function extractInitData() {{
        return PlatformBridge.extractInitData();
      }}

      const iconSvg = (name, cls = "ic") =>
        `<svg class="${{cls}}" aria-hidden="true"><use href="#ic-${{name}}"></use></svg>`;

      const REACTION_MAP = [
        {{ key: "👍", icon: "thumb-up", label: "Лайк" }},
        {{ key: "👎", icon: "thumb-down", label: "Дизлайк" }},
      ];

      const fpDiag = window.__FP_DIAG__ = {{
        reconnects: 0,
        playerErrors: 0,
        lastPlayerError: "",
        seekErrors: 0,
        repeatRequests: 0,
        videoLoadMs: 0,
        subtitleLoadMs: 0,
        slideSwitchMs: 0,
      }};

      const state = {{
        initData: "",
        authToken: "",
        user: null,
        feed: [],
        photos: [],
        mine: [],
        saved: [],
        liked: [],
        reposted: [],
        totalReceivedLikes: 0,
        activeProfileTab: "posts",
        sortBy: "popular",
        feedTab: "for_you",
        trendWindow: "24h",
        activeTag: "",
        feedOffset: 0,
        feedHasMore: false,
        feedAbort: null,
        feedScrollY: 0,
        lastViewSource: "recommendations",
        currentAuthorId: 0,
        mineSubTab: "own",
        uploadVisibility: "public",
        searchQuery: "",
        currentAlbum: null,
        currentAlbumCode: "",
        currentPhotoIdx: 0,
        currentMediaId: "",
        suppressTrackScrollUntil: 0,
        isProgrammaticScroll: false,
        isSwipingPost: false,
        isPhotoZoomed: false,
        previousTab: "feed",
        currentView: "feed",
        albumCache: new Map(),
        profileCache: new Map(),
        videoPositions: new Map(),
        uploadAborted: false,
        uploadActiveXhr: null,
        authorPostsOffset: 0,
        authorHasMore: false,
        authorProfileData: null,
        myProfileData: null,
        myPostsOffset: 0,
        myHasMore: false,
        profileReplyToId: "",
        authorReplyToId: "",
        myReplyToId: "",
        commentSubmitting: false,
        commentMode: "account",
        movePhotoIdx: -1,
        uploadFiles: [],
        coverIndex: 0,
        coverFile: null,
        coverPreviewUrl: "",
        replyToId: "",
        confirmAction: null,
      }};



      const $ = (id) => document.getElementById(id);

      // Snow: one RAF loop shared by two synchronized canvas layers.
      const SNOW_DEFAULT_MODE="bg-only";
      const snow={{enabled:true,mode:SNOW_DEFAULT_MODE,raf:0,last:0,lastFrame:0,w:0,h:0,dpr:1,back:[],front:[],bc:null,fc:null,bs:null,fs:null}};
      const snowBg=$("snowBackgroundCanvas"),snowFg=$("snowOverlayCanvas");
      function snowRead(){{try{{snow.enabled=localStorage.getItem("snow_enabled")!=="0";}}catch(_){{}}try{{snow.mode=localStorage.getItem("snow_mode")==="bg-and-overlay"?"bg-and-overlay":SNOW_DEFAULT_MODE;}}catch(_){{}}}}
      function snowSave(){{try{{localStorage.setItem("snow_enabled",snow.enabled?"1":"0");localStorage.setItem("snow_mode",snow.mode);}}catch(_){{}}}}
      function snowSprite(a){{const c=document.createElement("canvas");c.width=c.height=64;const x=c.getContext("2d");x.translate(32,32);x.lineCap="round";x.lineJoin="round";x.strokeStyle="rgba(242,249,255,"+a+")";x.fillStyle="rgba(248,252,255,"+a+")";x.shadowColor="rgba(220,240,255,"+(a*.45)+")";x.shadowBlur=3;x.lineWidth=2.15;x.beginPath();for(let k=0;k<6;k++){{const q=k*Math.PI/3,ex=Math.cos(q)*26,ey=Math.sin(q)*26;x.moveTo(0,0);x.lineTo(ex,ey);for(const t of [.58,.76]){{const bx=Math.cos(q)*26*t,by=Math.sin(q)*26*t;for(const side of [-1,1]){{const ang=q+Math.PI+side*.78;x.moveTo(bx,by);x.lineTo(bx+Math.cos(ang)*7.5,by+Math.sin(ang)*7.5);}}}}}}x.stroke();x.beginPath();x.arc(0,0,2.4,0,Math.PI*2);x.fill();return c;}}
      function snowMake(n,front){{const a=[];for(let i=0;i<n;i++){{a.push({{x:Math.random()*snow.w,y:Math.random()*snow.h,r:front?4.4+Math.random()*1.5:3.1+Math.random()*1.35,v:(front?23:12)+Math.random()*(front?22:17),d:7+Math.random()*15,p:Math.random()*6.28,o:front?.66+Math.random()*.18:.48+Math.random()*.25,rot:Math.random()*6.28,spin:(Math.random()-.5)*.18}});}}return a;}}
      function snowResize(){{snow.w=Math.max(1,innerWidth);snow.h=Math.max(1,innerHeight);snow.dpr=Math.min(2,Math.max(1,devicePixelRatio||1));[snowBg,snowFg].forEach(c=>{{c.width=Math.round(snow.w*snow.dpr);c.height=Math.round(snow.h*snow.dpr);c.style.width=snow.w+"px";c.style.height=snow.h+"px";}});snow.bc=snowBg.getContext("2d");snow.fc=snowFg.getContext("2d");snow.bc.setTransform(snow.dpr,0,0,snow.dpr,0,0);snow.fc.setTransform(snow.dpr,0,0,snow.dpr,0,0);const n=Math.max(34,Math.min(58,Math.round(snow.w/390*48))),nf=Math.round(n*.24);snow.front=snowMake(nf,true);snow.back=snowMake(n-nf,false);}}
      function snowDraw(ctx,a,sp,dt,t){{ctx.setTransform(snow.dpr,0,0,snow.dpr,0,0);ctx.clearRect(0,0,snow.w,snow.h);for(const p of a){{p.y+=p.v*dt;p.x+=Math.sin(t*.00055+p.p)*p.d*dt;if(p.y>snow.h+20){{p.y=-20;p.x=Math.random()*snow.w;}}if(p.x<-20)p.x=snow.w+14;else if(p.x>snow.w+20)p.x=-14;ctx.globalAlpha=p.o*(.94+Math.sin(t*.001+p.p)*.06);const z=p.r*2.7,c=Math.cos(p.rot),sn=Math.sin(p.rot);ctx.setTransform(snow.dpr*c,snow.dpr*sn,-snow.dpr*sn,snow.dpr*c,snow.dpr*p.x,snow.dpr*p.y);ctx.drawImage(sp,-z/2,-z/2,z,z);p.rot+=p.spin*dt;}}ctx.globalAlpha=1;ctx.setTransform(snow.dpr,0,0,snow.dpr,0,0);}}
      function snowTick(t){{if(!snow.enabled||document.hidden){{snow.raf=0;return;}}if(snow.lastFrame&&t-snow.lastFrame<1000/20){{snow.raf=requestAnimationFrame(snowTick);return;}}const dt=Math.min(.08,Math.max(0,(t-snow.last)/1000||0));snow.last=t;snow.lastFrame=t;snowDraw(snow.bc,snow.back,snow.bs,dt,t);if(snow.mode==="bg-and-overlay")snowDraw(snow.fc,snow.front,snow.fs,dt,t);else snow.fc.clearRect(0,0,snow.w,snow.h);snow.raf=requestAnimationFrame(snowTick);}}
            let snowScrollResumeTimer=0;
      function snowPauseWhileScrolling(){{if(!snow.enabled||document.hidden)return;if(snow.raf)cancelAnimationFrame(snow.raf);snow.raf=0;if(snowScrollResumeTimer)clearTimeout(snowScrollResumeTimer);snowScrollResumeTimer=setTimeout(()=>{{snowScrollResumeTimer=0;snowStart();}},240);}}
      window.addEventListener("scroll",snowPauseWhileScrolling,{{passive:true}});
      function snowStop(){{if(snow.raf)cancelAnimationFrame(snow.raf);snow.raf=0;snow.last=0;snow.lastFrame=0;[snowBg,snowFg].forEach(c=>{{c.getContext("2d").clearRect(0,0,c.width,c.height);c.classList.remove("is-active");}});}}
      function snowStart(){{if(!snow.enabled||document.hidden||snow.raf)return;snowBg.classList.add("is-active");snowFg.classList.toggle("is-active",snow.mode==="bg-and-overlay");snow.last=0;snow.raf=requestAnimationFrame(snowTick);}}
      function snowUI(){{$("snowEnabledToggle").setAttribute("aria-checked",snow.enabled?"true":"false");$("snowModeGroup").style.opacity=snow.enabled?"1":".45";$("snowModeBgOnly").setAttribute("aria-pressed",snow.mode==="bg-only"?"true":"false");$("snowModeOverlay").setAttribute("aria-pressed",snow.mode==="bg-and-overlay"?"true":"false");$("snowModeBgOnly").disabled=!snow.enabled;$("snowModeOverlay").disabled=!snow.enabled;}}
      function snowApply(){{snowSave();snowUI();if(!snow.enabled||document.hidden){{snowStop();return;}}if(!snow.bc)snowResize();snowBg.classList.add("is-active");snowFg.classList.toggle("is-active",snow.mode==="bg-and-overlay");snowStart();}}
      snowRead();snow.bs=snowSprite(.82);snow.fs=snowSprite(.92);snowResize();snowUI();
      $("snowEnabledToggle").addEventListener("click",()=>{{snow.enabled=!snow.enabled;snowApply();}});
      $("snowModeBgOnly").addEventListener("click",()=>{{snow.mode="bg-only";snowApply();}});
      $("snowModeOverlay").addEventListener("click",()=>{{snow.mode="bg-and-overlay";snowApply();}});
      window.addEventListener("resize",()=>{{snowResize();if(snow.enabled&&!document.hidden)snowApply();}},{{passive:true}});
      document.addEventListener("visibilitychange",()=>{{if(document.hidden)snowStop();else if(snow.enabled)snowApply();}});
      if(snow.enabled)snowApply();

      // Тема (тёмная / светлая)
      function applyTheme(theme) {{
        document.documentElement.setAttribute("data-theme", theme);
        try {{ localStorage.setItem("photobot_theme", theme); }} catch (_) {{}}
        const btn = $("themeToggleBtn");
        btn.innerHTML = theme === "light"
          ? `${{iconSvg("moon")}} Тёмная`
          : `${{iconSvg("sun")}} Светлая`;
        PlatformBridge.syncThemeColors(theme);
      }}
      let _savedTheme = "dark";
      try {{ _savedTheme = localStorage.getItem("photobot_theme") || "dark"; }} catch (_) {{}}
      applyTheme(_savedTheme);
      function renderNotifToggle(enabled) {{
        const btn = $("notifToggleBtn");
        btn.textContent = enabled ? "Включены" : "Отключены";
        btn.classList.toggle("primary", Boolean(enabled));
      }}
      renderNotifToggle(true);

      $("notifToggleBtn").addEventListener("click", async () => {{
        if (!state.user) {{
          showToast("Сначала войдите через Telegram");
          return;
        }}
        const nextVal = !(state.user.notifications_enabled !== false);
        try {{
          const res = await apiFetch("/api/settings/notifications", {{
            method: "POST",
            headers: {{ "Content-Type": "application/json" }},
            body: JSON.stringify({{ enabled: nextVal }}),
          }});
          state.user.notifications_enabled = res.notifications_enabled;
          renderNotifToggle(res.notifications_enabled);
          showToast(res.notifications_enabled ? "Уведомления включены" : "Уведомления отключены");
        }} catch (err) {{
          showToast(err.message);
        }}
      }});

      $("themeToggleBtn").addEventListener("click", () => {{
        const cur = document.documentElement.getAttribute("data-theme") || "dark";
        applyTheme(cur === "dark" ? "light" : "dark");
      }});
      function applyReducedMotion(on) {{
        document.body.classList.toggle("reduced-motion", Boolean(on));
        try {{ localStorage.setItem("fp_reduced_motion", on ? "1" : "0"); }} catch (_) {{}}
        const rb = $("reducedMotionBtn");
        if (rb) {{
          rb.textContent = on ? "Вкл." : "Выкл.";
          rb.classList.toggle("primary", Boolean(on));
        }}
      }}
      let _savedRm = false;
      try {{ _savedRm = localStorage.getItem("fp_reduced_motion") === "1"; }} catch (_) {{}}
      applyReducedMotion(_savedRm);
      if ($("reducedMotionBtn")) {{
        $("reducedMotionBtn").addEventListener("click", () => {{
          applyReducedMotion(!document.body.classList.contains("reduced-motion"));
        }});
      }}

      function escapeHtml(str) {{
        return String(str || "")
          .replace(/&/g, "&amp;")
          .replace(/</g, "&lt;")
          .replace(/>/g, "&gt;")
          .replace(/"/g, "&quot;");
      }}

      function setRichText(el, rawText) {{
        const escaped = escapeHtml(rawText);
        const withUrls = escaped.replace(
          /(https?:\/\/[^\s<]+)/gi,
          (url) => `<a class="rich-link" href="${{url}}" target="_blank" rel="noopener noreferrer">${{url}}</a>`
        );
        const withMentions = withUrls.replace(
          /(^|[\s(])@([A-Za-z0-9_]{{5,32}})\\b/g,
          (m, prefix, uname) => `${{prefix}}<a class="rich-link" href="https://t.me/${{uname}}" target="_blank" rel="noopener noreferrer">@${{uname}}</a>`
        );
        el.innerHTML = withMentions;
        el.querySelectorAll("a.rich-link").forEach((a) => {{
          a.addEventListener("click", (e) => {{
            const href = a.getAttribute("href") || "";
            const tgApp = getTelegramWebApp();
            if (tgApp) {{
              e.preventDefault();
              if (href.startsWith("https://t.me/") && typeof tgApp.openTelegramLink === "function") {{
                tgApp.openTelegramLink(href);
              }} else if (typeof tgApp.openLink === "function") {{
                tgApp.openLink(href);
              }} else {{
                window.open(href, "_blank", "noopener");
              }}
            }}
          }});
        }});
      }}

      let _toastTimer = null;
      function showToast(msg) {{
        const t = $("toast");
        t.textContent = msg;
        t.classList.add("show");
        if (_toastTimer) clearTimeout(_toastTimer);
        _toastTimer = setTimeout(() => {{
          t.classList.remove("show");
          _toastTimer = null;
        }}, 2100);
      }}

      function getViewerKey() {{
        try {{
          let k = localStorage.getItem("photobot_viewer_key") || "";
          if (!k) {{
            k = "v_" + Math.random().toString(36).slice(2) + Date.now().toString(36);
            localStorage.setItem("photobot_viewer_key", k);
          }}
          return k;
        }} catch (_) {{
          return "";
        }}
      }}

      let _viewTimer = null;
      function hasViewedInSession(code) {{
        try {{
          const raw = sessionStorage.getItem("photobot_viewed") || "";
          return raw.split(",").includes(code);
        }} catch (_) {{
          return false;
        }}
      }}
      function markViewedInSession(code) {{
        try {{
          const raw = sessionStorage.getItem("photobot_viewed") || "";
          const set = new Set(raw ? raw.split(",") : []);
          set.add(code);
          sessionStorage.setItem("photobot_viewed", Array.from(set).slice(-200).join(","));
        }} catch (_) {{}}
      }}
      function applyViewsToUI(code, viewsCount) {{
        if (state.currentAlbum && state.currentAlbum.code === code) {{
          state.currentAlbum.views_count = viewsCount;
          $("albumViews").innerHTML = `${{iconSvg("eye", "ic ic-sm")}}${{viewsCount}}`;
        }}
        state.feed.forEach((it) => {{ if (it.code === code) it.views_count = viewsCount; }});
        state.mine.forEach((it) => {{ if (it.code === code) it.views_count = viewsCount; }});
        state.saved.forEach((it) => {{ if (it.code === code) it.views_count = viewsCount; }});
        document.querySelectorAll(`[data-views-code="${{code}}"]`).forEach((el) => {{
          el.textContent = String(viewsCount);
        }});
      }}
      function cancelPendingView() {{
        if (_viewTimer) {{
          clearTimeout(_viewTimer);
          _viewTimer = null;
        }}
      }}
      function scheduleViewCount(code) {{
        cancelPendingView();
        if (!code || hasViewedInSession(code)) return;
        _viewTimer = setTimeout(async () => {{
          _viewTimer = null;
          if (hasViewedInSession(code)) return;
          markViewedInSession(code);
          try {{
            const vk = getViewerKey();
            const hdrs = {{ "Content-Type": "application/json" }};
            if (vk) hdrs["X-Viewer-Key"] = vk;
            const res = await apiFetch(`/api/albums/${{encodeURIComponent(code)}}/view`, {{
              method: "POST",
              headers: hdrs,
              body: JSON.stringify({{ source: state.lastViewSource || "feed" }}),
            }});
            if (res && typeof res.views_count === "number") {{
              applyViewsToUI(code, res.views_count);
            }}
          }} catch (_) {{}}
        }}, 750);
      }}

      const _inflightGetMap = new Map();

      async function apiFetch(url, options = {{}}) {{
        const method = String((options && options.method) || "GET").toUpperCase();
        const isGet = method === "GET";
        const canRetry = isGet || Boolean(options && options.retryOnBusy);
        const maxAttempts = canRetry ? 3 : 1;
        const headers = new Headers(options.headers || {{}});
        if (state.initData) {{
          headers.set("X-Telegram-Init-Data", state.initData);
        }}
        if (state.authToken) {{
          headers.set("X-Telegram-Auth-Token", state.authToken);
        }}

        const execOnce = async () => {{
          let lastErr = null;
          for (let attempt = 0; attempt < maxAttempts; attempt++) {{
            if (options.signal && options.signal.aborted) {{
              throw new DOMException("Aborted", "AbortError");
            }}
            try {{
              const res = await fetch(url, {{ ...options, headers }});
              let data = null;
              try {{ data = await res.json(); }} catch (_) {{}}
              if (!res.ok) {{
                const isBusy = res.status === 502 || res.status === 503 || res.status === 504;
                if (isBusy && attempt < maxAttempts - 1) {{
                  await new Promise((r) => setTimeout(r, attempt === 0 ? 450 : 1100));
                  continue;
                }}
                let fallbackMsg = `Сбой соединения с сервером (код ${{res.status}})`;
                if (res.status === 401 || res.status === 403) fallbackMsg = "Сессия истекла — перезапустите приложение";
                else if (res.status === 413) fallbackMsg = "Слишком большой размер фрагмента";
                else if (isBusy) {{
                  if (String(url).includes("/api/upload")) {{
                    fallbackMsg = "Хранилище временно занято — нажмите «Продолжить загрузку»";
                  }} else if (res.status === 504) {{
                    fallbackMsg = "Превышено время ожидания ответа сервера (504) — попробуйте повторить сохранение";
                  }} else {{
                    fallbackMsg = `Сервер временно недоступен (код ${{res.status}}) — попробуйте через пару секунд`;
                  }}
                }}
                const err = new Error((data && data.error) || fallbackMsg);
                err.status = res.status;
                err.code = (data && data.code) || "";
                err.data = data;
                throw err;
              }}
              return data;
            }} catch (err) {{
              if (err && err.name === "AbortError") throw err;
              lastErr = err;
              if (canRetry && !err.status && attempt < maxAttempts - 1) {{
                await new Promise((r) => setTimeout(r, attempt === 0 ? 450 : 1100));
                continue;
              }}
              throw err;
            }}
          }}
          throw lastErr || new Error("Сбой соединения с сервером");
        }};

        if (isGet && !options.signal && String(url).startsWith("/api/album/")) {{
          const key = String(url);
          if (_inflightGetMap.has(key)) return _inflightGetMap.get(key);
          const p = execOnce().finally(() => _inflightGetMap.delete(key));
          _inflightGetMap.set(key, p);
          return p;
        }}
        return execOnce();
      }}

      function _ensureAutoplayVideo(v) {{
        if (!v) return;
        v.muted = true;
        v.defaultMuted = true;
        v.loop = true;
        v.playsInline = true;
        v.setAttribute("muted", "");
        v.setAttribute("autoplay", "");
        v.setAttribute("loop", "");
        v.setAttribute("playsinline", "");
        v.setAttribute("webkit-playsinline", "");
        const tryPlay = () => {{
          try {{
            const p = v.play();
            if (p && typeof p.catch === "function") p.catch(() => {{}});
          }} catch (_) {{}}
        }};
        v.addEventListener("loadedmetadata", tryPlay, {{ once: true }});
        v.addEventListener("canplay", tryPlay, {{ once: true }});
        tryPlay();
      }}

      function setAvatar(el, name, photoUrl, isVideo) {{
        if (!el) return;
        const vid = Boolean(isVideo) || Boolean(state.user && state.user.photo_url === photoUrl && state.user.avatar_media_type === "video");
        if (photoUrl && vid) {{
          const existing = el.querySelector("video");
          if (existing && existing.getAttribute("data-src") === photoUrl) {{
            _ensureAutoplayVideo(existing);
            return;
          }}
          el.innerHTML = "";
          const v = document.createElement("video");
          v.src = photoUrl;
          v.setAttribute("data-src", photoUrl);
          v.preload = "auto";
          v.style.cssText = "width:100%;height:100%;object-fit:cover;border-radius:50%;display:block;pointer-events:none;";
          el.appendChild(v);
          _ensureAutoplayVideo(v);
        }} else if (photoUrl) {{
          el.innerHTML = `<img src="${{photoUrl}}" alt="" />`;
        }} else {{
          el.textContent = (name || "?").trim().charAt(0).toUpperCase() || "?";
        }}
      }}

      function syncTelegramBackButton() {{
        const needBack = $("lightbox").classList.contains("open")
          || state.currentView === "album"
          || state.currentView === "author"
          || state.currentView === "settings"
          || state.currentView === "upload";
        PlatformBridge.syncBackButton(needBack, handleBackNavigation);
      }}

      try {{
        if (typeof history !== "undefined" && "scrollRestoration" in history) {{
          history.scrollRestoration = "manual";
        }}
      }} catch (_) {{}}

      let _feedScrollRestoreRaf = null;
      let _albumTopPinActive = false;
      let _albumTopPinUntil = 0;
      let _albumTopPinTimers = [];
      let _albumOpenSeq = 0;
      let _albumPinSeq = 0;

      function getPageScrollY() {{
        const se = document.scrollingElement;
        return Math.max(
          window.scrollY || window.pageYOffset || 0,
          (se && se.scrollTop) || 0,
          (document.documentElement && document.documentElement.scrollTop) || 0,
          (document.body && document.body.scrollTop) || 0
        );
      }}

      function resetAllScrollContainersToTop() {{
        try {{
          const se = document.scrollingElement;
          if (se) se.scrollTop = 0;
          if (document.documentElement) document.documentElement.scrollTop = 0;
          if (document.body) document.body.scrollTop = 0;
          const va = $("viewAlbum");
          if (va) va.scrollTop = 0;
          const cont = document.querySelector(".container");
          if (cont) cont.scrollTop = 0;
          window.scrollTo(0, 0);
        }} catch (_) {{}}
      }}

      function cancelAlbumScrollPin() {{
        _albumPinSeq += 1;
        _albumTopPinActive = false;
        _albumTopPinUntil = 0;
        if (_albumTopPinTimers.length) {{
          _albumTopPinTimers.forEach((id) => clearTimeout(id));
          _albumTopPinTimers = [];
        }}
      }}

      function pinAlbumScrollTop(durationMs = 950) {{
        if (_feedScrollRestoreRaf !== null) {{
          cancelAnimationFrame(_feedScrollRestoreRaf);
          _feedScrollRestoreRaf = null;
        }}
        try {{
          const ae = document.activeElement;
          if (ae && ae !== document.body && typeof ae.blur === "function" && !ae.closest("#commentForm")) {{
            ae.blur();
          }}
        }} catch (_) {{}}
        cancelAlbumScrollPin();
        const pinSeq = _albumPinSeq;
        _albumTopPinActive = true;
        _albumTopPinUntil = Date.now() + durationMs;
        resetAllScrollContainersToTop();
        requestAnimationFrame(() => {{
          if (pinSeq !== _albumPinSeq || !_albumTopPinActive || state.currentView !== "album") return;
          resetAllScrollContainersToTop();
          requestAnimationFrame(() => {{
            if (pinSeq !== _albumPinSeq || !_albumTopPinActive || state.currentView !== "album") return;
            resetAllScrollContainersToTop();
          }});
        }});
        [60, 180, 380].forEach((ms) => {{
          const tid = setTimeout(() => {{
            if (pinSeq !== _albumPinSeq || !_albumTopPinActive || state.currentView !== "album") return;
            if (getPageScrollY() > 2) resetAllScrollContainersToTop();
          }}, ms);
          _albumTopPinTimers.push(tid);
        }});
        const endTid = setTimeout(() => {{
          if (pinSeq !== _albumPinSeq) return;
          _albumTopPinActive = false;
        }}, durationMs);
        _albumTopPinTimers.push(endTid);
      }}

      ["touchstart", "wheel", "pointerdown", "keydown"].forEach((evName) => {{
        window.addEventListener(evName, () => {{
          if (_albumTopPinActive) cancelAlbumScrollPin();
        }}, {{ passive: true }});
      }});
      window.addEventListener("scroll", () => {{
        if (_albumTopPinActive && state.currentView === "album") {{
          if (Date.now() < _albumTopPinUntil) {{
            if (getPageScrollY() > 2) resetAllScrollContainersToTop();
          }} else {{
            cancelAlbumScrollPin();
          }}
        }}
      }}, {{ passive: true }});

      function switchView(name, title) {{
        if (name === "saved") {{
          name = "profile";
          title = "Профиль";
          setTimeout(() => {{ if ($("myProfTabSaved")) $("myProfTabSaved").click(); }}, 0);
        }} else if (name === "mine" || name === "admin") {{
          name = "profile";
          title = "Профиль";
        }}
        if (_feedScrollRestoreRaf !== null) {{
          cancelAnimationFrame(_feedScrollRestoreRaf);
          _feedScrollRestoreRaf = null;
        }}
        const previousView = state.currentView;
        if (state.currentView === "feed" && name !== "feed") {{
          state.feedScrollY = getPageScrollY();
        }}
        state.currentView = name;
        document.querySelectorAll(".view").forEach((v) => v.classList.remove("active"));
        const map = {{
          feed: "viewFeed",
          upload: "viewUpload",
          album: "viewAlbum",
          author: "viewAuthor",
          profile: "viewProfile",
          settings: "viewSettings",
        }};
        if ($(map[name])) $(map[name]).classList.add("active");
        $("headerTitle").textContent = title;
        $("headerBackBtn").style.display = (name === "album" || name === "author" || name === "settings" || name === "upload") ? "inline-flex" : "none";
        document.querySelectorAll(".tab-btn").forEach((btn) => {{
          btn.classList.toggle("active", btn.dataset.tab === name);
        }});
        if (name === "album") {{
          // Каждая публикация открывается с начала страницы, независимо от scrollY ленты.
          pinAlbumScrollTop(950);
        }}
        if (name !== "album") {{
          _albumOpenSeq += 1;
          cancelAlbumScrollPin();
          cancelPendingView();
          releaseAlbumVideos();
          if ($("lightbox").classList.contains("open")) {{
            $("lightbox").classList.remove("open");
          }}
          document.body.classList.remove("lightbox-open", "landscape-video-fs");
          if (name === "upload" || name === "profile" || name === "settings" || name === "author") {{
            resetAllScrollContainersToTop();
          }}
        }}
        if (name === "feed" || name === "upload" || name === "profile" || name === "settings") {{
          syncUrlForAlbum("", 0);
        }}
        if (name === "feed" && previousView !== "feed") {{
          const targetFeedY = state.feedScrollY;
          _feedScrollRestoreRaf = requestAnimationFrame(() => {{
            _feedScrollRestoreRaf = null;
            if (state.currentView === "feed") {{
              window.scrollTo(0, targetFeedY);
            }}
          }});
        }}
        if (name === "profile" && state.user) {{ loadMyRichProfile(false, false); }}
        if (name === "settings" && state.user) {{ renderNsfwSettingBtn(); loadAuthorAnalytics(); }}
        syncTelegramBackButton();
      }}

      const ASPECT_CACHE_KEY = "fp_cover_aspect_v1";
      let _aspectCacheMem = null;
      function loadAspectCache() {{
        if (_aspectCacheMem) return _aspectCacheMem;
        try {{ _aspectCacheMem = JSON.parse(localStorage.getItem(ASPECT_CACHE_KEY) || "{{}}") || {{}}; }}
        catch (_) {{ _aspectCacheMem = {{}}; }}
        return _aspectCacheMem;
      }}
      function getCachedAspect(code) {{
        const c = loadAspectCache();
        const v = Number(c[code]);
        return Number.isFinite(v) && v >= 0.45 && v <= 2.2 ? v : 0;
      }}
      function saveCachedAspect(code, aspect) {{
        if (!code || !Number.isFinite(aspect) || aspect < 0.45 || aspect > 2.2) return;
        const c = loadAspectCache();
        const rounded = Math.round(aspect * 1000) / 1000;
        if (Math.abs((c[code] || 0) - rounded) < 0.015) return;
        c[code] = rounded;
        const keys = Object.keys(c);
        if (keys.length > 400) {{
          for (let i = 0; i < keys.length - 320; i++) delete c[keys[i]];
        }}
        try {{ localStorage.setItem(ASPECT_CACHE_KEY, JSON.stringify(c)); }} catch (_) {{}}
      }}
      function clampAspect(raw, fallback = 0.82) {{
        const v = Number(raw);
        if (!Number.isFinite(v) || v <= 0) return fallback;
        return Math.max(0.46, Math.min(2.15, v));
      }}
      function getMasonryColCount() {{
        const w = window.innerWidth || 390;
        if (w >= 980) return 4;
        if (w >= 640) return 3;
        return 2;
      }}

      // ===== Умная система предзагрузки и 3-уровневого кэширования медиа (v109) =====
      // Уровень 1 (L1): ограниченный RAM LRU-кэш ObjectURL (до 24 МБ / 12 МБ на слабых Android)
      // Уровень 2 (L2): локальный Cache API браузера (frankphoto-media-v109, до 120 записей, TTL 24ч/6ч)
      // Уровень 3 (L3): Telegram как постоянное хранилище оригиналов (file_id / file_unique_id + HTTP Range)
      const FrankPhotoPrefetch = (() => {{
        const CACHE_NAME = "frankphoto-media-v109";
        const PREFETCH_AHEAD = 4; // Подготавливаем 4 следующих публикации вперёд (окно 3-5 постов)
        const VIDEO_RANGE_BYTES = 1048575; // Первые 1 МБ видео (Range: bytes=0-1048575) для мгновенного старта
        const PROFILE_VIDEO_RANGE_BYTES = 524287; // Первые 512 КБ для видеоаватарки / видеообложки
        const TTL_IMAGE_MS = 24 * 60 * 60 * 1000;
        const TTL_VIDEO_MS = 6 * 60 * 60 * 1000;
        const MAX_L2_ITEMS = 120;

        const devMem = Number(navigator.deviceMemory || 4);
        const isLowMem = devMem <= 3;
        const MAX_L1_ITEMS = isLowMem ? 28 : 48;
        const MAX_L1_BYTES = (isLowMem ? 12 : 24) * 1024 * 1024;
        const MAX_IMG_CONC = isLowMem ? 2 : 3;
        const MAX_VID_CONC = 1;

        // L1 RAM LRU: url -> {{ objectUrl, bytes, ts }}
        const l1Map = new Map();
        let l1Bytes = 0;
        // Дедупликация активных загрузок: key -> Promise
        const inflight = new Map();
        // Приоритетные очереди: 0 = HIGH, 1 = NORMAL, 2 = LOW
        const imgQueues = [[], [], []];
        const vidQueue = [];
        let activeImg = 0;
        let activeVid = 0;
        let cacheObjPromise = null;
        let lastServerWarmKey = "";
        let lastServerWarmTs = 0;

        function isConstrainedNetwork() {{
          if (typeof navigator !== "undefined" && navigator.onLine === false) return true;
          const conn = navigator.connection || navigator.mozConnection || navigator.webkitConnection;
          if (!conn) return false;
          if (conn.saveData) return true;
          const et = String(conn.effectiveType || "").toLowerCase();
          return et === "slow-2g" || et === "2g";
        }}

        function openL2Cache() {{
          if (typeof window === "undefined" || !("caches" in window)) return Promise.resolve(null);
          if (!cacheObjPromise) {{
            cacheObjPromise = window.caches.open(CACHE_NAME).catch(() => null);
          }}
          return cacheObjPromise;
        }}

        function l1Get(url) {{
          const hit = l1Map.get(url);
          if (!hit) return null;
          l1Map.delete(url);
          l1Map.set(url, hit);
          return hit.objectUrl;
        }}

        function l1Put(url, blob) {{
          if (!blob || blob.size <= 0 || blob.size > MAX_L1_BYTES * 0.45) return null;
          const existing = l1Map.get(url);
          if (existing) {{
            l1Map.delete(url);
            l1Map.set(url, existing);
            return existing.objectUrl;
          }}
          const objectUrl = URL.createObjectURL(blob);
          l1Map.set(url, {{ objectUrl, bytes: blob.size, ts: Date.now() }});
          l1Bytes += blob.size;
          while ((l1Map.size > MAX_L1_ITEMS || l1Bytes > MAX_L1_BYTES) && l1Map.size > 1) {{
            const firstKey = l1Map.keys().next().value;
            const evicted = l1Map.get(firstKey);
            l1Map.delete(firstKey);
            if (evicted) {{
              l1Bytes = Math.max(0, l1Bytes - evicted.bytes);
              try {{ URL.revokeObjectURL(evicted.objectUrl); }} catch (_) {{}}
            }}
          }}
          return objectUrl;
        }}

        function clearL1() {{
          l1Map.forEach((entry) => {{
            try {{ URL.revokeObjectURL(entry.objectUrl); }} catch (_) {{}}
          }});
          l1Map.clear();
          l1Bytes = 0;
        }}

        async function pruneL2Cache() {{
          const cache = await openL2Cache();
          if (!cache) return;
          try {{
            const keys = await cache.keys();
            const now = Date.now();
            const valid = [];
            for (const req of keys) {{
              const resp = await cache.match(req);
              if (!resp) continue;
              const cachedAt = Number(resp.headers.get("X-FP-Cached-At") || 0);
              const ttl = Number(resp.headers.get("X-FP-TTL") || TTL_IMAGE_MS);
              if (cachedAt > 0 && now - cachedAt > ttl) {{
                await cache.delete(req);
              }} else {{
                valid.push({{ req, cachedAt }});
              }}
            }}
            if (valid.length > MAX_L2_ITEMS) {{
              valid.sort((a, b) => a.cachedAt - b.cachedAt);
              const dropCount = valid.length - MAX_L2_ITEMS;
              for (let i = 0; i < dropCount; i++) {{
                await cache.delete(valid[i].req);
              }}
            }}
          }} catch (_) {{}}
        }}

        async function l2GetBlob(cacheKey) {{
          const cache = await openL2Cache();
          if (!cache) return null;
          try {{
            const resp = await cache.match(cacheKey);
            if (!resp) return null;
            const cachedAt = Number(resp.headers.get("X-FP-Cached-At") || 0);
            const ttl = Number(resp.headers.get("X-FP-TTL") || TTL_IMAGE_MS);
            if (cachedAt > 0 && Date.now() - cachedAt > ttl) {{
              cache.delete(cacheKey).catch(() => {{}});
              return null;
            }}
            return await resp.blob();
          }} catch (_) {{
            return null;
          }}
        }}

        async function l2PutBlob(cacheKey, blob, contentType, ttlMs) {{
          if (!blob || blob.size <= 0 || blob.size > 6 * 1024 * 1024) return;
          const cache = await openL2Cache();
          if (!cache) return;
          try {{
            const headers = new Headers({{
              "Content-Type": contentType || blob.type || "application/octet-stream",
              "X-FP-Cached-At": String(Date.now()),
              "X-FP-TTL": String(ttlMs || TTL_IMAGE_MS),
            }});
            await cache.put(cacheKey, new Response(blob, {{ status: 200, headers }}));
          }} catch (err) {{
            // При переполнении квоты браузера (QuotaExceededError) чистим старый кэш
            try {{
              const keys = await cache.keys();
              for (let i = 0; i < Math.min(30, keys.length); i++) {{
                await cache.delete(keys[i]);
              }}
            }} catch (_) {{}}
          }}
        }}

        function _pumpImgQueue() {{
          while (activeImg < MAX_IMG_CONC) {{
            let job = null;
            for (let p = 0; p < imgQueues.length; p++) {{
              if (imgQueues[p].length) {{ job = imgQueues[p].shift(); break; }}
            }}
            if (!job) break;
            activeImg++;
            job().finally(() => {{
              activeImg = Math.max(0, activeImg - 1);
              _pumpImgQueue();
            }});
          }}
        }}

        function _pumpVidQueue() {{
          while (activeVid < MAX_VID_CONC && vidQueue.length) {{
            const job = vidQueue.shift();
            activeVid++;
            job().finally(() => {{
              activeVid = Math.max(0, activeVid - 1);
              _pumpVidQueue();
            }});
          }}
        }}

        function invalidate(url) {{
          if (!url || typeof url !== "string") return;
          const existing = l1Map.get(url);
          if (existing) {{
            l1Map.delete(url);
            l1Bytes = Math.max(0, l1Bytes - existing.bytes);
            try {{ URL.revokeObjectURL(existing.objectUrl); }} catch (_) {{}}
          }}
          openL2Cache().then((cache) => {{
            if (cache) cache.delete(url).catch(() => {{}});
          }}).catch(() => {{}});
        }}

        function fetchImageCached(url, priority = 1) {{
          if (!url || typeof url !== "string" || url.startsWith("blob:") || url.startsWith("data:")) {{
            return Promise.resolve(url || "");
          }}
          const l1Hit = l1Get(url);
          if (l1Hit) return Promise.resolve(l1Hit);
          if (inflight.has(url)) return inflight.get(url);

          const taskPromise = new Promise((resolve) => {{
            const run = async () => {{
              try {{
                const l2Blob = await l2GetBlob(url);
                if (l2Blob && l2Blob.size > 0 && !String(l2Blob.type || "").toLowerCase().includes("json") && !String(l2Blob.type || "").toLowerCase().includes("html")) {{
                  resolve(l1Put(url, l2Blob) || url);
                  return;
                }}
                if (priority > 0 && isConstrainedNetwork()) {{
                  resolve(url);
                  return;
                }}
                const maxAttempts = priority === 0 ? 2 : 1;
                for (let attempt = 0; attempt < maxAttempts; attempt++) {{
                  try {{
                    const reqUrl = attempt === 0 ? url : bustMediaCacheUrl(url);
                    const res = await fetch(reqUrl, {{ credentials: "same-origin" }});
                    if (!res.ok) {{
                      if (attempt + 1 < maxAttempts && (res.status >= 500 || res.status === 429 || res.status === 408)) {{
                        await new Promise((r) => setTimeout(r, 450));
                        continue;
                      }}
                      resolve(url);
                      return;
                    }}
                    const ct = (res.headers.get("Content-Type") || "").toLowerCase();
                    if (ct.includes("text/html") || ct.includes("application/json") || ct.includes("text/plain")) {{
                      resolve(url);
                      return;
                    }}
                    const blob = await res.blob();
                    if (!blob || blob.size <= 0) {{
                      if (attempt + 1 < maxAttempts) {{
                        await new Promise((r) => setTimeout(r, 450));
                        continue;
                      }}
                      resolve(url);
                      return;
                    }}
                    l2PutBlob(url, blob, ct || "image/jpeg", TTL_IMAGE_MS).catch(() => {{}});
                    resolve(l1Put(url, blob) || url);
                    return;
                  }} catch (_) {{
                    if (attempt + 1 < maxAttempts) {{
                      await new Promise((r) => setTimeout(r, 450));
                      continue;
                    }}
                  }}
                }}
                resolve(url);
              }} catch (_) {{
                resolve(url);
              }} finally {{
                // A stale task must never erase a newer request for the same URL.
                if (inflight.get(url) === taskPromise) inflight.delete(url);
              }}
            }};
            const lane = Math.max(0, Math.min(2, Number(priority) || 0));
            // A discarded prefetch must settle its Promise and release only its own key.
            run.cancel = () => {{
              if (inflight.get(url) === taskPromise) inflight.delete(url);
              resolve(url);
            }};
            if (imgQueues[lane].length >= 24 && lane > 0) {{
              const dropped = imgQueues[lane].shift();
              if (dropped) dropped.cancel();
            }}
            imgQueues[lane].push(run);
            _pumpImgQueue();
          }});
          inflight.set(url, taskPromise);
          return taskPromise;
        }}

        function prefetchVideoHead(url, rangeEnd = VIDEO_RANGE_BYTES) {{
          if (!url || typeof url !== "string" || isConstrainedNetwork()) return;
          const cleanUrl = url.split("#")[0];
          const cacheKey = `${{cleanUrl}}#fp_range_0_${{rangeEnd}}`;
          if (inflight.has(cacheKey)) return;
          const p = new Promise((resolve) => {{
            const run = async () => {{
              try {{
                const existing = await l2GetBlob(cacheKey);
                if (existing) {{ resolve(true); return; }}
                const res = await fetch(cleanUrl, {{
                  headers: {{ "Range": `bytes=0-${{rangeEnd}}` }},
                  credentials: "same-origin",
                }});
                if (res.ok || res.status === 206) {{
                  const ct = (res.headers.get("Content-Type") || "").toLowerCase();
                  if (!ct.includes("text/html") && !ct.includes("application/json")) {{
                    const blob = await res.blob();
                    await l2PutBlob(cacheKey, blob, ct || "video/mp4", TTL_VIDEO_MS);
                  }}
                }}
                resolve(true);
              }} catch (_) {{
                resolve(false);
              }} finally {{
                inflight.delete(cacheKey);
              }}
            }};
            if (vidQueue.length >= 4) vidQueue.shift();
            vidQueue.push(run);
            _pumpVidQueue();
          }});
          inflight.set(cacheKey, p);
        }}

        function attachImage(imgEl, url, priority = 0, opts = {{}}) {{
          if (!imgEl || !url) return;
          imgEl.dataset.fpOrigUrl = url;
          imgEl.dataset.fpRetry = "0";
          const maxRetries = Number.isFinite(Number(opts.maxRetries)) ? Number(opts.maxRetries) : 2;
          const onPermanentError = typeof opts.onPermanentError === "function" ? opts.onPermanentError : null;
          const onRecovered = typeof opts.onRecovered === "function" ? opts.onRecovered : null;

          const manualRetry = () => {{
            imgEl.dataset.fpRetry = "0";
            invalidate(url);
            imgEl.style.display = "";
            imgEl.src = bustMediaCacheUrl(url);
          }};

          if (!imgEl._fpResilientBound) {{
            imgEl._fpResilientBound = true;
            imgEl.addEventListener("load", () => {{
              if (imgEl._fpRetryTimer) {{
                clearTimeout(imgEl._fpRetryTimer);
                imgEl._fpRetryTimer = null;
              }}
              imgEl.dataset.fpRetry = "0";
              if (typeof imgEl._fpOnRecovered === "function") imgEl._fpOnRecovered();
            }});
            imgEl.addEventListener("error", () => {{
              const orig = imgEl.dataset.fpOrigUrl || "";
              if (!orig) return;
              // Если отозвался временный ObjectURL из L1 — мгновенно переключаемся на прямой URL.
              if (String(imgEl.currentSrc || imgEl.src || "").startsWith("blob:")) {{
                invalidate(orig);
                imgEl.src = orig;
                return;
              }}
              const retries = Number(imgEl.dataset.fpRetry || "0");
              const limit = Number(imgEl.dataset.fpMaxRetries || "2");
              if (retries < limit) {{
                imgEl.dataset.fpRetry = String(retries + 1);
                invalidate(orig);
                const delay = retries === 0 ? 500 : 1300;
                if (imgEl._fpRetryTimer) clearTimeout(imgEl._fpRetryTimer);
                imgEl._fpRetryTimer = setTimeout(() => {{
                  imgEl._fpRetryTimer = null;
                  if (!imgEl.isConnected) return;
                  imgEl.src = bustMediaCacheUrl(orig);
                }}, delay);
                return;
              }}
              if (typeof imgEl._fpOnPermanentError === "function") {{
                imgEl._fpOnPermanentError(imgEl, () => {{
                  imgEl.dataset.fpRetry = "0";
                  invalidate(orig);
                  imgEl.style.display = "";
                  imgEl.src = bustMediaCacheUrl(orig);
                }});
              }}
            }});
          }}
          imgEl.dataset.fpMaxRetries = String(maxRetries);
          imgEl._fpOnPermanentError = onPermanentError;
          imgEl._fpOnRecovered = onRecovered;

          const fast = l1Get(url);
          if (fast) {{
            imgEl.src = fast;
            return;
          }}
          fetchImageCached(url, priority).then((resolved) => {{
            if (imgEl.isConnected && imgEl.dataset.fpOrigUrl === url && resolved) {{
              imgEl.src = resolved;
            }}
          }});
          return manualRetry;
        }}

        function warmServerMetadata(albumCodes, authorIds) {{
          if (isConstrainedNetwork()) return;
          const codes = (albumCodes || []).filter(Boolean).slice(0, 5);
          const authors = (authorIds || []).filter((x) => Number(x) > 0).slice(0, 4);
          if (!codes.length && !authors.length) return;
          const sig = `${{codes.join(",")}}|${{authors.join(",")}}`;
          const now = Date.now();
          if (sig === lastServerWarmKey && now - lastServerWarmTs < 15000) return;
          lastServerWarmKey = sig;
          lastServerWarmTs = now;
          const headers = new Headers({{ "Content-Type": "application/json" }});
          if (state.initData) headers.set("X-Telegram-Init-Data", state.initData);
          if (state.authToken) headers.set("X-Telegram-Auth-Token", state.authToken);
          fetch("/api/prefetch", {{
            method: "POST",
            headers,
            body: JSON.stringify({{ album_codes: codes, author_ids: authors }}),
          }}).catch(() => {{}});
        }}

        function prefetchAlbumMeta(code) {{
          if (!code || state.albumCache.has(code) || isConstrainedNetwork()) return;
          const key = `meta:${{code}}`;
          if (inflight.has(key)) return;
          const p = apiFetch(`/api/album/${{encodeURIComponent(code)}}`)
            .then((data) => {{
              if (data && data.code) {{
                state.albumCache.set(code, data);
                const first = (data.photos || []).find((x) => x.media_type !== "audio");
                if (first) {{
                  if (first.media_type === "video") {{
                    if (first.thumb_url) fetchImageCached(first.thumb_url, 2);
                    if (first.url) prefetchVideoHead(first.url, VIDEO_RANGE_BYTES);
                  }} else if (first.url) {{
                    fetchImageCached(first.url, 2);
                  }}
                }}
              }}
            }})
            .catch(() => {{}})
            .finally(() => inflight.delete(key));
          inflight.set(key, p);
        }}

        function prefetchFeedWindow(items, startIdx) {{
          if (!Array.isArray(items) || !items.length || isConstrainedNetwork()) return;
          const slice = items.slice(Math.max(0, startIdx), Math.max(0, startIdx) + PREFETCH_AHEAD);
          if (!slice.length) return;
          const codes = [];
          const authorIds = [];
          slice.forEach((it, offset) => {{
            if (!it) return;
            if (it.code) codes.push(it.code);
            if (it.author_id) authorIds.push(it.author_id);
            if (it.cover_url && it.cover_type !== "audio") {{
              if (it.cover_type === "video" && !it.cover_has_thumb) {{
                if (offset === 0) prefetchVideoHead(it.cover_url, PROFILE_VIDEO_RANGE_BYTES);
              }} else {{
                fetchImageCached(it.cover_url, 1);
              }}
            }}
            if (it.author_photo_url && !String(it.author_photo_url).endsWith(".mp4")) {{
              fetchImageCached(it.author_photo_url, 2);
            }}
            if (offset < 2 && it.code) {{
              prefetchAlbumMeta(it.code);
            }}
          }});
          warmServerMetadata(codes, authorIds);
        }}

        function prefetchAlbumAround(albumData, activeIdx) {{
          if (!albumData || !Array.isArray(albumData.photos) || isConstrainedNetwork()) return;
          const vis = albumData.photos.filter((p) => p.media_type !== "audio");
          [activeIdx + 1, activeIdx + 2].forEach((ni, step) => {{
            const item = vis[ni];
            if (!item) return;
            if (item.media_type === "video") {{
              if (item.thumb_url) fetchImageCached(item.thumb_url, 1);
              if (step === 0 && item.url) prefetchVideoHead(item.url, VIDEO_RANGE_BYTES);
            }} else if (item.url) {{
              fetchImageCached(item.url, 1);
            }}
          }});
        }}

        function prefetchProfileAssets(prof) {{
          if (!prof || isConstrainedNetwork()) return;
          if (prof.photo_url) {{
            if (prof.avatar_media_type === "video") prefetchVideoHead(prof.photo_url, PROFILE_VIDEO_RANGE_BYTES);
            else fetchImageCached(prof.photo_url, 0);
          }}
          if (prof.banner_url) {{
            if (prof.banner_media_type === "video") prefetchVideoHead(prof.banner_url, PROFILE_VIDEO_RANGE_BYTES);
            else fetchImageCached(prof.banner_url, 1);
          }}
          const posts = Array.isArray(prof.posts) ? prof.posts.slice(0, 6) : [];
          posts.forEach((p) => {{
            if (p && p.cover_url && p.cover_type !== "audio" && !(p.cover_type === "video" && !p.cover_has_thumb)) {{
              fetchImageCached(p.cover_url, 2);
            }}
          }});
          if (prof.id) warmServerMetadata(posts.slice(0, 3).map((p) => p.code), [prof.id]);
        }}

        function getStats() {{
          return {{
            l1Items: l1Map.size,
            l1Bytes,
            maxL1Bytes: MAX_L1_BYTES,
            inflight: inflight.size,
            prefetchAhead: PREFETCH_AHEAD,
            lowMemMode: isLowMem,
          }};
        }}

        // Периодическая очистка просроченного кэша + авто-восстановление при возврате сети + освобождение RAM
        setTimeout(() => pruneL2Cache(), 2500);
        window.addEventListener("pagehide", clearL1);
        window.addEventListener("online", () => {{
          _pumpImgQueue();
          _pumpVidQueue();
        }});

        return {{
          PREFETCH_AHEAD,
          attachImage,
          invalidate,
          fetchImageCached,
          prefetchVideoHead,
          prefetchFeedWindow,
          prefetchAlbumAround,
          prefetchProfileAssets,
          warmServerMetadata,
          pruneL2Cache,
          clearL1,
          getStats,
        }};
      }})();
      window.FrankPhotoPrefetch = FrankPhotoPrefetch;

      const _lazyMediaObserver = (typeof IntersectionObserver !== "undefined")
        ? new IntersectionObserver((entries) => {{
            entries.forEach((entry) => {{
              if (!entry.isIntersecting) return;
              const el = entry.target;
              const ds = el.dataset.src;
              if (ds) {{
                if (el.tagName === "IMG") {{
                  FrankPhotoPrefetch.attachImage(el, ds, 0);
                }} else {{
                  el.src = ds;
                }}
                delete el.dataset.src;
              }}
              const cardEl = el.closest && el.closest(".card");
              if (cardEl && cardEl.dataset.feedIdx !== undefined) {{
                const idx = Number(cardEl.dataset.feedIdx);
                const grid = cardEl.closest && cardEl.closest(".masonry-grid");
                if (grid && Array.isArray(grid._masonryItems) && Number.isFinite(idx)) {{
                  FrankPhotoPrefetch.prefetchFeedWindow(grid._masonryItems, idx + 1);
                }}
              }}
              _lazyMediaObserver.unobserve(el);
            }});
          }}, {{ rootMargin: "360px 0px" }})
        : null;

      function createMasonryCard(item, allowDelete) {{
        const card = document.createElement("article");
        card.className = "card";
        card.dataset.albumCode = item.code || "";
        const serverAspect = Number(item.cover_aspect) || 0;
        const cachedAspect = serverAspect || getCachedAspect(item.code);
        const defaultAspect = item.cover_type === "audio" ? 1.0 : (item.cover_type === "video" ? 0.78 : 0.82);
        const initAspect = clampAspect(cachedAspect, defaultAspect);
        card.dataset.aspect = String(initAspect);

        let coverInner = "";
        if (item.cover_type === "audio") {{
          coverInner = `<div class="media-placeholder">${{iconSvg("music", "ic ic-xl")}}<span>Музыка</span></div>`;
        }} else if (item.cover_type === "video" && !item.cover_has_thumb) {{
          coverInner = `<video class="card-video-thumb" data-src="${{item.cover_url}}#t=0.1" muted playsinline preload="metadata"></video><span class="video-play-badge">${{iconSvg("play", "ic ic-xs")}}</span>`;
        }} else {{
          const playBadge = (item.cover_type === "video" || item.has_video) ? `<span class="video-play-badge">${{iconSvg("play", "ic ic-xs")}}</span>` : "";
          coverInner = `<img data-src="${{item.cover_url}}" loading="lazy" decoding="async" alt="" />${{playBadge}}`;
        }}

        card.innerHTML = `
          <div class="card-cover" style="--card-aspect:${{initAspect}};">
            ${{coverInner}}
            ${{allowDelete && item.visibility === "link_only" ? `<span class="badge-vis">${{iconSvg("link", "ic ic-sm")}}По ссылке</span>` : ""}}
            ${{item.count > 1 ? `<span class="badge-count">${{item.count}} файл.</span>` : ""}}
            ${{(item.has_video && (item.processing_status === "uploaded" || item.processing_status === "processing")) ? `<span class="badge-vis" style="left:8px;top:8px;right:auto;">Обработка…</span>` : ""}}
          </div>
          <div class="card-body">
            ${{item.game ? `<div class="card-game-tag">${{iconSvg("gamepad", "ic ic-sm")}}${{escapeHtml(item.game)}}</div>` : ""}}
            <h3 class="card-title"></h3>
            <div class="card-sub">
              <span class="card-author"></span>
              <span class="card-stats">
                <span class="stat-pair">${{iconSvg("eye", "ic ic-sm")}}<span data-views-code="${{item.code}}">${{item.views_count || 0}}</span></span>
                <span class="stat-pair">${{iconSvg("thumb-up", "ic ic-sm")}}${{item.likes_count || 0}}</span>
                <span class="stat-pair">${{iconSvg("comment", "ic ic-sm")}}${{item.comments_count || 0}}</span>
              </span>
            </div>
          </div>
        `;
        card.querySelector(".card-title").textContent = item.title || (item.count > 1 ? "Альбом" : "Фотография");
        card.querySelector(".card-author").innerHTML = `${{escapeHtml(item.author_name || "Автор")}}${{renderCustomEmojiHtml(item.author_name_emoji || "")}}`;

        const coverEl = card.querySelector(".card-cover");
        const imgEl = card.querySelector(".card-cover img");
        if (imgEl) {{
          imgEl.addEventListener("load", () => {{
            imgEl.classList.add("is-loaded");
            if (imgEl.naturalWidth > 0 && imgEl.naturalHeight > 0) {{
              const realA = clampAspect(imgEl.naturalWidth / imgEl.naturalHeight, initAspect);
              if (Math.abs(realA - initAspect) > 0.03) {{
                coverEl.style.setProperty("--card-aspect", String(realA));
                card.dataset.aspect = String(realA);
              }}
              saveCachedAspect(item.code, realA);
            }}
          }}, {{ once: true }});
          const _showCardPhotoRetry = (retryFn) => {{
            if (!coverEl || coverEl.querySelector(".fp-img-retry-box")) return;
            const fb = document.createElement("div");
            fb.className = "fp-img-retry-box";
            fb.innerHTML = `<span>Не удалось загрузить фото</span><button type="button" class="mini-btn">Повторить</button>`;
            const retryBtn = fb.querySelector("button");
            if (retryBtn) {{
              retryBtn.addEventListener("click", (ev) => {{
                ev.stopPropagation();
                fb.remove();
                retryFn();
              }});
            }}
            coverEl.appendChild(fb);
          }};
          imgEl.addEventListener("load", () => {{
            const oldFb = coverEl && coverEl.querySelector(".fp-img-retry-box");
            if (oldFb) oldFb.remove();
          }});
          imgEl.addEventListener("error", () => {{
            // Если включён автоповтор через FrankPhotoPrefetch и попытки ещё есть — не показываем заглушку раньше времени.
            if (imgEl._fpResilientBound && Number(imgEl.dataset.fpRetry || "0") < Number(imgEl.dataset.fpMaxRetries || "2")) {{
              return;
            }}
            imgEl.classList.add("is-loaded");
            const fallbackVideoUrl = (item.video_url && !String(item.video_url).startsWith("blob:"))
              ? item.video_url
              : ((item.cover_type === "video" || item.has_video) ? `/media/${{encodeURIComponent(item.code)}}/0` : "");
            if (fallbackVideoUrl) {{
              imgEl.style.display = "none";
              const fbVid = document.createElement("video");
              fbVid.className = "card-video-thumb";
              fbVid.muted = true;
              fbVid.playsInline = true;
              fbVid.preload = "metadata";
              fbVid.src = `${{fallbackVideoUrl}}#t=0.1`;
              fbVid.addEventListener("loadeddata", () => {{
                fbVid.classList.add("is-loaded");
                try {{ if (fbVid.currentTime < 0.05) fbVid.currentTime = Math.min(0.15, fbVid.duration || 0.15); }} catch (_) {{}}
              }}, {{ once: true }});
              fbVid.addEventListener("error", () => {{
                fbVid.remove();
                const fb = document.createElement("div");
                fb.className = "video-fallback-poster";
                fb.innerHTML = `${{iconSvg("play", "ic ic-xl")}}<span>${{escapeHtml((item.title || "Видео").slice(0, 24))}}</span><button type="button" class="mini-btn" style="margin-top:6px;">Повторить</button>`;
                const retryBtn = fb.querySelector("button");
                if (retryBtn) {{
                  retryBtn.addEventListener("click", (ev) => {{
                    ev.stopPropagation();
                    fb.remove();
                    imgEl.style.display = "";
                    imgEl.src = bustMediaCacheUrl(item.cover_url);
                  }});
                }}
                coverEl.insertBefore(fb, coverEl.firstChild);
              }}, {{ once: true }});
              coverEl.insertBefore(fbVid, coverEl.firstChild);
            }} else {{
              _showCardPhotoRetry(() => {{
                FrankPhotoPrefetch.invalidate(item.cover_url);
                imgEl.dataset.fpRetry = "0";
                imgEl.src = bustMediaCacheUrl(item.cover_url);
              }});
            }}
          }});
          if (_lazyMediaObserver) _lazyMediaObserver.observe(imgEl);
          else if (imgEl.dataset.src) {{ imgEl.src = imgEl.dataset.src; delete imgEl.dataset.src; }}
        }}

        const cardVid = card.querySelector("video.card-video-thumb");
        if (cardVid) {{
          cardVid.addEventListener("loadedmetadata", () => {{
            if (cardVid.videoWidth > 0 && cardVid.videoHeight > 0) {{
              const realA = clampAspect(cardVid.videoWidth / cardVid.videoHeight, initAspect);
              coverEl.style.setProperty("--card-aspect", String(realA));
              card.dataset.aspect = String(realA);
              saveCachedAspect(item.code, realA);
            }}
          }}, {{ once: true }});
          cardVid.addEventListener("loadeddata", () => {{
            cardVid.classList.add("is-loaded");
            try {{ if (cardVid.currentTime < 0.05) cardVid.currentTime = Math.min(0.15, cardVid.duration || 0.15); }} catch (_) {{}}
          }}, {{ once: true }});
          if (_lazyMediaObserver) _lazyMediaObserver.observe(cardVid);
          else if (cardVid.dataset.src) {{ cardVid.src = cardVid.dataset.src; delete cardVid.dataset.src; }}
        }}

        card.addEventListener("click", () => openAlbum(item.code));
        return card;
      }}

      function renderCards(container, emptyEl, items, allowDelete, opts = {{}}) {{
        const append = Boolean(opts && opts.append);
        const colCount = getMasonryColCount();
        container.classList.add("masonry-grid");

        if (!append) {{
          container.innerHTML = "";
          container._masonryHeights = new Array(colCount).fill(0);
          container._masonryCols = [];
          container._masonryCount = colCount;
          container._masonryItems = Array.isArray(items) ? [...items] : [];
          container._masonryAllowDelete = Boolean(allowDelete);
          container._masonryEmptyEl = emptyEl;
          for (let c = 0; c < colCount; c++) {{
            const col = document.createElement("div");
            col.className = "masonry-col";
            container.appendChild(col);
            container._masonryCols.push(col);
          }}
        }} else {{
          if (!container._masonryCols || container._masonryCount !== colCount) {{
            const allItems = (container._masonryItems || []).concat(items || []);
            renderCards(container, emptyEl, allItems, allowDelete, {{ append: false }});
            return;
          }}
          container._masonryItems = (container._masonryItems || []).concat(items || []);
        }}

        const totalItems = (container._masonryItems || []).length;
        if (!totalItems) {{
          if (emptyEl) emptyEl.style.display = "flex";
          return;
        }}
        if (emptyEl) emptyEl.style.display = "none";

        const cols = container._masonryCols;
        const heights = container._masonryHeights;
        const baseIdx = append ? Math.max(0, (container._masonryItems || []).length - (items || []).length) : 0;
        (items || []).forEach((item, localIdx) => {{
          const card = createMasonryCard(item, allowDelete);
          card.dataset.feedIdx = String(baseIdx + localIdx);
          const aspect = Number(card.dataset.aspect) || 0.82;
          // Оценочная относительная высота карточки = (1 / aspect) + компактный подвал
          const estHeight = (1 / Math.max(0.45, aspect)) + 0.34;
          let bestCol = 0;
          for (let i = 1; i < heights.length; i++) {{
            if (heights[i] < heights[bestCol]) bestCol = i;
          }}
          cols[bestCol].appendChild(card);
          heights[bestCol] += estHeight;
        }});
        if (!append && Array.isArray(items) && items.length) {{
          FrankPhotoPrefetch.prefetchFeedWindow(items, 0);
        }}
      }}

      let _lastMasonryCols = getMasonryColCount();
      window.addEventListener("resize", () => {{
        const nextCols = getMasonryColCount();
        if (nextCols === _lastMasonryCols) return;
        _lastMasonryCols = nextCols;
        ["feedGrid", "savedGrid", "mineGrid", "authorPostsGrid", "similarGrid"].forEach((id) => {{
          const el = $(id);
          if (el && Array.isArray(el._masonryItems) && el._masonryItems.length) {{
            renderCards(el, el._masonryEmptyEl, el._masonryItems, el._masonryAllowDelete, {{ append: false }});
          }}
        }});
      }});

      function renderFilteredFeed() {{
        const q = state.searchQuery.trim().toLowerCase();
        const list = q
          ? state.feed.filter((x) =>
              (x.title || "").toLowerCase().includes(q)
              || (x.description || "").toLowerCase().includes(q)
              || (x.author_name || "").toLowerCase().includes(q)
            )
          : state.feed;
        renderCards($("feedGrid"), $("feedEmpty"), list, false);
      }}

      $("feedSearch").addEventListener("input", (e) => {{
        state.searchQuery = e.target.value || "";
        renderFilteredFeed();
      }});

      async function authenticateTelegram(showSuccessToast = false, opts = {{}}) {{
        const tgApp = getTelegramWebApp();
        if (tgApp) {{
          try {{ tgApp.ready(); tgApp.expand(); }} catch (_) {{}}
        }}
        state.initData = extractInitData();

        // Подхватываем подписанный ?tg_auth= от бота или сохранённую сессию из localStorage
        const urlParams = new URLSearchParams(window.location.search);
        const urlAuth = (urlParams.get("tg_auth") || "").trim();
        if (urlAuth) {{
          state.authToken = urlAuth;
          try {{ localStorage.setItem("photobot_auth_token", urlAuth); }} catch (_) {{}}
        }} else if (!state.authToken) {{
          try {{ state.authToken = localStorage.getItem("photobot_auth_token") || ""; }} catch (_) {{}}
        }}

        if (!state.initData && !state.authToken) {{
          state.user = null;
          $("userName").textContent = "Гость";
          $("profileName").textContent = "Гость";
          $("profileUsername").textContent = "Нажмите кнопку ниже для входа через Telegram";
          $("profileId").textContent = "";
          $("tgLoginBtn").style.display = "inline-flex";
          if (showSuccessToast && BOT_USERNAME) {{
            const albumCode = String((state.currentAlbum && state.currentAlbum.code) || "").trim();
            const loginPayload = albumCode ? `login_${{albumCode}}` : "login";
            const loginLink = `https://t.me/${{BOT_USERNAME}}?start=${{encodeURIComponent(loginPayload)}}`;
            if (tgApp && typeof tgApp.openTelegramLink === "function") {{
              tgApp.openTelegramLink(loginLink);
            }} else {{
              window.location.href = loginLink;
            }}
          }}
          return false;
        }}

        try {{
          const me = await apiFetch("/api/me");
          state.user = me.user;
          refreshCommentModeIdentity();
          if (me.session_token) {{
            state.authToken = me.session_token;
            try {{ localStorage.setItem("photobot_auth_token", me.session_token); }} catch (_) {{}}
          }}
          updateNotifBadge(me.unread_notifications || 0);
          renderNotifToggle(state.user.notifications_enabled !== false);
          renderNsfwSettingBtn();
          const allowOnb = Boolean(opts && opts.allowOnboarding);
          const localDoneKey = state.user ? `fp_content_onb_done_${{state.user.id}}` : "";
          let localDone = false;
          try {{ localDone = Boolean(localDoneKey && localStorage.getItem(localDoneKey) === "1"); }} catch (_) {{}}
          if (state.user && state.user.content_onboarding_done && localDoneKey) {{
            try {{ localStorage.setItem(localDoneKey, "1"); }} catch (_) {{}}
          }} else if (allowOnb && state.user && !state.user.content_onboarding_done && !localDone && state.currentView !== "album") {{
            openContentSettingsModal(true);
          }}
          $("userName").textContent = state.user.display_name;
          setAvatar($("userAvatar"), state.user.display_name, state.user.photo_url);
          $("profileName").textContent = state.user.display_name;
          $("profileUsername").textContent = state.user.username ? `@${{state.user.username}}` : "Аккаунт Telegram подтверждён";
          $("profileId").textContent = `Telegram ID: ${{state.user.id}}`;
          setAvatar($("profileAvatar"), state.user.display_name, state.user.photo_url);
          $("tgLoginBtn").style.display = "none";
          if (showSuccessToast) {{
            showToast("Вход через Telegram подтверждён");
          }}
          return true;
        }} catch (err) {{
          state.user = null;
          // Не оставляем просроченный/отозванный токен: иначе кнопка входа
          // будет бесконечно повторять тот же неуспешный запрос.
          state.authToken = "";
          try {{ localStorage.removeItem("photobot_auth_token"); }} catch (_) {{}}
          $("userName").textContent = "Гость";
          $("tgLoginBtn").style.display = "inline-flex";
          showToast(err.message || "Не удалось подтвердить вход. Повторите авторизацию через бота.");
          if (showSuccessToast && BOT_USERNAME) {{
            const albumCode = String((state.currentAlbum && state.currentAlbum.code) || "").trim();
            const loginPayload = albumCode ? `login_${{albumCode}}` : "login";
            const loginLink = `https://t.me/${{BOT_USERNAME}}?start=${{encodeURIComponent(loginPayload)}}`;
            if (tgApp && typeof tgApp.openTelegramLink === "function") {{
              tgApp.openTelegramLink(loginLink);
            }} else {{
              window.location.href = loginLink;
            }}
          }}
          return false;
        }}
      }}

      $("tgLoginBtn").addEventListener("click", async () => {{
        const ok = await authenticateTelegram(true);
        if (ok) await refreshLists();
      }});

      async function loadAuthAndFeed() {{
        await authenticateTelegram(false, {{ allowOnboarding: true }});
        await refreshLists();
      }}

      function updateNotifBadge(count) {{
        const badge = $("notifBadge");
        if (count > 0) {{
          badge.textContent = count > 99 ? "99+" : String(count);
          badge.classList.add("show");
        }} else {{
          badge.classList.remove("show");
        }}
      }}

      function renderProfileSavedGrid() {{
        const grid = $("myProfileSavedGrid");
        const emptyEl = $("myProfileSavedEmpty");
        if (!grid) return;
        const arr = Array.isArray(state.saved) ? state.saved : [];
        const renderKey = arr.map((item) => `${{item.code || ""}}:${{item.views_count || 0}}:${{item.count || 0}}`).join("|");
        if (grid.dataset.renderKey === renderKey) return;
        grid.dataset.renderKey = renderKey;
        grid.innerHTML = "";
        if (!arr.length) {{
          if (emptyEl) emptyEl.style.display = "flex";
          return;
        }}
        if (emptyEl) emptyEl.style.display = "none";
        arr.forEach((item) => {{
          const tile = document.createElement("div");
          tile.className = "tiktok-tile";
          const mediaHtml = item.cover_type === "audio"
            ? `<div class="media-placeholder">${{iconSvg("music", "ic ic-lg")}}<span>Музыка</span></div>`
            : `<img data-src="${{escapeHtml(item.cover_url)}}" loading="lazy" decoding="async" alt="" />`;
          const topBadge = item.count > 1
            ? `<span class="tiktok-tile-top">${{iconSvg("album", "ic ic-sm")}}${{item.count}}</span>`
            : (item.cover_type === "video" || item.has_video ? `<span class="tiktok-tile-top">${{iconSvg("play", "ic ic-sm")}}</span>` : "");
          tile.innerHTML = `
            ${{mediaHtml}}
            ${{topBadge}}
            <button type="button" class="tiktok-tile-unsave" title="Убрать из сохранённых" aria-label="Убрать из сохранённых">${{iconSvg("close", "ic ic-xs")}}</button>
            <span class="tiktok-tile-views">${{iconSvg("eye", "ic ic-sm")}}${{item.views_count || 0}}</span>
          `;
          tile.querySelector(".tiktok-tile-unsave").addEventListener("click", async (ev) => {{
            ev.stopPropagation();
            try {{
              await apiFetch(`/api/albums/${{encodeURIComponent(item.code)}}/save`, {{ method: "POST" }});
              state.saved = state.saved.filter((x) => x.code !== item.code);
              renderMineView();
              showToast("Удалено из сохранённых");
            }} catch (err) {{
              showToast((err && err.message) || "Не удалось удалить из сохранённых");
            }}
          }});
          tile.addEventListener("click", () => openAlbum(item.code));
          grid.appendChild(tile);
          const lazyImg = tile.querySelector("img[data-src]");
          if (lazyImg && _lazyMediaObserver) _lazyMediaObserver.observe(lazyImg);
          else if (lazyImg) {{ lazyImg.src = lazyImg.dataset.src; delete lazyImg.dataset.src; }}
        }});
      }}

      function computeTotalReceivedLikes() {{
        if (Array.isArray(state.mine) && state.mine.length > 0) {{
          return state.mine.reduce((acc, item) => acc + Math.max(0, Number(item && item.likes_count) || 0), 0);
        }}
        return Math.max(0, Number(state.totalReceivedLikes) || 0);
      }}

      function updateProfileLikesStats() {{
        const totalLikes = computeTotalReceivedLikes();
        const numEl = $("myProfileLikesStatNum");
        if (numEl) numEl.textContent = String(totalLikes);
      }}

      function renderProfileLikedGrid() {{
        const grid = $("myProfileLikedGrid");
        const emptyEl = $("myProfileLikedEmpty");
        if (!grid) return;
        const items = Array.isArray(state.liked) ? state.liked : [];
        const renderKey = items.map((item) => `${{item.code || ""}}:${{item.views_count || 0}}:${{item.count || 0}}`).join("|");
        if (grid.dataset.renderKey === renderKey) return;
        grid.dataset.renderKey = renderKey;
        renderTikTokGrid(grid, emptyEl, items, false);
      }}

      function renderProfileRepostedGrid() {{
        const grid = $("myProfileRepostedGrid");
        const emptyEl = $("myProfileRepostedEmpty");
        if (!grid) return;
        const items = Array.isArray(state.reposted) ? state.reposted : [];
        const renderKey = items.map((item) => `${{item.code || ""}}:${{item.views_count || 0}}:${{item.count || 0}}`).join("|");
        if (grid.dataset.renderKey === renderKey) return;
        grid.dataset.renderKey = renderKey;
        renderTikTokGrid(grid, emptyEl, items, false);
      }}

      function renderMineView() {{
        if ($("mineEmptyText")) {{
          $("mineEmptyText").textContent = state.user
            ? "У вас пока нет публикаций. Нажмите «Загрузить» внизу."
            : "Войдите через Telegram, чтобы видеть свои публикации.";
        }}
        if ($("mineGrid") && $("mineEmpty")) {{
          renderCards($("mineGrid"), $("mineEmpty"), state.mine, true);
        }}
        // Не создаём DOM и изображения для скрытых вкладок профиля.
        if (state.currentView === "profile") {{
          if (state.activeProfileTab === "saved") renderProfileSavedGrid();
          else if (state.activeProfileTab === "liked") renderProfileLikedGrid();
          else if (state.activeProfileTab === "comments") renderMyProfileComments(state.myProfileData);
        }}
        updateProfileLikesStats();
      }}

      async function refreshMyCollections() {{
        if (!state.user) return;
        try {{
          const myData = await apiFetch("/api/my-albums");
          state.mine = myData.mine || [];
          state.saved = myData.saved || [];
          state.liked = myData.liked || [];
          state.reposted = myData.reposted || [];
          state.totalReceivedLikes = Number(myData.total_received_likes) || 0;
          renderMineView();
        }} catch (_) {{}}
      }}

      const VIDEO_MUTE_KEY = "frankphoto_video_muted";
      function getVideoMutedPref() {{
        try {{ return localStorage.getItem(VIDEO_MUTE_KEY) === "1"; }} catch (_) {{ return false; }}
      }}
      function setVideoMutedPref(muted) {{
        try {{ localStorage.setItem(VIDEO_MUTE_KEY, muted ? "1" : "0"); }} catch (_) {{}}
        document.querySelectorAll(".video-sound-btn, .video-sound-btn-inline").forEach((btn) => {{
          btn.innerHTML = iconSvg(muted ? "volume-off" : "volume-on", "ic");
          btn.setAttribute("aria-label", muted ? "Включить звук" : "Выключить звук");
        }});
      }}
      function pauseAllVideos(exceptEl = null) {{
        document.querySelectorAll("video").forEach((v) => {{
          if (v !== exceptEl) {{
            if (typeof v._fpCancelWantPlay === "function") v._fpCancelWantPlay();
            if (!v.paused) {{
              try {{ v.pause(); }} catch (_) {{}}
            }}
          }}
        }});
      }}
      function releaseAlbumVideos() {{
        ["stageTrack", "lightboxTrack"].forEach((id) => {{
          const el = $(id);
          if (!el) return;
          el.querySelectorAll("video").forEach((v) => {{
            try {{
              if (v._fpCtrl && typeof v._fpCtrl.cleanup === "function") v._fpCtrl.cleanup();
              v.pause();
              v.removeAttribute("src");
              v.load();
            }} catch (_) {{}}
          }});
          if (id === "stageTrack") el.dataset.key = "";
        }});
      }}
      function formatVideoTime(sec) {{
        if (!Number.isFinite(sec) || sec < 0) return "0:00";
        const s = Math.floor(sec);
        const m = Math.floor(s / 60);
        const r = s % 60;
        return `${{m}}:${{r < 10 ? "0" : ""}}${{r}}`;
      }}

      const VIDEO_ENHANCE_MODES = ["auto", "max", "performance", "off"];
      function getVideoEnhancePref() {{
        try {{
          const m = localStorage.getItem("fp_video_enhance_mode");
          return VIDEO_ENHANCE_MODES.includes(m) ? m : "off";
        }} catch (_) {{ return "off"; }}
      }}
      function setVideoEnhancePref(mode) {{
        try {{ localStorage.setItem("fp_video_enhance_mode", mode); }} catch (_) {{}}
      }}
      function enhanceModeLabel(mode) {{
        if (mode === "max") return "Макс. качество (до 4K)";
        if (mode === "performance") return "Производительность";
        if (mode === "off") return "Выключено";
        return "Авто";
      }}

      function createVideoEnhancer(videoEl, canvasEl, badgeEl) {{
        const stateObj = {{
          mode: getVideoEnhancePref(),
          gl: null,
          program: null,
          buffer: null,
          texture: null,
          locs: null,
          supported: false,
          destroyed: false,
          maxTexSize: 2048,
          running: false,
          rafId: 0,
          vfcId: 0,
          adaptiveTier: 0, // 0 = full target, 1 = stepped down once, 2 = lightweight, 3 = paused due to low FPS
          srcW: 0,
          srcH: 0,
          targetW: 0,
          targetH: 0,
          webglVersion: "Нет",
          lastFps: 0,
          avgDrawMs: 0,
          framesRendered: 0,
          consecutiveErrors: 0,
          lastError: "",
          cachedCfg: null,
          cfgDirty: true,
          statusText: "Ожидание первого кадра видео…",
          engineText: "WebGL GPU (CAS + адаптивный апскейл, без нейросети)",
        }};

        function initWebGL() {{
          if (stateObj.destroyed) return false;
          if (stateObj.gl) return true;
          try {{
            const opts = {{ alpha: false, antialias: false, depth: false, stencil: false, powerPreference: "high-performance", preserveDrawingBuffer: false }};
            const gl2 = canvasEl.getContext("webgl2", opts);
            const gl = gl2 || canvasEl.getContext("webgl", opts);
            if (!gl) {{
              stateObj.supported = false;
              stateObj.webglVersion = "Нет";
              stateObj.lastError = "Контекст WebGL недоступен в этом WebView/браузере.";
              stateObj.engineText = "WebGL недоступен (исходный плеер)";
              stateObj.statusText = stateObj.lastError;
              console.warn("[FrankPhoto GPU]", stateObj.lastError);
              return false;
            }}
            stateObj.webglVersion = gl2 ? "WebGL 2" : "WebGL 1";
            stateObj.maxTexSize = Number(gl.getParameter(gl.MAX_TEXTURE_SIZE)) || 2048;
            const vsSrc = [
              "attribute vec2 a_pos;",
              "varying vec2 v_uv;",
              "void main() {{",
              "  v_uv = vec2(a_pos.x * 0.5 + 0.5, 0.5 - a_pos.y * 0.5);",
              "  gl_Position = vec4(a_pos, 0.0, 1.0);",
              "}}"
            ].join("\\n");
            const fsSrc = [
              "#ifdef GL_FRAGMENT_PRECISION_HIGH",
              "precision highp float;",
              "#else",
              "precision mediump float;",
              "#endif",
              "uniform sampler2D u_tex;",
              "uniform vec2 u_texel;",
              "uniform float u_sharp;",
              "uniform float u_denoise;",
              "varying vec2 v_uv;",
              "float luma(vec3 c) {{ return dot(c, vec3(0.299, 0.587, 0.114)); }}",
              "void main() {{",
              "  vec3 c = texture2D(u_tex, v_uv).rgb;",
              "  vec3 n = texture2D(u_tex, v_uv + vec2(0.0, -u_texel.y)).rgb;",
              "  vec3 s = texture2D(u_tex, v_uv + vec2(0.0,  u_texel.y)).rgb;",
              "  vec3 w = texture2D(u_tex, v_uv + vec2(-u_texel.x, 0.0)).rgb;",
              "  vec3 e = texture2D(u_tex, v_uv + vec2( u_texel.x, 0.0)).rgb;",
              "  vec3 nw = texture2D(u_tex, v_uv + vec2(-u_texel.x, -u_texel.y)).rgb;",
              "  vec3 ne = texture2D(u_tex, v_uv + vec2( u_texel.x, -u_texel.y)).rgb;",
              "  vec3 sw = texture2D(u_tex, v_uv + vec2(-u_texel.x,  u_texel.y)).rgb;",
              "  vec3 se = texture2D(u_tex, v_uv + vec2( u_texel.x,  u_texel.y)).rgb;",
              "  vec3 n2 = texture2D(u_tex, v_uv + vec2(0.0, -2.0 * u_texel.y)).rgb;",
              "  vec3 s2 = texture2D(u_tex, v_uv + vec2(0.0,  2.0 * u_texel.y)).rgb;",
              "  vec3 w2 = texture2D(u_tex, v_uv + vec2(-2.0 * u_texel.x, 0.0)).rgb;",
              "  vec3 e2 = texture2D(u_tex, v_uv + vec2( 2.0 * u_texel.x, 0.0)).rgb;",
              "  vec3 mn = min(min(min(n, s), min(w, e)), c);",
              "  vec3 mx = max(max(max(n, s), max(w, e)), c);",
              "  vec3 avgCross = (n + s + w + e) * 0.25;",
              "  vec3 avgDiag = (nw + ne + sw + se) * 0.25;",
              "  vec3 avg9 = c * 0.25 + avgCross * 0.5 + avgDiag * 0.25;",
              "  float yC = luma(c);",
              "  float yAvg = luma(avg9);",
              "  float yWide = luma((n2 + s2 + w2 + e2) * 0.25);",
              "  float flatMask = smoothstep(0.028, 0.005, abs(yC - yAvg));",
              "  vec3 base = mix(c, avg9, clamp(u_denoise * 0.45, 0.0, 0.35) * flatMask);",
              "  float yBase = luma(base);",
              "  float fineDetail = yBase - yAvg;",
              "  float medDetail = yBase - yWide;",
              "  float localRange = max(0.02, luma(mx) - luma(mn));",
              "  float edgeGate = smoothstep(0.008, 0.045, localRange);",
              "  float deltaY = (fineDetail * mix(0.65, 1.55, u_sharp) + medDetail * mix(0.18, 0.42, u_sharp)) * edgeGate;",
              "  deltaY = clamp(deltaY, -0.14, 0.14);",
              "  vec3 enh = base + vec3(deltaY);",
              "  float contrastLift = mix(0.03, 0.08, u_sharp);",
              "  enh = mix(enh, enh * enh * (3.0 - 2.0 * enh), contrastLift);",
              "  float yEnh = luma(enh);",
              "  enh = mix(vec3(yEnh), enh, 1.0 + mix(0.04, 0.10, u_sharp));",
              "  vec3 outColor = clamp(enh, mn - vec3(0.08), mx + vec3(0.08));",
              "  gl_FragColor = vec4(clamp(outColor, 0.0, 1.0), 1.0);",
              "}}"
            ].join("\\n");

            const compile = (type, srcText, label) => {{
              const sh = gl.createShader(type);
              gl.shaderSource(sh, srcText);
              gl.compileShader(sh);
              if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {{
                const log = gl.getShaderInfoLog(sh) || "unknown shader error";
                console.warn("[FrankPhoto GPU] Shader compile failed:", label, log);
                stateObj.lastError = `Ошибка компиляции шейдера (${{label}}): ${{log.slice(0, 120)}}`;
                gl.deleteShader(sh);
                return null;
              }}
              return sh;
            }};
            const vs = compile(gl.VERTEX_SHADER, vsSrc, "VS");
            const fs = compile(gl.FRAGMENT_SHADER, fsSrc, "FS");
            if (!vs || !fs) {{
              stateObj.supported = false;
              stateObj.statusText = stateObj.lastError || "Ошибка инициализации GPU-шейдера.";
              return false;
            }}
            const prog = gl.createProgram();
            gl.attachShader(prog, vs);
            gl.attachShader(prog, fs);
            gl.linkProgram(prog);
            gl.deleteShader(vs);
            gl.deleteShader(fs);
            if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) {{
              const log = gl.getProgramInfoLog(prog) || "link error";
              console.warn("[FrankPhoto GPU] Program link failed:", log);
              stateObj.lastError = `Ошибка линковки GPU-программы: ${{log.slice(0, 120)}}`;
              stateObj.supported = false;
              stateObj.statusText = stateObj.lastError;
              gl.deleteProgram(prog);
              return false;
            }}

            const buf = gl.createBuffer();
            gl.bindBuffer(gl.ARRAY_BUFFER, buf);
            gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
            const posLoc = gl.getAttribLocation(prog, "a_pos");
            gl.enableVertexAttribArray(posLoc);
            gl.vertexAttribPointer(posLoc, 2, gl.FLOAT, false, 0, 0);

            const tex = gl.createTexture();
            gl.bindTexture(gl.TEXTURE_2D, tex);
            gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
            gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
            gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
            gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);

            stateObj.gl = gl;
            stateObj.program = prog;
            stateObj.buffer = buf;
            stateObj.texture = tex;
            stateObj.locs = {{
              uTex: gl.getUniformLocation(prog, "u_tex"),
              uTexel: gl.getUniformLocation(prog, "u_texel"),
              uSharp: gl.getUniformLocation(prog, "u_sharp"),
              uDenoise: gl.getUniformLocation(prog, "u_denoise"),
            }};
            stateObj.maxTexSize = Number(gl.getParameter(gl.MAX_TEXTURE_SIZE)) || 2048;
            stateObj.supported = true;
            stateObj.lastError = "";
            stateObj.cfgDirty = true;
            return true;
          }} catch (err) {{
            stateObj.supported = false;
            stateObj.lastError = `Ошибка WebGL: ${{(err && err.message) || err}}`;
            stateObj.engineText = "WebGL недоступен (исходный плеер)";
            stateObj.statusText = stateObj.lastError;
            console.warn("[FrankPhoto GPU] initWebGL exception:", err);
            return false;
          }}
        }}

        function computeTargetDims(forceRecompute = false) {{
          const sw = Number(videoEl.videoWidth || 0);
          const sh = Number(videoEl.videoHeight || 0);
          if (!forceRecompute && !stateObj.cfgDirty && stateObj.cachedCfg && sw === stateObj.srcW && sh === stateObj.srcH) {{
            return stateObj.cachedCfg;
          }}
          stateObj.srcW = sw;
          stateObj.srcH = sh;
          stateObj.cfgDirty = false;
          if (!sw || !sh) {{
            stateObj.cachedCfg = {{ active: false, tw: 0, th: 0, sharp: 0, denoise: 0, badge: "" }};
            return stateObj.cachedCfg;
          }}
          if (stateObj.mode === "off") {{
            stateObj.targetW = sw;
            stateObj.targetH = sh;
            stateObj.statusText = "Обработка выключена (показывается исходное видео).";
            stateObj.cachedCfg = {{ active: false, tw: sw, th: sh, sharp: 0, denoise: 0, badge: "" }};
            return stateObj.cachedCfg;
          }}
          if (sw >= 3840 || sh >= 2160) {{
            stateObj.targetW = sw;
            stateObj.targetH = sh;
            stateObj.statusText = "Видео уже в 4K — повторное масштабирование не требуется.";
            stateObj.cachedCfg = {{ active: false, tw: sw, th: sh, sharp: 0, denoise: 0, badge: "4K" }};
            return stateObj.cachedCfg;
          }}
          if (!stateObj.supported) {{
            stateObj.targetW = sw;
            stateObj.targetH = sh;
            stateObj.statusText = stateObj.lastError || "WebGL недоступен на этом устройстве — показывается исходное видео.";
            stateObj.cachedCfg = {{ active: false, tw: sw, th: sh, sharp: 0, denoise: 0, badge: "" }};
            return stateObj.cachedCfg;
          }}
          if (stateObj.adaptiveTier >= 3) {{
            stateObj.targetW = sw;
            stateObj.targetH = sh;
            stateObj.statusText = `GPU-обработка приостановлена из-за падения FPS (${{stateObj.lastFps || "<20"}} FPS). Используется исходное видео.`;
            stateObj.cachedCfg = {{ active: false, tw: sw, th: sh, sharp: 0, denoise: 0, badge: "" }};
            return stateObj.cachedCfg;
          }}

          const isMobile = /Android|iPhone|iPad|Mobile/i.test(navigator.userAgent || "");
          const memGb = Number(navigator.deviceMemory || (isMobile ? 4 : 8));
          const cores = Number(navigator.hardwareConcurrency || 4);
          const dpr = Math.min(2.5, Number(window.devicePixelRatio || 1));
          const maxCap = Math.min(3840, stateObj.maxTexSize);

          let maxLongSide = 1920;
          let sharp = 0.56;
          let denoise = 0.22;
          let limitReason = "";
          if (stateObj.mode === "max") {{
            maxLongSide = Math.min(3840, maxCap);
            sharp = 0.80;
            denoise = 0.26;
            if (maxCap < 3840) limitReason = `лимит GPU MAX_TEXTURE_SIZE=${{stateObj.maxTexSize}}`;
          }} else if (stateObj.mode === "performance") {{
            maxLongSide = Math.min(1920, maxCap);
            sharp = 0.40;
            denoise = 0.14;
            limitReason = "режим «Производительность» (до 1080p)";
          }} else {{
            // В авто-режиме мобильный GPU не гоняем на 4K каждый кадр:
            // это отнимает ресурсы у прокрутки и декодирования соседних медиа.
            const capableHighRes = !isMobile || (memGb >= 6 && cores >= 8 && stateObj.maxTexSize >= 4096);
            maxLongSide = isMobile
              ? (capableHighRes ? Math.min(2560, maxCap) : Math.min(1920, maxCap))
              : Math.min(3840, maxCap);
            if (isMobile && memGb <= 3) {{
              maxLongSide = Math.min(1280, maxCap);
              limitReason = "ограничено до 720p для стабильной работы мобильного GPU";
            }} else if (isMobile && capableHighRes) {{
              limitReason = "адаптивная обработка до 2.5K для сохранения плавности";
            }} else if (isMobile) {{
              limitReason = "адаптивная обработка до 1080p для сохранения плавности";
            }}
            sharp = 0.58;
            denoise = 0.22;
          }}

          if (stateObj.adaptiveTier === 1) {{
            maxLongSide = Math.min(maxLongSide, 1920);
            sharp *= 0.85;
            limitReason = `снижено из-за нагрузки GPU (${{stateObj.lastFps || "<20"}} FPS)`;
          }} else if (stateObj.adaptiveTier === 2) {{
            maxLongSide = Math.min(maxLongSide, 1280);
            sharp *= 0.65;
            denoise = 0.08;
            limitReason = `лёгкий режим из-за нагрузки GPU (${{stateObj.lastFps || "<20"}} FPS)`;
          }}

          const srcLong = Math.max(sw, sh);
          const wrapRect = videoEl.parentElement ? videoEl.parentElement.getBoundingClientRect() : null;
          const screenPhysLong = wrapRect && wrapRect.width > 60 && wrapRect.height > 60
            ? Math.round(Math.max(wrapRect.width, wrapRect.height) * Math.min(2.5, dpr))
            : Math.round(Math.max(window.innerWidth || 390, window.innerHeight || 844) * Math.min(2.5, dpr));
          // Разумный множитель апскейла: не растягиваем 480p в 4K-мыло и не рендерим лишнее сверх физического экрана
          const maxSafeMult = stateObj.mode === "max"
            ? (srcLong >= 1200 ? 3.0 : 2.2)
            : (srcLong >= 1200 ? 2.2 : 1.8);
          const displayBound = stateObj.mode === "max"
            ? Math.max(screenPhysLong, srcLong >= 1200 ? 3840 : Math.round(screenPhysLong * 1.15))
            : Math.round(screenPhysLong * 1.1);
          const desiredLong = Math.min(
            maxLongSide,
            displayBound,
            Math.max(srcLong, Math.round(srcLong * maxSafeMult))
          );
          const scale = desiredLong / srcLong;
          const tw = Math.max(sw, Math.min(maxCap, Math.round(sw * scale)));
          const th = Math.max(sh, Math.min(maxCap, Math.round(sh * scale)));
          stateObj.targetW = tw;
          stateObj.targetH = th;
          if (sw > 0 && sh > 0) {{
            canvasEl.style.aspectRatio = `${{sw}} / ${{sh}}`;
          }}
          if (srcLong < 1200 && stateObj.mode === "max" && !limitReason) {{
            limitReason = `исходник ${{sw}}×${{sh}} ограничен до ${{tw}}×${{th}}, чтобы избежать размытия`;
          }}

          const longOut = Math.max(tw, th);
          // Честный значок: «4K GPU» показываем только при реальном 4K-выводе из HD/FHD (не на 480p!)
          const badge = (longOut >= 3200 && srcLong >= 1200) ? "4K GPU" : (longOut >= 1600 ? "HD+ GPU" : "GPU");
          if (stateObj.framesRendered > 0) {{
            stateObj.statusText = limitReason
              ? `Активно (${{sw}}×${{sh}} → ${{tw}}×${{th}}): ${{limitReason}}.`
              : `Локальный GPU-апскейл активен: ${{sw}}×${{sh}} → ${{tw}}×${{th}} (обработано кадров: ${{stateObj.framesRendered}}).`;
          }} else {{
            stateObj.statusText = `Готово к запуску (${{sw}}×${{sh}} → ${{tw}}×${{th}}). Запустите видео для обработки кадров.`;
          }}
          stateObj.cachedCfg = {{ active: true, tw, th, sharp, denoise, badge }};
          return stateObj.cachedCfg;
        }}

        function hideCanvas() {{
          canvasEl.classList.remove("active");
          videoEl.parentElement && videoEl.parentElement.classList.remove("is-enhanced");
          if (badgeEl) badgeEl.classList.remove("visible");
        }}

        let frameCount = 0;
        let windowStart = performance.now();
        let drawTimeSum = 0;

        function drawOneFrame() {{
          if (stateObj.destroyed || !stateObj.gl || videoEl.readyState < 2) return false;
          const cfg = computeTargetDims();
          if (!cfg.active) {{
            hideCanvas();
            return false;
          }}
          const gl = stateObj.gl;
          if (canvasEl.width !== cfg.tw || canvasEl.height !== cfg.th) {{
            canvasEl.width = cfg.tw;
            canvasEl.height = cfg.th;
          }}
          try {{
            gl.viewport(0, 0, cfg.tw, cfg.th);
            gl.useProgram(stateObj.program);
            gl.activeTexture(gl.TEXTURE0);
            gl.bindTexture(gl.TEXTURE_2D, stateObj.texture);
            gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, videoEl);
            gl.uniform1i(stateObj.locs.uTex, 0);
            gl.uniform2f(stateObj.locs.uTexel, 1.0 / Math.max(1, stateObj.srcW), 1.0 / Math.max(1, stateObj.srcH));
            gl.uniform1f(stateObj.locs.uSharp, cfg.sharp);
            gl.uniform1f(stateObj.locs.uDenoise, cfg.denoise);
            gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
            if (stateObj.framesRendered === 0) {{
              const glErr = gl.getError();
              if (glErr && glErr !== gl.NO_ERROR) {{
                throw new Error(`WebGL error code 0x${{glErr.toString(16)}}`);
              }}
            }}
            stateObj.framesRendered += 1;
            stateObj.consecutiveErrors = 0;
            stateObj.lastError = "";
            if (stateObj.framesRendered === 1) {{
              stateObj.cfgDirty = true;
              computeTargetDims(true);
            }}
            canvasEl.classList.add("active");
            videoEl.parentElement && videoEl.parentElement.classList.add("is-enhanced");
            if (badgeEl && cfg.badge) {{
              badgeEl.textContent = cfg.badge;
              badgeEl.classList.add("visible");
            }}
            return true;
          }} catch (err) {{
            stateObj.consecutiveErrors += 1;
            const msg = (err && err.message) ? err.message : String(err);
            console.warn("[FrankPhoto GPU] Frame draw error:", msg);
            if (stateObj.consecutiveErrors >= 3) {{
              stateObj.supported = false;
              stateObj.lastError = `Ошибка GPU-рендера кадров (${{msg.slice(0, 90)}}). Переключено на исходное видео.`;
              stateObj.statusText = stateObj.lastError;
              hideCanvas();
              stop();
              if (activeSettingsCtrl && activeSettingsCtrl.video === videoEl) renderVideoSettingsSheet();
            }}
            return false;
          }}
        }}

        function renderFrame() {{
          if (!stateObj.running || stateObj.destroyed) return;
          if (videoEl.paused || videoEl.ended) {{
            stateObj.running = false;
            return;
          }}
          // Если видео только запускается и первый кадр ещё декодируется — ждём следующий тик вместо навсегда остановить цикл
          if (videoEl.readyState < 2) {{
            scheduleNext();
            return;
          }}
          const t0 = performance.now();
          const ok = drawOneFrame();
          if (!ok && !stateObj.supported) {{
            stateObj.running = false;
            return;
          }}
          if (ok) {{
            const dt = performance.now() - t0;
            frameCount++;
            drawTimeSum += dt;
            const elapsed = performance.now() - windowStart;
            if (elapsed >= 2000) {{
              const fps = (frameCount * 1000) / elapsed;
              const avgDraw = drawTimeSum / Math.max(1, frameCount);
              stateObj.lastFps = Math.round(fps);
              stateObj.avgDrawMs = Math.round(avgDraw * 10) / 10;
              if ((fps < 18 || avgDraw > 32) && stateObj.adaptiveTier < 3) {{
                stateObj.adaptiveTier += 1;
                stateObj.cfgDirty = true;
                computeTargetDims(true);
                console.warn("[FrankPhoto GPU] Adaptive step down to tier", stateObj.adaptiveTier, "FPS:", stateObj.lastFps, "avgDrawMs:", Math.round(avgDraw));
                if (activeSettingsCtrl && activeSettingsCtrl.video === videoEl) renderVideoSettingsSheet();
              }}
              frameCount = 0;
              drawTimeSum = 0;
              windowStart = performance.now();
            }}
          }}
          scheduleNext();
        }}

        function scheduleNext() {{
          if (!stateObj.running || stateObj.destroyed) return;
          if (typeof videoEl.requestVideoFrameCallback === "function") {{
            stateObj.vfcId = videoEl.requestVideoFrameCallback(() => renderFrame());
          }} else {{
            stateObj.rafId = requestAnimationFrame(renderFrame);
          }}
        }}

        function start() {{
          if (stateObj.destroyed) return;
          if (stateObj.mode === "off") {{ hideCanvas(); return; }}
          if (!initWebGL()) {{ hideCanvas(); return; }}
          const cfg = computeTargetDims(true);
          if (!cfg.active) {{ hideCanvas(); return; }}
          if (stateObj.running) return;
          stateObj.running = true;
          frameCount = 0;
          drawTimeSum = 0;
          windowStart = performance.now();
          renderFrame();
        }}

        function stop() {{
          stateObj.running = false;
          if (stateObj.rafId) {{ cancelAnimationFrame(stateObj.rafId); stateObj.rafId = 0; }}
          if (stateObj.vfcId && typeof videoEl.cancelVideoFrameCallback === "function") {{
            try {{ videoEl.cancelVideoFrameCallback(stateObj.vfcId); }} catch (_) {{}}
            stateObj.vfcId = 0;
          }}
        }}

        function destroy() {{
          if (stateObj.destroyed) return;
          stateObj.destroyed = true;
          stop();
          hideCanvas();
          const gl = stateObj.gl;
          if (gl) {{
            try {{
              if (stateObj.texture) gl.deleteTexture(stateObj.texture);
              if (stateObj.buffer) gl.deleteBuffer(stateObj.buffer);
              if (stateObj.program) gl.deleteProgram(stateObj.program);
              const loseExt = gl.getExtension("WEBGL_lose_context");
              if (loseExt) loseExt.loseContext();
            }} catch (_) {{}}
          }}
          stateObj.gl = null;
          stateObj.program = null;
          stateObj.buffer = null;
          stateObj.texture = null;
          stateObj.locs = null;
        }}

        canvasEl.addEventListener("webglcontextlost", (e) => {{
          e.preventDefault();
          stop();
          hideCanvas();
          stateObj.supported = false;
          stateObj.lastError = "Контекст GPU был сброшен системой — используется исходный плеер.";
          stateObj.statusText = stateObj.lastError;
          console.warn("[FrankPhoto GPU] webglcontextlost");
        }});

        videoEl.addEventListener("play", () => start());
        videoEl.addEventListener("playing", () => start());
        videoEl.addEventListener("canplay", () => {{
          if (!videoEl.paused && !videoEl.ended) start();
        }});
        videoEl.addEventListener("loadeddata", () => {{
          stateObj.cfgDirty = true;
          computeTargetDims(true);
          if (!videoEl.paused && !videoEl.ended) start();
        }});
        videoEl.addEventListener("pause", () => stop());
        videoEl.addEventListener("ended", () => stop());
        videoEl.addEventListener("seeked", () => {{
          if (stateObj.mode !== "off" && initWebGL() && videoEl.readyState >= 2) {{
            drawOneFrame();
          }}
        }});
        videoEl.addEventListener("loadedmetadata", () => {{
          stateObj.cfgDirty = true;
          computeTargetDims(true);
          if (!videoEl.paused && !videoEl.ended) start();
        }});

        return {{
          getMode() {{ return stateObj.mode; }},
          setMode(nextMode) {{
            if (!VIDEO_ENHANCE_MODES.includes(nextMode)) return;
            stateObj.mode = nextMode;
            stateObj.adaptiveTier = 0;
            stateObj.consecutiveErrors = 0;
            stateObj.cfgDirty = true;
            setVideoEnhancePref(nextMode);
            if (nextMode === "off") {{
              stop();
              hideCanvas();
              computeTargetDims(true);
            }} else {{
              if (initWebGL()) {{
                computeTargetDims(true);
                if (!videoEl.paused && !videoEl.ended) start();
                else if (videoEl.readyState >= 2) drawOneFrame();
              }}
            }}
          }},
          destroy,
          getStateLabel() {{
            if (stateObj.mode === "off" || stateObj.srcW >= 3840 || stateObj.srcH >= 2160) return "Оригинал";
            if (!stateObj.supported || stateObj.lastError || stateObj.adaptiveTier >= 3) return "Обработка недоступна";
            if (stateObj.framesRendered > 0) return "Улучшение активно";
            return "Оригинал";
          }},
          getSummary() {{
            const st = this.getStateLabel();
            if (st === "Обработка недоступна") return st;
            if (stateObj.mode === "off") return "Оригинал";
            if (stateObj.srcW >= 3840 || stateObj.srcH >= 2160) return "Оригинал (4K)";
            const srcLong = Math.max(stateObj.srcW, stateObj.srcH);
            const outLong = Math.max(stateObj.targetW, stateObj.targetH);
            if (stateObj.framesRendered > 0) {{
              if (outLong >= 3200 && srcLong >= 1200) return "Улучшение активно · 4K";
              return "Улучшение активно";
            }}
            return enhanceModeLabel(stateObj.mode);
          }},
          getInfo() {{
            if (stateObj.mode !== "off" && !stateObj.gl && !stateObj.lastError) initWebGL();
            computeTargetDims(true);
            return {{
              mode: stateObj.mode,
              supported: stateObj.supported,
              src: stateObj.srcW && stateObj.srcH ? `${{stateObj.srcW}}×${{stateObj.srcH}}` : "определяется…",
              target: stateObj.targetW && stateObj.targetH ? `${{stateObj.targetW}}×${{stateObj.targetH}}` : "—",
              webglVersion: stateObj.webglVersion,
              fps: stateObj.lastFps,
              avgDrawMs: stateObj.avgDrawMs,
              framesRendered: stateObj.framesRendered,
              lastError: stateObj.lastError,
              maxTexSize: stateObj.maxTexSize,
              statusText: stateObj.statusText,
              engineText: stateObj.engineText,
              stateLabel: this.getStateLabel(),
            }};
          }},
        }};
      }}

      
      const AUDIO_ENHANCE_KEY = "fp_audio_enhance";
      function getAudioEnhancePref() {{
        try {{ return localStorage.getItem(AUDIO_ENHANCE_KEY) === "1"; }} catch (_) {{ return false; }}
      }}
      function setAudioEnhancePref(on) {{
        try {{ localStorage.setItem(AUDIO_ENHANCE_KEY, on ? "1" : "0"); }} catch (_) {{}}
      }}

      function createAudioEnhancer(videoEl) {{
        const st = {{
          enabled: getAudioEnhancePref(),
          supported: Boolean(window.AudioContext || window.webkitAudioContext),
          ctx: null,
          source: null,
          nodes: null,
          connectedEnhanced: false,
          lastError: "",
          destroyed: false,
        }};

        function ensureGraph() {{
          if (st.destroyed || !st.supported) return false;
          if (st.ctx && st.source) return true;
          try {{
            const Ctx = window.AudioContext || window.webkitAudioContext;
            const ctx = new Ctx();
            const source = ctx.createMediaElementSource(videoEl);

            // 1. High-pass 85 Hz: убирает низкочастотный гул, ветер и шум микрофона
            const hp = ctx.createBiquadFilter();
            hp.type = "highpass";
            hp.frequency.value = 85;
            hp.Q.value = 0.707;

            // 2. Low-shelf 180 Hz (+1 dB): сохраняет естественную теплоту музыки и голоса
            const warmth = ctx.createBiquadFilter();
            warmth.type = "lowshelf";
            warmth.frequency.value = 180;
            warmth.gain.value = 1.0;

            // 3. Speech clarity peaking 2600 Hz (+3.2 dB): повышает разборчивость речи
            const speech = ctx.createBiquadFilter();
            speech.type = "peaking";
            speech.frequency.value = 2600;
            speech.Q.value = 1.1;
            speech.gain.value = 3.2;

            // 4. Компрессор: выравнивает громкость и сглаживает резкие перепады
            const comp = ctx.createDynamicsCompressor();
            comp.threshold.value = -22;
            comp.knee.value = 18;
            comp.ratio.value = 3.5;
            comp.attack.value = 0.008;
            comp.release.value = 0.18;

            // 5. Мягкое усиление + защитный лимитер от клиппинга
            const makeup = ctx.createGain();
            makeup.gain.value = 1.22;

            const limiter = ctx.createDynamicsCompressor();
            limiter.threshold.value = -1.5;
            limiter.knee.value = 2;
            limiter.ratio.value = 20;
            limiter.attack.value = 0.002;
            limiter.release.value = 0.05;

            hp.connect(warmth);
            warmth.connect(speech);
            speech.connect(comp);
            comp.connect(makeup);
            makeup.connect(limiter);
            limiter.connect(ctx.destination);

            st.ctx = ctx;
            st.source = source;
            st.nodes = {{ hp, warmth, speech, comp, makeup, limiter }};
            st.lastError = "";
            return true;
          }} catch (err) {{
            st.supported = false;
            st.lastError = (err && err.message) ? err.message : String(err);
            return false;
          }}
        }}

        function applyRouting() {{
          if (st.destroyed) return;
          if (!st.enabled) {{
            if (st.source && st.ctx) {{
              try {{
                st.source.disconnect();
                st.source.connect(st.ctx.destination);
                st.connectedEnhanced = false;
              }} catch (_) {{}}
            }}
            return;
          }}
          if (!ensureGraph()) return;
          try {{
            if (st.ctx.state === "suspended") st.ctx.resume().catch(() => {{}});
            st.source.disconnect();
            st.source.connect(st.nodes.hp);
            st.connectedEnhanced = true;
          }} catch (err) {{
            st.lastError = (err && err.message) ? err.message : String(err);
          }}
        }}

        videoEl.addEventListener("play", () => {{
          if (st.enabled) applyRouting();
          else if (st.ctx && st.ctx.state === "suspended") st.ctx.resume().catch(() => {{}});
        }});

        return {{
          isEnabled() {{ return st.enabled; }},
          isSupported() {{ return st.supported; }},
          getSummary() {{
            if (!st.supported) return "Недоступно";
            return st.enabled ? "Вкл." : "Выкл.";
          }},
          setEnabled(nextOn) {{
            st.enabled = Boolean(nextOn);
            setAudioEnhancePref(st.enabled);
            applyRouting();
          }},
          destroy() {{
            if (st.destroyed) return;
            st.destroyed = true;
            if (st.ctx) {{
              try {{ st.ctx.close(); }} catch (_) {{}}
              st.ctx = null;
              st.source = null;
              st.nodes = null;
            }}
          }},
        }};
      }}

      const VIDEO_SPEEDS = [0.25, 0.5, 0.75, 1, 1.25, 1.5, 1.75, 2];
      const SUB_LANGS = [
        {{ code: "ru", name: "Русский" }},
        {{ code: "en", name: "English" }},
        {{ code: "uk", name: "Українська" }},
        {{ code: "es", name: "Español" }},
        {{ code: "de", name: "Deutsch" }},
        {{ code: "fr", name: "Français" }},
        {{ code: "ja", name: "日本語" }},
        {{ code: "ko", name: "한국어" }},
        {{ code: "zh", name: "中文" }},
        {{ code: "tr", name: "Türkçe" }},
        {{ code: "pt", name: "Português" }},
        {{ code: "it", name: "Italiano" }},
        {{ code: "pl", name: "Polski" }},
      ];
      function getVideoSpeedPref() {{
        try {{
          const v = Number(localStorage.getItem("fp_video_speed") || "1");
          return VIDEO_SPEEDS.includes(v) ? v : 1;
        }} catch (_) {{ return 1; }}
      }}
      function setVideoSpeedPref(rate) {{
        try {{ localStorage.setItem("fp_video_speed", String(rate)); }} catch (_) {{}}
      }}

      function getSubStylePref() {{
        const def = {{ size: "md", bg: "black", opacity: 0.72 }};
        try {{
          const raw = JSON.parse(localStorage.getItem("fp_sub_style") || "null");
          if (raw && typeof raw === "object") {{
            return {{
              size: ["sm", "md", "lg", "xl"].includes(raw.size) ? raw.size : def.size,
              bg: ["black", "slate", "none"].includes(raw.bg) ? raw.bg : def.bg,
              opacity: Number.isFinite(Number(raw.opacity)) ? Math.max(0, Math.min(1, Number(raw.opacity))) : def.opacity,
            }};
          }}
        }} catch (_) {{}}
        return def;
      }}
      function setSubStylePref(styleObj) {{
        try {{ localStorage.setItem("fp_sub_style", JSON.stringify(styleObj)); }} catch (_) {{}}
      }}
      function getAiSubPrefs() {{
        const def = {{ enabled: false, showMode: "translated", sourceLang: "auto", targetLang: "ru" }};
        try {{
          const raw = JSON.parse(localStorage.getItem("fp_ai_sub_prefs") || "null");
          if (raw && typeof raw === "object") {{
            return {{
              enabled: Boolean(raw.enabled),
              showMode: raw.showMode === "original" ? "original" : "translated",
              sourceLang: typeof raw.sourceLang === "string" ? raw.sourceLang : "auto",
              targetLang: typeof raw.targetLang === "string" ? raw.targetLang : "ru",
            }};
          }}
        }} catch (_) {{}}
        return def;
      }}
      function setAiSubPrefs(prefs) {{
        try {{ localStorage.setItem("fp_ai_sub_prefs", JSON.stringify(prefs)); }} catch (_) {{}}
      }}
      function langNameByCode(code) {{
        if (code === "auto") return "Автоопределение";
        const found = SUB_LANGS.find((l) => l.code === code);
        return found ? found.name : String(code || "").toUpperCase();
      }}
      function parseVttTime(raw) {{
        const m = String(raw || "").trim().match(/(?:(\\d{{1,2}}):)?(\\d{{2}}):(\\d{{2}})[.,](\\d{{3}})/);
        if (!m) return null;
        return (Number(m[1] || 0) * 3600) + (Number(m[2]) * 60) + Number(m[3]) + (Number(m[4]) / 1000);
      }}
      function parseWebVtt(vttText) {{
        if (!vttText) return [];
        const normalized = String(vttText).replace(/\\r\\n/g, "\\n").replace(/\\r/g, "\\n").replace(/^\\uFEFF/, "");
        const blocks = normalized.split(/\\n\\s*\\n/);
        const cues = [];
        for (const block of blocks) {{
          const lines = block.split("\\n").map((l) => l.trim()).filter(Boolean);
          if (!lines.length || /^WEBVTT/i.test(lines[0]) || /^NOTE/i.test(lines[0])) continue;
          const timeIdx = lines.findIndex((l) => l.includes("-->"));
          if (timeIdx < 0) continue;
          const parts = lines[timeIdx].split("-->");
          if (parts.length < 2) continue;
          const start = parseVttTime(parts[0]);
          const end = parseVttTime(parts[1].trim().split(/\\s+/)[0]);
          if (start === null || end === null) continue;
          const txt = lines.slice(timeIdx + 1).join("\\n").trim();
          if (txt) cues.push({{ start, end: Math.max(end, start + 0.1), text: txt }});
        }}
        return cues;
      }}

      let activeSettingsCtrl = null;
      let activeSettingsView = "main";

      function closeVideoSettingsSheet() {{
        const prevCtrl = activeSettingsCtrl;
        $("videoSettingsSheet").classList.remove("open");
        activeSettingsCtrl = null;
        activeSettingsView = "main";
        if (prevCtrl && typeof prevCtrl.onSettingsClosed === "function") prevCtrl.onSettingsClosed();
      }}
      $("videoSettingsSheet").addEventListener("click", (e) => {{
        if (e.target === $("videoSettingsSheet")) closeVideoSettingsSheet();
      }});

      function openVideoSettingsSheet(ctrl, initialView = "main") {{
        activeSettingsCtrl = ctrl;
        activeSettingsView = initialView;
        if (ctrl && typeof ctrl.onSettingsOpened === "function") ctrl.onSettingsOpened();
        $("videoSettingsSheet").classList.add("open");
        renderVideoSettingsSheet();
        if (ctrl && typeof ctrl.fetchSubtitlesMeta === "function") {{
          ctrl.fetchSubtitlesMeta().then(() => {{
            if (activeSettingsCtrl === ctrl) renderVideoSettingsSheet();
          }}).catch(() => {{}});
        }}
      }}

      function renderVideoSettingsSheet() {{
        const card = $("videoSettingsCard");
        const ctrl = activeSettingsCtrl;
        if (!card || !ctrl) return;
        card.innerHTML = "";

        const head = document.createElement("div");
        head.className = "yt-sheet-head";
        const titleWrap = document.createElement("div");
        titleWrap.className = "yt-sheet-title";
        if (activeSettingsView !== "main") {{
          const backBtn = document.createElement("button");
          backBtn.type = "button";
          backBtn.className = "yt-sheet-back";
          backBtn.innerHTML = iconSvg("arrow-left", "ic");
          backBtn.addEventListener("click", () => {{ activeSettingsView = "main"; renderVideoSettingsSheet(); }});
          titleWrap.appendChild(backBtn);
        }}
        const titleTxt = document.createElement("span");
        const titles = {{
          main: "Настройки видео",
          quality: "Качество видео",
          enhance: "Автоматическое улучшение качества",
          speed: "Скорость воспроизведения",
          subtitles: "Субтитры",
          ai_translate: "ИИ-перевод субтитров",
        }};
        titleTxt.textContent = titles[activeSettingsView] || "Настройки видео";
        titleWrap.appendChild(titleTxt);

        const closeBtn = document.createElement("button");
        closeBtn.type = "button";
        closeBtn.className = "yt-sheet-back";
        closeBtn.innerHTML = iconSvg("close", "ic");
        closeBtn.addEventListener("click", closeVideoSettingsSheet);
        head.appendChild(titleWrap);
        head.appendChild(closeBtn);
        card.appendChild(head);

        if (activeSettingsView === "main") {{
          const rows = [
            {{ label: "Качество", val: ctrl.getQualitySummary(), view: "quality" }},
            {{ label: "Улучшение качества", val: ctrl.enhancer ? ctrl.enhancer.getSummary() : "Оригинал", view: "enhance" }},
            {{ label: "Скорость воспроизведения", val: `${{ctrl.getSpeed()}}x`, view: "speed" }},
            {{ label: "Субтитры", val: ctrl.getSubtitlesSummary(), view: "subtitles" }},
            {{ label: "ИИ-перевод субтитров", val: ctrl.getAiTranslateSummary(), view: "ai_translate" }},
          ];
          rows.forEach((r) => {{
            const btn = document.createElement("button");
            btn.type = "button";
            btn.className = "yt-sheet-row";
            btn.innerHTML = `<span>${{escapeHtml(r.label)}}</span><span class="yt-sheet-row-sub">${{escapeHtml(r.val)}} ${{iconSvg("arrow-right", "ic")}}</span>`;
            btn.addEventListener("click", () => {{ activeSettingsView = r.view; renderVideoSettingsSheet(); }});
            card.appendChild(btn);
          }});
          const audioOn = ctrl.audioEnhancer ? ctrl.audioEnhancer.isEnabled() : false;
          const audioRow = document.createElement("div");
          audioRow.className = "yt-toggle-row";
          audioRow.style.marginTop = "4px";
          audioRow.innerHTML = `<span>Автоулучшение звука: ${{ctrl.audioEnhancer ? ctrl.audioEnhancer.getSummary() : "Выкл."}}</span>`;
          const audioSw = document.createElement("button");
          audioSw.type = "button";
          audioSw.className = `yt-switch ${{audioOn ? "on" : ""}}`;
          audioSw.setAttribute("aria-pressed", audioOn ? "true" : "false");
          audioSw.addEventListener("click", () => {{
            if (ctrl.audioEnhancer) ctrl.audioEnhancer.setEnabled(!audioOn);
            renderVideoSettingsSheet();
          }});
          audioRow.appendChild(audioSw);
          card.appendChild(audioRow);
          return;
        }}

        if (activeSettingsView === "quality") {{
          const variants = ctrl.getRealQualityVariants();
          if (!variants.length) {{
            const detH = ctrl.getDetectedHeight();
            const row = document.createElement("div");
            row.className = "yt-sheet-row";
            row.style.cursor = "default";
            row.innerHTML = `<span>Оригинал${{detH ? ` (${{detH}}p)` : ""}}</span><span class="yt-sheet-row-sub">${{iconSvg("check", "ic")}}</span>`;
            card.appendChild(row);
            const note = document.createElement("div");
            note.className = "yt-sheet-note";
            note.textContent = "Исходный файл в Telegram хранится в одном разрешении. Чтобы включить локальное GPU-улучшение до 4K в реальном времени, откройте пункт ниже.";
            card.appendChild(note);
            const enhJump = document.createElement("button");
            enhJump.type = "button";
            enhJump.className = "yt-sheet-row";
            enhJump.innerHTML = `<span>Улучшение качества (4K GPU)</span><span class="yt-sheet-row-sub">${{escapeHtml(ctrl.enhancer ? ctrl.enhancer.getSummary() : "Выкл")}} ${{iconSvg("arrow-right", "ic")}}</span>`;
            enhJump.addEventListener("click", () => {{ activeSettingsView = "enhance"; renderVideoSettingsSheet(); }});
            card.appendChild(enhJump);
            return;
          }}
          const options = [{{ label: "auto", text: `Автоматическое (${{variants[0].label}})` }}].concat(
            variants.map((qv) => ({{ label: qv.label, text: qv.label }}))
          );
          options.forEach((opt) => {{
            const active = ctrl.selectedQuality === opt.label;
            const btn = document.createElement("button");
            btn.type = "button";
            btn.className = "yt-sheet-row";
            btn.innerHTML = `<span>${{escapeHtml(opt.text)}}</span><span class="yt-sheet-row-sub">${{active ? iconSvg("check", "ic") : ""}}</span>`;
            btn.addEventListener("click", () => {{
              ctrl.switchQuality(opt.label);
              renderVideoSettingsSheet();
            }});
            card.appendChild(btn);
          }});
          return;
        }}

        if (activeSettingsView === "enhance") {{
          const enh = ctrl.enhancer;
          const info = enh ? enh.getInfo() : {{ mode: "off", src: "—", target: "—", statusText: "Недоступно", engineText: "—" }};
          const modes = [
            {{ id: "auto", label: "Автоматическое улучшение", desc: "Подбирает алгоритм и масштаб до 4K под GPU устройства" }},
            {{ id: "max", label: "Максимальное качество", desc: "Приоритет чёткости и масштабирования до 4K" }},
            {{ id: "performance", label: "Производительность", desc: "Лёгкое улучшение чёткости без нагрузки на батарею" }},
            {{ id: "off", label: "Выключено", desc: "Исходное видео без GPU-обработки" }},
          ];
          modes.forEach((m) => {{
            const active = info.mode === m.id;
            const btn = document.createElement("button");
            btn.type = "button";
            btn.className = "yt-sheet-row";
            btn.innerHTML = `<span><div>${{escapeHtml(m.label)}}</div><div style="font-size:11.5px;color:rgba(255,255,255,0.55);margin-top:2px;">${{escapeHtml(m.desc)}}</div></span><span class="yt-sheet-row-sub">${{active ? iconSvg("check", "ic") : ""}}</span>`;
            btn.addEventListener("click", () => {{
              if (enh) enh.setMode(m.id);
              renderVideoSettingsSheet();
            }});
            card.appendChild(btn);
          }});
          const statBox = document.createElement("div");
          statBox.className = `yt-sheet-note ${{info.lastError ? "err" : (info.mode !== "off" && info.supported && info.framesRendered > 0 ? "ok" : "")}}`;
          statBox.innerHTML = `<div><b>Состояние:</b> ${{escapeHtml(info.stateLabel || "Оригинал")}}</div><div style="margin-top:4px;"><b>Исходник:</b> ${{escapeHtml(info.src)}} · <b>Кадр GPU:</b> ${{escapeHtml(info.target)}}${{info.fps ? ` · ${{info.fps}} FPS` : ""}}${{info.avgDrawMs ? ` (${{info.avgDrawMs}} мс/кадр)` : ""}}</div><div style="margin-top:4px;">${{escapeHtml(info.statusText)}}</div><div style="margin-top:4px;opacity:0.8;">${{escapeHtml(info.engineText)}} · ${{escapeHtml(info.webglVersion || "WebGL")}} · maxTex: ${{info.maxTexSize}}px.</div>`;
          card.appendChild(statBox);
          return;
        }}

        if (activeSettingsView === "speed") {{
          const curSpeed = ctrl.getSpeed();
          VIDEO_SPEEDS.forEach((sp) => {{
            const active = Math.abs(curSpeed - sp) < 0.01;
            const btn = document.createElement("button");
            btn.type = "button";
            btn.className = "yt-sheet-row";
            btn.innerHTML = `<span>${{sp === 1 ? "1x (обычная)" : `${{sp}}x`}}</span><span class="yt-sheet-row-sub">${{active ? iconSvg("check", "ic") : ""}}</span>`;
            btn.addEventListener("click", () => {{
              ctrl.setSpeed(sp);
              renderVideoSettingsSheet();
            }});
            card.appendChild(btn);
          }});
          return;
        }}

        if (activeSettingsView === "subtitles") {{
          const offBtn = document.createElement("button");
          offBtn.type = "button";
          offBtn.className = "yt-sheet-row";
          const isOff = !ctrl.activeTrackId;
          offBtn.innerHTML = `<span>Выключить субтитры</span><span class="yt-sheet-row-sub">${{isOff ? iconSvg("check", "ic") : ""}}</span>`;
          offBtn.addEventListener("click", () => {{
            ctrl.disableSubtitles();
            renderVideoSettingsSheet();
          }});
          card.appendChild(offBtn);

          const tracks = ctrl.availableTracks || [];
          if (tracks.length) {{
            tracks.forEach((tr) => {{
              const active = ctrl.activeTrackId === tr.id;
              const btn = document.createElement("button");
              btn.type = "button";
              btn.className = "yt-sheet-row";
              const tag = tr.source === "ai_translated" ? "ИИ-перевод" : (tr.source === "auto" ? "Авто" : "Оригинал");
              btn.innerHTML = `<span>${{escapeHtml(tr.label || langNameByCode(tr.lang))}}</span><span class="yt-sheet-row-sub">${{escapeHtml(tag)}} ${{active ? iconSvg("check", "ic") : ""}}</span>`;
              btn.addEventListener("click", () => {{
                ctrl.selectSubtitleTrack(tr);
                renderVideoSettingsSheet();
              }});
              card.appendChild(btn);
            }});
          }} else {{
            const emptyNote = document.createElement("div");
            emptyNote.className = "yt-sheet-note";
            emptyNote.textContent = ctrl.subJobStatus === "processing"
              ? "Автоматически создаём субтитры для этого видео…"
              : (ctrl.subJobStatus === "no_speech"
                  ? "В этом видео не обнаружена речь для субтитров."
                  : "Для этого видео пока нет готовых субтитров.");
            card.appendChild(emptyNote);
          }}

          const uploadInput = document.createElement("input");
          uploadInput.type = "file";
          uploadInput.accept = ".vtt,.srt,text/vtt,text/plain";
          uploadInput.style.display = "none";
          uploadInput.addEventListener("change", async () => {{
            const f = uploadInput.files && uploadInput.files[0];
            uploadInput.value = "";
            if (!f) return;
            try {{
              const rawText = await f.text();
              await ctrl.uploadSubtitleFile(rawText, ctrl.aiPrefs.sourceLang === "auto" ? "en" : ctrl.aiPrefs.sourceLang, f.name.replace(/\.(vtt|srt)$/i, ""));
              renderVideoSettingsSheet();
            }} catch (err) {{
              showToast((err && err.message) || "Ошибка загрузки субтитров");
            }}
          }});
          card.appendChild(uploadInput);

          const upBtn = document.createElement("button");
          upBtn.type = "button";
          upBtn.className = "yt-sheet-row";
          upBtn.innerHTML = `<span>Загрузить субтитры (.vtt / .srt)</span><span class="yt-sheet-row-sub">${{iconSvg("upload", "ic")}}</span>`;
          upBtn.addEventListener("click", () => uploadInput.click());
          card.appendChild(upBtn);

          const prov = ctrl.providerStatus;
          if (prov && prov.asr_configured) {{
            const genBtn = document.createElement("button");
            genBtn.type = "button";
            genBtn.className = "yt-sheet-row";
            genBtn.innerHTML = `<span>Создать автоматические субтитры</span><span class="yt-sheet-row-sub">${{ctrl.subJobStatus === "processing" ? "Обработка…" : iconSvg("arrow-right", "ic")}}</span>`;
            genBtn.addEventListener("click", () => {{
              ctrl.requestSubtitles("original", true);
              renderVideoSettingsSheet();
            }});
            card.appendChild(genBtn);
          }} else {{
            const provNote = document.createElement("div");
            provNote.className = "yt-sheet-note warn";
            const asrErr = (prov && prov.asr_error) ? ` (${{prov.asr_error}})` : "";
            provNote.textContent = `Автораспознавание речи сейчас недоступно${{asrErr}}. Подключите faster-whisper / FRANKPHOTO_SUBTITLE_SERVICE_URL / OPENAI_API_KEY в Render или загрузите .vtt/.srt выше.`;
            card.appendChild(provNote);
          }}
          if (ctrl.subStatusMessage) {{
            const stNote = document.createElement("div");
            stNote.className = `yt-sheet-note ${{ctrl.subJobStatus === "error" ? "err" : (ctrl.subJobStatus === "provider_unconfigured" ? "warn" : "ok")}}`;
            stNote.textContent = ctrl.subStatusMessage;
            card.appendChild(stNote);
          }}
          if (ctrl.subJobStatus === "error") {{
            const retryBtn = document.createElement("button");
            retryBtn.type = "button";
            retryBtn.className = "yt-sheet-row";
            retryBtn.innerHTML = `<span>Повторить создание субтитров</span><span class="yt-sheet-row-sub">${{iconSvg("arrow-right", "ic")}}</span>`;
            retryBtn.addEventListener("click", () => {{
              ctrl.requestSubtitles("original", true);
              renderVideoSettingsSheet();
            }});
            card.appendChild(retryBtn);
          }}
          return;
        }}

        if (activeSettingsView === "ai_translate") {{
          const prefs = ctrl.aiPrefs;
          const style = ctrl.subStyle;
          const prov = ctrl.providerStatus;

          const info = document.createElement("div");
          info.className = "yt-sheet-note";
          info.textContent = "Только текстовые субтитры поверх видео. Оригинальный звук не изменяется и не озвучивается.";
          card.appendChild(info);

          const toggleRow = document.createElement("div");
          toggleRow.className = "yt-toggle-row";
          toggleRow.innerHTML = `<span>Включить ИИ-перевод субтитров</span>`;
          const sw = document.createElement("button");
          sw.type = "button";
          sw.className = `yt-switch ${{prefs.enabled ? "on" : ""}}`;
          sw.setAttribute("aria-pressed", prefs.enabled ? "true" : "false");
          sw.addEventListener("click", () => {{
            ctrl.toggleAiTranslate(!prefs.enabled);
            renderVideoSettingsSheet();
          }});
          toggleRow.appendChild(sw);
          card.appendChild(toggleRow);

          if (prov && prov.translate_configured) {{
            const okBadge = document.createElement("div");
            okBadge.className = "yt-sheet-note ok";
            okBadge.textContent = prov.translate_provider === "frankphoto_builtin"
              ? "Встроенный сервис перевода FrankPhoto активен (работает без API-ключей)."
              : `Активный сервис перевода: ${{prov.translate_provider}}.`;
            card.appendChild(okBadge);
          }} else if (prov && !prov.translate_configured) {{
            const warn = document.createElement("div");
            warn.className = "yt-sheet-note warn";
            warn.textContent = "Перевод субтитров отключён в настройках сервера.";
            card.appendChild(warn);
          }}

          const modeField = document.createElement("div");
          modeField.className = "yt-sheet-field";
          modeField.innerHTML = `<label>Отображаемый текст</label>`;
          const modePills = document.createElement("div");
          modePills.className = "yt-sheet-pills";
          [
            {{ id: "translated", label: "Переведённые субтитры" }},
            {{ id: "original", label: "Оригинальные субтитры" }},
          ].forEach((m) => {{
            const b = document.createElement("button");
            b.type = "button";
            b.className = `yt-pill ${{prefs.showMode === m.id ? "active" : ""}}`;
            b.textContent = m.label;
            b.addEventListener("click", () => {{
              ctrl.setAiShowMode(m.id);
              renderVideoSettingsSheet();
            }});
            modePills.appendChild(b);
          }});
          modeField.appendChild(modePills);
          card.appendChild(modeField);

          const tgtField = document.createElement("div");
          tgtField.className = "yt-sheet-field";
          tgtField.innerHTML = `<label>Язык перевода</label>`;
          const tgtSel = document.createElement("select");
          tgtSel.className = "yt-sheet-select";
          SUB_LANGS.forEach((l) => {{
            const opt = document.createElement("option");
            opt.value = l.code;
            opt.textContent = l.name;
            if (l.code === prefs.targetLang) opt.selected = true;
            tgtSel.appendChild(opt);
          }});
          tgtSel.addEventListener("change", () => {{
            ctrl.updateAiLangs(prefs.sourceLang, tgtSel.value);
            renderVideoSettingsSheet();
          }});
          tgtField.appendChild(tgtSel);
          card.appendChild(tgtField);

          const srcField = document.createElement("div");
          srcField.className = "yt-sheet-field";
          srcField.innerHTML = `<label>Язык оригинальной речи</label>`;
          const srcSel = document.createElement("select");
          srcSel.className = "yt-sheet-select";
          const autoOpt = document.createElement("option");
          autoOpt.value = "auto";
          autoOpt.textContent = "Автоопределение";
          if (prefs.sourceLang === "auto") autoOpt.selected = true;
          srcSel.appendChild(autoOpt);
          SUB_LANGS.forEach((l) => {{
            const opt = document.createElement("option");
            opt.value = l.code;
            opt.textContent = l.name;
            if (l.code === prefs.sourceLang) opt.selected = true;
            srcSel.appendChild(opt);
          }});
          srcSel.addEventListener("change", () => {{
            ctrl.updateAiLangs(srcSel.value, prefs.targetLang);
            renderVideoSettingsSheet();
          }});
          srcField.appendChild(srcSel);
          card.appendChild(srcField);

          const sizeField = document.createElement("div");
          sizeField.className = "yt-sheet-field";
          sizeField.innerHTML = `<label>Размер текста субтитров</label>`;
          const sizePills = document.createElement("div");
          sizePills.className = "yt-sheet-pills";
          [
            {{ id: "sm", label: "Мелкий" }},
            {{ id: "md", label: "Средний" }},
            {{ id: "lg", label: "Крупный" }},
            {{ id: "xl", label: "Очень крупный" }},
          ].forEach((sz) => {{
            const b = document.createElement("button");
            b.type = "button";
            b.className = `yt-pill ${{style.size === sz.id ? "active" : ""}}`;
            b.textContent = sz.label;
            b.addEventListener("click", () => {{
              ctrl.updateSubStyle({{ ...style, size: sz.id }});
              renderVideoSettingsSheet();
            }});
            sizePills.appendChild(b);
          }});
          sizeField.appendChild(sizePills);
          card.appendChild(sizeField);

          const bgField = document.createElement("div");
          bgField.className = "yt-sheet-field";
          bgField.innerHTML = `<label>Фон субтитров и прозрачность (${{Math.round(style.opacity * 100)}}%)</label>`;
          const bgPills = document.createElement("div");
          bgPills.className = "yt-sheet-pills";
          [
            {{ id: "black", label: "Чёрный" }},
            {{ id: "slate", label: "Тёмно-серый" }},
            {{ id: "none", label: "Без фона" }},
          ].forEach((bg) => {{
            const b = document.createElement("button");
            b.type = "button";
            b.className = `yt-pill ${{style.bg === bg.id ? "active" : ""}}`;
            b.textContent = bg.label;
            b.addEventListener("click", () => {{
              ctrl.updateSubStyle({{ ...style, bg: bg.id }});
              renderVideoSettingsSheet();
            }});
            bgPills.appendChild(b);
          }});
          bgField.appendChild(bgPills);
          const opRange = document.createElement("input");
          opRange.type = "range";
          opRange.min = "0";
          opRange.max = "100";
          opRange.value = String(Math.round(style.opacity * 100));
          opRange.style.width = "100%";
          opRange.style.marginTop = "4px";
          opRange.addEventListener("input", () => {{
            const nextOp = Number(opRange.value) / 100;
            ctrl.updateSubStyle({{ ...ctrl.subStyle, opacity: nextOp }});
            bgField.querySelector("label").textContent = `Фон субтитров и прозрачность (${{Math.round(nextOp * 100)}}%)`;
          }});
          bgField.appendChild(opRange);
          card.appendChild(bgField);

          if (ctrl.subStatusMessage) {{
            const stNote = document.createElement("div");
            stNote.className = `yt-sheet-note ${{ctrl.subJobStatus === "error" ? "err" : (ctrl.subJobStatus === "provider_unconfigured" ? "warn" : "ok")}}`;
            stNote.textContent = ctrl.subStatusMessage;
            card.appendChild(stNote);
          }}
          if (ctrl.subJobStatus === "error") {{
            const retryAiBtn = document.createElement("button");
            retryAiBtn.type = "button";
            retryAiBtn.className = "yt-sheet-row";
            retryAiBtn.innerHTML = `<span>Повторить перевод субтитров</span><span class="yt-sheet-row-sub">${{iconSvg("arrow-right", "ic")}}</span>`;
            retryAiBtn.addEventListener("click", () => {{
              ctrl.requestSubtitles(prefs.showMode === "original" ? "original" : "translate", true);
              renderVideoSettingsSheet();
            }});
            card.appendChild(retryAiBtn);
          }}
        }}
      }}

      function buildCustomVideoPlayer(item, idx, canDownload, albumCode = "") {{
        const wrap = document.createElement("div");
        wrap.className = "fp-video-wrap";
        wrap.dataset.slideIdx = String(idx);

        const v = document.createElement("video");
        v.crossOrigin = "anonymous";
        v.dataset.videoUrl = item.url || "";
        v.dataset.mediaId = getMediaStableId(item, idx);
        v.dataset.loadedSrc = "";
        if (item.thumb_url) v.poster = item.thumb_url;
        v.controls = false;
        v.removeAttribute("controls");
        v.removeAttribute("muted");
        v.defaultMuted = false;
        v.playsInline = true;
        v.setAttribute("playsinline", "");
        v.setAttribute("webkit-playsinline", "");
        v.preload = "none";
        v.muted = getVideoMutedPref();
        v.volume = 1.0;
        v.playbackRate = getVideoSpeedPref();
        v.dataset.slideIdx = String(idx);
        if (!canDownload) {{
          v.addEventListener("contextmenu", (e) => {{ e.preventDefault(); showToast("Автор запретил скачивание"); }});
        }}
        wrap.appendChild(v);

        const enhCanvas = document.createElement("canvas");
        enhCanvas.className = "fp-video-enhance-canvas";
        wrap.appendChild(enhCanvas);

        const enhBadge = document.createElement("span");
        enhBadge.className = "fp-enhance-badge";
        wrap.appendChild(enhBadge);

        const enhancer = createVideoEnhancer(v, enhCanvas, enhBadge);
        const audioEnhancer = createAudioEnhancer(v);

        const subStatusPill = document.createElement("div");
        subStatusPill.className = "fp-sub-status-pill";
        wrap.appendChild(subStatusPill);

        const errPill = document.createElement("div");
        errPill.className = "fp-video-err-pill";
        wrap.appendChild(errPill);

        const subOverlay = document.createElement("div");
        subOverlay.className = "fp-sub-overlay";
        const subCueEl = document.createElement("span");
        subCueEl.className = "fp-sub-cue";
        subOverlay.appendChild(subCueEl);
        wrap.appendChild(subOverlay);

        const centerBtn = document.createElement("button");
        centerBtn.type = "button";
        centerBtn.className = "fp-video-center-btn";
        centerBtn.setAttribute("aria-label", "Воспроизвести");
        centerBtn.innerHTML = iconSvg("play", "ic ic-lg");
        wrap.appendChild(centerBtn);

        const bar = document.createElement("div");
        bar.className = "fp-video-bar";
        bar.addEventListener("click", (e) => e.stopPropagation());
        bar.addEventListener("touchstart", (e) => e.stopPropagation(), {{ passive: true }});

        const playBtn = document.createElement("button");
        playBtn.type = "button";
        playBtn.className = "fp-video-btn";
        playBtn.setAttribute("aria-label", "Воспроизвести");
        playBtn.innerHTML = iconSvg("play", "ic");

        const scrub = document.createElement("div");
        scrub.className = "fp-scrub";
        scrub.setAttribute("role", "slider");
        scrub.setAttribute("aria-label", "Перемотка видео");
        const scrubTrack = document.createElement("div");
        scrubTrack.className = "fp-scrub-track";
        const scrubBuf = document.createElement("div");
        scrubBuf.className = "fp-scrub-buf";
        const scrubFill = document.createElement("div");
        scrubFill.className = "fp-scrub-fill";
        scrubTrack.appendChild(scrubBuf);
        scrubTrack.appendChild(scrubFill);
        const scrubThumb = document.createElement("div");
        scrubThumb.className = "fp-scrub-thumb";
        const scrubTooltip = document.createElement("div");
        scrubTooltip.className = "fp-scrub-tooltip";
        scrubTooltip.textContent = "0:00";
        scrub.appendChild(scrubTrack);
        scrub.appendChild(scrubThumb);
        scrub.appendChild(scrubTooltip);

        const timeEl = document.createElement("span");
        timeEl.className = "fp-video-time";
        const serverDur = Number(item.duration_sec || 0);
        const effDuration = () => (Number.isFinite(v.duration) && v.duration > 0 ? v.duration : serverDur);
        timeEl.textContent = `0:00 / ${{formatVideoTime(serverDur)}}`;

        const soundBtn = document.createElement("button");
        soundBtn.type = "button";
        soundBtn.className = "fp-video-btn video-sound-btn-inline";
        const initMuted = getVideoMutedPref();
        soundBtn.setAttribute("aria-label", initMuted ? "Включить звук" : "Выключить звук");
        soundBtn.innerHTML = iconSvg(initMuted ? "volume-off" : "volume-on", "ic");

        const settingsBtn = document.createElement("button");
        settingsBtn.type = "button";
        settingsBtn.className = "fp-video-btn fp-video-settings-btn";
        settingsBtn.setAttribute("aria-label", "Настройки видео");
        settingsBtn.innerHTML = iconSvg("settings", "ic");

        bar.appendChild(playBtn);
        bar.appendChild(scrub);
        bar.appendChild(timeEl);
        bar.appendChild(soundBtn);
        bar.appendChild(settingsBtn);
        wrap.appendChild(bar);

        let seeking = false;
        let detectedNoAudio = false;
        let checkedNoAudio = false;
        let pollTimer = null;

        const mediaIndex = Number.isFinite(Number(item.index)) ? Number(item.index) : idx;
        const allowedQualityOrder = ["1080p", "720p", "480p", "360p", "240p", "144p"];
        const rawVariants = Array.isArray(item.quality_variants) ? item.quality_variants : [];
        const realVariants = rawVariants
          .filter((qv) => qv && qv.label && qv.url && allowedQualityOrder.includes(String(qv.label).toLowerCase()))
          .sort((a, b) => allowedQualityOrder.indexOf(String(a.label).toLowerCase()) - allowedQualityOrder.indexOf(String(b.label).toLowerCase()));

        const stableMediaId = getMediaStableId(item, idx);
        const ctrl = {{
          video: v,
          wrap,
          enhancer,
          audioEnhancer,
          item,
          albumCode,
          slideIdx: idx,
          mediaIndex,
          mediaId: stableMediaId,
          destroyed: false,
          subReqSeq: 0,
          subAbortCtrl: null,
          activeTrackMediaId: "",
          selectedQuality: realVariants.length ? "auto" : "original",
          availableTracks: Array.isArray(item.subtitles) ? [...item.subtitles] : [],
          providerStatus: null,
          activeTrackId: "",
          activeTrackLabel: "",
          originalTrackId: "",
          translatedTrackId: "",
          vttCache: new Map(),
          activeCues: [],
          subJobStatus: "",
          subStatusMessage: "",
          subStyle: getSubStylePref(),
          aiPrefs: getAiSubPrefs(),

          isCurrentActiveVideo() {{
            return Boolean(
              !this.destroyed
              && state.currentView === "album"
              && state.currentAlbumCode === this.albumCode
              && state.currentMediaId === this.mediaId
              && state.currentPhotoIdx === this.slideIdx
            );
          }},
          abortSubtitlesRequests() {{
            this.subReqSeq += 1;
            if (pollTimer) {{ clearTimeout(pollTimer); pollTimer = null; }}
            if (this.subAbortCtrl) {{
              try {{ this.subAbortCtrl.abort(); }} catch (_) {{}}
              this.subAbortCtrl = null;
            }}
          }},
          clearSubtitleOverlay(clearPill = false) {{
            subCueEl.textContent = "";
            subCueEl.classList.remove("visible");
            if (clearPill) this.setStatusPill("");
          }},

          getRealQualityVariants() {{ return realVariants; }},
          getDetectedHeight() {{
            const h = Number(v.videoHeight || item.height || 0);
            if (!h) return 0;
            const std = [144, 240, 360, 480, 720, 1080];
            let best = std[0];
            for (const s of std) {{ if (Math.abs(s - h) < Math.abs(best - h)) best = s; }}
            return best;
          }},
          getQualitySummary() {{
            if (!realVariants.length) {{
              const h = this.getDetectedHeight();
              return h ? `Оригинал (${{h}}p)` : "Оригинал";
            }}
            if (this.selectedQuality === "auto") return `Авто (${{realVariants[0].label}})`;
            return this.selectedQuality;
          }},
          switchQuality(nextLabel) {{
            if (!realVariants.length) return;
            this.selectedQuality = nextLabel;
            const target = nextLabel === "auto"
              ? (realVariants.find((q) => q.is_default) || realVariants[0])
              : realVariants.find((q) => q.label === nextLabel);
            if (!target || !target.url || v.currentSrc.endsWith(target.url)) return;
            const wasPlaying = !v.paused && !v.ended;
            const savedTime = Number.isFinite(v.currentTime) ? v.currentTime : 0;
            const savedRate = v.playbackRate || 1;
            const savedMuted = v.muted;
            const onReady = () => {{
              v.removeEventListener("loadedmetadata", onReady);
              try {{
                if (savedTime > 0 && Number.isFinite(v.duration) && savedTime < v.duration) {{
                  v.currentTime = savedTime;
                }}
                v.playbackRate = savedRate;
                v.muted = savedMuted;
              }} catch (_) {{}}
              if (wasPlaying) v.play().catch(() => {{}});
            }};
            v.addEventListener("loadedmetadata", onReady);
            v.src = target.url;
            v.load();
          }},
          getSpeed() {{ return Number(v.playbackRate) || 1; }},
          setSpeed(rate) {{
            const r = VIDEO_SPEEDS.includes(Number(rate)) ? Number(rate) : 1;
            v.playbackRate = r;
            setVideoSpeedPref(r);
            this.updateSubtitleOverlay();
          }},
          applySubStyle() {{
            const sizes = {{ sm: "12px", md: "14.5px", lg: "17px", xl: "20px" }};
            subCueEl.style.fontSize = sizes[this.subStyle.size] || "14.5px";
            if (this.subStyle.bg === "none") {{
              subCueEl.style.background = "transparent";
            }} else if (this.subStyle.bg === "slate") {{
              subCueEl.style.background = `rgba(30, 34, 42, ${{this.subStyle.opacity}})`;
            }} else {{
              subCueEl.style.background = `rgba(0, 0, 0, ${{this.subStyle.opacity}})`;
            }}
          }},
          updateSubStyle(next) {{
            this.subStyle = next;
            setSubStylePref(next);
            this.applySubStyle();
          }},
          setStatusPill(text) {{
            if (text) {{
              subStatusPill.textContent = text;
              subStatusPill.classList.add("visible");
            }} else {{
              subStatusPill.textContent = "";
              subStatusPill.classList.remove("visible");
            }}
          }},
          getSubtitlesSummary() {{
            if (!this.activeTrackId) return this.availableTracks.length ? "Выкл" : "Нет";
            return this.activeTrackLabel || "Вкл";
          }},
          getAiTranslateSummary() {{
            if (this.subJobStatus === "processing") return "Обработка…";
            if (this.providerStatus && !this.providerStatus.translate_configured) return "Не подключён";
            if (!this.aiPrefs.enabled) return "Выкл";
            return this.aiPrefs.showMode === "original" ? "Оригинал" : langNameByCode(this.aiPrefs.targetLang);
          }},
          syncSettingsBadge() {{
            settingsBtn.classList.toggle("has-badge", Boolean(this.activeTrackId || this.aiPrefs.enabled));
          }},
          updateSubtitleOverlay() {{
            if (
              !this.isCurrentActiveVideo()
              || !this.activeTrackId
              || this.activeTrackMediaId !== this.mediaId
              || !this.activeCues.length
            ) {{
              this.clearSubtitleOverlay(false);
              return;
            }}
            const t = Number(v.currentTime) || 0;
            let hit = "";
            for (let i = 0; i < this.activeCues.length; i++) {{
              const c = this.activeCues[i];
              if (t >= c.start && t < c.end) {{
                hit = hit ? `${{hit}}\\n${{c.text}}` : c.text;
              }}
            }}
            if (hit) {{
              subCueEl.textContent = hit;
              subCueEl.classList.add("visible");
            }} else {{
              subCueEl.textContent = "";
              subCueEl.classList.remove("visible");
            }}
          }},
          disableSubtitles() {{
            this.subReqSeq += 1;
            this.activeTrackId = "";
            this.activeTrackMediaId = "";
            this.activeTrackLabel = "";
            this.activeCues = [];
            this.aiPrefs.enabled = false;
            setAiSubPrefs(this.aiPrefs);
            this.clearSubtitleOverlay(true);
            this.syncSettingsBadge();
          }},
          async loadTrackCues(track, signal = null) {{
            if (!track || !track.url) return [];
            const cacheKey = `${{albumCode}}::${{this.mediaId}}::${{track.id}}`;
            if (this.vttCache.has(cacheKey)) return this.vttCache.get(cacheKey);
            const opts = {{ cache: "no-cache" }};
            if (signal) opts.signal = signal;
            const resp = await fetch(track.url, opts);
            if (!resp.ok) throw new Error("Не удалось загрузить файл субтитров");
            const vtt = await resp.text();
            const cues = parseWebVtt(vtt);
            this.vttCache.set(cacheKey, cues);
            return cues;
          }},
          async selectSubtitleTrack(track) {{
            this.abortSubtitlesRequests();
            const reqSeq = this.subReqSeq;
            const expectedMediaId = this.mediaId;
            const ac = typeof AbortController !== "undefined" ? new AbortController() : null;
            this.subAbortCtrl = ac;
            try {{
              const cues = await this.loadTrackCues(track, ac ? ac.signal : null);
              if (this.destroyed || reqSeq !== this.subReqSeq || (ac && ac.signal.aborted) || this.mediaId !== expectedMediaId || !this.isCurrentActiveVideo()) return;
              this.activeTrackId = track.id;
              this.activeTrackMediaId = expectedMediaId;
              this.activeTrackLabel = track.label || langNameByCode(track.lang);
              this.activeCues = cues;
              this.applySubStyle();
              this.updateSubtitleOverlay();
              this.syncSettingsBadge();
            }} catch (err) {{
              if (err && err.name === "AbortError") return;
              if (this.isCurrentActiveVideo()) showToast((err && err.message) || "Ошибка загрузки субтитров");
            }}
          }},
          async fetchSubtitlesMeta(autoPoll = true) {{
            if (!albumCode || this.destroyed || !this.isCurrentActiveVideo()) return;
            this.abortSubtitlesRequests();
            const reqSeq = this.subReqSeq;
            const expectedMediaId = this.mediaId;
            const ac = typeof AbortController !== "undefined" ? new AbortController() : null;
            this.subAbortCtrl = ac;
            let res = null;
            try {{
              res = await apiFetch(`/api/albums/${{encodeURIComponent(albumCode)}}/media/${{mediaIndex}}/subtitles`, ac ? {{ signal: ac.signal }} : {{}});
            }} catch (err) {{
              if (err && err.name === "AbortError") return;
              throw err;
            }}
            if (this.destroyed || reqSeq !== this.subReqSeq || (ac && ac.signal.aborted) || this.mediaId !== expectedMediaId || !this.isCurrentActiveVideo()) return;
            if (res && res.media_id && String(res.media_id) !== expectedMediaId && !expectedMediaId.startsWith("idx_")) {{
              return;
            }}
            if (res && Array.isArray(res.tracks)) this.availableTracks = res.tracks;
            if (res && res.provider) this.providerStatus = res.provider;
            if (res && res.active_job && autoPoll) {{
              if (res.active_job.status === "processing") {{
                this.subJobStatus = "processing";
                this.subStatusMessage = res.active_job.message || "Автоматическая генерация субтитров…";
                if (!pollTimer) {{
                  this.handleJobState(res.active_job, true);
                }}
              }} else if (res.active_job.status === "no_speech") {{
                this.subJobStatus = "no_speech";
                this.subStatusMessage = res.active_job.message || "В этом видео не обнаружена речь для субтитров.";
              }}
            }}
            if (this.availableTracks.length && this.aiPrefs.enabled && !this.activeTrackId && autoPoll) {{
              const tgtLang = (this.aiPrefs.targetLang || "ru").toLowerCase();
              const readyTrack = this.aiPrefs.showMode === "original"
                ? (this.availableTracks.find((t) => t.source === "original" || t.source === "auto") || this.availableTracks[0])
                : (this.availableTracks.find((t) => (t.lang || "").toLowerCase() === tgtLang) || null);
              if (readyTrack) {{
                // Готовый трек уже сохранён на сервере — подключаем мгновенно без распознавания!
                this.selectSubtitleTrack(readyTrack);
              }} else {{
                this.requestSubtitles(this.aiPrefs.showMode === "original" ? "original" : "translate");
              }}
            }} else if (
              autoPoll
              && !this.availableTracks.length
              && !this._autoSubKicked
              && item.processing_status !== "no_speech"
              && this.providerStatus
              && this.providerStatus.asr_configured
              && this.subJobStatus !== "processing"
              && this.subJobStatus !== "no_speech"
            ) {{
              this._autoSubKicked = true;
              const autoMode = (this.aiPrefs.enabled && this.aiPrefs.showMode !== "original") ? "translate" : "original";
              this.requestSubtitles(autoMode, false, !this.aiPrefs.enabled);
            }}
          }},
          async uploadSubtitleFile(vttText, lang = "en", label = "") {{
            if (!albumCode) return;
            const res = await apiFetch(`/api/albums/${{encodeURIComponent(albumCode)}}/media/${{mediaIndex}}/subtitles/upload`, {{
              method: "POST",
              headers: {{ "Content-Type": "application/json" }},
              body: JSON.stringify({{ vtt_text: vttText, lang, label }}),
            }});
            if (res && Array.isArray(res.tracks)) this.availableTracks = res.tracks;
            if (res && res.provider) this.providerStatus = res.provider;
            if (res && res.track) {{
              this.originalTrackId = res.track.id;
              await this.selectSubtitleTrack(res.track);
              showToast("Субтитры загружены");
            }}
          }},
          toggleAiTranslate(enable) {{
            this.aiPrefs.enabled = Boolean(enable);
            setAiSubPrefs(this.aiPrefs);
            if (!this.aiPrefs.enabled) {{
              this.disableSubtitles();
              this.setStatusPill("");
              return;
            }}
            this.requestSubtitles(this.aiPrefs.showMode === "original" ? "original" : "translate");
          }},
          setAiShowMode(mode) {{
            this.aiPrefs.showMode = mode === "original" ? "original" : "translated";
            setAiSubPrefs(this.aiPrefs);
            // Сразу очищаем старые реплики, чтобы не мелькал текст от предыдущего режима
            this.activeCues = [];
            this.updateSubtitleOverlay();
            if (!this.aiPrefs.enabled) return;
            if (this.aiPrefs.showMode === "original") {{
              const tr = this.availableTracks.find((t) => t.id === this.originalTrackId)
                || this.availableTracks.find((t) => t.source === "original" || t.source === "auto");
              if (tr) {{ this.selectSubtitleTrack(tr); return; }}
              this.requestSubtitles("original");
              return;
            }}
            const tgt = this.aiPrefs.targetLang || "ru";
            const tr = this.availableTracks.find((t) => t.source === "ai_translated" && t.lang === tgt);
            if (tr) {{
              this.translatedTrackId = tr.id;
              this.selectSubtitleTrack(tr);
              return;
            }}
            this.requestSubtitles("translate");
          }},
          updateAiLangs(srcLang, tgtLang) {{
            this.aiPrefs.sourceLang = srcLang || "auto";
            this.aiPrefs.targetLang = tgtLang || "ru";
            this.translatedTrackId = "";
            setAiSubPrefs(this.aiPrefs);
            if (this.aiPrefs.enabled) {{
              this.activeCues = [];
              this.updateSubtitleOverlay();
              this.requestSubtitles(this.aiPrefs.showMode === "original" ? "original" : "translate");
            }}
          }},
          async requestSubtitles(mode = "translate", forceRetry = false, silentAuto = false) {{
            if (!albumCode) return;
            if (pollTimer) {{ clearTimeout(pollTimer); pollTimer = null; }}
            this.subJobStatus = "processing";
            this.subStatusMessage = "Запрос субтитров…";
            if (!silentAuto || this.aiPrefs.enabled) {{
              this.setStatusPill("Подготовка субтитров…");
            }}
            try {{
              const res = await apiFetch(`/api/albums/${{encodeURIComponent(albumCode)}}/media/${{mediaIndex}}/subtitles/generate`, {{
                method: "POST",
                headers: {{ "Content-Type": "application/json" }},
                body: JSON.stringify({{
                  mode,
                  source_lang: this.aiPrefs.sourceLang || "auto",
                  target_lang: this.aiPrefs.targetLang || "ru",
                  force_retry: Boolean(forceRetry),
                }}),
              }});
              if (res && Array.isArray(res.tracks)) this.availableTracks = res.tracks;
              if (res && res.provider) this.providerStatus = res.provider;
              const job = res && res.job;
              if (!job) return;
              await this.handleJobState(job, Boolean(silentAuto));
            }} catch (err) {{
              this.subJobStatus = "error";
              this.subStatusMessage = (err && err.message) || "Ошибка обработки субтитров";
              this.setStatusPill("");
              if (activeSettingsCtrl === this) renderVideoSettingsSheet();
            }}
          }},
          onSettingsOpened() {{ cancelHideControls(); showControls(false); }},
          onSettingsClosed() {{ if (!v.paused && !v.ended) scheduleHideControls(); }},
          cleanup() {{
            this.destroyed = true;
            this.abortSubtitlesRequests();
            this.activeCues = [];
            this.activeTrackId = "";
            this.activeTrackMediaId = "";
            this.clearSubtitleOverlay(true);
            cancelHideControls();
            stopScrubRaf();
            if (pollTimer) {{ clearTimeout(pollTimer); pollTimer = null; }}
            if (activeSettingsCtrl === this) closeVideoSettingsSheet();
            try {{ enhancer.destroy(); }} catch (_) {{}}
            try {{ audioEnhancer.destroy(); }} catch (_) {{}}
          }},
          async handleJobState(job, silentAuto = false, pollRetry = 0) {{
            this.subJobStatus = job.status || "";
            this.subStatusMessage = job.message || "";
            if (job.original_track_id) this.originalTrackId = job.original_track_id;
            if (job.status === "processing") {{
              if (!silentAuto || this.aiPrefs.enabled) {{
                this.setStatusPill(job.message || "Создание субтитров…");
              }}
              pollTimer = setTimeout(async () => {{
                pollTimer = null;
                try {{
                  const res = await apiFetch(`/api/subtitles/jobs/${{encodeURIComponent(job.job_id)}}?code=${{encodeURIComponent(albumCode)}}&idx=${{mediaIndex}}`);
                  if (res && res.job) {{
                    await this.handleJobState(res.job, silentAuto, 0);
                  }} else {{
                    throw new Error("Сервер не вернул статус задачи субтитров.");
                  }}
                }} catch (err) {{
                  const msg = (err && err.message) ? err.message : "Сетевая ошибка опроса субтитров";
                  console.warn("[FrankPhoto Subtitles] poll error:", msg);
                  const isMissing = /job_not_found|404/i.test(msg);
                  if (!isMissing && pollRetry < 3) {{
                    await this.handleJobState(job, silentAuto, pollRetry + 1);
                    return;
                  }}
                  this.subJobStatus = "error";
                  this.subStatusMessage = isMissing
                    ? "Задача обработки субтитров прервана (сервер перезапустился). Нажмите «Повторить»."
                    : `Ошибка получения статуса субтитров: ${{msg}}`;
                  this.setStatusPill("");
                  this.syncSettingsBadge();
                  if (activeSettingsCtrl === this) renderVideoSettingsSheet();
                }}
              }}, 2000);
            }} else if (job.status === "ready") {{
              this.setStatusPill("");
              await this.fetchSubtitlesMeta(false);
              const targetTrack = this.availableTracks.find((t) => t.id === job.track_id) ||
                (job.track_url ? {{ id: job.track_id, url: job.track_url, label: langNameByCode(this.aiPrefs.targetLang), lang: this.aiPrefs.targetLang }} : null);
              if (this.destroyed) return;
              if (targetTrack) {{
                this.vttCache.delete(`${{this.mediaId}}::${{targetTrack.id}}`);
                if (targetTrack.source === "ai_translated") this.translatedTrackId = targetTrack.id;
                else this.originalTrackId = targetTrack.id;
                if (!silentAuto) {{
                  await this.selectSubtitleTrack(targetTrack);
                }} else if (this.aiPrefs.enabled) {{
                  this.requestSubtitles(this.aiPrefs.showMode === "original" ? "original" : "translate");
                }}
              }}
            }} else {{
              this.setStatusPill("");
              if (job.status === "provider_unconfigured") {{
                this.aiPrefs.enabled = false;
                setAiSubPrefs(this.aiPrefs);
              }}
            }}
            this.syncSettingsBadge();
            if (activeSettingsCtrl === this) renderVideoSettingsSheet();
          }},
        }};
        ctrl.applySubStyle();
        ctrl.syncSettingsBadge();
        v._fpCtrl = ctrl;
        if (item.processing_status === "no_speech") {{
          ctrl.subJobStatus = "no_speech";
          ctrl.subStatusMessage = "В этом видео не обнаружена речь для субтитров.";
        }}
        // Если субтитры уже заранее сохранены на сервере — подключаем мгновенно без запроса распознавания!
        if (ctrl.availableTracks.length && ctrl.aiPrefs.enabled) {{
          const tgtLang = (ctrl.aiPrefs.targetLang || "ru").toLowerCase();
          const readyTrack = ctrl.aiPrefs.showMode === "original"
            ? (ctrl.availableTracks.find((t) => t.source === "original" || t.source === "auto") || ctrl.availableTracks[0])
            : (ctrl.availableTracks.find((t) => (t.lang || "").toLowerCase() === tgtLang) || null);
          if (readyTrack) ctrl.selectSubtitleTrack(readyTrack);
        }}

        const playerState = {{
          status: "idle", // idle | loading | playing | paused | ended | error
          wantPlay: false,
          errorMsg: "",
        }};
        const applyPlayerState = (nextStatus, errMsg = "") => {{
          playerState.status = nextStatus;
          playerState.errorMsg = errMsg || "";
          const isPlaying = nextStatus === "playing" && !v.paused && !v.ended;
          const isLoading = nextStatus === "loading";
          const isErr = nextStatus === "error";
          wrap.classList.toggle("is-playing", isPlaying);
          wrap.classList.toggle("is-loading", isLoading);
          wrap.classList.toggle("is-error", isErr);
          if (isErr) {{
            errPill.textContent = playerState.errorMsg || "Не удалось загрузить видео. Нажмите, чтобы повторить.";
          }} else {{
            errPill.textContent = "";
          }}
          if (isLoading) {{
            playBtn.innerHTML = `<span class="fp-spin" aria-hidden="true"></span>`;
            playBtn.setAttribute("aria-label", "Загрузка видео");
            centerBtn.innerHTML = `<span class="fp-spin" aria-hidden="true"></span>`;
            centerBtn.setAttribute("aria-label", "Загрузка видео");
          }} else if (isPlaying) {{
            playBtn.innerHTML = iconSvg("pause", "ic");
            playBtn.setAttribute("aria-label", "Пауза");
            centerBtn.innerHTML = iconSvg("pause", "ic ic-lg");
            centerBtn.setAttribute("aria-label", "Пауза");
          }} else {{
            playBtn.innerHTML = iconSvg("play", "ic");
            playBtn.setAttribute("aria-label", "Воспроизвести");
            centerBtn.innerHTML = iconSvg("play", "ic ic-lg");
            centerBtn.setAttribute("aria-label", "Воспроизвести");
          }}
        }};
        const syncPlayUI = () => {{
          if (!v.paused && !v.ended) {{
            applyPlayerState(v.readyState < 3 && playerState.status === "loading" ? "loading" : "playing");
          }} else if (v.ended) {{
            playerState.wantPlay = false;
            applyPlayerState("ended");
          }} else if (playerState.wantPlay && playerState.status === "loading") {{
            applyPlayerState("loading");
          }} else if (playerState.status !== "error") {{
            applyPlayerState("paused");
          }}
        }};
        v._fpCancelWantPlay = () => {{
          playerState.wantPlay = false;
          if (playerState.status === "loading") applyPlayerState("paused");
        }};
        const syncSoundIcon = () => {{
          const m = detectedNoAudio || v.muted || v.volume === 0;
          soundBtn.classList.toggle("no-audio", detectedNoAudio);
          soundBtn.innerHTML = iconSvg(m ? "volume-off" : "volume-on", "ic");
          soundBtn.setAttribute("aria-label", detectedNoAudio ? "В видео нет звука" : (m ? "Включить звук" : "Выключить звук"));
        }};
        const hasAudioTrack = () => {{
          if (typeof v.mozHasAudio === "boolean") return v.mozHasAudio;
          if (v.audioTracks && typeof v.audioTracks.length === "number") return v.audioTracks.length > 0;
          if (typeof v.webkitAudioDecodedByteCount === "number" && v.currentTime > 0.45) {{
            return v.webkitAudioDecodedByteCount > 0;
          }}
          return true;
        }};
        const tryNativePlay = (fromUserGesture = false) => {{
          if (!playerState.wantPlay || ctrl.destroyed) return;
          const pr = v.play();
          if (pr && typeof pr.catch === "function") {{
            pr.catch((err) => {{
              if (!playerState.wantPlay || ctrl.destroyed) return;
              const name = (err && err.name) || "";
              if (name === "NotAllowedError" && !v.muted) {{
                v.muted = true;
                syncSoundIcon();
                const pr2 = v.play();
                if (pr2 && typeof pr2.catch === "function") {{
                  pr2.catch(() => {{
                    playerState.wantPlay = false;
                    applyPlayerState("paused");
                  }});
                }}
              }} else if (name === "AbortError") {{
                // Загрузка/переключение источника: canplay автоматически запустит видео, пока wantPlay === true
                if (playerState.wantPlay && v.readyState < 3) applyPlayerState("loading");
              }} else if (v.error) {{
                playerState.wantPlay = false;
                applyPlayerState("error", "Не удалось воспроизвести видео. Нажмите для повтора.");
              }} else if (v.readyState < 2 && playerState.wantPlay) {{
                applyPlayerState("loading");
              }} else {{
                playerState.wantPlay = false;
                applyPlayerState("paused");
              }}
            }});
          }}
        }};
        const startPlayback = (fromUserGesture = false) => {{
          pauseAllVideos(v);
          playerState.wantPlay = true;
          const targetUrl = v.dataset.videoUrl || "";
          if (targetUrl && v.dataset.loadedSrc !== targetUrl) {{
            v.preload = "auto";
            v.src = targetUrl;
            v.dataset.loadedSrc = targetUrl;
            try {{ v.load(); }} catch (_) {{}}
          }}
          if (v.ended) {{
            try {{ v.currentTime = 0; }} catch (_) {{}}
          }}
          const wantMuted = getVideoMutedPref();
          v.defaultMuted = false;
          v.muted = wantMuted;
          v.volume = 1.0;
          v.playbackRate = getVideoSpeedPref();
          syncSoundIcon();
          if (v.readyState < 3) {{
            applyPlayerState("loading");
          }}
          tryNativePlay(fromUserGesture);
        }};
        const togglePlay = () => {{
          if (playerState.status === "playing" || playerState.status === "loading" || (!v.paused && !v.ended)) {{
            playerState.wantPlay = false;
            try {{ v.pause(); }} catch (_) {{}}
            applyPlayerState("paused");
            return;
          }}
          startPlayback(true);
        }};

        v._fpAutoStart = () => startPlayback(false);

        // ===== YouTube-стиль: автоскрытие контролов + плавный прогресс-бар на rAF =====
        let hideControlsTimer = null;
        let scrubRafId = 0;
        let controlsVisible = true;

        function cancelHideControls() {{
          if (hideControlsTimer) {{ clearTimeout(hideControlsTimer); hideControlsTimer = null; }}
        }}
        function setControlsVisibility(visible) {{
          controlsVisible = Boolean(visible);
          wrap.classList.toggle("controls-hidden", !controlsVisible);
          if ($("lightbox").classList.contains("open") && wrap.closest("#lightbox")) {{
            document.body.classList.toggle("yt-controls-hidden", !controlsVisible);
          }}
        }}
        function scheduleHideControls(delayMs = 2800) {{
          cancelHideControls();
          if (v.paused || v.ended || seeking || activeSettingsCtrl === ctrl) return;
          hideControlsTimer = setTimeout(() => {{
            hideControlsTimer = null;
            if (!v.paused && !v.ended && !seeking && activeSettingsCtrl !== ctrl) {{
              setControlsVisibility(false);
            }}
          }}, delayMs);
        }}
        function showControls(autoHide = true) {{
          setControlsVisibility(true);
          if (autoHide && !v.paused && !v.ended) scheduleHideControls();
          else cancelHideControls();
        }}

        function updateScrubVisual(ratio) {{
          const r = Math.max(0, Math.min(1, Number.isFinite(ratio) ? ratio : 0));
          scrubFill.style.transform = `scaleX(${{r}})`;
          scrubThumb.style.left = `${{(r * 100).toFixed(3)}}%`;
          if (Number.isFinite(v.duration) && v.duration > 0 && v.buffered && v.buffered.length) {{
            try {{
              const bEnd = v.buffered.end(v.buffered.length - 1);
              const br = Math.max(0, Math.min(1, bEnd / v.duration));
              scrubBuf.style.transform = `scaleX(${{br}})`;
            }} catch (_) {{}}
          }}
        }}
        function stopScrubRaf() {{
          if (scrubRafId) {{ cancelAnimationFrame(scrubRafId); scrubRafId = 0; }}
        }}
        function tickScrubRaf() {{
          scrubRafId = 0;
          if (v.paused || v.ended) return;
          if (!seeking && Number.isFinite(v.duration) && v.duration > 0) {{
            updateScrubVisual(v.currentTime / v.duration);
          }}
          if (ctrl.activeTrackId && ctrl.activeCues.length) {{
            ctrl.updateSubtitleOverlay();
          }}
          scrubRafId = requestAnimationFrame(tickScrubRaf);
        }}
        function startScrubRaf() {{
          if (scrubRafId || v.paused || v.ended) return;
          scrubRafId = requestAnimationFrame(tickScrubRaf);
        }}

        function ratioFromClientX(clientX) {{
          const rect = scrub.getBoundingClientRect();
          if (!rect || rect.width <= 0) return 0;
          return Math.max(0, Math.min(1, (clientX - rect.left) / rect.width));
        }}
        function applyScrubPreview(ratio) {{
          updateScrubVisual(ratio);
          scrubTooltip.style.left = `${{(ratio * 100).toFixed(2)}}%`;
          if (Number.isFinite(v.duration) && v.duration > 0) {{
            const t = ratio * v.duration;
            scrubTooltip.textContent = formatVideoTime(t);
            timeEl.textContent = `${{formatVideoTime(t)}} / ${{formatVideoTime(v.duration)}}`;
          }}
        }}

        let wasPlayingBeforeSeek = false;
        scrub.addEventListener("pointerdown", (e) => {{
          e.stopPropagation();
          seeking = true;
          wasPlayingBeforeSeek = !v.paused && !v.ended;
          cancelHideControls();
          scrub.classList.add("is-scrubbing");
          try {{ scrub.setPointerCapture(e.pointerId); }} catch (_) {{}}
          const r = ratioFromClientX(e.clientX);
          applyScrubPreview(r);
        }});
        scrub.addEventListener("pointermove", (e) => {{
          if (!seeking) return;
          e.stopPropagation();
          const r = ratioFromClientX(e.clientX);
          applyScrubPreview(r);
        }});
        const finishScrub = (e) => {{
          if (!seeking) return;
          e.stopPropagation();
          const r = ratioFromClientX(e.clientX);
          scrub.classList.remove("is-scrubbing");
          try {{ scrub.releasePointerCapture(e.pointerId); }} catch (_) {{}}
          const dur = effDuration();
          if (Number.isFinite(dur) && dur > 0) {{
            let targetSec = r * dur;
            try {{
              if (v.seekable && v.seekable.length > 0) {{
                const sMin = v.seekable.start(0);
                const sMax = v.seekable.end(v.seekable.length - 1);
                if (Number.isFinite(sMin) && Number.isFinite(sMax) && sMax > sMin) {{
                  targetSec = Math.max(sMin, Math.min(targetSec, sMax));
                }}
              }}
              v.currentTime = targetSec;
              if (v.dataset.mediaId) state.videoPositions.set(v.dataset.mediaId, targetSec);
            }} catch (_) {{
              fpDiag.seekErrors += 1;
            }}
            updateScrubVisual(r);
            ctrl.updateSubtitleOverlay();
          }}
          seeking = false;
          if (wasPlayingBeforeSeek) {{
            if (v.paused && !v.ended) {{
              const pr = v.play();
              if (pr && typeof pr.catch === "function") pr.catch(() => {{}});
            }}
            scheduleHideControls();
          }} else {{
            if (!v.paused) {{ try {{ v.pause(); }} catch (_) {{}} }}
          }}
        }};
        scrub.addEventListener("pointerup", finishScrub);
        scrub.addEventListener("pointercancel", finishScrub);

        v.addEventListener("click", (e) => {{
          if (state.isSwipingPost) return;
          e.stopPropagation();
          if (!controlsVisible) {{
            showControls(true);
            return;
          }}
          togglePlay();
        }});
        centerBtn.addEventListener("click", (e) => {{ e.stopPropagation(); togglePlay(); showControls(true); }});
        playBtn.addEventListener("click", (e) => {{ e.stopPropagation(); togglePlay(); showControls(true); }});
        settingsBtn.addEventListener("click", (e) => {{
          e.stopPropagation();
          cancelHideControls();
          openVideoSettingsSheet(ctrl, "main");
        }});

        soundBtn.addEventListener("click", (e) => {{
          e.stopPropagation();
          showControls(true);
          if (detectedNoAudio) {{
            showToast("В этом видеофайле нет звуковой дорожки");
            return;
          }}
          const nextMuted = !v.muted;
          v.muted = nextMuted;
          if (!nextMuted) {{
            v.defaultMuted = false;
            v.volume = 1.0;
          }}
          setVideoMutedPref(nextMuted);
          syncSoundIcon();
          if (!nextMuted && v.paused) startPlayback(true);
        }});

        let netRetryCount = 0;
        let netRetryTimer = null;
        let loadStartTs = 0;
        v.addEventListener("loadstart", () => {{ loadStartTs = performance.now(); }});
        v.addEventListener("waiting", () => {{
          if (playerState.wantPlay && !v.ended) applyPlayerState("loading");
        }});
        v.addEventListener("canplay", () => {{
          if (loadStartTs > 0) {{
            fpDiag.videoLoadMs = Math.round(performance.now() - loadStartTs);
            loadStartTs = 0;
          }}
          if (playerState.wantPlay && v.paused && !v.ended && ctrl.isCurrentActiveVideo()) {{
            tryNativePlay(false);
          }}
        }});
        const recoverVideoNetwork = () => {{
          // Только при реальной фатальной ошибке сети (не на stalled и не во время перемотки!)
          if (!v.dataset.loadedSrc || seeking || v.seeking || netRetryCount >= 2) return;
          const mediaErr = v.error;
          if (!mediaErr || mediaErr.code !== 2) return;
          netRetryCount += 1;
          fpDiag.reconnects += 1;
          fpDiag.playerErrors += 1;
          fpDiag.lastPlayerError = mediaErr ? `MEDIA_ERR_${{mediaErr.code}}` : "NETWORK";
          const resumeT = Number.isFinite(v.currentTime) ? v.currentTime : 0;
          const wasPlaying = !v.paused && !v.ended;
          if (netRetryTimer) clearTimeout(netRetryTimer);
          netRetryTimer = setTimeout(() => {{
            netRetryTimer = null;
            if (!v.dataset.loadedSrc || seeking) return;
            try {{
              const baseUrl = v.dataset.videoUrl || v.dataset.loadedSrc;
              v.src = baseUrl;
              v.load();
              const onRec = () => {{
                v.removeEventListener("loadedmetadata", onRec);
                try {{ if (resumeT > 0.2 && Number.isFinite(v.duration)) v.currentTime = Math.min(resumeT, v.duration); }} catch (_) {{}}
                if (wasPlaying) v.play().catch(() => {{}});
              }};
              v.addEventListener("loadedmetadata", onRec, {{ once: true }});
            }} catch (_) {{}}
          }}, 1400 * netRetryCount);
        }};
        v.addEventListener("error", () => {{
          if (v.dataset.loadedSrc && v.error) {{
            if (netRetryCount < 2 && v.error.code === 2) {{
              recoverVideoNetwork();
            }} else {{
              playerState.wantPlay = false;
              applyPlayerState("error", "Не удалось загрузить видео. Нажмите Play для повтора.");
            }}
          }}
        }});
        v.addEventListener("playing", () => {{
          netRetryCount = 0;
          if (netRetryTimer) {{ clearTimeout(netRetryTimer); netRetryTimer = null; }}
        }});
        v.addEventListener("durationchange", () => {{
          if (Number.isFinite(v.duration) && v.duration > 0) {{
            timeEl.textContent = `${{formatVideoTime(v.currentTime)}} / ${{formatVideoTime(effDuration())}}`;
          }}
        }});
        v.addEventListener("loadedmetadata", () => {{
          if (Number(v.dataset.slideIdx) === state.currentPhotoIdx) fitAlbumStageToActiveSlide(false);
          v.playbackRate = getVideoSpeedPref();
          const savedPos = state.videoPositions.get(v.dataset.mediaId || "");
          if (savedPos && savedPos > 0.5 && Number.isFinite(v.duration) && savedPos < v.duration - 0.5 && v.currentTime < 0.3) {{
            try {{ v.currentTime = savedPos; }} catch (_) {{}}
          }}
          timeEl.textContent = `${{formatVideoTime(v.currentTime)}} / ${{formatVideoTime(effDuration())}}`;
          if (Number.isFinite(v.duration) && v.duration > 0) updateScrubVisual(v.currentTime / v.duration);
          if (v.audioTracks && typeof v.audioTracks.length === "number" && v.audioTracks.length === 0) {{
            detectedNoAudio = true;
            syncSoundIcon();
          }}
          ctrl.updateSubtitleOverlay();
          if (activeSettingsCtrl === ctrl) renderVideoSettingsSheet();
        }});
        v.addEventListener("timeupdate", () => {{
          if (!seeking && Number.isFinite(v.duration) && v.duration > 0) {{
            updateScrubVisual(v.currentTime / v.duration);
          }}
          timeEl.textContent = `${{formatVideoTime(v.currentTime)}} / ${{formatVideoTime(effDuration())}}`;
          if (v.dataset.mediaId && Number.isFinite(v.currentTime) && v.currentTime > 0.3) {{
            state.videoPositions.set(v.dataset.mediaId, v.currentTime);
          }}
          ctrl.updateSubtitleOverlay();
          if (!checkedNoAudio && !v.muted && v.currentTime > 0.55) {{
            checkedNoAudio = true;
            if (!hasAudioTrack()) {{
              detectedNoAudio = true;
              syncSoundIcon();
              showToast("В этом видео нет звуковой дорожки");
            }}
          }}
        }});
        v.addEventListener("seeked", () => {{
          if (Number.isFinite(v.duration) && v.duration > 0) updateScrubVisual(v.currentTime / v.duration);
          ctrl.updateSubtitleOverlay();
        }});
        v.addEventListener("ratechange", () => ctrl.updateSubtitleOverlay());
        v.addEventListener("play", () => {{
          pauseAllVideos(v);
          syncPlayUI();
          startScrubRaf();
          scheduleHideControls(2800);
          ctrl.updateSubtitleOverlay();
        }});
        v.addEventListener("playing", () => {{
          applyPlayerState("playing");
          startScrubRaf();
          scheduleHideControls(2800);
          ctrl.updateSubtitleOverlay();
        }});
        v.addEventListener("pause", () => {{
          if (!seeking && !playerState.wantPlay) {{
            applyPlayerState("paused");
          }} else if (!seeking) {{
            playerState.wantPlay = false;
            applyPlayerState("paused");
          }}
          stopScrubRaf();
          showControls(false);
          ctrl.updateSubtitleOverlay();
        }});
        v.addEventListener("ended", () => {{
          syncPlayUI();
          stopScrubRaf();
          showControls(false);
        }});
        v.addEventListener("volumechange", syncSoundIcon);

        return wrap;
      }}

      function syncDownloadsInUI(code, count) {{
        if (!code || typeof count !== "number") return;
        document.querySelectorAll(`[data-downloads-code="${{code}}"]`).forEach((el) => {{
          el.textContent = String(count);
        }});
        if (state.currentAlbum && state.currentAlbum.code === code) {{
          state.currentAlbum.downloads_count = count;
          const dEl = $("albumDownloads");
          if (dEl) dEl.innerHTML = `${{iconSvg("download", "ic ic-sm")}}${{count}}`;
        }}
        [state.feed, state.mine, state.saved].forEach((arr) => {{
          (arr || []).forEach((it) => {{ if (it.code === code) it.downloads_count = count; }});
        }});
      }}
      function syncSharesInUI(code, count) {{
        if (!code || typeof count !== "number") return;
        document.querySelectorAll(`[data-shares-code="${{code}}"]`).forEach((el) => {{
          el.textContent = String(count);
        }});
        if (state.currentAlbum && state.currentAlbum.code === code) {{
          state.currentAlbum.shares_count = count;
          const sEl = $("albumShares");
          if (sEl) sEl.innerHTML = `${{iconSvg("share", "ic ic-sm")}}${{count}}`;
        }}
        [state.feed, state.mine, state.saved].forEach((arr) => {{
          (arr || []).forEach((it) => {{ if (it.code === code) it.shares_count = count; }});
        }});
      }}

      function buildDirectLink(albumCode, photoIdx = -1) {{
        const hasPhoto = Number.isInteger(photoIdx) && photoIdx > 0;
        const param = hasPhoto ? `${{albumCode}}_p${{photoIdx}}` : albumCode;
        if (BOT_USERNAME) {{
          const appPath = MINIAPP_SHORT_NAME ? `/${{encodeURIComponent(MINIAPP_SHORT_NAME)}}` : "";
          return `https://t.me/${{BOT_USERNAME}}${{appPath}}?startapp=${{encodeURIComponent(param)}}`;
        }}
        return hasPhoto
          ? `${{window.location.origin}}/a/${{encodeURIComponent(albumCode)}}?photo=${{photoIdx}}`
          : `${{window.location.origin}}/a/${{encodeURIComponent(albumCode)}}`;
      }}

      async function shareDirectLink(albumCode, photoIdx, title) {{
        const link = buildDirectLink(albumCode, photoIdx);
        const tgApp = getTelegramWebApp();
        let shared = false;
        if (navigator.share) {{
          try {{
            await navigator.share({{ title: title || "FrankPhoto", url: link }});
            shared = true;
          }} catch (err) {{
            if (err && err.name === "AbortError") return;
          }}
        }}
        if (!shared && navigator.clipboard && navigator.clipboard.writeText) {{
          try {{
            await navigator.clipboard.writeText(link);
            showToast("Ссылка скопирована!");
            shared = true;
          }} catch (_) {{}}
        }}
        if (!shared && tgApp && typeof tgApp.openTelegramLink === "function") {{
          tgApp.openTelegramLink(`https://t.me/share/url?url=${{encodeURIComponent(link)}}`);
          shared = true;
        }}
        if (!shared) {{
          showToast(link);
          shared = true;
        }}
        if (shared) {{
          try {{
            const res = await apiFetch(`/api/albums/${{encodeURIComponent(albumCode)}}/share`, {{
              method: "POST",
              headers: {{ "X-Viewer-Key": getViewerKey() }},
            }});
            if (res && typeof res.shares_count === "number") {{
              syncSharesInUI(albumCode, res.shares_count);
            }}
            refreshMyCollections();
          }} catch (_) {{}}
        }}
      }}

      function sendSignal(signal, payload = {{}}) {{
        if (!state.user || !signal) return;
        apiFetch("/api/signals", {{
          method: "POST",
          headers: {{ "Content-Type": "application/json" }},
          body: JSON.stringify({{ signal, ...payload }}),
        }}).catch(() => {{}});
      }}

      function renderTagsBar(tags, isRelated) {{
        const bar = $("popularTagsBar");
        bar.innerHTML = "";
        const banner = $("activeTagBanner");
        if (state.activeTag) {{
          banner.classList.add("open");
          $("activeTagLabel").textContent = `#${{state.activeTag}}${{isRelated && tags.length ? " · Похожие:" : ""}}`;
        }} else {{
          banner.classList.remove("open");
        }}
        (tags || []).forEach((item) => {{
          const t = typeof item === "string" ? item : item.tag;
          if (!t) return;
          const b = document.createElement("button");
          b.type = "button";
          b.className = `tag-pill ${{state.activeTag === t ? "active" : ""}}`;
          b.textContent = `#${{t}}`;
          b.addEventListener("click", () => selectHashtag(t));
          bar.appendChild(b);
        }});
      }}

      async function loadHashtagsBar() {{
        try {{
          const url = state.activeTag
            ? `/api/hashtags?tag=${{encodeURIComponent(state.activeTag)}}`
            : "/api/hashtags";
          const info = await apiFetch(url);
          if (state.activeTag && info.related && info.related.length) {{
            renderTagsBar(info.related, true);
          }} else {{
            renderTagsBar(info.popular || [], false);
          }}
        }} catch (_) {{}}
      }}

      async function selectHashtag(tag) {{
        const clean = String(tag || "").replace(/^#/, "").trim().toLowerCase();
        state.activeTag = state.activeTag === clean ? "" : clean;
        if (state.activeTag) {{
          sendSignal("tag_click", {{ tag: state.activeTag }});
          state.lastViewSource = "search";
        }}
        switchView("feed", "Лента");
        await refreshLists(false);
      }}

      async function loadAuthorAnalytics() {{
        const card = $("authorAnalyticsCard");
        if (!state.user) {{
          card.style.display = "none";
          return;
        }}
        try {{
          const res = await apiFetch("/api/my-analytics");
          const a = res.analytics;
          if (!a) return;
          card.style.display = "block";
          $("analyticsSummaryGrid").innerHTML = `
            <div class="stat-tile"><div class="stat-tile-val">${{a.total_views || 0}}</div><div class="stat-tile-lbl">Просмотры</div></div>
            <div class="stat-tile"><div class="stat-tile-val">${{a.total_likes || 0}}</div><div class="stat-tile-lbl">Лайки</div></div>
            <div class="stat-tile"><div class="stat-tile-val">${{a.total_saves || 0}}</div><div class="stat-tile-lbl">Сохранения</div></div>
            <div class="stat-tile"><div class="stat-tile-val">${{a.total_clicks || 0}}</div><div class="stat-tile-lbl">Переходы</div></div>
            <div class="stat-tile"><div class="stat-tile-val">${{a.total_downloads || 0}}</div><div class="stat-tile-lbl">Скачивания</div></div>
            <div class="stat-tile"><div class="stat-tile-val">${{a.total_shares || 0}}</div><div class="stat-tile-lbl">Репосты</div></div>
            <div class="stat-tile"><div class="stat-tile-val">${{a.followers_count || 0}}</div><div class="stat-tile-lbl">Подписчики</div></div>
          `;
          const src = a.view_sources || {{}};
          $("analyticsSourcesBox").textContent =
            `Источники просмотров: рекомендации — ${{src.recommendations || 0}}, поиск/теги — ${{src.search || 0}}, профиль — ${{src.profile || 0}}, прямая ссылка — ${{src.direct || 0}}, лента — ${{src.feed || 0}}`;
          const tBox = $("analyticsTopTags");
          tBox.innerHTML = "";
          (a.top_hashtags || []).forEach((it) => {{
            const b = document.createElement("button");
            b.type = "button";
            b.className = "tag-pill";
            b.textContent = `#${{it.tag}}`;
            b.addEventListener("click", () => selectHashtag(it.tag));
            tBox.appendChild(b);
          }});
        }} catch (_) {{}}
      }}

      async function openAuthorProfile(authorId) {{
        if (!authorId) return;
        state.currentAuthorId = authorId;
        state.lastViewSource = "profile";
        if (state.currentView !== "author") state.previousTab = state.currentView || "feed";
        switchView("author", "Автор");
        try {{
          await loadAuthorProfilePage(authorId, false, false);
        }} catch (err) {{
          showToast(err.message);
        }}
      }}

      async function loadSimilarPosts(code) {{
        const openSeq = _albumOpenSeq;
        const sec = $("similarSection");
        const grid = $("similarGrid");
        sec.style.display = "none";
        grid.innerHTML = "";
        try {{
          const res = await apiFetch(`/api/albums/${{encodeURIComponent(code)}}/similar`);
          if (state.currentView !== "album" || state.currentAlbumCode !== code) return;
          if (openSeq !== _albumOpenSeq) return;
          const items = res.items || [];
          if (items.length) {{
            sec.style.display = "block";
            renderCards(grid, document.createElement("div"), items, false);
            if (_albumTopPinActive && state.currentView === "album") {{
              resetAllScrollContainersToTop();
              requestAnimationFrame(() => {{
                if (_albumTopPinActive && state.currentView === "album") resetAllScrollContainersToTop();
              }});
            }}
          }}
        }} catch (_) {{}}
      }}

      async function refreshLists(append = false) {{
        if (state.feedAbort) {{
          try {{ state.feedAbort.abort(); }} catch (_) {{}}
        }}
        const ctrl = new AbortController();
        state.feedAbort = ctrl;
        const offset = append ? state.feedOffset : 0;
        const params = new URLSearchParams({{
          tab: state.feedTab || "for_you",
          window: state.trendWindow || "24h",
          offset: String(offset),
          limit: "20",
        }});
        if (state.activeTag) params.set("tag", state.activeTag);
        if (state.searchQuery.trim()) params.set("q", state.searchQuery.trim());

        let feedData;
        try {{
          feedData = await apiFetch(`/api/feed?${{params.toString()}}`, {{ signal: ctrl.signal, cache: "no-store" }});
        }} catch (err) {{
          if (err && err.name === "AbortError") return;
          throw err;
        }}
        const incoming = feedData.items || [];
        state.feed = append ? state.feed.concat(incoming) : incoming;
        state.feedOffset = feedData.next_offset || state.feed.length;
        state.feedHasMore = Boolean(feedData.has_more);
        if (!append) state.albumCache.clear();
        $("loadMoreFeedBtn").style.display = state.feedHasMore ? "inline-flex" : "none";
        $("feedEmptyText").textContent = state.feedTab === "following"
          ? "Вы пока ни на кого не подписаны или у авторов нет публикаций."
          : (state.activeTag ? `По хештегу #${{state.activeTag}} публикаций не найдено.` : "Пока нет публикаций. Нажмите «Загрузить», чтобы добавить первую.");
        renderCards($("feedGrid"), $("feedEmpty"), append ? incoming : state.feed, false, {{ append }});
        if (!append) loadHashtagsBar();
        if (state.user) {{
          try {{
            const myData = await apiFetch("/api/my-albums");
            state.mine = myData.mine || [];
            state.saved = myData.saved || [];
            state.liked = myData.liked || [];
            state.reposted = myData.reposted || [];
            state.totalReceivedLikes = Number(myData.total_received_likes) || 0;
          }} catch (_) {{
            state.mine = state.feed.filter((x) => x.owner_id === state.user.id);
            state.saved = [];
            state.liked = [];
            state.reposted = [];
            state.totalReceivedLikes = 0;
          }}
          updateProfileLikesStats();
        }} else {{
          state.mine = [];
          state.saved = [];
          state.liked = [];
          state.reposted = [];
          state.totalReceivedLikes = 0;
          updateProfileLikesStats();
        }}
        renderMineView();
      }}

      function syncUrlForAlbum(code, photoIdx) {{
        try {{
          if (code) {{
            const suffix = Number.isInteger(photoIdx) && photoIdx > 0 ? `?photo=${{photoIdx}}` : "";
            window.history.replaceState(null, "", `/a/${{encodeURIComponent(code)}}${{suffix}}`);
          }} else {{
            window.history.replaceState(null, "", "/app");
          }}
        }} catch (_) {{}}
      }}

      async function openAlbum(code, photoIdx = 0) {{
        const openSeq = ++_albumOpenSeq;
        if (state.currentView !== "album") state.previousTab = state.currentView || "feed";
        pauseAllVideos();
        releaseAlbumVideos();
        $("albumErrorBox").style.display = "none";
        $("similarSection").style.display = "none";
        $("similarGrid").innerHTML = "";
        let data = state.albumCache.get(code);
        if (!data) {{
          $("albumContentWrap").style.display = "none";
          $("albumLoading").style.display = "flex";
          switchView("album", "Загрузка…");
          try {{
            data = await apiFetch(`/api/album/${{encodeURIComponent(code)}}`);
            state.albumCache.set(code, data);
          }} catch (err) {{
            if (openSeq !== _albumOpenSeq || state.currentView !== "album") return;
            $("albumLoading").style.display = "none";
            $("albumContentWrap").style.display = "none";
            $("albumErrorText").textContent = (err && err.message) || "Публикация не найдена или была удалена.";
            $("albumErrorBox").style.display = "flex";
            $("headerTitle").textContent = "Не найдено";
            return;
          }}
        }}
        if (openSeq !== _albumOpenSeq) return;
        $("albumLoading").style.display = "none";
        $("albumContentWrap").style.display = "block";
        state.currentAlbum = data;
        state.currentAlbumCode = data.code || code;
        const initVis = (data.photos || []).filter((p) => p.media_type !== "audio");
        const maxIdx = Math.max(0, initVis.length - 1);
        state.currentPhotoIdx = Math.max(0, Math.min(Number(photoIdx) || 0, maxIdx));
        state.currentMediaId = initVis[state.currentPhotoIdx] ? getMediaStableId(initVis[state.currentPhotoIdx], state.currentPhotoIdx) : "";
        state.replyToId = "";
        $("replyBanner").classList.remove("open");
        syncUrlForAlbum(code, state.currentPhotoIdx);
        switchView("album", data.title || "Альбом");
        renderAlbumPage();
        // Повторно фиксируем верх после отрисовки контента (до первого жеста пользователя).
        pinAlbumScrollTop(950);
        scheduleViewCount(code);
        sendSignal("open_album", {{ album_code: code }});
        loadSimilarPosts(code);
        // В вертикальной ориентации открываем обычный режим альбома (только стрелки, без свайпов).
        // Если телефон уже повёрнут горизонтально на видео — автоматически включаем полноэкранный режим.
        state.autoLandscapeFs = false;
        state.manualLightbox = false;
        state._stageSwipeHintSeen = false;
        state._lightboxSwipeHintSeen = false;
        const stageHint = $("stageSwipeHint");
        if (stageHint) stageHint.classList.toggle("is-visible", (data.photos || []).filter((m) => m.media_type !== "audio").length > 1);
        requestAnimationFrame(() => {{
          if (openSeq !== _albumOpenSeq || state.currentView !== "album") return;
          syncStageSlidesInstant(state.currentPhotoIdx);
          fitAlbumStageToActiveSlide(true);
          handleOrientationChange();
          FrankPhotoPrefetch.prefetchAlbumAround(data, state.currentPhotoIdx);
        }});
      }}


      function resetAllPhotoZooms() {{
        state.isPhotoZoomed = false;
        const lt = $("lightboxTrack");
        if (lt) lt.classList.remove("is-photo-zoomed");
        document.querySelectorAll("img.fp-zoomable").forEach((el) => {{
          if (typeof el._fpResetZoom === "function") el._fpResetZoom(false);
          else {{
            el.classList.remove("fp-zoomed", "is-zoomed", "is-zoom-anim");
            el.style.transform = "";
          }}
        }});
      }}

      function attachPhotoZoom(imgEl, slideEl, opts = {{}}) {{
        if (!imgEl || !slideEl) return;
        const isLightbox = Boolean(opts && opts.isLightbox);
        const onSingleTap = (opts && typeof opts.onSingleTap === "function") ? opts.onSingleTap : null;
        imgEl.classList.add("fp-zoomable");

        let scale = 1;
        let tx = 0;
        let ty = 0;
        let lastTapTs = 0;
        let singleTapTimer = null;
        let dragging = false;
        let dragStartX = 0;
        let dragStartY = 0;
        let dragOrigTx = 0;
        let dragOrigTy = 0;
        let pinching = false;
        let pinchStartDist = 0;
        let pinchStartScale = 1;
        let pinchMoved = false;

        const clampPan = (nx, ny, sc) => {{
          if (sc <= 1.01) return {{ x: 0, y: 0 }};
          const sr = slideEl.getBoundingClientRect();
          const baseW = imgEl.offsetWidth || sr.width || 300;
          const baseH = imgEl.offsetHeight || sr.height || 300;
          const maxX = Math.max(0, (baseW * sc - sr.width) / 2);
          const maxY = Math.max(0, (baseH * sc - sr.height) / 2);
          return {{
            x: Math.max(-maxX, Math.min(maxX, nx)),
            y: Math.max(-maxY, Math.min(maxY, ny)),
          }};
        }};

        const applyTransform = (animate = false) => {{
          const zoomed = scale > 1.02;
          if (!zoomed) {{ scale = 1; tx = 0; ty = 0; }}
          const clamped = clampPan(tx, ty, scale);
          tx = clamped.x;
          ty = clamped.y;
          imgEl.classList.toggle("is-zoom-anim", Boolean(animate));
          imgEl.classList.toggle("is-zoomed", zoomed);
          imgEl.classList.toggle("fp-zoomed", zoomed);
          imgEl.style.transform = zoomed
            ? `translate3d(${{tx.toFixed(1)}}px, ${{ty.toFixed(1)}}px, 0) scale(${{scale.toFixed(3)}})`
            : "";
          state.isPhotoZoomed = zoomed;
          if (isLightbox) {{
            const lt = $("lightboxTrack");
            if (lt) lt.classList.toggle("is-photo-zoomed", zoomed);
          }}
        }};

        imgEl._fpResetZoom = (animate = false) => {{
          scale = 1; tx = 0; ty = 0;
          applyTransform(animate);
        }};
        imgEl._fpGetScale = () => scale;

        const toggleDoubleTapZoom = (clientX, clientY) => {{
          if (scale > 1.05) {{
            scale = 1; tx = 0; ty = 0;
            applyTransform(true);
            return;
          }}
          const sr = slideEl.getBoundingClientRect();
          const targetScale = 2.5;
          const cx = sr.left + sr.width / 2;
          const cy = sr.top + sr.height / 2;
          scale = targetScale;
          tx = (cx - clientX) * (targetScale - 1);
          ty = (cy - clientY) * (targetScale - 1);
          applyTransform(true);
        }};

        slideEl.addEventListener("touchstart", (e) => {{
          if (!e.touches) return;
          if (e.touches.length === 2) {{
            pinching = true;
            dragging = false;
            pinchMoved = true;
            if (singleTapTimer) {{ clearTimeout(singleTapTimer); singleTapTimer = null; }}
            pinchStartDist = Math.hypot(
              e.touches[0].clientX - e.touches[1].clientX,
              e.touches[0].clientY - e.touches[1].clientY
            ) || 1;
            pinchStartScale = scale;
            imgEl.classList.remove("is-zoom-anim");
            if (isLightbox) {{
              const lt = $("lightboxTrack");
              if (lt) lt.classList.add("is-photo-zoomed");
            }}
          }} else if (e.touches.length === 1 && scale > 1.02) {{
            dragging = true;
            dragStartX = e.touches[0].clientX;
            dragStartY = e.touches[0].clientY;
            dragOrigTx = tx;
            dragOrigTy = ty;
            imgEl.classList.remove("is-zoom-anim");
          }}
        }}, {{ passive: true }});

        slideEl.addEventListener("touchmove", (e) => {{
          if (!e.touches) return;
          if (pinching && e.touches.length === 2) {{
            if (e.cancelable) e.preventDefault();
            e.stopPropagation();
            const d = Math.hypot(
              e.touches[0].clientX - e.touches[1].clientX,
              e.touches[0].clientY - e.touches[1].clientY
            );
            scale = Math.max(1, Math.min(4.5, pinchStartScale * (d / pinchStartDist)));
            applyTransform(false);
          }} else if (dragging && e.touches.length === 1 && scale > 1.02) {{
            if (e.cancelable) e.preventDefault();
            e.stopPropagation();
            tx = dragOrigTx + (e.touches[0].clientX - dragStartX);
            ty = dragOrigTy + (e.touches[0].clientY - dragStartY);
            applyTransform(false);
          }}
        }}, {{ passive: false }});

        slideEl.addEventListener("touchend", (e) => {{
          if (pinching && (!e.touches || e.touches.length < 2)) {{
            pinching = false;
            if (scale <= 1.05) {{ scale = 1; tx = 0; ty = 0; applyTransform(true); }}
            else applyTransform(false);
            setTimeout(() => {{ pinchMoved = false; }}, 120);
          }}
          if (!e.touches || e.touches.length === 0) dragging = false;
        }}, {{ passive: true }});

        imgEl.addEventListener("pointerdown", (e) => {{
          if (e.pointerType === "touch" || scale <= 1.02) return;
          dragging = true;
          dragStartX = e.clientX;
          dragStartY = e.clientY;
          dragOrigTx = tx;
          dragOrigTy = ty;
          imgEl.classList.remove("is-zoom-anim");
          try {{ imgEl.setPointerCapture(e.pointerId); }} catch (_) {{}}
        }});
        imgEl.addEventListener("pointermove", (e) => {{
          if (!dragging || e.pointerType === "touch" || scale <= 1.02) return;
          tx = dragOrigTx + (e.clientX - dragStartX);
          ty = dragOrigTy + (e.clientY - dragStartY);
          applyTransform(false);
        }});
        imgEl.addEventListener("pointerup", () => {{ dragging = false; }});
        imgEl.addEventListener("pointercancel", () => {{ dragging = false; }});

        imgEl.addEventListener("click", (ev) => {{
          if (state.isSwipingPost || pinchMoved) return;
          ev.stopPropagation();
          const nowTs = Date.now();
          if (nowTs - lastTapTs < 270) {{
            if (singleTapTimer) {{ clearTimeout(singleTapTimer); singleTapTimer = null; }}
            lastTapTs = 0;
            toggleDoubleTapZoom(ev.clientX, ev.clientY);
            return;
          }}
          lastTapTs = nowTs;
          if (scale > 1.02 || !onSingleTap) return;
          const cx = ev.clientX;
          const rect = imgEl.getBoundingClientRect();
          const relX = rect.width > 0 ? ((cx - rect.left) / rect.width) : 0.65;
          singleTapTimer = setTimeout(() => {{
            singleTapTimer = null;
            if (scale <= 1.02) onSingleTap(relX);
          }}, 210);
        }});
      }}

      function renderAlbumPage() {{
        const album = state.currentAlbum;
        if (!album || !album.photos.length) return;
        const isOwner = Boolean(state.user && album.owner_id === state.user.id);
        const allMedia = album.photos || [];
        const visuals = allMedia.filter((m) => m.media_type !== "audio");
        const audios = allMedia.filter((m) => m.media_type === "audio");
        const canDownload = album.allow_download !== false;

        $("saveAlbumBtn").classList.toggle("primary", Boolean(album.is_saved));
        $("saveAlbumText").textContent = album.is_saved
          ? `Сохранено (${{album.saves_count || 0}})`
          : `Сохранить (${{album.saves_count || 0}})`;

        const stageEl = $("albumStage");
        const stageTrack = $("stageTrack");
        const lbTrack = $("lightboxTrack");
        const dotsBar = $("stageDots");

        function updateActiveSlideUI(idx) {{
          if (!visuals.length) return;
          state.currentPhotoIdx = Math.max(0, Math.min(idx, visuals.length - 1));
          const cur = visuals[state.currentPhotoIdx];
          state.currentMediaId = cur ? getMediaStableId(cur, state.currentPhotoIdx) : "";
          $("openOriginalBtn").href = canDownload ? (cur.original_url || cur.url) : "#";
          dotsBar.querySelectorAll(".dot").forEach((d, i) => d.classList.toggle("active", i === state.currentPhotoIdx));
          $("albumThumbs").querySelectorAll(".thumb-btn").forEach((b, i) => b.classList.toggle("active", i === state.currentPhotoIdx));
          stageTrack.querySelectorAll("video").forEach((v) => {{
            if (Number(v.dataset.slideIdx) !== state.currentPhotoIdx) v.pause();
          }});
          lbTrack.querySelectorAll("video").forEach((v) => {{
            if (Number(v.dataset.slideIdx) !== state.currentPhotoIdx) v.pause();
          }});
        }}

        if (visuals.length > 0) {{
          stageEl.style.display = "block";
          if (state.currentPhotoIdx >= visuals.length) state.currentPhotoIdx = visuals.length - 1;
          const trackKey = `${{album.code}}:${{visuals.length}}:${{canDownload}}`;
          if (stageTrack.dataset.key !== trackKey) {{
            stageTrack.dataset.key = trackKey;
            stageTrack.innerHTML = "";
            lbTrack.innerHTML = "";
            dotsBar.innerHTML = "";

            visuals.forEach((item, idx) => {{
              const slide = document.createElement("div");
              slide.className = "carousel-slide";
              slide.dataset.slideIdx = String(idx);
              if (idx === state.currentPhotoIdx) slide.classList.add("is-active");
              if (item.media_type === "video") {{
                slide.appendChild(buildCustomVideoPlayer(item, idx, canDownload, album.code));
              }} else {{
                const im = document.createElement("img");
                im.decoding = "async";
                im.addEventListener("load", () => {{
                  const oldErr = slide.querySelector(".fp-img-retry-box");
                  if (oldErr) oldErr.remove();
                  if (Number(idx) === state.currentPhotoIdx) fitAlbumStageToActiveSlide(true);
                }});
                im.alt = `Фото ${{idx + 1}}`;
                // В основном слайде показываем исходное качество фото; миниатюры оставляем только для ленты превью.
                FrankPhotoPrefetch.attachImage(im, item.original_url || item.url, idx === state.currentPhotoIdx ? 0 : 1, {{
                  maxRetries: 2,
                  onPermanentError: (_el, retryFn) => {{
                    if (slide.querySelector(".fp-img-retry-box")) return;
                    const box = document.createElement("div");
                    box.className = "fp-img-retry-box";
                    box.innerHTML = `<span>Не удалось загрузить фото #${{idx + 1}}</span><button type="button" class="mini-btn">Повторить</button>`;
                    const btnR = box.querySelector("button");
                    if (btnR) {{
                      btnR.addEventListener("click", (ev) => {{
                        ev.stopPropagation();
                        box.remove();
                        retryFn();
                      }});
                    }}
                    slide.appendChild(box);
                  }},
                }});
                im.draggable = canDownload;
                attachPhotoZoom(im, slide, {{
                  isLightbox: false,
                  onSingleTap: visuals.length > 1 ? ((relX) => {{
                    if (relX < 0.34) prevPhoto({{ axis: "x" }});
                    else nextPhoto({{ axis: "x" }});
                  }}) : null,
                }});
                if (!canDownload) im.classList.add("protected-img");
                
                slide.appendChild(im);
                if (!canDownload) {{
                  const sh = document.createElement("div");
                  sh.className = "stage-shield active";
                  
                  sh.addEventListener("contextmenu", (e) => {{ e.preventDefault(); showToast("Автор запретил скачивание фото"); }});
                  slide.appendChild(sh);
                }}
              }}
              stageTrack.appendChild(slide);

              // Слайд для полноэкранного режима (для видео используется единый живой плеер без перезапуска)
              const lbSlide = document.createElement("div");
              lbSlide.className = "carousel-slide";
              lbSlide.dataset.slideIdx = String(idx);
              if (item.media_type === "video") {{
                lbSlide.dataset.videoSlot = "1";
              }} else {{
                const lim = document.createElement("img");
                lim.decoding = "async";
                lim.addEventListener("load", () => {{
                  const oldErr = lbSlide.querySelector(".fp-img-retry-box");
                  if (oldErr) oldErr.remove();
                }});
                lim.alt = `Фото ${{idx + 1}}`;
                // Оригинал для полноэкранного режима не загружаем заранее:
                // скрытый lightbox иначе скачивает каждую фотографию второй раз.
                lim.dataset.fpDeferredUrl = item.original_url || item.url;
                lim.draggable = canDownload;
                if (!canDownload) lim.classList.add("protected-img");
                lbSlide.appendChild(lim);
                attachPhotoZoom(lim, lbSlide, {{ isLightbox: true }});
                if (!canDownload) {{
                  const lsh = document.createElement("div");
                  lsh.className = "stage-shield active";
                  lsh.style.cursor = "default";
                  lsh.addEventListener("contextmenu", (e) => {{ e.preventDefault(); showToast("Автор запретил скачивание фото"); }});
                  lbSlide.appendChild(lsh);
                }}
              }}
              lbTrack.appendChild(lbSlide);

              if (visuals.length > 1) {{
                const dot = document.createElement("span");
                dot.className = `dot ${{idx === state.currentPhotoIdx ? "active" : ""}}`;
                dot.addEventListener("click", () => scrollToSlide(idx));
                dotsBar.appendChild(dot);
              }}
            }});
          }}

          dotsBar.style.display = visuals.length > 1 ? "flex" : "none";
          $("openOriginalBtn").style.display = canDownload ? "inline-flex" : "none";
          $("noDownloadBadge").style.display = canDownload ? "none" : "inline-flex";
          $("stagePrev").style.display = "none";
          $("stageNext").style.display = "none";
          $("lightboxPrev").style.display = "none";
          $("lightboxNext").style.display = "none";

          updateActiveSlideUI(state.currentPhotoIdx);
          virtualizeAlbumVideos(state.currentPhotoIdx);
          requestAnimationFrame(() => {{
            if (lbTrack.clientHeight) lbTrack.scrollTop = state.currentPhotoIdx * lbTrack.clientHeight;
          }});
        }} else {{
          stageEl.style.display = "none";
          dotsBar.style.display = "none";
          $("openOriginalBtn").style.display = "none";
          $("noDownloadBadge").style.display = canDownload ? "none" : "inline-flex";
        }}

        // Плейлист аудио/музыки
        const audioList = $("albumAudioList");
        audioList.innerHTML = "";
        audios.forEach((a, i) => {{
          const card = document.createElement("div");
          card.className = "audio-card";
          const titleText = a.filename || `Аудиозапись #${{i + 1}}`;
          card.innerHTML = `
            <div class="audio-card-head">${{iconSvg("music", "ic")}}<span></span></div>
            <audio controls preload="metadata" ${{canDownload ? "" : 'controlsList="nodownload"'}} src="${{a.url}}"></audio>
          `;
          card.querySelector(".audio-card-head span").textContent = titleText;
          if (!canDownload) {{
            card.querySelector("audio").addEventListener("contextmenu", (e) => e.preventDefault());
          }}
          audioList.appendChild(card);
        }});
        const photos = visuals;

        if (album.game) {{
          $("albumGameBadge").style.display = "inline-flex";
          $("albumGameBadge").innerHTML = `${{iconSvg("gamepad", "ic ic-sm")}}${{escapeHtml(album.game)}}`;
        }} else {{
          $("albumGameBadge").style.display = "none";
        }}
        $("albumTitle").textContent = album.title || (photos.length > 1 ? "Альбом" : "Фотография");
        if (album.description) {{
          $("albumDesc").style.display = "block";
          setRichText($("albumDesc"), album.description);
        }} else {{
          $("albumDesc").style.display = "none";
        }}
        const tagsBar = $("albumTagsBar");
        tagsBar.innerHTML = "";
        (album.hashtags || []).forEach((t) => {{
          const pill = document.createElement("button");
          pill.type = "button";
          pill.className = "tag-pill";
          pill.textContent = `#${{t}}`;
          pill.addEventListener("click", () => selectHashtag(t));
          tagsBar.appendChild(pill);
        }});
        $("albumAuthor").textContent = `Автор: ${{album.author_name || "Пользователь"}}`;
        $("hideAlbumBtn").style.display = (state.user && !isOwner) ? "inline-flex" : "none";
        $("reportAlbumBtn").style.display = (state.user && !isOwner) ? "inline-flex" : "none";
        $("albumViews").innerHTML = `${{iconSvg("eye", "ic ic-sm")}}${{album.views_count || 0}}`;
        $("albumDownloads").innerHTML = `${{iconSvg("download", "ic ic-sm")}}${{album.downloads_count || 0}}`;
        $("albumShares").innerHTML = `${{iconSvg("share", "ic ic-sm")}}${{album.shares_count || 0}}`;
        $("albumDate").textContent = album.created_at ? album.created_at.slice(0, 10) : "";

        $("editAlbumBtn").style.display = isOwner ? "inline-flex" : "none";

        // Миниатюры + удаление фото через крестик ×
        const thumbs = $("albumThumbs");
        thumbs.innerHTML = "";
        photos.forEach((p, idx) => {{
          const wrap = document.createElement("div");
          wrap.className = "thumb-wrap";

          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = `thumb-btn ${{idx === state.currentPhotoIdx ? "active" : ""}}`;
          btn.innerHTML = p.media_type === "video"
            ? (p.thumb_url
                ? `<img src="${{p.thumb_url}}" alt="" /><span class="thumb-play-dot">${{iconSvg("play", "ic ic-xs")}}</span>`
                : `<video class="thumb-video-preview" src="${{p.url}}#t=0.1" muted playsinline preload="metadata"></video><span class="thumb-play-dot">${{iconSvg("play", "ic ic-xs")}}</span>`)
            : `<img src="${{p.url}}" alt="" />`;
          const tImg = btn.querySelector("img");
          if (tImg) {{
            const thumbOrig = tImg.getAttribute("src") || "";
            if (thumbOrig) {{
              FrankPhotoPrefetch.attachImage(tImg, thumbOrig, 1, {{ maxRetries: 2 }});
            }}
          }}
          const tVid = btn.querySelector("video.thumb-video-preview");
          if (tVid) {{
            tVid.addEventListener("loadeddata", () => {{
              try {{ if (tVid.currentTime < 0.05) tVid.currentTime = Math.min(0.15, tVid.duration || 0.15); }} catch (_) {{}}
            }}, {{ once: true }});
          }}
          btn.addEventListener("click", () => scrollToSlide(idx));
          wrap.appendChild(btn);



          thumbs.appendChild(wrap);
        }});

        // Реакции (единый стиль SVG)
        const rBar = $("reactionsBar");
        rBar.innerHTML = "";
        const counts = album.reaction_counts || {{}};
        const myReact = album.my_reaction || "";
        REACTION_MAP.forEach((r) => {{
          const pill = document.createElement("button");
          pill.type = "button";
          pill.className = `react-pill ${{myReact === r.key ? "active" : ""}}`;
          pill.setAttribute("aria-label", r.label);
          pill.innerHTML = `${{iconSvg(r.icon, "ic ic-sm")}}<span>${{counts[r.key] || 0}}</span>`;
          pill.addEventListener("click", async () => {{
            if (pill.dataset.pending === "1") return;
            pill.dataset.pending = "1";
            pill.disabled = true;
            const prevCounts = {{ ...(state.currentAlbum.reaction_counts || {{}}) }};
            const prevReaction = state.currentAlbum.my_reaction || "";
            const nextReaction = prevReaction === r.key ? "" : r.key;
            const nextCounts = {{ "👍": Number(prevCounts["👍"] || 0), "👎": Number(prevCounts["👎"] || 0) }};
            if (prevReaction) nextCounts[prevReaction] = Math.max(0, nextCounts[prevReaction] - 1);
            if (nextReaction) nextCounts[nextReaction] += 1;
            const paintReaction = (counts, mine) => {{
              state.currentAlbum.reaction_counts = counts;
              state.currentAlbum.my_reaction = mine;
              rBar.querySelectorAll(".react-pill").forEach((el, idx) => {{
                const item = REACTION_MAP[idx];
                el.classList.toggle("active", mine === item.key);
                const value = el.querySelector("span");
                if (value) value.textContent = String(counts[item.key] || 0);
              }});
              const likes = Math.max(0, Number(counts["👍"]) || 0);
              const mineEntry = state.mine.find((x) => x.code === album.code);
              if (mineEntry) mineEntry.likes_count = likes;
              const feedEntry = state.feed.find((x) => x.code === album.code);
              if (feedEntry) feedEntry.likes_count = likes;
              updateProfileLikesStats();
            }};
            paintReaction(nextCounts, nextReaction);
            try {{
              const updated = await apiFetch(`/api/albums/${{encodeURIComponent(album.code)}}/react`, {{
                method: "POST",
                headers: {{ "Content-Type": "application/json" }},
                body: JSON.stringify({{ emoji: r.key }}),
              }});
              paintReaction(updated.reaction_counts || nextCounts, updated.my_reaction || "");
            }} catch (err) {{
              paintReaction(prevCounts, prevReaction);
              showToast(err.message);
            }} finally {{
              pill.dataset.pending = "0";
              pill.disabled = false;
            }}
          }});
          rBar.appendChild(pill);
        }});

        // Комментарии
        const comments = album.comments || [];
        $("commentsHeading").innerHTML = `${{iconSvg("comment")}} Комментарии (${{comments.length}})`;
        const cList = $("commentsList");
        cList.innerHTML = "";
        if (!comments.length) {{
          cList.innerHTML = `<div style="font-size:13px;color:var(--muted);padding:6px 0;">Пока нет комментариев.</div>`;
        }} else {{
          comments.forEach((c) => {{
            const row = document.createElement("div");
            row.className = "comment-item";
            const avWrap = document.createElement("div");
            avWrap.className = "fp-av-wrap comment-author-link";
            const av = document.createElement("div");
            av.className = "avatar";
            avWrap.appendChild(av);
            setAvatar(av, c.author_name, c.author_photo_url);
            if (c.user_id) {{
              avWrap.addEventListener("click", () => openAuthorProfile(c.user_id));
            }}

            const body = document.createElement("div");
            body.className = "comment-body";
            body.innerHTML = `
              <div class="comment-meta">
                <span class="comment-author"></span>
                <span style="color:var(--muted);font-size:11px;">${{(c.created_at || "").slice(0, 10)}}</span>
              </div>
              ${{c.reply_to_author ? `<div class="comment-reply-quote">Ответ для ${{c.reply_to_author}}</div>` : ""}}
              <div class="comment-text"></div>
              <div class="comment-actions"></div>
            `;
            const authorLink = body.querySelector(".comment-author");
            authorLink.classList.add("comment-author-link");
            authorLink.textContent = c.author_name;
            if (c.user_id) {{
              authorLink.addEventListener("click", () => openAuthorProfile(c.user_id));
            }}
            setRichText(body.querySelector(".comment-text"), c.text);
            (c.attachments || []).forEach((att) => {{
              const media = document.createElement(att.media_type === "video" ? "video" : att.media_type === "audio" ? "audio" : "img");
              media.src = att.url;
              media.className = "comment-media-attachment";
              if (att.media_type === "video" || att.media_type === "audio") {{
                media.controls = true;
                media.preload = "metadata";
                if (att.media_type === "video") media.playsInline = true;
              }} else {{
                media.alt = att.filename || "Вложение комментария";
                media.loading = "lazy";
              }}
              body.insertBefore(media, body.querySelector(".comment-actions"));
            }});

            const actions = body.querySelector(".comment-actions");
            const replyBtn = document.createElement("button");
            replyBtn.type = "button";
            replyBtn.className = "link-btn";
            replyBtn.textContent = "Ответить";
            replyBtn.addEventListener("click", () => {{
              state.replyToId = c.id;
              $("replyText").textContent = `Ответ для ${{c.author_name}}`;
              $("replyBanner").classList.add("open");
              $("commentInput").focus();
            }});
            actions.appendChild(replyBtn);

            if (state.user && (c.user_id === state.user.id || album.owner_id === state.user.id)) {{
              const delC = document.createElement("button");
              delC.type = "button";
              delC.className = "link-btn";
              delC.style.color = "var(--danger)";
              delC.innerHTML = `${{iconSvg("trash", "ic ic-sm")}} Удалить`;
              delC.addEventListener("click", async () => {{
                try {{
                  await apiFetch(`/api/albums/${{encodeURIComponent(album.code)}}/comments/${{encodeURIComponent(c.id)}}`, {{
                    method: "DELETE",
                  }});
                  state.currentAlbum.comments = state.currentAlbum.comments.filter((x) => x.id !== c.id);
                  renderAlbumPage();
                  showToast("Комментарий удалён");
                }} catch (err) {{
                  showToast(err.message);
                }}
              }});
              actions.appendChild(delC);
            }}

            const cReactBar = document.createElement("div");
            cReactBar.className = "comment-reactions";
            const cCounts = c.reaction_counts || {{}};
            const cMyReact = c.my_reaction || "";
            REACTION_MAP.forEach((r) => {{
              const pill = document.createElement("button");
              pill.type = "button";
              pill.className = `comment-react-pill ${{cMyReact === r.key ? "active" : ""}}`;
              pill.setAttribute("aria-label", r.label);
              pill.innerHTML = `${{iconSvg(r.icon, "ic ic-sm")}}<span>${{cCounts[r.key] || 0}}</span>`;
              pill.addEventListener("click", async () => {{
                try {{
                  const updated = await apiFetch(
                    `/api/albums/${{encodeURIComponent(album.code)}}/comments/${{encodeURIComponent(c.id)}}/react`,
                    {{
                      method: "POST",
                      headers: {{ "Content-Type": "application/json" }},
                      body: JSON.stringify({{ emoji: r.key }}),
                    }}
                  );
                  c.reaction_counts = updated.reaction_counts;
                  c.my_reaction = updated.my_reaction;
                  renderAlbumPage();
                }} catch (err) {{
                  showToast(err.message);
                }}
              }});
              cReactBar.appendChild(pill);
            }});
            body.appendChild(cReactBar);

            row.appendChild(avWrap);
            row.appendChild(body);
            cList.appendChild(row);
          }});
        }}
      }}

      function getCurrentAlbumVisuals() {{
        if (!state.currentAlbum || !Array.isArray(state.currentAlbum.photos)) return [];
        return state.currentAlbum.photos.filter((m) => m.media_type !== "audio");
      }}

      function getMediaStableId(item, idx = 0) {{
        if (!item) return "";
        const raw = item.file_id || item.file_unique_id || item.url || item.original_url || "";
        return raw ? String(raw) : `idx_${{Number.isFinite(Number(item.index)) ? Number(item.index) : idx}}`;
      }}

      function resolveActiveSlideIndex(vis = null) {{
        const visuals = vis || getCurrentAlbumVisuals();
        if (!visuals.length) return 0;
        if (state.currentMediaId) {{
          const byId = visuals.findIndex((item, i) => getMediaStableId(item, i) === state.currentMediaId);
          if (byId >= 0) {{
            state.currentPhotoIdx = byId;
            return byId;
          }}
        }}
        const clamped = Math.max(0, Math.min(Number(state.currentPhotoIdx) || 0, visuals.length - 1));
        state.currentPhotoIdx = clamped;
        state.currentMediaId = getMediaStableId(visuals[clamped], clamped);
        return clamped;
      }}

      function suppressTrackScroll(ms = 450) {{
        state.suppressTrackScrollUntil = Math.max(state.suppressTrackScrollUntil || 0, performance.now() + ms);
      }}

      function alignLightboxScrollInstant(targetIdx = null) {{
        const lt = $("lightboxTrack");
        const vis = getCurrentAlbumVisuals();
        if (!lt || !vis.length) return;
        const idx = targetIdx !== null ? Math.max(0, Math.min(targetIdx, vis.length - 1)) : resolveActiveSlideIndex(vis);
        const h = lt.clientHeight || window.innerHeight || 0;
        if (!h) return;
        suppressTrackScroll(450);
        state.isProgrammaticScroll = true;
        const prevSnap = lt.style.scrollSnapType;
        lt.style.scrollSnapType = "none";
        lt.scrollTop = idx * h;
        requestAnimationFrame(() => {{
          if (lt.clientHeight) lt.scrollTop = idx * lt.clientHeight;
          lt.style.scrollSnapType = prevSnap || "";
          setTimeout(() => {{ state.isProgrammaticScroll = false; }}, 120);
        }});
      }}

      function attachVideoPlayersTo(targetMode) {{
        const st = $("stageTrack");
        const lt = $("lightboxTrack");
        if (!st || !lt) return;
        const fromTrack = targetMode === "lightbox" ? st : lt;
        const toTrack = targetMode === "lightbox" ? lt : st;
        const wraps = Array.from(fromTrack.querySelectorAll(".fp-video-wrap"));
        wraps.forEach((wrap) => {{
          const sIdx = wrap.dataset.slideIdx;
          const destSlide = toTrack.querySelector(`.carousel-slide[data-slide-idx="${{sIdx}}"]`);
          if (!destSlide || wrap.parentElement === destSlide) return;
          const v = wrap.querySelector("video");
          const wasPlaying = Boolean(v && !v.paused && !v.ended);
          const wasPaused = Boolean(v && v.paused);
          const savedTime = v && Number.isFinite(v.currentTime) ? v.currentTime : 0;
          const savedMuted = v ? v.muted : getVideoMutedPref();
          const savedVolume = v && Number.isFinite(v.volume) ? v.volume : 1.0;
          const savedRate = v ? v.playbackRate : getVideoSpeedPref();
          destSlide.appendChild(wrap);
          if (v) {{
            try {{
              v.muted = savedMuted;
              v.volume = savedVolume;
              v.playbackRate = savedRate;
              if (Math.abs((v.currentTime || 0) - savedTime) > 0.25 && Number.isFinite(v.duration) && v.duration > 0) {{
                v.currentTime = Math.min(savedTime, v.duration);
              }}
            }} catch (_) {{}}
            if (wasPlaying && v.paused) {{
              const pr = v.play();
              if (pr && typeof pr.catch === "function") pr.catch(() => {{}});
            }} else if (wasPaused && !v.paused) {{
              try {{ v.pause(); }} catch (_) {{}}
            }}
          }}
        }});
      }}

      let stageAnimTimer = null;
      let stageAnimSeq = 0;

      function fitAlbumStageToActiveSlide(instant = false) {{
        const stageEl = $("albumStage");
        const st = $("stageTrack");
        if (!stageEl || !st || stageEl.style.display === "none") return;
        const vis = getCurrentAlbumVisuals();
        if (!vis.length) return;
        const idx = resolveActiveSlideIndex(vis);
        const item = vis[idx];
        const slide = st.querySelector(`.carousel-slide[data-slide-idx="${{idx}}"]`);
        let aspect = 0;
        if (slide) {{
          const im = slide.querySelector("img");
          if (im && im.naturalWidth > 0 && im.naturalHeight > 0) {{
            aspect = im.naturalWidth / im.naturalHeight;
          }} else {{
            const vid = slide.querySelector("video");
            if (vid && vid.videoWidth > 0 && vid.videoHeight > 0) {{
              aspect = vid.videoWidth / vid.videoHeight;
            }}
          }}
        }}
        if (!aspect && item && Number(item.width) > 0 && Number(item.height) > 0) {{
          aspect = Number(item.width) / Number(item.height);
        }}
        if (!aspect) aspect = (item && item.media_type === "video") ? (16 / 9) : (4 / 3);
        const clampedAspect = Math.max(0.32, Math.min(3.5, aspect));
        const stageW = stageEl.clientWidth || Math.min(window.innerWidth || 390, 960);
        const cssVh = parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--fp-vh")) || 0;
        const vh = (cssVh > 200 ? cssVh : (window.innerHeight || 720));
        const maxH = Math.max(240, Math.min(Math.round(vh * 0.78), Math.round(vh - 165)));
        const idealH = Math.round(stageW / clampedAspect);
        const targetH = Math.max(160, Math.min(maxH, idealH));
        if (instant) {{
          stageEl.classList.add("no-height-anim");
          stageEl.style.height = `${{targetH}}px`;
          void stageEl.offsetHeight;
          requestAnimationFrame(() => stageEl.classList.remove("no-height-anim"));
        }} else {{
          stageEl.style.height = `${{targetH}}px`;
        }}
        if (_albumTopPinActive && state.currentView === "album" && getPageScrollY() > 2) {{
          resetAllScrollContainersToTop();
        }}
      }}

      function syncStageSlidesInstant(idx) {{
        stageAnimSeq += 1;
        if (stageAnimTimer) {{ clearTimeout(stageAnimTimer); stageAnimTimer = null; }}
        const st = $("stageTrack");
        if (!st) return;
        const slides = Array.from(st.querySelectorAll(".carousel-slide"));
        slides.forEach((sl, i) => {{
          sl.classList.remove("is-animating", "is-leaving");
          sl.style.transform = "";
          if (i === idx) {{
            sl.classList.add("is-active");
          }} else {{
            sl.classList.remove("is-active");
          }}
        }});
        if (state.currentAlbum) FrankPhotoPrefetch.prefetchAlbumAround(state.currentAlbum, idx);
      }}

      function animateStageSlide(prevIdx, nextIdx, direction, axis = "x") {{
        const t0 = performance.now();
        const st = $("stageTrack");
        if (!st) return;
        const slides = Array.from(st.querySelectorAll(".carousel-slide"));
        if (nextIdx < 0 || nextIdx >= slides.length) return;
        if (prevIdx === nextIdx || prevIdx < 0 || prevIdx >= slides.length) {{
          syncStageSlidesInstant(nextIdx);
          return;
        }}
        const seq = ++stageAnimSeq;
        if (stageAnimTimer) {{
          clearTimeout(stageAnimTimer);
          stageAnimTimer = null;
        }}
        // Мгновенно сбрасываем любые незавершённые переходы при быстром перелистывании
        slides.forEach((sl, i) => {{
          sl.classList.remove("is-animating", "is-leaving");
          if (i !== prevIdx && i !== nextIdx) {{
            sl.classList.remove("is-active");
            sl.style.transform = "";
          }}
        }});
        const dir = direction >= 0 ? 1 : -1;
        const shiftIn = axis === "y"
          ? `translate3d(0, ${{dir > 0 ? "18px" : "-18px"}}, 0) scale(0.99)`
          : `translate3d(${{dir > 0 ? "18px" : "-18px"}}, 0, 0) scale(0.99)`;
        const shiftOut = axis === "y"
          ? `translate3d(0, ${{dir > 0 ? "-14px" : "14px"}}, 0) scale(0.985)`
          : `translate3d(${{dir > 0 ? "-14px" : "14px"}}, 0, 0) scale(0.985)`;

        const outSlide = slides[prevIdx];
        const inSlide = slides[nextIdx];
        outSlide.classList.remove("is-active");
        outSlide.classList.add("is-leaving");
        outSlide.style.transform = "translate3d(0, 0, 0) scale(1)";

        inSlide.classList.add("is-active");
        inSlide.style.transform = shiftIn;
        void inSlide.offsetWidth;

        outSlide.classList.add("is-animating");
        inSlide.classList.add("is-animating");
        outSlide.style.transform = shiftOut;
        inSlide.style.transform = "translate3d(0, 0, 0) scale(1)";

        stageAnimTimer = setTimeout(() => {{
          if (seq !== stageAnimSeq) return;
          stageAnimTimer = null;
          outSlide.classList.remove("is-leaving", "is-animating");
          outSlide.style.transform = "";
          inSlide.classList.remove("is-animating");
          inSlide.style.transform = "";
          fpDiag.slideSwitchMs = Math.round(performance.now() - t0);
        }}, 215);
      }}

      function virtualizeAlbumVideos(activeIdx) {{
        document.querySelectorAll("#stageTrack video, #lightboxTrack video").forEach((v) => {{
          const sIdx = Number(v.dataset.slideIdx);
          const dist = Math.abs(sIdx - activeIdx);
          const targetUrl = v.dataset.videoUrl || "";
          if (!targetUrl) return;
          if (dist === 0) {{
            if (v.dataset.loadedSrc !== targetUrl) {{
              v.preload = "auto";
              v.src = targetUrl;
              v.dataset.loadedSrc = targetUrl;
              try {{ v.load(); }} catch (_) {{}}
            }} else {{
              v.preload = "auto";
            }}
            if (v._fpCtrl) {{
              v._fpCtrl.updateSubtitleOverlay();
              if (!v._fpCtrl._metaSynced && !v._fpCtrl.availableTracks.length) {{
                v._fpCtrl._metaSynced = true;
                v._fpCtrl.fetchSubtitlesMeta(true).catch(() => {{}});
              }}
            }}
          }} else if (dist === 1) {{
            if (typeof v._fpCancelWantPlay === "function") v._fpCancelWantPlay();
            if (!v.paused) {{ try {{ v.pause(); }} catch (_) {{}} }}
            if (v._fpCtrl) {{ v._fpCtrl.abortSubtitlesRequests(); v._fpCtrl.clearSubtitleOverlay(true); }}
            if (v.dataset.loadedSrc !== targetUrl) {{
              v.preload = "metadata";
              v.src = targetUrl;
              v.dataset.loadedSrc = targetUrl;
            }}
          }} else {{
            if (typeof v._fpCancelWantPlay === "function") v._fpCancelWantPlay();
            if (!v.paused) {{ try {{ v.pause(); }} catch (_) {{}} }}
            if (v._fpCtrl) {{ v._fpCtrl.abortSubtitlesRequests(); v._fpCtrl.clearSubtitleOverlay(true); }}
            if (v.dataset.mediaId && Number.isFinite(v.currentTime) && v.currentTime > 0.3) {{
              state.videoPositions.set(v.dataset.mediaId, v.currentTime);
            }}
            if (v.dataset.loadedSrc) {{
              v.dataset.loadedSrc = "";
              try {{
                v.removeAttribute("src");
                v.load();
              }} catch (_) {{}}
            }}
          }}
        }});
      }}

      function syncSlideState(idx, autoPlayVideo = false) {{
        const vis = getCurrentAlbumVisuals();
        const visLen = vis.length;
        if (idx < 0 || idx >= visLen) return;
        const prevIdx = state.currentPhotoIdx;
        state.currentPhotoIdx = idx;
        if (prevIdx !== idx) {{
          const inLbForHint = $("lightbox").classList.contains("open");
          const hint = $(inLbForHint ? "lightboxSwipeHint" : "stageSwipeHint");
          if (inLbForHint) state._lightboxSwipeHintSeen = true;
          else state._stageSwipeHintSeen = true;
          if (hint) hint.classList.remove("is-visible");
        }}
        const cur = vis[idx];
        state.currentMediaId = cur ? getMediaStableId(cur, idx) : "";
        if (state.currentAlbum) {{
          state.currentAlbumCode = state.currentAlbum.code || state.currentAlbumCode;
          if (prevIdx !== idx) sendSignal("flip_photo", {{ album_code: state.currentAlbum.code }});
          syncUrlForAlbum(state.currentAlbum.code, idx);
        }}
        const canDownload = state.currentAlbum && state.currentAlbum.allow_download !== false;
        if (cur) $("openOriginalBtn").href = canDownload ? (cur.original_url || cur.url) : "#";
        $("stageDots").querySelectorAll(".dot").forEach((d, i) => d.classList.toggle("active", i === idx));
        $("albumThumbs").querySelectorAll(".thumb-btn").forEach((b, i) => b.classList.toggle("active", i === idx));

        const inLb = $("lightbox").classList.contains("open");
        if (inLb) loadLightboxImage(idx);
        const activeTrack = inLb ? $("lightboxTrack") : $("stageTrack");
        virtualizeAlbumVideos(idx);
        // Предзагрузка соседних фото и сброс зума при переходе
        resetAllPhotoZooms();
        [idx - 1, idx + 1].forEach((ni) => {{
          if (ni >= 0 && ni < visLen && vis[ni] && vis[ni].media_type === "photo" && vis[ni].url) {{
            if (!state._preloadedPhotos) state._preloadedPhotos = new Set();
            if (!state._preloadedPhotos.has(vis[ni].url)) {{
              state._preloadedPhotos.add(vis[ni].url);
              const preImg = new Image();
              preImg.decoding = "async";
              preImg.src = vis[ni].url;
            }}
          }}
        }});
        if (autoPlayVideo && activeTrack) {{
          const activeVid = activeTrack.querySelector(`video[data-slide-idx="${{idx}}"]`);
          if (activeVid && typeof activeVid._fpAutoStart === "function") {{
            activeVid._fpAutoStart();
          }}
        }}
      }}

      function scrollToSlide(idx, instant = false, opts = {{}}) {{
        const vis = getCurrentAlbumVisuals();
        if (idx < 0 || idx >= vis.length) return;
        const prevIdx = resolveActiveSlideIndex(vis);
        if (prevIdx === idx && !instant) return;
        const inLb = $("lightbox").classList.contains("open");
        const axis = (opts && opts.axis) || "x";
        const autoPlay = (opts && typeof opts.autoPlay === "boolean") ? opts.autoPlay : inLb;
        const swipeTrack = inLb ? $("lightboxTrack") : $("stageTrack");
        if (swipeTrack && !instant) {{
          swipeTrack.classList.add("is-swiping");
          clearTimeout(swipeTrack._fpSwipeFxTimer);
          swipeTrack._fpSwipeFxTimer = setTimeout(() => swipeTrack.classList.remove("is-swiping"), 120);
        }}
        if (inLb) {{
          suppressTrackScroll(instant ? 400 : 520);
          syncSlideState(idx, autoPlay);
          const lt = $("lightboxTrack");
          if (lt && lt.clientHeight) {{
            if (instant) {{
              alignLightboxScrollInstant(idx);
            }} else {{
              state.isProgrammaticScroll = true;
              try {{ lt.scrollTo({{ top: idx * lt.clientHeight, behavior: "smooth" }}); }}
              catch (_) {{ lt.scrollTop = idx * lt.clientHeight; }}
              setTimeout(() => {{ state.isProgrammaticScroll = false; }}, 380);
            }}
          }}
        }} else {{
          const direction = idx >= prevIdx ? 1 : -1;
          syncSlideState(idx, autoPlay);
          if (instant) {{
            syncStageSlidesInstant(idx);
            fitAlbumStageToActiveSlide(true);
          }} else {{
            animateStageSlide(prevIdx, idx, direction, axis);
            fitAlbumStageToActiveSlide(false);
          }}
        }}
      }}

      function prevPhoto(opts = {{}}) {{
        const idx = resolveActiveSlideIndex();
        if (idx > 0) scrollToSlide(idx - 1, false, opts);
      }}
      function nextPhoto(opts = {{}}) {{
        const vis = getCurrentAlbumVisuals();
        const idx = resolveActiveSlideIndex(vis);
        if (idx < vis.length - 1) scrollToSlide(idx + 1, false, opts);
      }}

      $("stagePrev").addEventListener("click", (e) => {{ e.stopPropagation(); prevPhoto({{ axis: "x" }}); }});
      $("stageNext").addEventListener("click", (e) => {{ e.stopPropagation(); nextPhoto({{ axis: "x" }}); }});
      $("lightboxPrev").addEventListener("click", (e) => {{ e.stopPropagation(); prevPhoto({{ axis: "y", autoPlay: true }}); }});
      $("lightboxNext").addEventListener("click", (e) => {{ e.stopPropagation(); nextPhoto({{ axis: "y", autoPlay: true }}); }});

      // Синхронизация нативного GPU-скролла #lightboxTrack без рывков: во время листания обновляем только счётчик, тяжёлую синхронизацию — после остановки
      function bindVerticalTrackScroll(trackEl) {{
        if (!trackEl) return;
        let rafId = 0;
        let settleTimer = null;
        const commitSettledSlide = () => {{
          if (!$("lightbox").classList.contains("open")) return;
          if (state.isProgrammaticScroll || performance.now() < (state.suppressTrackScrollUntil || 0)) return;
          const h = trackEl.clientHeight;
          if (!h || !state.currentAlbum) return;
          const vis = getCurrentAlbumVisuals();
          if (!vis.length) return;
          const idx = Math.max(0, Math.min(Math.round(trackEl.scrollTop / h), vis.length - 1));
          if (idx !== state.currentPhotoIdx) {{
            syncSlideState(idx, false);
          }}
          const activeVid = trackEl.querySelector(`video[data-slide-idx="${{state.currentPhotoIdx}}"]`);
          if (activeVid && activeVid.paused && typeof activeVid._fpAutoStart === "function") {{
            activeVid._fpAutoStart();
          }}
        }};
        trackEl.addEventListener("scroll", () => {{
          if (!$("lightbox").classList.contains("open")) return;
          if (state.isProgrammaticScroll || performance.now() < (state.suppressTrackScrollUntil || 0)) return;
          // Native vertical scrolling is the primary fullscreen gesture. Start the effect
          // on the first scroll event (not after scroll settles), then fade it out.
          trackEl.classList.add("is-swiping");
          clearTimeout(trackEl._fpSwipeFxTimer);
          trackEl._fpSwipeFxTimer = setTimeout(() => trackEl.classList.remove("is-swiping"), 140);
          if (!rafId) {{
            rafId = requestAnimationFrame(() => {{
              rafId = 0;
              const h = trackEl.clientHeight;
              if (!h || !state.currentAlbum) return;
              const vis = getCurrentAlbumVisuals();
              if (!vis.length) return;
              const position = trackEl.scrollTop / h;
              const idx = Math.max(0, Math.min(Math.round(position), vis.length - 1));
              // Чем дальше соседний слайд от центра экрана, тем сильнее blur и ниже opacity.
              const slides = trackEl.querySelectorAll(".carousel-slide");
              slides.forEach((slide, i) => {{
                const distance = Math.min(1, Math.abs(i - position));
                slide.style.filter = distance < 0.015 ? "none" : "blur(" + (distance * 5).toFixed(2) + "px)";
                slide.style.opacity = String(1 - distance * .62);
              }});
            }});
          }}
          if (settleTimer) clearTimeout(settleTimer);
          settleTimer = setTimeout(() => {{
            commitSettledSlide();
            trackEl.querySelectorAll(".carousel-slide").forEach((slide) => {{
              slide.style.removeProperty("filter");
              slide.style.removeProperty("opacity");
            }});
            trackEl.classList.remove("is-swiping");
          }}, 130);
        }}, {{ passive: true }});
        const clearSwipeVisuals = () => {{
          if (settleTimer) {{ clearTimeout(settleTimer); settleTimer = null; }}
          if (trackEl._fpSwipeFxTimer) {{ clearTimeout(trackEl._fpSwipeFxTimer); trackEl._fpSwipeFxTimer = null; }}
          trackEl.querySelectorAll(".carousel-slide").forEach((slide) => {{
            slide.style.removeProperty("filter");
            slide.style.removeProperty("opacity");
          }});
          trackEl.classList.remove("is-swiping");
        }};
        if ("onscrollend" in window) {{
          trackEl.addEventListener("scrollend", () => {{
            commitSettledSlide();
            clearSwipeVisuals();
          }}, {{ passive: true }});
        }}
      }}

      // Надёжные вертикальные свайпы (вверх -> следующее, вниз -> предыдущее) в обоих режимах и обеих ориентациях
      function bindVerticalSwipeGesture(containerEl, mode) {{
        if (!containerEl) return;
        let tracking = false;
        let startX = 0;
        let startY = 0;
        let startTime = 0;
        let handled = false;
        let swipeResetTimer = null;

        const isInteractiveTarget = (target) => {{
          if (!target || typeof target.closest !== "function") return false;
          return Boolean(target.closest(".fp-video-bar, .fp-scrub, .yt-sheet-card, button, input, select, textarea, a"));
        }};

        containerEl.addEventListener("touchstart", (e) => {{
          if (state.isPhotoZoomed || !e.touches || e.touches.length !== 1) {{ tracking = false; return; }}
          if (isInteractiveTarget(e.target)) {{ tracking = false; return; }}
          const vis = getCurrentAlbumVisuals();
          if (vis.length <= 1) {{ tracking = false; return; }}
          if (mode === "lightbox" && !$("lightbox").classList.contains("open")) {{ tracking = false; return; }}
          if (mode === "stage" && $("lightbox").classList.contains("open")) {{ tracking = false; return; }}
          tracking = true;
          handled = false;
          startX = e.touches[0].clientX;
          startY = e.touches[0].clientY;
          startTime = performance.now();
        }}, {{ passive: true }});

        containerEl.addEventListener("touchmove", (e) => {{
          if (!tracking || handled || !e.touches || e.touches.length !== 1) return;
          const dx = e.touches[0].clientX - startX;
          const dy = e.touches[0].clientY - startY;
          // Если жест явно вертикальный внутри сцены альбома с несколькими файлами — перехватываем, чтобы не путать с прокруткой страницы
          if (mode === "stage" && Math.abs(dy) > 16 && Math.abs(dy) > Math.abs(dx) * 1.25) {{
            if (e.cancelable) e.preventDefault();
          }}
        }}, {{ passive: false }});

        const finishTouch = (clientX, clientY) => {{
          if (!tracking || handled) {{ tracking = false; return; }}
          tracking = false;
          const dx = clientX - startX;
          const dy = clientY - startY;
          const dt = Math.max(1, performance.now() - startTime);
          // Исключаем случайные тапы и горизонтальные жесты
          if (Math.abs(dy) < 46) return;
          if (Math.abs(dy) < Math.abs(dx) * 1.35) return;
          if (dt > 1200) return;

          const vis = getCurrentAlbumVisuals();
          const curIdx = resolveActiveSlideIndex(vis);
          let nextIdx = curIdx;
          if (dy < 0 && curIdx < vis.length - 1) nextIdx = curIdx + 1;
          else if (dy > 0 && curIdx > 0) nextIdx = curIdx - 1;
          if (nextIdx === curIdx) return;

          handled = true;
          state.isSwipingPost = true;
          if (swipeResetTimer) clearTimeout(swipeResetTimer);
          swipeResetTimer = setTimeout(() => {{ state.isSwipingPost = false; }}, 240);

          const curIsVid = Boolean(vis[nextIdx] && vis[nextIdx].media_type === "video");
          scrollToSlide(nextIdx, false, {{ axis: "y", autoPlay: curIsVid }});
        }};

        containerEl.addEventListener("touchend", (e) => {{
          const t = (e.changedTouches && e.changedTouches[0]) || null;
          if (!t) {{ tracking = false; return; }}
          finishTouch(t.clientX, t.clientY);
        }}, {{ passive: true }});

        containerEl.addEventListener("touchcancel", () => {{ tracking = false; }}, {{ passive: true }});
      }}

      bindVerticalTrackScroll($("lightboxTrack"));
      // В обычном режиме альбома вертикальная прокрутка страницы ВСЕГДА принадлежит странице (никогда не переключает видео).
      // Для переключения слайдов внутри альбома поддерживается только явный горизонтальный свайп (|dx| > 56 и |dx| > |dy| * 1.6).
      (function bindHorizontalStageSwipe(containerEl) {{
        if (!containerEl) return;
        let tracking = false, startX = 0, startY = 0, startT = 0, dragIdx = -1;
        const isInteractive = (target) => Boolean(target && typeof target.closest === "function" && target.closest(".fp-video-bar, .fp-scrub, .yt-sheet-card, button, input, select, textarea, a"));
        const clearDrag = () => {{
          containerEl.querySelectorAll(".carousel-slide").forEach((slide) => {{
            slide.classList.remove("is-drag-preview");
            slide.style.removeProperty("transform");
            slide.style.removeProperty("opacity");
            slide.style.removeProperty("filter");
            slide.style.removeProperty("visibility");
            slide.style.removeProperty("z-index");
            slide.style.removeProperty("transition");
          }});
          dragIdx = -1;
        }};
        containerEl.addEventListener("touchstart", (e) => {{
          if (state.isPhotoZoomed || $("lightbox").classList.contains("open") || !e.touches || e.touches.length !== 1 || isInteractive(e.target)) {{
            tracking = false; return;
          }}
          if (getCurrentAlbumVisuals().length <= 1) {{ tracking = false; return; }}
          tracking = true;
          startX = e.touches[0].clientX;
          startY = e.touches[0].clientY;
          startT = performance.now();
          dragIdx = resolveActiveSlideIndex();
        }}, {{ passive: true }});
        containerEl.addEventListener("touchmove", (e) => {{
          if (!tracking || !e.touches || e.touches.length !== 1) return;
          const dx = e.touches[0].clientX - startX;
          const dy = e.touches[0].clientY - startY;
          if (Math.abs(dx) < 5 || Math.abs(dx) < Math.abs(dy) * 1.15) return;
          if (e.cancelable) e.preventDefault();
          const slides = Array.from(containerEl.querySelectorAll(".carousel-slide"));
          const current = slides[dragIdx];
          if (!current) return;
          const width = Math.max(1, containerEl.clientWidth);
          const visuals = getCurrentAlbumVisuals();
          const dir = dx < 0 ? 1 : -1;
          const nextIdx = dragIdx + dir;
          const progress = Math.min(1, Math.abs(dx) / width);
          current.style.transition = "none";
          current.style.transform = "translate3d(" + dx.toFixed(1) + "px,0,0)";
          current.style.opacity = String(1 - progress * .48);
          current.style.filter = "blur(" + (progress * 5).toFixed(2) + "px)";
          const neighbor = slides[nextIdx];
          if (neighbor && visuals[nextIdx]) {{
            neighbor.classList.add("is-drag-preview");
            neighbor.style.visibility = "visible";
            neighbor.style.zIndex = "3";
            neighbor.style.transition = "none";
            neighbor.style.transform = "translate3d(" + (dx + dir * width).toFixed(1) + "px,0,0)";
            neighbor.style.opacity = String(.35 + progress * .65);
            neighbor.style.filter = "blur(" + ((1 - progress) * 5).toFixed(2) + "px)";
          }}
        }}, {{ passive: false }});
        containerEl.addEventListener("touchend", (e) => {{
          if (!tracking) return;
          tracking = false;
          const t = (e.changedTouches && e.changedTouches[0]) || null;
          if (!t) {{ clearDrag(); return; }}
          const dx = t.clientX - startX;
          const dy = t.clientY - startY;
          const dt = Math.max(1, performance.now() - startT);
          const valid = Math.abs(dx) >= 60 && Math.abs(dx) >= Math.abs(dy) * 1.8 && Math.abs(dy) <= 42 && dt <= 1000;
          const nextIdx = dragIdx + (dx < 0 ? 1 : -1);
          const canMove = valid && nextIdx >= 0 && nextIdx < getCurrentAlbumVisuals().length;
          clearDrag();
          if (canMove) {{
            if (dx < 0) nextPhoto({{ axis: "x" }});
            else prevPhoto({{ axis: "x" }});
          }}
        }}, {{ passive: true }});
        containerEl.addEventListener("touchcancel", () => {{ tracking = false; clearDrag(); }}, {{ passive: true }});
      }})($("stageTrack"));

      function isLandscapeViewport() {{
        const ae = document.activeElement;
        if (ae && (ae.tagName === "INPUT" || ae.tagName === "TEXTAREA" || ae.tagName === "SELECT")) {{
          return false;
        }}
        if (window.matchMedia && window.matchMedia("(orientation: landscape)").matches && window.innerWidth >= 420) {{
          return true;
        }}
        return window.innerWidth > window.innerHeight && window.innerWidth >= 420;
      }}

      function isCurrentSlideVideo() {{
        if (!$("viewAlbum").classList.contains("active")) return false;
        const vis = getCurrentAlbumVisuals();
        const idx = resolveActiveSlideIndex(vis);
        const cur = vis[idx];
        return Boolean(cur && cur.media_type === "video");
      }}

      function loadLightboxImage(idx) {{
        const track = $("lightboxTrack");
        const slide = track && track.querySelector(`.carousel-slide[data-slide-idx="${{idx}}"]`);
        const img = slide && slide.querySelector("img[data-fp-deferred-url]");
        if (!img || img.dataset.fpDeferredLoaded === "1") return;
        const url = img.dataset.fpDeferredUrl || "";
        if (!url) return;
        img.dataset.fpDeferredLoaded = "1";
        FrankPhotoPrefetch.attachImage(img, url, 0, {{
          maxRetries: 2,
          onPermanentError: (_el, retryFn) => {{
            if (slide.querySelector(".fp-img-retry-box")) return;
            const box = document.createElement("div");
            box.className = "fp-img-retry-box";
            box.innerHTML = `<span>Не удалось загрузить оригинал #${{idx + 1}}</span><button type="button" class="mini-btn">Повторить</button>`;
            const btnR = box.querySelector("button");
            if (btnR) {{
              btnR.addEventListener("click", (ev) => {{
                ev.stopPropagation();
                box.remove();
                retryFn();
              }});
            }}
            slide.appendChild(box);
          }},
        }});
      }}

      function openLightbox(opts = {{}}) {{
        const visuals = getCurrentAlbumVisuals();
        if (!visuals.length) return;
        const targetIdx = resolveActiveSlideIndex(visuals);
        const autoLandscape = Boolean(opts && opts.autoLandscape);
        const alreadyOpen = $("lightbox").classList.contains("open");
        suppressTrackScroll(550);
        if (autoLandscape) {{
          state.autoLandscapeFs = true;
        }} else {{
          state.manualLightbox = true;
        }}
        if (!alreadyOpen) {{
          state._preLightboxScrollY = window.scrollY || 0;
          attachVideoPlayersTo("lightbox");
          $("lightbox").classList.add("open");
          document.body.classList.add("lightbox-open");
          $("lightboxPrev").style.display = "none";
          $("lightboxNext").style.display = "none";
        }}
        const lbHint = $("lightboxSwipeHint");
        if (lbHint) lbHint.classList.toggle("is-visible", visuals.length > 1 && !state._lightboxSwipeHintSeen);
        if (autoLandscape || (isLandscapeViewport() && isCurrentSlideVideo())) {{
          document.body.classList.add("landscape-video-fs");
        }}
        alignLightboxScrollInstant(targetIdx);
        loadLightboxImage(targetIdx);
        syncTelegramBackButton();
        PlatformBridge.setImmersiveFullscreen(true);
      }}

      function closeLightbox(opts = {{}}) {{
        const fromOrientation = Boolean(opts && opts.fromOrientation);
        if (!$("lightbox").classList.contains("open")) return;
        resetAllPhotoZooms();
        const targetIdx = resolveActiveSlideIndex();
        suppressTrackScroll(500);
        attachVideoPlayersTo("stage");
        $("lightbox").classList.remove("open");
        document.body.classList.remove("lightbox-open", "landscape-video-fs", "yt-controls-hidden");
        PlatformBridge.setImmersiveFullscreen(false);
        state.autoLandscapeFs = false;
        if (!fromOrientation) state.manualLightbox = false;
        syncStageSlidesInstant(targetIdx);
        fitAlbumStageToActiveSlide(true);
        syncSlideState(targetIdx, false);
        syncTelegramBackButton();
        if (screen.orientation && typeof screen.orientation.unlock === "function") {{
          try {{ screen.orientation.unlock(); }} catch (_) {{}}
        }}
        const savedScrollY = Number(state._preLightboxScrollY || 0);
        const openSeq = _albumOpenSeq;
        requestAnimationFrame(() => {{
          if (openSeq === _albumOpenSeq && state.currentView === "album" && !_albumTopPinActive) {{
            window.scrollTo(0, savedScrollY);
          }}
        }});
      }}

      function toggleFullscreenMode() {{
        if ($("lightbox").classList.contains("open")) closeLightbox();
        else openLightbox({{ autoLandscape: false }});
      }}

      let _orientSettleTimer = null;
      function handleOrientationChange() {{
        const inAlbum = $("viewAlbum").classList.contains("active");
        if (!inAlbum || !state.currentAlbum) return;
        suppressTrackScroll(550);
        const vis = getCurrentAlbumVisuals();
        const pinnedIdx = resolveActiveSlideIndex(vis);
        const landscape = isLandscapeViewport();
        const onVideo = Boolean(vis[pinnedIdx] && vis[pinnedIdx].media_type === "video");
        const lbOpen = $("lightbox").classList.contains("open");

        if (landscape && onVideo) {{
          if (!lbOpen) {{
            openLightbox({{ autoLandscape: true }});
          }} else {{
            document.body.classList.add("landscape-video-fs");
            alignLightboxScrollInstant(pinnedIdx);
          }}
        }} else {{
          document.body.classList.remove("landscape-video-fs");
          if (lbOpen && state.autoLandscapeFs && !state.manualLightbox) {{
            closeLightbox({{ fromOrientation: true }});
          }} else if (lbOpen) {{
            alignLightboxScrollInstant(pinnedIdx);
          }} else {{
            syncStageSlidesInstant(pinnedIdx);
          }}
        }}

        if (_orientSettleTimer) clearTimeout(_orientSettleTimer);
        _orientSettleTimer = setTimeout(() => {{
          _orientSettleTimer = null;
          if (!$("viewAlbum").classList.contains("active")) return;
          const settledIdx = resolveActiveSlideIndex();
          if ($("lightbox").classList.contains("open")) {{
            alignLightboxScrollInstant(settledIdx);
          }} else {{
            syncStageSlidesInstant(settledIdx);
            fitAlbumStageToActiveSlide(true);
          }}
        }}, 140);
      }}

      function bustMediaCacheUrl(url) {{
        if (!url || url.startsWith("data:") || url.startsWith("blob:")) return url || "";
        const sep = url.includes("?") ? "&" : "?";
        return `${{url}}${{sep}}v=${{Date.now()}}`;
      }}

      async function openMediaEditorForAlbum(albumCode, slideIdx = 0) {{
        if (!window.FrankPhotoEditor) {{
          showToast("Редактор ещё загружается, попробуйте через секунду");
          return;
        }}
        let album = (state.currentAlbum && state.currentAlbum.code === albumCode) ? state.currentAlbum : null;
        if (!album) {{
          try {{
            album = await apiFetch(`/api/album/${{encodeURIComponent(albumCode)}}`);
          }} catch (err) {{
            showToast((err && err.message) || "Не удалось загрузить публикацию для редактирования");
            return;
          }}
        }}
        const visuals = (album.photos || []).filter((m) => m.media_type !== "audio");
        const target = visuals[Math.max(0, Math.min(slideIdx, visuals.length - 1))];
        if (!target) {{
          showToast("В публикации нет фото или видео для редактирования");
          return;
        }}
        const mediaIndex = Number.isFinite(Number(target.index)) ? Number(target.index) : Math.max(0, slideIdx);
        pauseAllVideos();
        window.FrankPhotoEditor.open({{
          albumCode: album.code,
          mediaIndex,
          mediaType: target.media_type === "video" ? "video" : "photo",
          mediaUrl: bustMediaCacheUrl(target.original_url || target.url),
          thumbUrl: target.thumb_url ? bustMediaCacheUrl(target.thumb_url) : "",
          initData: state.initData || "",
          authToken: state.authToken || "",
          showToast,
          onSaved: async (updatedAlbum) => {{
            state.albumCache.delete(album.code);
            if (state.user) state.profileCache.delete(state.user.id);
            const bust = Date.now();
            if (updatedAlbum && Array.isArray(updatedAlbum.photos)) {{
              updatedAlbum.photos.forEach((p) => {{
                if (p.url) p.url = bustMediaCacheUrl(p.url);
                if (p.original_url) p.original_url = bustMediaCacheUrl(p.original_url);
                if (p.thumb_url) p.thumb_url = bustMediaCacheUrl(p.thumb_url);
              }});
            }}
            if (state.currentAlbum && state.currentAlbum.code === album.code && updatedAlbum) {{
              state.currentAlbum = updatedAlbum;
              const stTrack = $("stageTrack");
              if (stTrack) stTrack.dataset.key = "";
              renderAlbumPage();
            }}
            showToast("Изменения сохранены в публикацию!");
            await refreshLists(false);
            if (state.currentView === "profile" && state.user) loadMyRichProfile(false, true);
          }},
        }});
      }}

      if ($("stageEditMediaBtn")) {{
        $("stageEditMediaBtn").addEventListener("click", (e) => {{
          e.stopPropagation();
          if (!state.currentAlbum) return;
          openMediaEditorForAlbum(state.currentAlbum.code, resolveActiveSlideIndex());
        }});
      }}

      $("stageFsToggleBtn").addEventListener("click", (e) => {{
        e.stopPropagation();
        toggleFullscreenMode();
      }});
      $("lightboxClose").addEventListener("click", (e) => {{
        e.stopPropagation();
        toggleFullscreenMode();
      }});

      const onViewportRotate = () => {{
        suppressTrackScroll(550);
        setTimeout(handleOrientationChange, 40);
      }};
      window.addEventListener("orientationchange", onViewportRotate);
      if (screen.orientation && typeof screen.orientation.addEventListener === "function") {{
        screen.orientation.addEventListener("change", onViewportRotate);
      }}
      if (window.matchMedia) {{
        const mqLandscape = window.matchMedia("(orientation: landscape)");
        if (typeof mqLandscape.addEventListener === "function") {{
          mqLandscape.addEventListener("change", onViewportRotate);
        }}
      }}
      window.addEventListener("resize", () => {{
        suppressTrackScroll(500);
        handleOrientationChange();
        if ($("lightbox").classList.contains("open")) {{
          const pinnedIdx = resolveActiveSlideIndex();
          alignLightboxScrollInstant(pinnedIdx);
          const tgApp = getTelegramWebApp();
          if (tgApp) {{ try {{ tgApp.expand(); }} catch (_) {{}} }}
        }}
      }});

      document.addEventListener("keydown", (e) => {{
        if (!$("viewAlbum").classList.contains("active")) return;
        const inLb = $("lightbox").classList.contains("open");
        if (e.key === "Escape") {{
          if ($("videoSettingsSheet").classList.contains("open")) closeVideoSettingsSheet();
          else if (inLb) closeLightbox();
        }} else if (e.key === "ArrowLeft" || (inLb && e.key === "ArrowUp")) {{
          e.preventDefault(); prevPhoto();
        }} else if (e.key === "ArrowRight" || (inLb && e.key === "ArrowDown")) {{
          e.preventDefault(); nextPhoto();
        }}
      }});

      $("openOriginalBtn").addEventListener("click", () => {{
        if (!state.currentAlbum || state.currentAlbum.allow_download === false) return;
        const dlCode = state.currentAlbum.code;
        setTimeout(async () => {{
          try {{
            const updated = await apiFetch(`/api/albums/${{encodeURIComponent(dlCode)}}`);
            if (updated && typeof updated.downloads_count === "number") {{
              syncDownloadsInUI(dlCode, updated.downloads_count);
            }}
          }} catch (_) {{}}
        }}, 1100);
      }});

      $("shareAlbumBtn").addEventListener("click", async () => {{
        if (!state.currentAlbum) return;
        await shareDirectLink(state.currentAlbum.code, state.currentPhotoIdx > 0 ? state.currentPhotoIdx : -1, state.currentAlbum.title);
      }});



      $("saveAlbumBtn").addEventListener("click", async () => {{
        if (!state.currentAlbum) return;
        try {{
          const res = await apiFetch(`/api/albums/${{encodeURIComponent(state.currentAlbum.code)}}/save`, {{
            method: "POST",
          }});
          state.currentAlbum.saves_count = res.saves_count;
          state.currentAlbum.is_saved = res.is_saved;
          renderAlbumPage();
          await refreshLists();
          showToast(res.is_saved ? "Добавлено в сохранённые" : "Удалено из сохранённых");
        }} catch (err) {{
          showToast(err.message);
        }}
      }});


      $("visPublicBtn").addEventListener("click", () => {{
        state.uploadVisibility = "public";
        $("visPublicBtn").classList.add("active");
        $("visLinkBtn").classList.remove("active");
      }});
      $("visLinkBtn").addEventListener("click", () => {{
        state.uploadVisibility = "link_only";
        $("visLinkBtn").classList.add("active");
        $("visPublicBtn").classList.remove("active");
      }});

      $("notifBtn").addEventListener("click", async () => {{
        if (!state.user) {{
          showToast("Войдите через Telegram, чтобы видеть уведомления");
          return;
        }}
        try {{
          const data = await apiFetch("/api/notifications");
          const list = $("notifList");
          list.innerHTML = "";
          const items = data.items || [];
          if (!items.length) {{
            list.innerHTML = `<div style="font-size:13.5px;color:var(--muted);padding:12px 0;">Уведомлений пока нет.</div>`;
          }} else {{
            items.forEach((n) => {{
              const row = document.createElement("div");
              row.className = `notif-item ${{n.read ? "" : "unread"}}`;
              row.innerHTML = `<div class="notif-msg"></div><div class="notif-date">${{(n.created_at || "").slice(0, 16).replace("T", " ")}}</div>`;
              row.querySelector(".notif-msg").textContent = n.text;
              row.addEventListener("click", () => {{
                $("notifModal").classList.remove("open");
                if (n.album_code) openAlbum(n.album_code);
              }});
              list.appendChild(row);
            }});
          }}
          $("notifModal").classList.add("open");
          updateNotifBadge(0);
          apiFetch("/api/notifications/read", {{ method: "POST" }}).catch(() => {{}});
        }} catch (err) {{
          showToast(err.message);
        }}
      }});
$("notifCloseBtn").addEventListener("click", () => $("notifModal").classList.remove("open"));

      // ===== v64: Иконки редактирования и настроек в карточке профиля + интерактивный стек галереи =====
      $("topSettingsBtn").addEventListener("click", () => {{
        if (state.currentView !== "settings") state.previousTab = state.currentView || "feed";
        switchView("settings", "Настройки");
      }});
      $("profileEditIconBtn").addEventListener("click", () => {{
        openProfileEditor();
      }});

      async function openBlockedAuthorsModal() {{
        if (!state.user) {{ showToast("Сначала войдите через Telegram"); return; }}
        const list = $("blockedAuthorsList");
        list.innerHTML = `<div style="font-size:13px;color:var(--muted);padding:8px 0;">Загрузка…</div>`;
        $("blockedAuthorsModal").classList.add("open");
        try {{
          const res = await apiFetch("/api/user/blocks");
          const items = (res && res.blocked_authors) || [];
          list.innerHTML = "";
          if (!items.length) {{
            list.innerHTML = `<div style="font-size:13.5px;color:var(--muted);padding:10px 0;">Заблокированных авторов нет.</div>`;
            return;
          }}
          items.forEach((a) => {{
            const row = document.createElement("div");
            row.className = "setting-row";
            row.innerHTML = `
              <div>
                <div style="font-size:14px;font-weight:600;">${{escapeHtml(a.display_name || "Автор")}}</div>
                <div style="font-size:12px;color:var(--muted);">${{a.username ? "@" + escapeHtml(a.username) : "ID: " + a.id}}</div>
              </div>
              <button type="button" class="btn">Разблокировать</button>
            `;
            row.querySelector("button").addEventListener("click", async () => {{
              try {{
                await apiFetch(`/api/user/blocked-authors/${{a.id}}/toggle`, {{ method: "POST" }});
                showToast("Автор разблокирован");
                openBlockedAuthorsModal();
                refreshLists(false);
              }} catch (err) {{ showToast(err.message); }}
            }});
            list.appendChild(row);
          }});
        }} catch (err) {{
          list.innerHTML = `<div style="font-size:13px;color:var(--danger);padding:8px 0;">${{escapeHtml(err.message)}}</div>`;
        }}
      }}

      async function openHiddenPostsModal() {{
        if (!state.user) {{ showToast("Сначала войдите через Telegram"); return; }}
        const list = $("hiddenPostsList");
        list.innerHTML = `<div style="font-size:13px;color:var(--muted);padding:8px 0;">Загрузка…</div>`;
        $("hiddenPostsModal").classList.add("open");
        try {{
          const res = await apiFetch("/api/user/blocks");
          const items = (res && res.hidden_posts) || [];
          list.innerHTML = "";
          if (!items.length) {{
            list.innerHTML = `<div style="font-size:13.5px;color:var(--muted);padding:10px 0;">Заблокированных публикаций нет.</div>`;
            return;
          }}
          items.forEach((hp) => {{
            const row = document.createElement("div");
            row.className = "setting-row";
            row.innerHTML = `
              <div style="min-width:0;">
                <div style="font-size:14px;font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${{escapeHtml(hp.title || "Публикация")}}</div>
                <div style="font-size:12px;color:var(--muted);">Автор: ${{escapeHtml(hp.author_name || "Автор")}}</div>
              </div>
              <button type="button" class="btn">Вернуть</button>
            `;
            row.querySelector("button").addEventListener("click", async () => {{
              try {{
                await apiFetch(`/api/user/hidden-posts/${{encodeURIComponent(hp.code)}}/unhide`, {{ method: "POST" }});
                showToast("Публикация возвращена в ленту");
                openHiddenPostsModal();
                refreshLists(false);
              }} catch (err) {{ showToast(err.message); }}
            }});
            list.appendChild(row);
          }});
        }} catch (err) {{
          list.innerHTML = `<div style="font-size:13px;color:var(--danger);padding:8px 0;">${{escapeHtml(err.message)}}</div>`;
        }}
      }}

      $("settingsBlockedAuthorsBtn").addEventListener("click", openBlockedAuthorsModal);
      $("settingsHiddenPostsBtn").addEventListener("click", openHiddenPostsModal);
      $("blockedAuthorsCloseBtn").addEventListener("click", () => $("blockedAuthorsModal").classList.remove("open"));
      $("hiddenPostsCloseBtn").addEventListener("click", () => $("hiddenPostsModal").classList.remove("open"));


      function renderEditPhotosGrid() {{
        const grid = $("editPhotosGrid");
        grid.innerHTML = "";
        const album = state.currentAlbum;
        if (!album || !album.photos) return;
        const curCovIdx = Number.isFinite(Number(state.editCoverIndex)) ? Number(state.editCoverIndex) : Number(album.cover_index || 0);
        const usingCustomCov = Boolean(album.has_custom_cover && state.editCoverIndex === null);
        album.photos.forEach((p, idx) => {{
          const tile = document.createElement("div");
          const isCov = !usingCustomCov && idx === curCovIdx;
          tile.className = "edit-photo-tile" + (isCov ? " is-cover" : "");
          if (isCov) tile.style.outline = "2px solid var(--accent, #38bdf8)";
          const tileMedia = p.media_type === "video"
            ? (p.thumb_url
                ? `<img src="${{p.thumb_url}}" alt="" /><span class="thumb-play-dot">${{iconSvg("play", "ic ic-xs")}}</span>`
                : `<video class="thumb-video-preview" src="${{p.url}}#t=0.1" muted playsinline preload="metadata"></video><span class="thumb-play-dot">${{iconSvg("play", "ic ic-xs")}}</span>`)
            : p.media_type === "audio"
              ? `<div class="media-placeholder">${{iconSvg("music", "ic")}}<span>Музыка</span></div>`
              : `<img src="${{p.url}}" alt="" />`;
          const covBadge = isCov
            ? `<span style="position:absolute;left:4px;top:4px;z-index:3;padding:2px 6px;border-radius:6px;background:var(--accent,#38bdf8);color:#090b10;font-size:10px;font-weight:700;">Обложка</span>`
            : "";
          tile.innerHTML = `
            ${{tileMedia}}
            ${{covBadge}}
            <button type="button" class="card-delete-x" style="width:24px;height:24px;top:4px;right:4px;" title="Удалить">${{iconSvg("close", "ic ic-sm")}}</button>
            <button type="button" class="move-photo-btn" title="Переместить в другой альбом">${{iconSvg("move", "ic ic-sm")}}</button>
          `;
          tile.addEventListener("click", (ev) => {{
            if (ev.target && ev.target.closest("button")) return;
            state.editCoverIndex = idx;
            renderEditPhotosGrid();
            showToast(`Выбрано превью #${{idx + 1}} — нажмите «Сохранить»`);
          }});
          tile.querySelector(".move-photo-btn").addEventListener("click", () => {{
            openMovePhotoModal(idx);
          }});
          tile.querySelector(".card-delete-x").addEventListener("click", () => {{
            const msg = album.photos.length === 1
              ? "Это последнее фото — будет удалён весь пост."
              : `Удалить фотографию #${{idx + 1}} из поста?`;
            askConfirm("Удалить фотографию?", msg, async () => {{
              const res = await apiFetch(
                `/api/albums/${{encodeURIComponent(album.code)}}/photos/${{idx}}`,
                {{ method: "DELETE" }}
              );
              showToast("Фото удалено");
              await refreshLists();
              if (res.deleted_album) {{
                $("editModal").classList.remove("open");
                switchView("mine", "Мои публикации");
              }} else {{
                const fresh = await apiFetch(`/api/album/${{encodeURIComponent(album.code)}}`);
                state.currentAlbum = fresh;
                renderAlbumPage();
                renderEditPhotosGrid();
              }}
            }});
          }});
          grid.appendChild(tile);
        }});
      }}


      function autoResizeTextarea(el) {{
        if (!el) return;
        const cs = window.getComputedStyle(el);
        const minH = parseFloat(cs.minHeight) || 76;
        const borderExtra = (parseFloat(cs.borderTopWidth) || 0) + (parseFloat(cs.borderBottomWidth) || 0);
        const prevH = el.offsetHeight;
        const winY = window.scrollY;
        el.style.height = "auto";
        const targetH = Math.max(minH, Math.ceil(el.scrollHeight + borderExtra));
        el.style.height = `${{targetH}}px`;
        if (targetH !== prevH && window.scrollY !== winY) {{
          window.scrollTo(window.scrollX, winY);
        }}
      }}
      ["uploadDesc", "editDescInput"].forEach((tid) => {{
        const ta = $(tid);
        if (!ta) return;
        ta.addEventListener("input", () => autoResizeTextarea(ta));
        ta.addEventListener("change", () => autoResizeTextarea(ta));
        autoResizeTextarea(ta);
      }});

      $("editAlbumBtn").addEventListener("click", () => {{
        if (!state.currentAlbum) return;
        state.editCoverIndex = state.currentAlbum.has_custom_cover ? null : Number(state.currentAlbum.cover_index || 0);
        $("editTitleInput").value = state.currentAlbum.title || "";
        $("editGameInput").value = state.currentAlbum.game || "";
        $("editHashtagsInput").value = (state.currentAlbum.hashtags || []).map((t) => "#" + t).join(" ");
        $("editDescInput").value = state.currentAlbum.description || "";
        $("editVisibilitySelect").value = state.currentAlbum.visibility || "public";
        $("editAllowDownload").checked = state.currentAlbum.allow_download !== false;
        renderEditPhotosGrid();
        $("editModal").classList.add("open");
        requestAnimationFrame(() => autoResizeTextarea($("editDescInput")));
      }});
      $("editCancelBtn").addEventListener("click", () => $("editModal").classList.remove("open"));
      $("editCloseTopBtn").addEventListener("click", () => $("editModal").classList.remove("open"));

      $("editCustomCoverBtn").addEventListener("click", () => $("editCustomCoverInput").click());
      $("editCustomCoverInput").addEventListener("change", async (e) => {{
        const f = e.target.files && e.target.files[0];
        e.target.value = "";
        if (!f || !state.currentAlbum) return;
        const btnC = $("editCustomCoverBtn");
        const prevHtml = btnC.innerHTML;
        btnC.disabled = true;
        btnC.textContent = "Загрузка превью…";
        try {{
          const fd = new FormData();
          fd.append("cover", f, f.name);
          const res = await apiFetch(`/api/albums/${{encodeURIComponent(state.currentAlbum.code)}}/cover`, {{
            method: "POST",
            retryOnBusy: true,
            body: fd,
          }});
          if (res && res.album) {{
            state.currentAlbum = res.album;
            state.editCoverIndex = null;
            state.albumCache.delete(state.currentAlbum.code);
            renderEditPhotosGrid();
            showToast("Превью поста обновлено");
            try {{ await refreshLists(); }} catch (_) {{}}
          }}
        }} catch (err) {{
          showToast((err && err.message) || "Не удалось обновить превью");
        }} finally {{
          btnC.disabled = false;
          btnC.innerHTML = prevHtml;
        }}
      }});
      $("editAddPhotosBtn").addEventListener("click", () => $("editAddPhotosInput").click());
      $("editAddPhotosInput").addEventListener("change", async (e) => {{
        const files = Array.from(e.target.files || []);
        e.target.value = "";
        if (!files.length || !state.currentAlbum) return;
        const addBtn = $("editAddPhotosBtn");
        addBtn.disabled = true;
        try {{
          for (let idx = 0; idx < files.length; idx++) {{
            const f = files[idx];
            addBtn.textContent = `Загрузка ${{idx + 1}}/${{files.length}}…`;
            if ((f.size > 4 * 1024 * 1024 || isVideoFile(f)) && typeof uploadFileChunked === "function") {{
              const holder = {{ uploadId: null, uploadedChunks: new Set(), totalChunks: 0 }};
              const upId = await uploadFileChunked(f, holder, (pct) => {{
                addBtn.textContent = `Загрузка ${{idx + 1}}/${{files.length}} (${{Math.round(pct)}}%)…`;
              }});
              const pubRes = await apiFetch("/api/uploads/publish", {{
                method: "POST",
                retryOnBusy: true,
                headers: {{ "Content-Type": "application/json" }},
                body: JSON.stringify({{
                  album_code: state.currentAlbum.code,
                  items: [{{ upload_id: upId }}],
                }}),
              }});
              if (pubRes && pubRes.job && pubRes.job.job_id && typeof waitPublishJob === "function") {{
                const doneAlb = await waitPublishJob(pubRes.job.job_id, (txt) => {{
                  addBtn.textContent = txt || `Сохранение ${{idx + 1}}/${{files.length}}…`;
                }});
                if (doneAlb) state.currentAlbum = doneAlb;
              }} else if (pubRes && pubRes.album) {{
                state.currentAlbum = pubRes.album;
              }}
            }} else {{
              const fd = new FormData();
              fd.append("photos", f, f.name);
              const res = await apiFetch(`/api/albums/${{encodeURIComponent(state.currentAlbum.code)}}/photos`, {{
                method: "POST",
                retryOnBusy: true,
                body: fd,
              }});
              if (res && res.album) state.currentAlbum = res.album;
            }}
          }}
          state.albumCache.delete(state.currentAlbum.code);
          renderAlbumPage();
          renderEditPhotosGrid();
          showToast("Медиа добавлены в пост");
          try {{ await refreshLists(); }} catch (_) {{}}
        }} catch (err) {{
          showToast(err.message);
        }} finally {{
          addBtn.disabled = false;
          addBtn.innerHTML = `${{iconSvg("plus", "ic ic-sm")}} Добавить фото`;
        }}
      }});

      $("editDeletePostBtn").addEventListener("click", () => {{
        if (!state.currentAlbum) return;
        askConfirm("Удалить пост?", "Пост и все его фотографии будут удалены безвозвратно.", async () => {{
          await apiFetch(`/api/albums/${{encodeURIComponent(state.currentAlbum.code)}}`, {{ method: "DELETE" }});
          $("editModal").classList.remove("open");
          showToast("Пост удалён");
          await refreshLists();
          switchView("mine", "Мои публикации");
        }});
      }});
      let _editSaveInFlight = false;
      $("editSaveBtn").addEventListener("click", async () => {{
        if (!state.currentAlbum || _editSaveInFlight) return;
        const saveBtn = $("editSaveBtn");
        const prevText = saveBtn.textContent || "Сохранить";
        _editSaveInFlight = true;
        saveBtn.disabled = true;
        saveBtn.textContent = "Сохранение…";
        try {{
          const updated = await apiFetch(`/api/albums/${{encodeURIComponent(state.currentAlbum.code)}}`, {{
            method: "PATCH",
            retryOnBusy: true,
            headers: {{ "Content-Type": "application/json" }},
            body: JSON.stringify({{
              title: $("editTitleInput").value,
              game: $("editGameInput").value,
              hashtags: $("editHashtagsInput").value,
              description: $("editDescInput").value,
              visibility: $("editVisibilitySelect").value,
              allow_download: $("editAllowDownload").checked,
              ...(state.editCoverIndex !== null && state.editCoverIndex !== undefined ? {{ cover_index: Number(state.editCoverIndex) }} : {{}}),
            }}),
          }});
          state.currentAlbum.title = updated.title;
          state.currentAlbum.game = updated.game || "";
          state.currentAlbum.hashtags = updated.hashtags || [];
          state.currentAlbum.description = updated.description;
          state.albumCache.delete(state.currentAlbum.code);
          state.currentAlbum.visibility = updated.visibility;
          state.currentAlbum.allow_download = updated.allow_download;
          if (updated.cover_index !== undefined) state.currentAlbum.cover_index = updated.cover_index;
          if (updated.has_custom_cover !== undefined) state.currentAlbum.has_custom_cover = updated.has_custom_cover;
          $("editModal").classList.remove("open");
          renderAlbumPage();
          showToast("Сохранено");
          try {{ await refreshLists(); }} catch (_) {{}}
        }} catch (err) {{
          // При ошибке оставляем редактор открытым, не сбрасывая введённый текст и медиафайлы
          showToast((err && err.message) || "Не удалось сохранить изменения — попробуйте ещё раз");
        }} finally {{
          _editSaveInFlight = false;
          saveBtn.disabled = false;
          saveBtn.textContent = prevText;
        }}
      }});

      const commentModeSheet = $("commentModeSheet");
      // Move the sheet to body so it is outside the album stacking context and above bottom navigation.
      document.body.appendChild(commentModeSheet);
      const refreshCommentModeIdentity = () => {{
        const user = state.user || {{}};
        const name = String(user.display_name || user.username || "Мой аккаунт");
        $("commentModeLabel").textContent = state.commentMode === "anonymous" ? "Анонимно" : name;
        $("commentModeOptionName").textContent = name;
        if (state.commentMode !== "anonymous") {{
          setAvatar($("commentModeIcon"), name, user.photo_url || "");
          setAvatar($("commentModeOptionAvatar"), name, user.photo_url || "");
        }}
      }};
      const setCommentMode = (mode) => {{
        state.commentMode = mode === "anonymous" ? "anonymous" : "account";
        $("commentModeLabel").textContent = state.commentMode === "anonymous" ? "Анонимно" : String((state.user && (state.user.display_name || state.user.username)) || "Мой аккаунт");
        if (state.commentMode === "anonymous") {{
          $("commentModeIcon").innerHTML = iconSvg("eye-off");
          $("commentModeOptionAvatar").innerHTML = iconSvg("eye-off");
        }} else {{
          refreshCommentModeIdentity();
        }}
        commentModeSheet.querySelectorAll("[data-comment-mode]").forEach((option) => {{
          const selected = option.dataset.commentMode === state.commentMode;
          option.classList.toggle("selected", selected);
          option.querySelector(".comment-mode-check").textContent = selected ? "✓" : "";
        }});
      }};
      $("commentModeTrigger").addEventListener("click", () => commentModeSheet.classList.add("open"));
      commentModeSheet.addEventListener("click", (e) => {{
        if (e.target === commentModeSheet) commentModeSheet.classList.remove("open");
      }});
      commentModeSheet.querySelectorAll("[data-comment-mode]").forEach((option) => {{
        option.addEventListener("click", () => setCommentMode(option.dataset.commentMode));
      }});
      $("commentModeDone").addEventListener("click", () => commentModeSheet.classList.remove("open"));
      setCommentMode("account");

      $("cancelReplyBtn").addEventListener("click", () => {{
        state.replyToId = "";
        $("replyBanner").classList.remove("open");
      }});
      const commentFilesInput = $("commentFilesInput");
      const commentEmojiPicker = $("commentEmojiPicker");
      const commentAttachMenu = $("commentAttachMenu");
      const commentPendingFiles = $("commentPendingFiles");
      let pendingCommentFiles = [];
      const commonCommentEmojis = "😀 😃 😄 😁 😆 😅 😂 🙂 🙃 😉 😊 😍 🥰 😘 😎 🤔 🤨 😭 😢 😡 🤬 🥳 🤩 🥺 😴 🤯 😱 👀 👍 👎 ❤️ 🧡 💛 💚 💙 💜 🖤 🤍 💔 🔥 ✨ 🎉 🙏 💯 💀 🤝 👏 💪 🫶 🐱 🐶 🍕 🍔 🍟 🍓 ⚡ 🌈".split(" ");
      $("commentEmojiPanel").innerHTML = commonCommentEmojis.map((emoji) => `<button type="button" class="comment-emoji" data-comment-emoji="${{emoji}}">${{emoji}}</button>`).join("");
      const closeCommentPickers = () => {{
        commentEmojiPicker.classList.remove("open");
        commentAttachMenu.classList.remove("open");
        $("commentEmojiToggle").classList.remove("active");
        $("commentAttachToggle").classList.remove("active");
      }};
      const renderPendingCommentFiles = () => {{
        commentPendingFiles.innerHTML = "";
        pendingCommentFiles.forEach((file, idx) => {{
          const chip = document.createElement("span");
          chip.className = "comment-pending-chip";
          chip.textContent = file.name + " ";
          const remove = document.createElement("button");
          remove.type = "button";
          remove.textContent = "×";
          remove.addEventListener("click", () => {{
            pendingCommentFiles.splice(idx, 1);
            renderPendingCommentFiles();
          }});
          chip.appendChild(remove);
          commentPendingFiles.appendChild(chip);
        }});
      }};
      $("commentEmojiToggle").addEventListener("click", () => {{
        const opening = !commentEmojiPicker.classList.contains("open");
        closeCommentPickers();
        if (opening) {{
          commentEmojiPicker.classList.add("open");
          $("commentEmojiToggle").classList.add("active");
        }}
      }});
      $("commentAttachToggle").addEventListener("click", () => {{
        const opening = !commentAttachMenu.classList.contains("open");
        closeCommentPickers();
        if (opening) {{
          commentAttachMenu.classList.add("open");
          $("commentAttachToggle").classList.add("active");
        }}
      }});
      commentEmojiPicker.querySelectorAll("[data-comment-picker-tab]").forEach((tab) => {{
        tab.addEventListener("click", () => {{
          const key = tab.dataset.commentPickerTab;
          commentEmojiPicker.querySelectorAll("[data-comment-picker-tab]").forEach((x) => x.classList.toggle("active", x === tab));
          $("commentEmojiPanel").hidden = key !== "emoji";
          $("commentStickerPanel").hidden = key !== "stickers";
          $("commentGifPanel").hidden = key !== "gif";
        }});
      }});
      $("commentEmojiPanel").addEventListener("click", (event) => {{
        const button = event.target.closest("[data-comment-emoji]");
        if (!button) return;
        const input = $("commentInput");
        input.value += button.dataset.commentEmoji;
        input.focus();
      }});
      commentEmojiPicker.addEventListener("click", (event) => {{
        const pick = event.target.closest("[data-comment-file-kind]");
        if (!pick) return;
        commentFilesInput.accept = pick.dataset.commentFileKind === "gif" ? "image/gif,video/mp4" : "image/webp,image/png,image/gif";
        commentFilesInput.click();
      }});
      commentAttachMenu.addEventListener("click", (event) => {{
        const choice = event.target.closest("[data-comment-accept]");
        if (!choice) return;
        commentFilesInput.accept = choice.dataset.commentAccept;
        commentFilesInput.click();
      }});
      commentFilesInput.addEventListener("change", () => {{
        const selected = Array.from(commentFilesInput.files || []);
        if (pendingCommentFiles.length + selected.length > 5) {{
          showToast("Можно прикрепить не более 5 файлов");
          commentFilesInput.value = "";
          return;
        }}
        pendingCommentFiles.push(...selected);
        renderPendingCommentFiles();
        commentFilesInput.value = "";
        closeCommentPickers();
      }});
      $("commentForm").addEventListener("submit", async (e) => {{
        e.preventDefault();
        if (!state.currentAlbum) return;
        const text = $("commentInput").value.trim();
        if (!text && !pendingCommentFiles.length) return;
        const submitButton = $("commentForm").querySelector('button[type="submit"]');
        submitButton.disabled = true;
        try {{
          let requestBody;
          const requestHeaders = {{}};
          if (pendingCommentFiles.length) {{
            requestBody = new FormData();
            requestBody.append("text", text);
            requestBody.append("reply_to_id", state.replyToId || "");
            requestBody.append("is_anonymous", state.commentMode === "anonymous" ? "true" : "false");
            pendingCommentFiles.forEach((file) => requestBody.append("files", file, file.name));
          }} else {{
            requestHeaders["Content-Type"] = "application/json";
            requestBody = JSON.stringify({{ text, reply_to_id: state.replyToId, is_anonymous: state.commentMode === "anonymous" }});
          }}
          const res = await apiFetch(`/api/albums/${{encodeURIComponent(state.currentAlbum.code)}}/comments`, {{
            method: "POST",
            headers: requestHeaders,
            body: requestBody,
          }});
          state.currentAlbum.comments.push(res.comment);
          $("commentInput").value = "";
          pendingCommentFiles = [];
          renderPendingCommentFiles();
          state.replyToId = "";
          $("replyBanner").classList.remove("open");
          closeCommentPickers();
          renderAlbumPage();
          await refreshLists();
        }} catch (err) {{
          showToast(err.message);
        }} finally {{
          submitButton.disabled = false;
        }}
      }});

      function isVideoFile(file) {{
        const ftype = (file && file.type || "").toLowerCase();
        const fname = (file && file.name || "").toLowerCase();
        return ftype.startsWith("video/") || /\.(mp4|mov|webm|mkv|m4v|avi|3gp)$/i.test(fname);
      }}
      function isAudioFile(file) {{
        const ftype = (file && file.type || "").toLowerCase();
        const fname = (file && file.name || "").toLowerCase();
        return ftype.startsWith("audio/") || /\.(mp3|ogg|wav|m4a|flac|aac|opus)$/i.test(fname);
      }}

      function scoreVideoFrameBrightness(videoEl) {{
        try {{
          const c = document.createElement("canvas");
          c.width = 48;
          c.height = 48;
          const ctx = c.getContext("2d", {{ willReadFrequently: true }});
          ctx.drawImage(videoEl, 0, 0, 48, 48);
          const data = ctx.getImageData(0, 0, 48, 48).data;
          let sum = 0;
          let sumSq = 0;
          const n = data.length / 4;
          for (let i = 0; i < data.length; i += 4) {{
            const y = 0.299 * data[i] + 0.587 * data[i + 1] + 0.114 * data[i + 2];
            sum += y;
            sumSq += y * y;
          }}
          const mean = sum / n;
          const variance = Math.max(0, (sumSq / n) - (mean * mean));
          const std = Math.sqrt(variance);
          // Отсеиваем чёрные и пустые однотонные кадры (fade-in / загрузка)
          if (mean < 18 || std < 8) return mean * 0.15;
          return std * 1.6 + mean * 0.6;
        }} catch (_) {{
          return 10;
        }}
      }}

      function extractVideoThumbnail(objectUrl) {{
        return new Promise((resolve, reject) => {{
          const video = document.createElement("video");
          video.muted = true;
          video.playsInline = true;
          video.setAttribute("playsinline", "");
          video.preload = "auto";
          video.crossOrigin = "anonymous";
          let settled = false;
          let bestCanvas = null;
          let bestScore = -1;
          let probeTimes = [];
          let probeIdx = 0;

          const cleanup = () => {{
            try {{
              video.pause();
              video.removeAttribute("src");
              video.load();
            }} catch (_) {{}}
          }};
          const fail = (msg) => {{
            if (settled) return;
            settled = true;
            clearTimeout(timer);
            cleanup();
            reject(new Error(msg || "Не удалось создать превью видео"));
          }};
          const renderCurrentToCanvas = () => {{
            const vw = video.videoWidth || 0;
            const vh = video.videoHeight || 0;
            if (!vw || !vh) return null;
            const maxSide = 720;
            const scale = Math.min(1, maxSide / Math.max(vw, vh));
            const cw = Math.max(1, Math.round(vw * scale));
            const ch = Math.max(1, Math.round(vh * scale));
            const canvas = document.createElement("canvas");
            canvas.width = cw;
            canvas.height = ch;
            canvas.getContext("2d").drawImage(video, 0, 0, cw, ch);
            return canvas;
          }};
          const finalize = () => {{
            if (settled) return;
            const chosen = bestCanvas || renderCurrentToCanvas();
            if (!chosen) {{
              fail("Не удалось прочитать кадр видео");
              return;
            }}
            try {{
              chosen.toBlob((blob) => {{
                if (settled) return;
                if (!blob || !blob.size) {{
                  fail("Пустой кадр превью");
                  return;
                }}
                settled = true;
                clearTimeout(timer);
                cleanup();
                resolve({{ blob, thumbUrl: URL.createObjectURL(blob) }});
              }}, "image/jpeg", 0.85);
            }} catch (err) {{
              fail("Ошибка захвата кадра видео");
            }}
          }};
          const seekNext = () => {{
            if (settled) return;
            if (probeIdx >= probeTimes.length) {{
              finalize();
              return;
            }}
            const t = probeTimes[probeIdx++];
            try {{ video.currentTime = t; }} catch (_) {{ finalize(); }}
          }};

          const timer = setTimeout(() => {{
            if (bestCanvas || (video.readyState >= 2 && video.videoWidth > 0)) finalize();
            else fail("Превышено время обработки видео");
          }}, 8500);

          video.addEventListener("error", () => fail("Формат видео не поддерживается для превью"));
          video.addEventListener("loadedmetadata", () => {{
            const dur = Number.isFinite(video.duration) && video.duration > 0 ? video.duration : 0;
            if (dur > 1.2) {{
              probeTimes = [
                Math.max(0.25, dur * 0.12),
                Math.max(0.5, dur * 0.28),
                Math.max(0.8, dur * 0.48),
                Math.max(1.0, dur * 0.68),
              ].map((t) => Math.min(Math.max(0.1, dur - 0.1), t));
            }} else if (dur > 0.25) {{
              probeTimes = [dur * 0.25, dur * 0.55];
            }} else {{
              probeTimes = [0.1];
            }}
            seekNext();
          }}, {{ once: true }});

          video.addEventListener("seeked", () => {{
            if (settled) return;
            if (video.videoWidth > 0 && video.videoHeight > 0) {{
              const sc = scoreVideoFrameBrightness(video);
              if (sc > bestScore) {{
                bestScore = sc;
                bestCanvas = renderCurrentToCanvas();
              }}
              // Если кадр уже достаточно яркий и контрастный — не тратим лишнее время
              if (bestScore >= 65) {{
                finalize();
                return;
              }}
            }}
            seekNext();
          }});

          video.src = objectUrl;
          try {{ video.load(); }} catch (_) {{}}
        }});
      }}

      function openUploadVideoModal(objectUrl) {{
        pauseAllVideos();
        const player = $("uploadVideoPlayer");
        player.src = objectUrl;
        player.muted = getVideoMutedPref();
        $("uploadVideoModal").classList.add("open");
      }}
      function closeUploadVideoModal() {{
        const player = $("uploadVideoPlayer");
        try {{
          player.pause();
          player.removeAttribute("src");
          player.load();
        }} catch (_) {{}}
        $("uploadVideoModal").classList.remove("open");
      }}
      $("uploadVideoCloseBtn").addEventListener("click", closeUploadVideoModal);
      $("uploadVideoModal").addEventListener("click", (e) => {{
        if (e.target === $("uploadVideoModal")) closeUploadVideoModal();
      }});

      async function generateUploadThumb(entry) {{
        entry.thumbStatus = "loading";
        entry.thumbError = "";
        renderUploadPreview();
        try {{
          const res = await extractVideoThumbnail(entry.url);
          if (entry.thumbUrl) URL.revokeObjectURL(entry.thumbUrl);
          entry.thumbBlob = res.blob;
          entry.thumbUrl = res.thumbUrl;
          entry.thumbStatus = "ready";
        }} catch (err) {{
          entry.thumbBlob = null;
          entry.thumbStatus = "error";
          entry.thumbError = (err && err.message) || "Ошибка создания превью";
        }}
        renderUploadPreview();
      }}

      function openUploadEntryEditor(entry) {{
        if (!entry || entry.isAudio) return;
        pauseAllVideos();
        if (!window.FrankPhotoEditor) {{
          showToast("Редактор ещё загружается, попробуйте через секунду");
          return;
        }}
        window.FrankPhotoEditor.open({{
          localMode: true,
          albumCode: "upload_draft",
          mediaIndex: state.uploadFiles.indexOf(entry),
          mediaType: entry.isVideo ? "video" : "photo",
          filename: (entry.file && entry.file.name) || (entry.isVideo ? "video.mp4" : "photo.png"),
          projectId: `upload:${{(entry.file && entry.file.name) || "media"}}:${{(entry.file && entry.file.size) || 0}}`,
          mediaUrl: entry.url,
          thumbUrl: entry.thumbUrl || "",
          initData: state.initData || "",
          authToken: state.authToken || "",
          showToast,
          onLocalSaved: (res) => {{
            if (!res || !res.blob) return;
            const newName = res.filename || (entry.file && entry.file.name) || (entry.isVideo ? "edited.webm" : "edited.png");
            const newFile = new File([res.blob], newName, {{ type: res.blob.type || (entry.isVideo ? "video/webm" : "image/png"), lastModified: Date.now() }});
            try {{ if (entry.url) URL.revokeObjectURL(entry.url); }} catch (_) {{}}
            entry.file = newFile;
            entry.url = URL.createObjectURL(newFile);
            entry.uploadId = "";
            entry.uploadedThumbId = "";
            entry.uploadedChunks = new Set();
            entry.uploadState = "pending";
            entry.uploadProgressText = "";
            entry.uploadError = "";
            if (entry.isVideo) {{
              if (res.thumbBlob) {{
                try {{ if (entry.thumbUrl) URL.revokeObjectURL(entry.thumbUrl); }} catch (_) {{}}
                entry.thumbBlob = res.thumbBlob;
                entry.thumbUrl = URL.createObjectURL(res.thumbBlob);
                entry.thumbStatus = "ready";
                entry.thumbError = "";
              }} else {{
                generateUploadThumb(entry);
              }}
            }}
            renderUploadPreview();
            showToast("Изменения применены к файлу");
          }},
        }});
      }}

      function renderUploadPreview() {{
        const list = $("uploadPreviewList");
        list.innerHTML = "";
        state.uploadFiles.forEach((entry, idx) => {{
          const card = document.createElement("div");
          card.className = "upload-item";
          const isVid = Boolean(entry.isVideo);
          const isAud = Boolean(entry.isAudio);
          let previewBody = "";
          if (isVid) {{
            if (entry.thumbStatus === "ready" && entry.thumbUrl) {{
              previewBody = `
                <img src="${{entry.thumbUrl}}" alt="Превью видео" />
                <button type="button" class="upload-play-btn" title="Проверить видео">${{iconSvg("play", "ic")}}</button>
              `;
            }} else if (entry.thumbStatus === "error") {{
              previewBody = `
                <video class="upload-video-preview" src="${{entry.url}}#t=0.1" muted playsinline preload="metadata"></video>
                <div class="upload-thumb-err">
                  <span>${{escapeHtml(entry.thumbError || "Ошибка превью")}}</span>
                  <button type="button" class="upload-thumb-retry">Повторить</button>
                </div>
              `;
            }} else {{
              previewBody = `
                <video class="upload-video-preview" src="${{entry.url}}#t=0.1" muted playsinline preload="metadata"></video>
                <span class="upload-thumb-status">Создаём превью…</span>
              `;
            }}
          }} else if (isAud) {{
            previewBody = `<div class="media-placeholder" style="aspect-ratio:1/1;">${{iconSvg("music", "ic ic-lg")}}<span style="word-break:break-word;">${{escapeHtml(entry.file.name.slice(0, 28))}}</span></div>`;
          }} else {{
            previewBody = `<img src="${{entry.url}}" alt="" />`;
          }}
          let upBadge = "";
          if (entry.uploadState === "uploaded") {{
            upBadge = `<span class="upload-thumb-status" style="background:rgba(22,163,74,0.88);color:#fff;">Загружено</span>`;
          }} else if (entry.uploadState === "uploading") {{
            upBadge = `<span class="upload-thumb-status">${{escapeHtml(entry.uploadProgressText || "Загрузка…")}}</span>`;
          }} else if (entry.uploadState === "error") {{
            upBadge = `<div class="upload-thumb-err"><span>${{escapeHtml(entry.uploadError || "Сбой сети при загрузке")}}</span></div>`;
          }}
          const editMediaBtnHtml = !isAud
            ? `<button type="button" class="upload-edit-media-btn" title="Редактировать" aria-label="Редактировать">${{iconSvg("edit", "ic")}}</button>`
            : "";
          card.innerHTML = `
            ${{previewBody}}
            ${{editMediaBtnHtml}}
            ${{upBadge}}
            <button type="button" class="card-delete-x" title="Убрать">${{iconSvg("close", "ic ic-sm")}}</button>
          `;
          const editMediaBtn = card.querySelector(".upload-edit-media-btn");
          if (editMediaBtn) {{
            editMediaBtn.addEventListener("click", (e) => {{
              e.stopPropagation();
              openUploadEntryEditor(entry);
            }});
          }}
          const playBtn = card.querySelector(".upload-play-btn");
          if (playBtn) {{
            playBtn.addEventListener("click", (e) => {{
              e.stopPropagation();
              openUploadVideoModal(entry.url);
            }});
          }}
          const retryBtn = card.querySelector(".upload-thumb-retry");
          if (retryBtn) {{
            retryBtn.addEventListener("click", (e) => {{
              e.stopPropagation();
              generateUploadThumb(entry);
            }});
          }}
          card.querySelector(".card-delete-x").addEventListener("click", () => {{
            URL.revokeObjectURL(entry.url);
            if (entry.thumbUrl) URL.revokeObjectURL(entry.thumbUrl);
            state.uploadFiles.splice(idx, 1);
            renderUploadPreview();
          }});
          list.appendChild(card);
        }});
      }}

      function renderCoverPreview() {{
        if (state.coverFile && state.coverPreviewUrl) {{
          $("coverPreviewImg").src = state.coverPreviewUrl;
          $("coverPreviewWrap").style.display = "block";
          $("setCoverBtn").innerHTML = `${{iconSvg("edit")}} Изменить обложку`;
        }} else {{
          $("coverPreviewWrap").style.display = "none";
          $("coverPreviewImg").src = "";
          $("setCoverBtn").innerHTML = `${{iconSvg("upload")}} Поставить обложку`;
        }}
      }}

      $("setCoverBtn").addEventListener("click", () => $("coverFileInput").click());
      $("coverFileInput").addEventListener("change", (e) => {{
        const file = e.target.files && e.target.files[0];
        if (!file) return;
        if (state.coverPreviewUrl) URL.revokeObjectURL(state.coverPreviewUrl);
        state.coverFile = file;
        state.coverPreviewUrl = URL.createObjectURL(file);
        e.target.value = "";
        renderCoverPreview();
      }});
      $("clearCoverBtn").addEventListener("click", () => {{
        if (state.coverPreviewUrl) URL.revokeObjectURL(state.coverPreviewUrl);
        state.coverFile = null;
        state.coverPreviewUrl = "";
        renderCoverPreview();
      }});

      if ($("uploadAddPlusBtn")) $("uploadAddPlusBtn").addEventListener("click", () => $("fileInput").click());

      $("fileInput").addEventListener("change", (e) => {{
        const files = Array.from(e.target.files || []);
        let added = 0;
        let skippedDup = 0;
        files.forEach((file) => {{
          const isDup = state.uploadFiles.some((ex) =>
            ex.file && ex.file.name === file.name && ex.file.size === file.size && ex.file.lastModified === file.lastModified
          );
          if (isDup) {{
            skippedDup += 1;
            return;
          }}
          const isVid = isVideoFile(file);
          const isAud = isAudioFile(file);
          const entry = {{
            file,
            url: URL.createObjectURL(file),
            isVideo: isVid,
            isAudio: isAud,
            thumbStatus: isVid ? "loading" : "none",
            thumbBlob: null,
            thumbUrl: "",
            thumbError: "",
            uploadId: "",
            uploadedThumbId: "",
            uploadedChunks: new Set(),
            uploadState: "pending",
            uploadProgressText: "",
            uploadError: "",
          }};
          state.uploadFiles.push(entry);
          added += 1;
          if (isVid) generateUploadThumb(entry);
        }});
        e.target.value = "";
        renderUploadPreview();
        if (skippedDup > 0) showToast("Дубликат файла пропущен");
      }});

      function resetUploadForm() {{
        closeUploadVideoModal();
        state.uploadFiles.forEach((f) => {{
          URL.revokeObjectURL(f.url);
          if (f.thumbUrl) URL.revokeObjectURL(f.thumbUrl);
        }});
        state.uploadFiles = [];
        state.coverIndex = 0;
        if (state.coverPreviewUrl) URL.revokeObjectURL(state.coverPreviewUrl);
        state.coverFile = null;
        state.coverPreviewUrl = "";
        $("uploadTitle").value = "";
        $("uploadGame").value = "";
        $("uploadHashtags").value = "";
        $("uploadTagSuggest").innerHTML = "";
        $("uploadDesc").value = "";
        autoResizeTextarea($("uploadDesc"));
        $("coverFileInput").value = "";
        renderCoverPreview();
        renderUploadPreview();
      }}

      $("cancelUploadBtn").addEventListener("click", () => {{
        state.uploadAborted = true;
        if (state.uploadActiveXhr) {{
          try {{ state.uploadActiveXhr.abort(); }} catch (_) {{}}
          state.uploadActiveXhr = null;
          showToast("Загрузка отменена");
          return;
        }}
        resetUploadForm();
        switchView("feed", "Лента");
      }});

      $("publishBtn").addEventListener("click", async () => {{
        if (!state.uploadFiles.length) {{
          showToast("Выберите хотя бы один файл");
          return;
        }}
        // Если для видео ещё создаётся превью — ждём завершения (до 4с)
        const pendingVids = state.uploadFiles.filter((e) => e.isVideo && e.thumbStatus === "loading");
        if (pendingVids.length) {{
          $("publishBtn").disabled = true;
          $("publishBtn").textContent = "Готовим превью видео…";
          const startWait = Date.now();
          while (state.uploadFiles.some((e) => e.isVideo && e.thumbStatus === "loading") && (Date.now() - startWait) < 4500) {{
            await new Promise((r) => setTimeout(r, 150));
          }}
        }}
        const failedVids = state.uploadFiles.filter((e) => e.isVideo && e.thumbStatus === "error" && !state.coverFile);
        if (failedVids.length) {{
          $("publishBtn").disabled = false;
          $("publishBtn").textContent = "Опубликовать альбом";
          showToast("Нажмите «Повторить» на видео с ошибкой превью или выберите обложку");
          return;
        }}
        const btn = $("publishBtn");
        btn.disabled = true;
        const total = state.uploadFiles.length;
        // Искусственных ограничений размера файлов нет — всё загружается потоково по 2 МБ

        const sendBinaryChunk = (url, blobPart, onPct) => new Promise((resolve, reject) => {{
          const xhr = new XMLHttpRequest();
          xhr.open("POST", url);
          if (state.initData) xhr.setRequestHeader("X-Telegram-Init-Data", state.initData);
          if (state.authToken) xhr.setRequestHeader("X-Telegram-Auth-Token", state.authToken);
          xhr.setRequestHeader("Content-Type", "application/octet-stream");
          xhr.upload.onprogress = (ev) => {{
            if (ev.lengthComputable && typeof onPct === "function") {{
              onPct(ev.loaded / Math.max(1, ev.total));
            }}
          }};
          xhr.onload = () => {{
            let parsed = null;
            try {{ parsed = JSON.parse(xhr.responseText); }} catch (_) {{}}
            if (xhr.status >= 200 && xhr.status < 300) resolve(parsed);
            else {{
              const err = new Error((parsed && parsed.error) || (xhr.status >= 500 ? "Сервер временно занят — повторная попытка…" : "Не удалось передать фрагмент файла"));
              err.status = xhr.status;
              err.code = (parsed && parsed.code) || "";
              reject(err);
            }}
          }};
          xhr.onabort = () => reject(new Error("Загрузка отменена"));
          xhr.onerror = () => reject(new Error("Потеряно соединение при передаче файла"));
          state.uploadActiveXhr = xhr;
          xhr.onloadend = () => {{ if (state.uploadActiveXhr === xhr) state.uploadActiveXhr = null; }};
          xhr.send(blobPart);
        }});

        async function uploadBlobResumable(blob, filename, mimeType, stateHolder, onProgress) {{
          for (let sessionAttempt = 0; sessionAttempt < 2; sessionAttempt++) {{
            if (!stateHolder.uploadId) {{
              let initRes = null;
              let initErr = null;
              for (let ia = 0; ia < 5; ia++) {{
                if (state.uploadAborted) throw new Error("Загрузка отменена");
                try {{
                  initRes = await apiFetch("/api/uploads/init", {{
                    method: "POST",
                    headers: {{ "Content-Type": "application/json" }},
                    body: JSON.stringify({{
                      filename: filename || "media.bin",
                      mime_type: mimeType || blob.type || "application/octet-stream",
                      total_size: blob.size,
                    }}),
                  }});
                  break;
                }} catch (err) {{
                  initErr = err;
                  const stCode = err && err.status;
                  if (stCode && stCode < 500 && stCode !== 429) throw err;
                  if (ia < 4) {{
                    if (typeof onProgress === "function") onProgress(0);
                    await new Promise((r) => setTimeout(r, 2000 * (ia + 1)));
                  }}
                }}
              }}
              if (!initRes) throw (initErr || new Error("Сервер временно занят — нажмите «Продолжить загрузку»"));
              stateHolder.uploadId = initRes.upload_id;
              stateHolder.chunkSize = initRes.chunk_size || (2 * 1024 * 1024);
              stateHolder.totalChunks = initRes.total_chunks || Math.max(1, Math.ceil(blob.size / stateHolder.chunkSize));
              if (!(stateHolder.uploadedChunks instanceof Set)) stateHolder.uploadedChunks = new Set();
            }}
            const csize = stateHolder.chunkSize || (2 * 1024 * 1024);
            const totalChunks = stateHolder.totalChunks || Math.max(1, Math.ceil(blob.size / csize));
            let needSessionReset = false;
            for (let ci = 0; ci < totalChunks; ci++) {{
              if (state.uploadAborted) throw new Error("Загрузка отменена");
              if (stateHolder.uploadedChunks.has(ci)) continue;
              const start = ci * csize;
              const end = Math.min(blob.size, start + csize);
              const slice = blob.slice(start, end);
              let sentOk = false;
              let lastErr = null;
              for (let attempt = 0; attempt < 5; attempt++) {{
                try {{
                  await sendBinaryChunk(
                    `/api/uploads/${{encodeURIComponent(stateHolder.uploadId)}}/chunk?index=${{ci}}`,
                    slice,
                    (frac) => {{
                      if (typeof onProgress === "function") {{
                        const overall = Math.min(99, Math.round(((ci + frac) / totalChunks) * 100));
                        onProgress(overall);
                      }}
                    }}
                  );
                  stateHolder.uploadedChunks.add(ci);
                  sentOk = true;
                  break;
                }} catch (err) {{
                  lastErr = err;
                  const st = err && err.status;
                  const code = (err && err.code) || "";
                  if (st === 410 || code === "session_expired" || (st === 400 && /Сессия загрузки/i.test((err && err.message) || ""))) {{
                    needSessionReset = true;
                    break;
                  }}
                  if (attempt < 4) await new Promise((r) => setTimeout(r, 1800 * (attempt + 1)));
                }}
              }}
              if (needSessionReset) break;
              if (!sentOk) throw (lastErr || new Error("Сервер временно занят — нажмите «Продолжить загрузку»"));
            }}
            if (needSessionReset && sessionAttempt === 0) {{
              stateHolder.uploadId = "";
              stateHolder.uploadedChunks = new Set();
              continue;
            }}
            if (needSessionReset) throw new Error("Сессия загрузки сбросилась — нажмите «Продолжить загрузку»");
            if (typeof onProgress === "function") onProgress(100);
            return stateHolder.uploadId;
          }}
        }}

        state.uploadAborted = false;
        let hadError = false;
        try {{
          // 1. Загружаем обложку альбома, если выбрана вручную
          let coverUploadId = state.coverUploadId || "";
          if (state.coverFile && !coverUploadId) {{
            const covHolder = {{ uploadId: "", uploadedChunks: new Set() }};
            btn.textContent = "Загрузка обложки…";
            coverUploadId = await uploadBlobResumable(state.coverFile, state.coverFile.name, state.coverFile.type, covHolder);
            state.coverUploadId = coverUploadId;
          }}

          // 2. Пошагово загружаем все файлы смешанного альбома (фото + видео любой величины без сжатия)
          for (let i = 0; i < state.uploadFiles.length; i++) {{
            const entry = state.uploadFiles[i];
            if (entry.uploadState === "uploaded" && entry.uploadId) continue;
            entry.uploadState = "uploading";
            entry.uploadError = "";
            entry.uploadProgressText = "0%";
            renderUploadPreview();
            try {{
              await uploadBlobResumable(entry.file, entry.file.name, entry.file.type, entry, (pct) => {{
                entry.uploadProgressText = `${{pct}}%`;
                btn.textContent = `Файл ${{i + 1}}/${{total}}: ${{pct}}%…`;
              }});
              if (entry.thumbBlob && !entry.uploadedThumbId) {{
                const thHolder = {{ uploadId: "", uploadedChunks: new Set() }};
                entry.uploadedThumbId = await uploadBlobResumable(entry.thumbBlob, `thumb_${{i}}.jpg`, "image/jpeg", thHolder);
              }}
              entry.uploadState = "uploaded";
              entry.uploadProgressText = "100%";
              renderUploadPreview();
            }} catch (fileErr) {{
              entry.uploadState = "error";
              entry.uploadError = (fileErr && fileErr.message) ? fileErr.message : "Ошибка загрузки файла";
              hadError = true;
              renderUploadPreview();
              // Не сбрасываем остальные выбранные файлы: продолжаем загружать остальные, чтобы пользователь мог повторить только сбойный
            }}
          }}

          if (hadError) {{
            showToast("Часть файлов не загрузилась. Нажмите «Продолжить загрузку» или уберите сбойный файл.");
            return;
          }}

          // 3. Финальная фоновая публикация альбома в исходном качестве (без HTTP-таймаутов Render)
          const pollPublishJob = async (jobId) => {{
            let pollErrs = 0;
            const startedAt = Date.now();
            while ((Date.now() - startedAt) < 10 * 60 * 1000) {{
              await new Promise((r) => setTimeout(r, 1500));
              try {{
                const st = await apiFetch(`/api/uploads/jobs/${{encodeURIComponent(jobId)}}`);
                pollErrs = 0;
                const job = st && st.job;
                if (!job) throw new Error("Сервер не вернул статус публикации");
                if (job.progress_text) btn.textContent = job.progress_text;
                if (job.status === "ready" && job.album) return job.album;
                if (job.status === "error") throw new Error(job.error || "Ошибка сохранения публикации");
              }} catch (pe) {{
                pollErrs += 1;
                if (pe && pe.status && pe.status < 500 && pe.status !== 429) throw pe;
                if (pollErrs >= 5) throw pe;
              }}
            }}
            throw new Error("Публикация занимает слишком много времени. Нажмите «Продолжить загрузку».");
          }};

          const runPublish = async (allowReupload) => {{
            btn.textContent = "Сохранение публикации…";
            try {{
              const pubRes = await apiFetch("/api/uploads/publish", {{
                method: "POST",
                headers: {{ "Content-Type": "application/json" }},
                body: JSON.stringify({{
                  title: $("uploadTitle").value.trim(),
                  game: $("uploadGame").value.trim(),
                  hashtags: $("uploadHashtags").value.trim(),
                  description: $("uploadDesc").value.trim(),
                  cover_index: 0,
                  cover_upload_id: coverUploadId,
                  visibility: state.uploadVisibility,
                  allow_download: $("uploadAllowDownload").checked,
                  items: state.uploadFiles.map((e) => ({{
                    upload_id: e.uploadId,
                    thumb_upload_id: e.uploadedThumbId || "",
                  }})),
                }}),
              }});
              if (pubRes && pubRes.album) return pubRes.album;
              if (pubRes && pubRes.job && pubRes.job.job_id) {{
                return await pollPublishJob(pubRes.job.job_id);
              }}
              throw new Error("Неожиданный ответ сервера при публикации");
            }} catch (pubErr) {{
              if (allowReupload && pubErr && pubErr.code === "session_expired") {{
                const expSet = new Set((pubErr.data && pubErr.data.expired_ids) || []);
                if (coverUploadId && expSet.has(coverUploadId) && state.coverFile) {{
                  coverUploadId = "";
                  state.coverUploadId = "";
                  const covHolder = {{ uploadId: "", uploadedChunks: new Set() }};
                  btn.textContent = "Повторная загрузка обложки…";
                  coverUploadId = await uploadBlobResumable(state.coverFile, state.coverFile.name, state.coverFile.type, covHolder);
                  state.coverUploadId = coverUploadId;
                }}
                for (let k = 0; k < state.uploadFiles.length; k++) {{
                  const ent = state.uploadFiles[k];
                  if (expSet.size === 0 || expSet.has(ent.uploadId)) {{
                    ent.uploadId = "";
                    ent.uploadedChunks = new Set();
                    ent.uploadState = "uploading";
                    renderUploadPreview();
                    await uploadBlobResumable(ent.file, ent.file.name, ent.file.type, ent, (pct) => {{
                      ent.uploadProgressText = `${{pct}}%`;
                      btn.textContent = `Повтор ${{k + 1}}/${{total}}: ${{pct}}%…`;
                    }});
                    ent.uploadState = "uploaded";
                    ent.uploadProgressText = "100%";
                    renderUploadPreview();
                  }}
                }}
                return await runPublish(false);
              }}
              throw pubErr;
            }}
          }};

          const createdAlbum = await runPublish(true);
          const albumCode = createdAlbum.code;
          state.coverUploadId = "";
          resetUploadForm();
          showToast("Публикация добавлена!");
          await refreshLists();
          await openAlbum(albumCode);
        }} catch (err) {{
          hadError = true;
          showToast((err && err.message) || "Не удалось завершить публикацию. Попробуйте продолжить загрузку.");
        }} finally {{
          btn.disabled = false;
          const hasPartial = state.uploadFiles.some((e) => e.uploadState === "error" || e.uploadState === "uploaded");
          btn.textContent = (hadError && hasPartial) ? "Продолжить загрузку" : "Опубликовать альбом";
        }}
      }});

      function askConfirm(title, text, onOk) {{
        $("confirmTitle").textContent = title;
        $("confirmText").textContent = text;
        state.confirmAction = onOk;
        $("confirmModal").classList.add("open");
      }}
      $("confirmCancelBtn").addEventListener("click", () => {{
        state.confirmAction = null;
        $("confirmModal").classList.remove("open");
      }});
      $("confirmOkBtn").addEventListener("click", async () => {{
        const fn = state.confirmAction;
        const okBtn = $("confirmOkBtn");
        state.confirmAction = null;
        if (fn) {{
          okBtn.disabled = true;
          okBtn.textContent = "Удаление…";
          try {{
            await fn();
          }} catch (err) {{
            showToast(err.message);
          }} finally {{
            okBtn.disabled = false;
            okBtn.textContent = "Удалить";
            $("confirmModal").classList.remove("open");
          }}
        }} else {{
          $("confirmModal").classList.remove("open");
        }}
      }});

      function openMovePhotoModal(photoIdx) {{
        if (!state.currentAlbum) return;
        const others = (state.mine || []).filter((a) => a.code !== state.currentAlbum.code);
        const list = $("movePhotoList");
        list.innerHTML = "";
        if (!others.length) {{
          list.innerHTML = `<div style="font-size:13.5px;color:var(--muted);padding:8px 0;">У вас пока нет других альбомов. Создайте второй альбом, чтобы перемещать фото.</div>`;
        }} else {{
          others.forEach((a) => {{
            const b = document.createElement("button");
            b.type = "button";
            b.className = "move-album-opt";
            b.innerHTML = `<span>${{escapeHtml(a.title || "Альбом")}}</span><span style="color:var(--muted);font-size:12px;">${{a.count}} фото</span>`;
            b.addEventListener("click", async () => {{
              try {{
                const res = await apiFetch(`/api/albums/${{encodeURIComponent(state.currentAlbum.code)}}/move-photo`, {{
                  method: "POST",
                  headers: {{ "Content-Type": "application/json" }},
                  body: JSON.stringify({{ photo_index: photoIdx, target_code: a.code }}),
                }});
                $("movePhotoModal").classList.remove("open");
                state.albumCache.clear();
                showToast(`Перемещено в «${{a.title || "Альбом"}}»`);
                await refreshLists();
                if (res.source_deleted) {{
                  $("editModal").classList.remove("open");
                  await openAlbum(a.code, 0);
                }} else {{
                  state.currentAlbum = res.source_album;
                  state.currentPhotoIdx = Math.min(state.currentPhotoIdx, Math.max(0, (res.source_album.photos || []).length - 1));
                  renderEditPhotosGrid();
                  renderAlbumPage();
                }}
              }} catch (err) {{
                showToast(err.message);
              }}
            }});
            list.appendChild(b);
          }});
        }}
        $("movePhotoModal").classList.add("open");
      }}
      $("movePhotoCancelBtn").addEventListener("click", () => $("movePhotoModal").classList.remove("open"));


      document.querySelectorAll("[data-feed-tab]").forEach((chip) => {{
        chip.addEventListener("click", async () => {{
          const t = chip.dataset.feedTab || "for_you";
          state.feedTab = t;
          state.lastViewSource = t === "for_you" ? "recommendations" : "feed";
          document.querySelectorAll("[data-feed-tab]").forEach((c) => c.classList.toggle("active", c.dataset.feedTab === t));
          $("trendWindowBar").style.display = t === "trending" ? "flex" : "none";
          await refreshLists(false);
        }});
      }});

      document.querySelectorAll("[data-window]").forEach((chip) => {{
        chip.addEventListener("click", async () => {{
          const w = chip.dataset.window || "24h";
          state.trendWindow = w;
          document.querySelectorAll("[data-window]").forEach((c) => c.classList.toggle("active", c.dataset.window === w));
          await refreshLists(false);
        }});
      }});

      $("clearTagFilterBtn").addEventListener("click", async () => {{
        state.activeTag = "";
        await refreshLists(false);
      }});

      $("loadMoreFeedBtn").addEventListener("click", () => refreshLists(true));

      let _searchDebTimer = null;
      $("feedSearch").addEventListener("input", (e) => {{
        state.searchQuery = e.target.value || "";
        state.lastViewSource = state.searchQuery.trim() ? "search" : (state.feedTab === "for_you" ? "recommendations" : "feed");
        if (_searchDebTimer) clearTimeout(_searchDebTimer);
        _searchDebTimer = setTimeout(() => refreshLists(false), 220);
      }});

      $("albumAuthor").addEventListener("click", () => {{
        if (state.currentAlbum && state.currentAlbum.owner_id) {{
          openAuthorProfile(state.currentAlbum.owner_id);
        }}
      }});

      $("authorFollowBtn").addEventListener("click", async () => {{
        if (!state.user) {{
          showToast("Войдите через Telegram, чтобы подписываться");
          return;
        }}
        if (!state.currentAuthorId) return;
        try {{
          const res = await apiFetch(`/api/authors/${{state.currentAuthorId}}/follow`, {{ method: "POST" }});
          const fBtn = $("authorFollowBtn");
          fBtn.classList.toggle("primary", !res.is_following);
          fBtn.innerHTML = res.is_following ? `${{iconSvg("check", "ic ic-sm")}} Вы подписаны` : `${{iconSvg("user-plus", "ic ic-sm")}} Подписаться`;
          showToast(res.is_following ? "Вы подписались на автора" : "Подписка отменена");
          openAuthorProfile(state.currentAuthorId);
        }} catch (err) {{
          showToast(err.message);
        }}
      }});

      $("hideAlbumBtn").addEventListener("click", async () => {{
        if (!state.currentAlbum || !state.user) return;
        try {{
          await apiFetch(`/api/albums/${{encodeURIComponent(state.currentAlbum.code)}}/hide`, {{ method: "POST" }});
          showToast("Публикация скрыта из рекомендаций");
          switchView("feed", "Лента");
          await refreshLists(false);
        }} catch (err) {{
          showToast(err.message);
        }}
      }});

      $("reportAlbumBtn").addEventListener("click", () => {{
        if (!state.currentAlbum || !state.user) return;
        askConfirm("Пожаловаться на публикацию?", "Жалоба будет отправлена администратору, а пост скроется из вашей ленты рекомендаций.", async () => {{
          await apiFetch(`/api/albums/${{encodeURIComponent(state.currentAlbum.code)}}/report`, {{
            method: "POST",
            headers: {{ "Content-Type": "application/json" }},
            body: JSON.stringify({{ reason: "Жалоба пользователя" }}),
          }});
          showToast("Жалоба отправлена");
          switchView("feed", "Лента");
          await refreshLists(false);
        }});
      }});

      function bindTagAutocomplete(inputEl, boxEl) {{
        let deb = null;
        const refresh = async () => {{
          const raw = inputEl.value || "";
          const parts = raw.split(/[\s,;]+/);
          const cur = (parts[parts.length - 1] || "").replace(/^#/, "").trim();
          try {{
            const info = await apiFetch(`/api/hashtags?prefix=${{encodeURIComponent(cur)}}`);
            const existing = new Set(parts.map((x) => x.replace(/^#/, "").toLowerCase()));
            boxEl.innerHTML = "";
            (info.suggestions || []).filter((t) => !existing.has(t)).slice(0, 6).forEach((t) => {{
              const b = document.createElement("button");
              b.type = "button";
              b.className = "tag-pill";
              b.textContent = `#${{t}}`;
              b.addEventListener("click", () => {{
                const kept = parts.slice(0, -1).filter(Boolean);
                kept.push(`#${{t}}`);
                inputEl.value = kept.join(" ") + " ";
                inputEl.focus();
                refresh();
              }});
              boxEl.appendChild(b);
            }});
          }} catch (_) {{}}
        }};
        inputEl.addEventListener("focus", refresh);
        inputEl.addEventListener("input", () => {{
          if (deb) clearTimeout(deb);
          deb = setTimeout(refresh, 160);
        }});
      }}
      bindTagAutocomplete($("uploadHashtags"), $("uploadTagSuggest"));
      bindTagAutocomplete($("editHashtagsInput"), $("editTagSuggest"));

      function handleBackNavigation() {{
        if ($("lightbox").classList.contains("open")) {{
          closeLightbox();
          syncTelegramBackButton();
          return;
        }}
        const titles = {{
          feed: "Лента",
          saved: "Сохранённое",
          upload: "Загрузить",
          profile: "Профиль",
        }};
        const back = titles[state.previousTab] ? state.previousTab : "feed";
        switchView(back, titles[back] || "Лента");
      }}

      $("headerBackBtn").addEventListener("click", handleBackNavigation);

      document.querySelectorAll(".tab-btn").forEach((btn) => {{
        btn.addEventListener("click", () => {{
          const tab = btn.dataset.tab;
          const titles = {{
            feed: "Лента",
            saved: "Сохранённое",
            upload: "Загрузить",
            profile: "Профиль",
          }};
          switchView(tab, titles[tab] || "Лента");
        }});
      }});
      $("userChip").addEventListener("click", () => {{
        if (state.currentView !== "profile") state.previousTab = state.currentView;
        switchView("profile", "Профиль");
      }});

      $("albumErrorHomeBtn").addEventListener("click", () => {{
        $("albumErrorBox").style.display = "none";
        switchView("feed", "Лента");
      }});

      function extractStartParam() {{
        const tgApp = getTelegramWebApp();
        if (tgApp && tgApp.initDataUnsafe && tgApp.initDataUnsafe.start_param) {{
          return String(tgApp.initDataUnsafe.start_param).trim();
        }}
        const urlParams = new URLSearchParams(window.location.search);
        const fromQuery = urlParams.get("tgWebAppStartParam")
          || urlParams.get("startapp")
          || urlParams.get("album");
        if (fromQuery) return String(fromQuery).trim();
        try {{
          const hash = (window.location.hash || "").replace(/^#/, "");
          if (hash) {{
            const hp = new URLSearchParams(hash);
            if (hp.get("tgWebAppStartParam")) return String(hp.get("tgWebAppStartParam")).trim();
            const rawTgData = hp.get("tgWebAppData");
            if (rawTgData) {{
              const inner = new URLSearchParams(rawTgData);
              if (inner.get("start_param")) return String(inner.get("start_param")).trim();
            }}
          }}
        }} catch (_) {{}}
        if ((INITIAL_CODE || "").trim()) return String(INITIAL_CODE).trim();
        const pathMatch = /^\/(?:a|album)\/([^\/?#]+)/i.exec(window.location.pathname || "");
        if (pathMatch && pathMatch[1]) {{
          try {{ return decodeURIComponent(pathMatch[1]).trim(); }} catch (_) {{ return pathMatch[1].trim(); }}
        }}
        return "";
      }}


      // ===== v50: Система кастомных эмодзи, рамок аватаров, профилей TikTok, редактора и комментариев профиля =====
      const PROFILE_FRAMES = [
        {{ id: "", label: "Без рамки" }},
        {{ id: "neon_cyan", label: "Неон" }},
        {{ id: "gold_crown", label: "Золото" }},
        {{ id: "fire_ring", label: "Огонь" }},
        {{ id: "cyber_rgb", label: "Кибер RGB" }},
        {{ id: "crystal_ice", label: "Кристалл" }},
        {{ id: "sakura", label: "Сакура" }},
      ];
      const BANNER_PRESETS = [
        {{ id: "", label: "Стандарт", css: "linear-gradient(135deg, #1b2234 0%, #14141c 55%, #241935 100%)" }},
        {{ id: "cyber", label: "Кибер", css: "linear-gradient(135deg, #0ea5e9 0%, #6366f1 50%, #ec4899 100%)" }},
        {{ id: "sunset", label: "Закат", css: "linear-gradient(135deg, #f97316 0%, #ef4444 55%, #7c3aed 100%)" }},
        {{ id: "emerald", label: "Изумруд", css: "linear-gradient(135deg, #059669 0%, #0d9488 50%, #0284c7 100%)" }},
        {{ id: "gold", label: "Золото", css: "linear-gradient(135deg, #d97706 0%, #b45309 50%, #1f2937 100%)" }},
        {{ id: "midnight", label: "Космос", css: "linear-gradient(135deg, #0f172a 0%, #312e81 55%, #581c87 100%)" }},
      ];
      const BG_PRESETS = [
        {{ id: "", label: "Без фона", css: "none" }},
        {{ id: "aurora", label: "Аврора", css: "radial-gradient(circle at 20% 20%, rgba(56,189,248,0.45), transparent 60%), radial-gradient(circle at 80% 80%, rgba(168,85,247,0.45), transparent 60%)" }},
        {{ id: "ember", label: "Огонь", css: "radial-gradient(circle at 30% 10%, rgba(249,115,22,0.5), transparent 55%), radial-gradient(circle at 75% 85%, rgba(239,68,68,0.45), transparent 60%)" }},
        {{ id: "mint", label: "Мята", css: "radial-gradient(circle at 20% 80%, rgba(16,185,129,0.45), transparent 60%), radial-gradient(circle at 85% 20%, rgba(6,182,212,0.45), transparent 60%)" }},
        {{ id: "rose", label: "Роза", css: "radial-gradient(circle at 50% 0%, rgba(244,114,182,0.45), transparent 65%)" }},
      ];
      const PROFILE_THEMES = ["", "#38BDF8", "#A855F7", "#F43F5E", "#10B981", "#F59E0B", "#EC4899"];
      const CUSTOM_EMOJIS = [
        {{ token: ":verified:", fallback: "✓", anim: false, svg: '<svg viewBox="0 0 24 24" width="18" height="18"><circle cx="12" cy="12" r="10" fill="#38bdf8"/><path d="M7.5 12.5l3 3 6-6.5" fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>' }},
        {{ token: ":crown:", fallback: "👑", anim: true, svg: '<svg viewBox="0 0 24 24" width="18" height="18"><path d="M3 18h18l-1.5-10-4.5 4-3-6-3 6-4.5-4L3 18z" fill="#fbbf24" stroke="#f59e0b" stroke-width="1.2"/></svg>' }},
        {{ token: ":spark:", fallback: "✨", anim: true, svg: '<svg viewBox="0 0 24 24" width="18" height="18"><path d="M12 2l2.4 7.6L22 12l-7.6 2.4L12 22l-2.4-7.6L2 12l7.6-2.4L12 2z" fill="#fde047"/></svg>' }},
        {{ token: ":fire:", fallback: "🔥", anim: true, svg: '<svg viewBox="0 0 24 24" width="18" height="18"><path d="M12 2c.8 4-3 6.2-3 9.5a3 3 0 0 0 6 0c0-1.5-.6-2.8-1.3-3.8 3.6 1.8 6.3 5 6.3 8.8A8 8 0 0 1 4 16.5C4 11.2 8.2 6.8 12 2z" fill="#f97316"/></svg>' }},
        {{ token: ":bolt:", fallback: "⚡", anim: true, svg: '<svg viewBox="0 0 24 24" width="18" height="18"><path d="M13 2L4 14h7l-1 8 9-12h-7l1-8z" fill="#facc15"/></svg>' }},
        {{ token: ":gem:", fallback: "💎", anim: true, svg: '<svg viewBox="0 0 24 24" width="18" height="18"><polygon points="6,3 18,3 22,9 12,21 2,9" fill="#38bdf8" stroke="#bae6fd" stroke-width="1.2"/></svg>' }},
        {{ token: ":star:", fallback: "⭐", anim: true, svg: '<svg viewBox="0 0 24 24" width="18" height="18"><path d="M12 2l3.1 6.3 6.9 1-5 4.9 1.2 6.8L12 17.8 5.8 21 7 14.2 2 9.3l6.9-1L12 2z" fill="#fbbf24"/></svg>' }},
        {{ token: ":heart:", fallback: "❤️", anim: true, svg: '<svg viewBox="0 0 24 24" width="18" height="18"><path d="M12 21s-8-4.9-9.8-9.6C.8 7.7 3.3 4 7.2 4c2.2 0 3.9 1.2 4.8 2.8C12.9 5.2 14.6 4 16.8 4c3.9 0 6.4 3.7 5 7.4C20 16.1 12 21 12 21z" fill="#f43f5e"/></svg>' }},
        {{ token: ":gamepad:", fallback: "🎮", anim: false, svg: '<svg viewBox="0 0 24 24" width="18" height="18"><rect x="2" y="6" width="20" height="12" rx="5" fill="#a855f7"/><path d="M6 12h4M8 10v4" stroke="#fff" stroke-width="1.8" stroke-linecap="round"/><circle cx="15.5" cy="11" r="1.2" fill="#fff"/><circle cx="17.8" cy="13" r="1.2" fill="#fff"/></svg>' }},
        {{ token: ":camera:", fallback: "📷", anim: false, svg: '<svg viewBox="0 0 24 24" width="18" height="18"><rect x="3" y="6" width="18" height="13" rx="3" fill="#60a5fa"/><circle cx="12" cy="12.5" r="3.5" fill="#0f172a" stroke="#fff" stroke-width="1.5"/></svg>' }},
        {{ token: ":rocket:", fallback: "🚀", anim: true, svg: '<svg viewBox="0 0 24 24" width="18" height="18"><path d="M14 4c3.5 0 6 2.5 6 6-3.2 3.2-6.5 6.5-10 8l-4-4c1.5-3.5 4.8-6.8 8-10z" fill="#f43f5e"/><circle cx="14.5" cy="9.5" r="1.8" fill="#fff"/></svg>' }},
        {{ token: ":trophy:", fallback: "🏆", anim: false, svg: '<svg viewBox="0 0 24 24" width="18" height="18"><path d="M7 4h10v6a5 5 0 0 1-10 0V4zM9 19h6M12 15v4" fill="#fbbf24" stroke="#f59e0b" stroke-width="1.6" stroke-linecap="round"/></svg>' }},
      ];
      const LINK_LABELS = {{ telegram: "Telegram", youtube: "YouTube", discord: "Discord", tiktok: "TikTok", instagram: "Instagram", github: "GitHub", vk: "VK", globe: "Сайт" }};

      function renderCustomEmojiHtml(token) {{
        const t = String(token || "").trim();
        if (!t) return "";
        const found = CUSTOM_EMOJIS.find((e) => e.token === t);
        if (found) {{
          return `<span class="fp-cemoji ${{found.anim ? "is-anim" : ""}}" title="${{escapeHtml(found.token)}}">${{found.svg}}</span>`;
        }}
        // Безопасный fallback для неизвестного пака / обычного Unicode-эмодзи
        return `<span class="fp-cemoji">${{escapeHtml(t.slice(0, 4))}}</span>`;
      }}

      function renderBioHtml(rawText) {{
        let out = escapeHtml(rawText || "");
        out = out.replace(/\\*\\*([^\\n*]+)\\*\\*/g, "<strong>$1</strong>");
        out = out.replace(/\\*([^\\n*]+)\\*/g, "<em>$1</em>");
        out = out.replace(/:([a-z0-9_]+):/gi, (m) => {{
          const found = CUSTOM_EMOJIS.find((e) => e.token === m.toLowerCase());
          return found ? renderCustomEmojiHtml(found.token) : m;
        }});
        out = out.replace(/(https?:\\/\\/[^\\s<]+)/gi, (u) => `<a class="rich-link" href="${{u}}" target="_blank" rel="noopener noreferrer">${{u}}</a>`);
        return out;
      }}

      function applyAvatarAndFrame(wrapEl, avEl, prof) {{
        if (!avEl) return;
        const name = (prof && prof.display_name) || "?";
        const url = (prof && prof.photo_url) || "";
        const px = Number(prof && prof.avatar_pos_x);
        const py = Number(prof && prof.avatar_pos_y);
        const zm = Number(prof && prof.avatar_zoom);
        const isVideoAv = Boolean(prof && (prof.avatar_media_type === "video" || String(prof.avatar_mime_type || "").toLowerCase().startsWith("video/")));
        if (url && isVideoAv) {{
          const ox = Number.isFinite(px) ? px : 50;
          const oy = Number.isFinite(py) ? py : 50;
          const sc = Number.isFinite(zm) && zm >= 1 ? zm : 1;
          const curV = avEl.querySelector("video");
          if (curV && curV.getAttribute("data-src") === url) {{
            curV.style.objectPosition = `${{ox}}% ${{oy}}%`;
            curV.style.transform = `scale(${{sc}})`;
            curV.style.transformOrigin = `${{ox}}% ${{oy}}%`;
            _ensureAutoplayVideo(curV);
          }} else {{
            avEl.innerHTML = "";
            const v = document.createElement("video");
            v.src = url;
            v.setAttribute("data-src", url);
            v.preload = "auto";
            v.style.cssText = `width:100%;height:100%;object-fit:cover;border-radius:50%;display:block;pointer-events:none;object-position:${{ox}}% ${{oy}}%;transform:scale(${{sc}});transform-origin:${{ox}}% ${{oy}}%;`;
            avEl.appendChild(v);
            _ensureAutoplayVideo(v);
          }}
        }} else if (url) {{
          const ox = Number.isFinite(px) ? px : 50;
          const oy = Number.isFinite(py) ? py : 50;
          const sc = Number.isFinite(zm) && zm >= 1 ? zm : 1;
          avEl.innerHTML = `<img src="${{escapeHtml(url)}}" alt="" style="object-position:${{ox}}% ${{oy}}%;transform:scale(${{sc}});transform-origin:${{ox}}% ${{oy}}%;" />`;
        }} else {{
          avEl.textContent = (name || "?").trim().charAt(0).toUpperCase() || "?";
        }}
        if (!wrapEl) return;
        wrapEl.querySelectorAll(".fp-av-frame, .fp-av-frame-img").forEach((n) => n.remove());
        const fid = (prof && prof.frame_id) || "";
        const cfUrl = (prof && prof.custom_frame_url) || "";
        if (fid === "custom" && cfUrl) {{
          const im = document.createElement("img");
          im.className = "fp-av-frame-img";
          im.src = cfUrl;
          im.alt = "";
          wrapEl.appendChild(im);
        }} else if (fid) {{
          const ring = document.createElement("span");
          ring.className = `fp-av-frame frame-${{fid}}`;
          wrapEl.appendChild(ring);
        }}
      }}

      function applyProfileVisuals(shellEl, bgEl, bannerEl, decoEl, avWrapEl, avEl, nameEl, handleEl, bioEl, linksEl, prof) {{
        if (!prof) return;
        const pal = (prof.theme_palette && typeof prof.theme_palette === "object") ? prof.theme_palette : {{}};
        if (shellEl) {{
          const accentCol = pal.accent || prof.theme_accent || "";
          const vars = {{
            "--prof-accent": accentCol,
            "--prof-bg": pal.bg || "",
            "--prof-cover": pal.cover || "",
            "--prof-avatar": pal.avatar || "",
            "--prof-frame": pal.frame || "",
            "--prof-text": pal.text || "",
            "--prof-card": pal.card || "",
          }};
          Object.entries(vars).forEach(([k, v]) => {{
            if (v) shellEl.style.setProperty(k, v);
            else shellEl.style.removeProperty(k);
          }});
        }}
        if (bgEl) {{
          if (prof.bg_url) {{
            bgEl.style.backgroundImage = `url("${{prof.bg_url}}")`;
          }} else {{
            const bp = BG_PRESETS.find((x) => x.id === (prof.bg_preset || ""));
            bgEl.style.backgroundImage = bp && bp.css !== "none" ? bp.css : "none";
          }}
        }}
        if (bannerEl) {{
          const posX = Number.isFinite(Number(prof.banner_pos_x)) ? Number(prof.banner_pos_x) : 50;
          const posY = Number.isFinite(Number(prof.banner_pos_y)) ? Number(prof.banner_pos_y) : 50;
          const bZoom = Number.isFinite(Number(prof.banner_zoom)) && Number(prof.banner_zoom) >= 1 ? Number(prof.banner_zoom) : 1;
          const isVideoBn = Boolean(prof.banner_url && (prof.banner_media_type === "video" || String(prof.banner_mime_type || "").toLowerCase().startsWith("video/")));
          const prevMedia = bannerEl.querySelector(".prof-banner-media");
          bannerEl.style.backgroundPosition = `${{posX}}% ${{posY}}%`;
          const applyBannerFallbackBg = () => {{
            if (pal.cover) {{
              bannerEl.style.backgroundImage = `linear-gradient(135deg, ${{pal.cover}} 0%, #14141c 100%)`;
              bannerEl.style.backgroundSize = "cover";
            }} else {{
              const bnp = BANNER_PRESETS.find((x) => x.id === (prof.banner_preset || "")) || BANNER_PRESETS[0];
              bannerEl.style.backgroundImage = bnp.css;
              bannerEl.style.backgroundSize = "cover";
            }}
          }};
          applyBannerFallbackBg();
          if (isVideoBn) {{
            if (prevMedia && prevMedia.tagName === "VIDEO" && prevMedia.getAttribute("data-src") === prof.banner_url) {{
              prevMedia.style.objectPosition = `${{posX}}% ${{posY}}%`;
              prevMedia.style.transform = bZoom > 1.01 ? `scale(${{bZoom}})` : "";
              prevMedia.style.transformOrigin = `${{posX}}% ${{posY}}%`;
              _ensureAutoplayVideo(prevMedia);
            }} else {{
              if (prevMedia) prevMedia.remove();
              const bv = document.createElement("video");
              bv.className = "prof-banner-media";
              bv.src = prof.banner_url;
              bv.setAttribute("data-src", prof.banner_url);
              bv.preload = "auto";
              bv.style.objectPosition = `${{posX}}% ${{posY}}%`;
              if (bZoom > 1.01) {{
                bv.style.transform = `scale(${{bZoom}})`;
                bv.style.transformOrigin = `${{posX}}% ${{posY}}%`;
              }}
              bv.addEventListener("error", () => {{
                bv.remove();
                applyBannerFallbackBg();
              }});
              bannerEl.insertBefore(bv, bannerEl.firstChild);
              _ensureAutoplayVideo(bv);
            }}
          }} else if (prof.banner_url) {{
            if (prevMedia && prevMedia.tagName === "IMG" && prevMedia.getAttribute("data-src") === prof.banner_url && prevMedia.complete && prevMedia.naturalWidth > 0) {{
              prevMedia.style.objectPosition = `${{posX}}% ${{posY}}%`;
              prevMedia.style.transform = bZoom > 1.01 ? `scale(${{bZoom}})` : "";
              prevMedia.style.transformOrigin = `${{posX}}% ${{posY}}%`;
            }} else {{
              if (prevMedia) prevMedia.remove();
              const bi = document.createElement("img");
              bi.className = "prof-banner-media";
              bi.alt = "";
              bi.style.opacity = "0";
              bi.style.transition = "opacity 0.18s ease";
              bi.style.objectPosition = `${{posX}}% ${{posY}}%`;
              if (bZoom > 1.01) {{
                bi.style.transform = `scale(${{bZoom}})`;
                bi.style.transformOrigin = `${{posX}}% ${{posY}}%`;
              }}
              bi.addEventListener("load", () => {{
                if (bi.naturalWidth > 0) {{
                  bi.style.opacity = "1";
                }} else {{
                  bi.remove();
                  applyBannerFallbackBg();
                }}
              }});
              bi.addEventListener("error", () => {{
                bi.remove();
                applyBannerFallbackBg();
              }});
              bi.setAttribute("data-src", prof.banner_url);
              bi.src = prof.banner_url;
              bannerEl.insertBefore(bi, bannerEl.firstChild);
            }}
          }} else {{
            if (prevMedia) prevMedia.remove();
          }}
        }}
        if (decoEl) {{
          const decos = Array.isArray(prof.deco_emojis) ? prof.deco_emojis : [];
          if (decos.length) {{
            decoEl.style.display = "flex";
            decoEl.innerHTML = decos.map((t) => renderCustomEmojiHtml(t)).join("");
          }} else {{
            decoEl.style.display = "none";
            decoEl.innerHTML = "";
          }}
        }}
        applyAvatarAndFrame(avWrapEl, avEl, prof);
        if (nameEl) {{
          nameEl.innerHTML = `<span>${{escapeHtml(prof.display_name || "Пользователь")}}</span>${{renderCustomEmojiHtml(prof.name_emoji || "")}}`;
        }}
        if (handleEl) {{
          handleEl.textContent = prof.username ? `@${{prof.username}}` : "";
        }}
        if (bioEl) {{
          if (prof.bio) {{
            bioEl.style.display = "block";
            bioEl.innerHTML = renderBioHtml(prof.bio);
          }} else {{
            bioEl.style.display = "none";
            bioEl.innerHTML = "";
          }}
        }}
        if (linksEl) {{
          const lks = Array.isArray(prof.links) ? prof.links : [];
          linksEl.innerHTML = "";
          if (lks.length) {{
            linksEl.style.display = "flex";
            lks.forEach((lk) => {{
              const a = document.createElement("a");
              a.className = "prof-link-card";
              a.href = lk.url;
              a.target = "_blank";
              a.rel = "noopener noreferrer";
              a.innerHTML = `${{iconSvg("link", "ic ic-sm")}}<span>${{escapeHtml(lk.title || LINK_LABELS[lk.icon] || "Ссылка")}}</span>`;
              a.addEventListener("click", (e) => {{
                e.preventDefault();
                PlatformBridge.openLink(lk.url);
              }});
              linksEl.appendChild(a);
            }});
          }} else {{
            linksEl.style.display = "none";
          }}
        }}
      }}

      function renderTikTokGrid(container, emptyEl, items, append = false, opts = {{}}) {{
        if (!append) container.innerHTML = "";
        const arr = Array.isArray(items) ? items : [];
        if (!append && !arr.length) {{
          if (emptyEl) emptyEl.style.display = "flex";
          return;
        }}
        if (emptyEl) emptyEl.style.display = "none";
        arr.forEach((item) => {{
          const tile = document.createElement("div");
          tile.className = "tiktok-tile";
          const mediaHtml = item.cover_type === "audio"
            ? `<div class="media-placeholder">${{iconSvg("music", "ic ic-lg")}}<span>Музыка</span></div>`
            : `<img data-src="${{escapeHtml(item.cover_url)}}" loading="lazy" decoding="async" alt="" />`;
          const topBadge = item.count > 1
            ? `<span class="tiktok-tile-top">${{iconSvg("album", "ic ic-sm")}}${{item.count}}</span>`
            : (item.cover_type === "video" || item.has_video ? `<span class="tiktok-tile-top">${{iconSvg("play", "ic ic-sm")}}</span>` : "");
          tile.innerHTML = `
            ${{mediaHtml}}
            ${{topBadge}}
            <span class="tiktok-tile-views">${{iconSvg("eye", "ic ic-sm")}}${{item.views_count || 0}}</span>
          `;
          if (opts && opts.showEditPencil && state.user && item.owner_id === state.user.id && item.cover_type !== "audio") {{
            const eBtn = document.createElement("button");
            eBtn.type = "button";
            eBtn.className = "tiktok-tile-edit-btn";
            eBtn.title = "Редактировать медиа";
            eBtn.setAttribute("aria-label", "Редактировать медиа");
            eBtn.innerHTML = iconSvg("edit", "ic");
            eBtn.addEventListener("click", (ev) => {{
              ev.stopPropagation();
              openMediaEditorForAlbum(item.code, 0);
            }});
            tile.appendChild(eBtn);
          }}
          tile.addEventListener("click", () => openAlbum(item.code));
          container.appendChild(tile);
          const lazyImg = tile.querySelector("img[data-src]");
          if (lazyImg && _lazyMediaObserver) _lazyMediaObserver.observe(lazyImg);
          else if (lazyImg) {{ lazyImg.src = lazyImg.dataset.src; delete lazyImg.dataset.src; }}
        }});
      }}

      // ===== Премиальный музыкальный плеер профиля + страница композиции + скачивание (v108) =====
      const FP_MUSIC_ICONS = {{
        music: `<svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/></svg>`,
        musicLg: `<svg style="width:52px;height:52px;opacity:0.82;" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/></svg>`,
        prev: `<svg class="ic ic-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polygon points="19 20 9 12 19 4 19 20"/><line x1="5" y1="19" x2="5" y2="5"/></svg>`,
        next: `<svg class="ic ic-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polygon points="5 4 15 12 5 20 5 4"/><line x1="19" y1="5" x2="19" y2="19"/></svg>`,
        playMorph: `<span class="fp-play-morph" aria-hidden="true"><svg class="ic-play" viewBox="0 0 24 24" fill="currentColor" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><polygon points="6 4 20 12 6 20 6 4"/></svg><svg class="ic-pause" viewBox="0 0 24 24" fill="currentColor" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="6" y="4" width="4" height="16" rx="1"/><rect x="14" y="4" width="4" height="16" rx="1"/></svg></span>`,
        download: `<svg class="ic ic-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>`,
        check: `<svg class="ic ic-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg>`,
        star: `<svg class="ic ic-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>`,
        starFilled: `<svg class="ic ic-sm" viewBox="0 0 24 24" fill="currentColor" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>`,
        up: `<svg class="ic ic-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="18 15 12 9 6 15"/></svg>`,
        down: `<svg class="ic ic-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="6 9 12 15 18 9"/></svg>`,
        trash: `<svg class="ic ic-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6"/><path d="M14 11v6"/></svg>`,
      }};

      const fpMusicState = {{
        audio: new Audio(),
        activeKey: "",
        activeTrackId: "",
        uiSyncFns: new Set(),
        rafId: 0,
        detailCtx: null,
        downloading: false,
      }};
      fpMusicState.audio.preload = "metadata";

      function _fmtAudioTime(sec) {{
        const s = Math.max(0, Math.floor(Number(sec) || 0));
        const m = Math.floor(s / 60);
        const r = s % 60;
        return `${{m}}:${{String(r).padStart(2, "0")}}`;
      }}
      function _fmtAudioFormat(mime) {{
        const m = String(mime || "").toLowerCase();
        if (m.includes("mpeg") || m.includes("mp3")) return "MP3";
        if (m.includes("mp4") || m.includes("m4a")) return "M4A";
        if (m.includes("aac")) return "AAC";
        if (m.includes("ogg") || m.includes("opus")) return "OGG";
        if (m.includes("wav")) return "WAV";
        if (m.includes("flac")) return "FLAC";
        if (m.includes("webm")) return "WebM";
        return "AUDIO";
      }}
      function _fmtAudioExt(mime) {{
        const map = {{ MP3: ".mp3", M4A: ".m4a", AAC: ".aac", OGG: ".ogg", WAV: ".wav", FLAC: ".flac", WebM: ".webm" }};
        return map[_fmtAudioFormat(mime)] || ".mp3";
      }}
      function _setSeekVisual(seekEl, pct) {{
        if (!seekEl) return;
        const clamped = Math.max(0, Math.min(100, Number(pct) || 0));
        seekEl.value = String(clamped);
        seekEl.style.setProperty("--seek-pct", `${{clamped.toFixed(2)}}%`);
      }}
      function _notifyMusicUIs() {{
        fpMusicState.uiSyncFns.forEach((fn) => {{
          try {{ fn(); }} catch (_) {{}}
        }});
      }}
      function _startMusicRaf() {{
        if (fpMusicState.rafId) return;
        const step = () => {{
          if (fpMusicState.audio.paused || fpMusicState.audio.ended) {{
            fpMusicState.rafId = 0;
            _notifyMusicUIs();
            return;
          }}
          _notifyMusicUIs();
          fpMusicState.rafId = requestAnimationFrame(step);
        }};
        fpMusicState.rafId = requestAnimationFrame(step);
      }}
      fpMusicState.audio.addEventListener("play", () => {{ _notifyMusicUIs(); _startMusicRaf(); }});
      ["pause", "timeupdate", "loadedmetadata", "ended", "seeking", "seeked"].forEach((ev) => {{
        fpMusicState.audio.addEventListener(ev, _notifyMusicUIs);
      }});
      fpMusicState.audio.addEventListener("error", () => {{
        if (fpMusicState.audio.getAttribute("data-src")) {{
          showToast("Не удалось загрузить аудиофайл трека");
        }}
        _notifyMusicUIs();
      }});

      function _musicPlayTrack(ownerKey, tr, autoPlay) {{
        if (!tr || !tr.audio_url) return;
        const url = tr.audio_url;
        const sameLoaded = fpMusicState.activeKey === ownerKey && fpMusicState.activeTrackId === tr.id && fpMusicState.audio.getAttribute("data-src") === url;
        if (!sameLoaded) {{
          fpMusicState.activeKey = ownerKey;
          fpMusicState.activeTrackId = tr.id;
          fpMusicState.audio.setAttribute("data-src", url);
          fpMusicState.audio.src = url;
        }}
        if (autoPlay) {{
          fpMusicState.audio.play().catch((err) => {{
            showToast("Не удалось воспроизвести трек: " + ((err && err.message) || "ошибка аудио"));
          }});
        }}
        _notifyMusicUIs();
      }}

      function _musicTogglePlay(ownerKey, tr) {{
        if (!tr || !tr.audio_url) return;
        const sameLoaded = fpMusicState.activeKey === ownerKey && fpMusicState.activeTrackId === tr.id && fpMusicState.audio.getAttribute("data-src") === tr.audio_url;
        if (sameLoaded) {{
          if (fpMusicState.audio.paused) {{
            fpMusicState.audio.play().catch((err) => {{
              showToast("Не удалось воспроизвести трек: " + ((err && err.message) || "ошибка аудио"));
            }});
          }} else {{
            fpMusicState.audio.pause();
          }}
        }} else {{
          _musicPlayTrack(ownerKey, tr, true);
        }}
      }}

      async function downloadProfileTrack(tr, btnEl, labelEl) {{
        if (!tr || !tr.audio_url) {{ showToast("Аудиофайл недоступен"); return; }}
        if (fpMusicState.downloading) return;
        fpMusicState.downloading = true;
        const origLabel = labelEl ? labelEl.textContent : "Скачать композицию";
        if (btnEl) btnEl.disabled = true;
        if (labelEl) labelEl.textContent = "Подготовка…";
        const dlPath = tr.download_url || (tr.audio_url + (tr.audio_url.includes("?") ? "&" : "?") + "download=1");
        const absUrl = new URL(dlPath, window.location.origin).toString();
        const baseLabel = [tr.artist, tr.title].filter(Boolean).join(" - ") || "track";
        const safeName = baseLabel.replace(/[\\/:*?"<>|]+/g, "_").trim().slice(0, 80) + _fmtAudioExt(tr.mime_type);

        try {{
          const tgApp = window.Telegram && window.Telegram.WebApp;
          if (tgApp && typeof tgApp.downloadFile === "function") {{
            let tgHandled = false;
            try {{
              await new Promise((resolve, reject) => {{
                tgApp.downloadFile({{ url: absUrl, file_name: safeName }}, (accepted) => {{
                  tgHandled = true;
                  if (accepted === false) reject(new Error("Скачивание отменено"));
                  else resolve();
                }});
                setTimeout(() => resolve(), 1500);
              }});
              if (tgHandled) {{
                if (labelEl) labelEl.textContent = "Скачивание начато";
                showToast(`Скачивание: ${{safeName}}`);
                setTimeout(() => {{ if (labelEl) labelEl.textContent = origLabel; }}, 2200);
                return;
              }}
            }} catch (_) {{}}
          }}

          const headers = new Headers();
          if (state.initData) headers.set("X-Telegram-Init-Data", state.initData);
          if (state.authToken) headers.set("X-Telegram-Auth-Token", state.authToken);
          const resp = await fetch(absUrl, {{ headers }});
          if (!resp.ok) {{
            throw new Error(`Файл недоступен (код ${{resp.status}})`);
          }}
          const ct = (resp.headers.get("Content-Type") || "").toLowerCase();
          if (ct.includes("text/html") || ct.includes("application/json")) {{
            throw new Error("Сервер вернул некорректный ответ вместо аудиофайла");
          }}

          let blob;
          const totalLen = Number(resp.headers.get("Content-Length") || 0);
          if (resp.body && typeof resp.body.getReader === "function") {{
            const reader = resp.body.getReader();
            const chunks = [];
            let loaded = 0;
            while (true) {{
              const {{ done, value }} = await reader.read();
              if (done) break;
              if (value) {{
                chunks.push(value);
                loaded += value.byteLength;
                if (labelEl) {{
                  labelEl.textContent = totalLen > 0
                    ? `Загрузка ${{Math.min(99, Math.round((loaded / totalLen) * 100))}}%`
                    : `Загрузка ${{(loaded / (1024 * 1024)).toFixed(1)}} МБ`;
                }}
              }}
            }}
            blob = new Blob(chunks, {{ type: ct || tr.mime_type || "audio/mpeg" }});
          }} else {{
            blob = await resp.blob();
          }}
          if (!blob || blob.size === 0) {{
            throw new Error("Получен пустой аудиофайл");
          }}

          const objUrl = URL.createObjectURL(blob);
          const a = document.createElement("a");
          a.href = objUrl;
          a.download = safeName;
          a.style.display = "none";
          document.body.appendChild(a);
          a.click();
          setTimeout(() => {{
            a.remove();
            try {{ URL.revokeObjectURL(objUrl); }} catch (_) {{}}
          }}, 4000);

          if (labelEl) labelEl.textContent = "Скачано";
          showToast(`Композиция сохранена: ${{safeName}}`);
          setTimeout(() => {{ if (labelEl) labelEl.textContent = origLabel; }}, 2400);
        }} catch (err) {{
          showToast((err && err.message) || "Не удалось скачать композицию");
          if (labelEl) labelEl.textContent = origLabel;
        }} finally {{
          fpMusicState.downloading = false;
          if (btnEl) btnEl.disabled = false;
        }}
      }}

      // ===== Полноэкранная страница композиции (v108) =====
      let tdSeeking = false;
      function _syncTrackDetailUI() {{
        const ctx = fpMusicState.detailCtx;
        const modal = $("trackDetailModal");
        if (!ctx || !modal || !modal.classList.contains("open")) return;
        const tr = ctx.tracks[ctx.idx] || ctx.tracks[0];
        if (!tr) return;
        const loaded = fpMusicState.activeKey === ctx.ownerKey && fpMusicState.activeTrackId === tr.id;
        const playing = loaded && !fpMusicState.audio.paused;
        $("trackDetailCard").classList.toggle("is-playing", playing);
        if (!tdSeeking) {{
          if (loaded) {{
            const dur = Number.isFinite(fpMusicState.audio.duration) ? fpMusicState.audio.duration : 0;
            const cur = Number.isFinite(fpMusicState.audio.currentTime) ? fpMusicState.audio.currentTime : 0;
            $("tdCurTime").textContent = _fmtAudioTime(cur);
            $("tdDurTime").textContent = _fmtAudioTime(dur);
            _setSeekVisual($("tdSeek"), dur > 0 ? (cur / dur) * 100 : 0);
          }} else {{
            $("tdCurTime").textContent = "0:00";
            $("tdDurTime").textContent = "0:00";
            _setSeekVisual($("tdSeek"), 0);
          }}
        }}
      }}
      fpMusicState.uiSyncFns.add(_syncTrackDetailUI);

      function _renderTrackDetailContent() {{
        const ctx = fpMusicState.detailCtx;
        if (!ctx || !ctx.tracks.length) return;
        const tr = ctx.tracks[ctx.idx] || ctx.tracks[0];
        $("tdCounter").textContent = ctx.tracks.length > 1 ? `Трек ${{ctx.idx + 1}} из ${{ctx.tracks.length}}` : (ctx.ownerName || "");
        $("tdTitle").textContent = tr.title || "Без названия";
        $("tdArtist").textContent = tr.artist || "Исполнитель не указан";
        const art = $("tdArtWrap");
        if (tr.cover_url) {{
          art.innerHTML = `<img src="${{escapeHtml(tr.cover_url)}}" alt="" />`;
          const im = art.querySelector("img");
          if (im) im.onerror = () => {{ art.innerHTML = FP_MUSIC_ICONS.musicLg; }};
        }} else {{
          art.innerHTML = FP_MUSIC_ICONS.musicLg;
        }}
        const badges = [];
        badges.push(_fmtAudioFormat(tr.mime_type));
        if (tr.file_size > 0) badges.push(`${{(tr.file_size / (1024 * 1024)).toFixed(1)}} МБ`);
        if (tr.created_at) badges.push(String(tr.created_at).slice(0, 10));
        $("tdBadges").innerHTML = badges.map((b) => `<span class="track-meta-pill">${{escapeHtml(b)}}</span>`).join("");

        const hasMulti = ctx.tracks.length > 1;
        $("tdPrevBtn").style.visibility = hasMulti ? "visible" : "hidden";
        $("tdNextBtn").style.visibility = hasMulti ? "visible" : "hidden";

        const pl = $("tdPlaylist");
        if (hasMulti) {{
          pl.style.display = "flex";
          pl.innerHTML = "";
          ctx.tracks.forEach((item, i) => {{
            const row = document.createElement("div");
            row.className = "track-playlist-row" + (i === ctx.idx ? " active" : "");
            const cov = item.cover_url
              ? `<div class="prof-music-cover" style="width:34px;height:34px;flex:0 0 34px;border-radius:8px;"><img src="${{escapeHtml(item.cover_url)}}" alt="" /></div>`
              : `<div class="prof-music-cover" style="width:34px;height:34px;flex:0 0 34px;border-radius:8px;">${{FP_MUSIC_ICONS.music}}</div>`;
            row.innerHTML = `${{cov}}<div style="min-width:0;flex:1;"><div class="prof-music-title" style="font-size:12.5px;">${{escapeHtml(item.title || "Без названия")}}</div><div class="prof-music-artist">${{escapeHtml(item.artist || "Исполнитель не указан")}}</div></div>`;
            row.addEventListener("click", () => {{
              ctx.idx = i;
              if (typeof ctx.onIndexChange === "function") ctx.onIndexChange(i);
              _renderTrackDetailContent();
              _musicPlayTrack(ctx.ownerKey, ctx.tracks[ctx.idx], true);
            }});
            pl.appendChild(row);
          }});
        }} else {{
          pl.style.display = "none";
          pl.innerHTML = "";
        }}
        _syncTrackDetailUI();
      }}

      function openTrackDetailModal(ownerKey, ownerName, tracks, idx, onIndexChange) {{
        fpMusicState.detailCtx = {{ ownerKey, ownerName, tracks, idx, onIndexChange }};
        _renderTrackDetailContent();
        $("trackDetailModal").classList.add("open");
      }}
      function closeTrackDetailModal() {{
        $("trackDetailModal").classList.remove("open");
      }}
      $("tdBackBtn").addEventListener("click", closeTrackDetailModal);
      $("tdCloseBtn").addEventListener("click", closeTrackDetailModal);
      $("trackDetailModal").addEventListener("click", (e) => {{
        if (e.target === $("trackDetailModal")) closeTrackDetailModal();
      }});
      $("tdPlayBtn").addEventListener("click", () => {{
        const ctx = fpMusicState.detailCtx;
        if (!ctx) return;
        _musicTogglePlay(ctx.ownerKey, ctx.tracks[ctx.idx]);
      }});
      $("tdPrevBtn").addEventListener("click", () => {{
        const ctx = fpMusicState.detailCtx;
        if (!ctx || ctx.tracks.length < 2) return;
        const wasPlaying = !fpMusicState.audio.paused && fpMusicState.activeKey === ctx.ownerKey;
        ctx.idx = (ctx.idx - 1 + ctx.tracks.length) % ctx.tracks.length;
        if (typeof ctx.onIndexChange === "function") ctx.onIndexChange(ctx.idx);
        _renderTrackDetailContent();
        _musicPlayTrack(ctx.ownerKey, ctx.tracks[ctx.idx], wasPlaying);
      }});
      $("tdNextBtn").addEventListener("click", () => {{
        const ctx = fpMusicState.detailCtx;
        if (!ctx || ctx.tracks.length < 2) return;
        const wasPlaying = !fpMusicState.audio.paused && fpMusicState.activeKey === ctx.ownerKey;
        ctx.idx = (ctx.idx + 1) % ctx.tracks.length;
        if (typeof ctx.onIndexChange === "function") ctx.onIndexChange(ctx.idx);
        _renderTrackDetailContent();
        _musicPlayTrack(ctx.ownerKey, ctx.tracks[ctx.idx], wasPlaying);
      }});
      $("tdSeek").addEventListener("pointerdown", () => {{ tdSeeking = true; }});
      $("tdSeek").addEventListener("input", () => {{
        const pct = Number($("tdSeek").value) || 0;
        _setSeekVisual($("tdSeek"), pct);
        const ctx = fpMusicState.detailCtx;
        if (!ctx) return;
        const tr = ctx.tracks[ctx.idx];
        if (fpMusicState.activeKey === ctx.ownerKey && fpMusicState.activeTrackId === tr.id) {{
          const dur = Number.isFinite(fpMusicState.audio.duration) ? fpMusicState.audio.duration : 0;
          if (dur > 0) {{
            const target = (pct / 100) * dur;
            $("tdCurTime").textContent = _fmtAudioTime(target);
            fpMusicState.audio.currentTime = target;
          }}
        }}
      }});
      ["pointerup", "change", "pointercancel"].forEach((ev) => {{
        $("tdSeek").addEventListener(ev, () => {{ tdSeeking = false; _syncTrackDetailUI(); }});
      }});
      $("tdDownloadBtn").addEventListener("click", () => {{
        const ctx = fpMusicState.detailCtx;
        if (!ctx) return;
        downloadProfileTrack(ctx.tracks[ctx.idx], $("tdDownloadBtn"), $("tdDownloadLabel"));
      }});

      function renderProfileMusicPlayer(boxEl, profileData) {{
        if (!boxEl) return;
        const tracks = (profileData && Array.isArray(profileData.profile_tracks)) ? profileData.profile_tracks : [];
        const enabled = !profileData || profileData.profile_music_enabled !== false;
        if (!enabled || !tracks.length) {{
          boxEl.style.display = "none";
          boxEl.innerHTML = "";
          if (boxEl._musicSyncFn) {{
            fpMusicState.uiSyncFns.delete(boxEl._musicSyncFn);
            boxEl._musicSyncFn = null;
          }}
          return;
        }}
        if (boxEl._musicSyncFn) {{
          fpMusicState.uiSyncFns.delete(boxEl._musicSyncFn);
        }}
        const ownerKey = String(profileData.id || "");
        const ownerName = profileData.display_name || "Профиль";
        let idx = 0;
        if (profileData.primary_track_id) {{
          const pIdx = tracks.findIndex((t) => t.id === profileData.primary_track_id);
          if (pIdx >= 0) idx = pIdx;
        }}
        if (fpMusicState.activeKey === ownerKey && fpMusicState.activeTrackId) {{
          const curIdx = tracks.findIndex((t) => t.id === fpMusicState.activeTrackId);
          if (curIdx >= 0) idx = curIdx;
        }}

        boxEl.style.display = "block";
        boxEl.innerHTML = `
          <div class="prof-music-card" data-role="card">
            <div class="prof-music-top">
              <div class="prof-music-cover" data-role="cover"></div>
              <div class="prof-music-meta" data-role="meta">
                <div class="prof-music-title-row">
                  <div class="prof-music-title" data-role="title"></div>
                </div>
                <div class="prof-music-artist" data-role="artist"></div>
              </div>
              <div class="prof-music-nav">
                <button type="button" class="prof-music-btn" data-role="prev" title="Предыдущий трек" aria-label="Предыдущий трек">${{FP_MUSIC_ICONS.prev}}</button>
                <button type="button" class="prof-music-btn play" data-role="play" title="Воспроизвести / пауза" aria-label="Воспроизвести">${{FP_MUSIC_ICONS.playMorph}}</button>
                <button type="button" class="prof-music-btn" data-role="next" title="Следующий трек" aria-label="Следующий трек">${{FP_MUSIC_ICONS.next}}</button>
              </div>
            </div>
            <div class="prof-music-controls">
              <span data-role="curTime">0:00</span>
              <input type="range" class="prof-music-seek" data-role="seek" min="0" max="100" value="0" step="0.2" aria-label="Позиция трека" />
              <span data-role="durTime">0:00</span>
            </div>
          </div>
        `;

        const cardEl = boxEl.querySelector('[data-role="card"]');
        const coverEl = boxEl.querySelector('[data-role="cover"]');
        const titleEl = boxEl.querySelector('[data-role="title"]');
        const artistEl = boxEl.querySelector('[data-role="artist"]');
        const prevBtn = boxEl.querySelector('[data-role="prev"]');
        const playBtn = boxEl.querySelector('[data-role="play"]');
        const nextBtn = boxEl.querySelector('[data-role="next"]');
        const curTimeEl = boxEl.querySelector('[data-role="curTime"]');
        const durTimeEl = boxEl.querySelector('[data-role="durTime"]');
        const seekEl = boxEl.querySelector('[data-role="seek"]');
        let isDraggingSeek = false;

        function currentTrack() {{ return tracks[idx] || tracks[0]; }}
        function isThisLoaded() {{
          const tr = currentTrack();
          return fpMusicState.activeKey === ownerKey && fpMusicState.activeTrackId === tr.id;
        }}
        function isThisPlaying() {{
          return isThisLoaded() && !fpMusicState.audio.paused;
        }}

        function renderTrackMeta() {{
          const tr = currentTrack();
          titleEl.textContent = tr.title || "Без названия";
          artistEl.textContent = tr.artist || "Исполнитель не указан";
          const eqHtml = `<div class="prof-music-cover-eq" aria-hidden="true"><div class="fp-eq-bars"><span></span><span></span><span></span><span></span></div></div>`;
          if (tr.cover_url) {{
            coverEl.innerHTML = `<img src="${{escapeHtml(tr.cover_url)}}" alt="" />${{eqHtml}}`;
            const im = coverEl.querySelector("img");
            if (im) im.onerror = () => {{ coverEl.innerHTML = `${{FP_MUSIC_ICONS.music}}${{eqHtml}}`; }};
          }} else {{
            coverEl.innerHTML = `${{FP_MUSIC_ICONS.music}}${{eqHtml}}`;
          }}
          prevBtn.style.display = tracks.length > 1 ? "inline-flex" : "none";
          nextBtn.style.display = tracks.length > 1 ? "inline-flex" : "none";
        }}

        function syncUI() {{
          const active = isThisLoaded();
          const playing = isThisPlaying();
          cardEl.classList.toggle("is-playing", playing);
          if (!isDraggingSeek) {{
            if (active) {{
              const dur = Number.isFinite(fpMusicState.audio.duration) ? fpMusicState.audio.duration : 0;
              const cur = Number.isFinite(fpMusicState.audio.currentTime) ? fpMusicState.audio.currentTime : 0;
              curTimeEl.textContent = _fmtAudioTime(cur);
              durTimeEl.textContent = _fmtAudioTime(dur);
              _setSeekVisual(seekEl, dur > 0 ? (cur / dur) * 100 : 0);
            }} else {{
              curTimeEl.textContent = "0:00";
              durTimeEl.textContent = "0:00";
              _setSeekVisual(seekEl, 0);
            }}
          }}
        }}

        cardEl.addEventListener("click", (e) => {{
          if (e.target.closest("button, input")) return;
          openTrackDetailModal(ownerKey, ownerName, tracks, idx, (newIdx) => {{
            idx = newIdx;
            renderTrackMeta();
            syncUI();
          }});
        }});
        playBtn.addEventListener("click", (e) => {{
          e.stopPropagation();
          _musicTogglePlay(ownerKey, currentTrack());
        }});
        prevBtn.addEventListener("click", (e) => {{
          e.stopPropagation();
          const wasPlaying = isThisPlaying();
          idx = (idx - 1 + tracks.length) % tracks.length;
          renderTrackMeta();
          _musicPlayTrack(ownerKey, currentTrack(), wasPlaying);
        }});
        nextBtn.addEventListener("click", (e) => {{
          e.stopPropagation();
          const wasPlaying = isThisPlaying();
          idx = (idx + 1) % tracks.length;
          renderTrackMeta();
          _musicPlayTrack(ownerKey, currentTrack(), wasPlaying);
        }});
        seekEl.addEventListener("click", (e) => e.stopPropagation());
        seekEl.addEventListener("pointerdown", () => {{ isDraggingSeek = true; }});
        seekEl.addEventListener("input", () => {{
          const pct = Number(seekEl.value) || 0;
          _setSeekVisual(seekEl, pct);
          if (!isThisLoaded()) return;
          const dur = Number.isFinite(fpMusicState.audio.duration) ? fpMusicState.audio.duration : 0;
          if (dur > 0) {{
            const target = (pct / 100) * dur;
            curTimeEl.textContent = _fmtAudioTime(target);
            fpMusicState.audio.currentTime = target;
          }}
        }});
        ["pointerup", "change", "pointercancel"].forEach((ev) => {{
          seekEl.addEventListener(ev, () => {{ isDraggingSeek = false; syncUI(); }});
        }});

        boxEl._musicSyncFn = syncUI;
        fpMusicState.uiSyncFns.add(syncUI);
        renderTrackMeta();
        syncUI();
      }}

      function renderProfileCommentsList(listEl, headingEl, targetUserId, comments, isOwner, onReplyFn, onRefreshFn) {{
        const arr = Array.isArray(comments) ? comments : [];
        if (headingEl) headingEl.innerHTML = `${{iconSvg("comment")}} Комментарии профиля (${{arr.length}})`;
        listEl.innerHTML = "";
        if (!arr.length) {{
          listEl.innerHTML = `<div style="font-size:13px;color:var(--muted);padding:6px 0;">Пока нет комментариев. Станьте первым!</div>`;
          return;
        }}
        arr.forEach((c) => {{
          const row = document.createElement("div");
          row.className = "comment-item";
          const avWrap = document.createElement("div");
          avWrap.className = "fp-av-wrap comment-author-link";
          const av = document.createElement("div");
          av.className = "avatar";
          avWrap.appendChild(av);
          applyAvatarAndFrame(avWrap, av, {{
            display_name: c.author_name,
            photo_url: c.author_photo_url,
            avatar_media_type: c.author_avatar_media_type || "photo",
            frame_id: c.author_frame_id,
            custom_frame_url: c.author_custom_frame_url,
          }});
          if (c.user_id) {{
            avWrap.addEventListener("click", () => openAuthorProfile(c.user_id));
          }}

          const handleHtml = c.author_username ? `<span class="comment-handle">@${{escapeHtml(c.author_username)}}</span>` : "";
          const editedHtml = c.edited_at ? `<span class="comment-edited-tag">(изм.)</span>` : "";

          const body = document.createElement("div");
          body.className = "comment-body";
          body.innerHTML = `
            <div class="comment-meta">
              <span class="comment-author comment-author-link">${{escapeHtml(c.author_name)}}${{renderCustomEmojiHtml(c.author_name_emoji || "")}}</span>
              ${{handleHtml}}
              <span style="color:var(--muted);font-size:11px;">${{(c.created_at || "").slice(0, 16).replace("T", " ")}}</span>
              ${{editedHtml}}
            </div>
            ${{c.reply_to_author ? `<div class="comment-reply-quote">Ответ для ${{escapeHtml(c.reply_to_author)}}</div>` : ""}}
            <div class="comment-text"></div>
            <div class="comment-actions"></div>
          `;
          const authorLink = body.querySelector(".comment-author");
          if (authorLink && c.user_id) {{
            authorLink.addEventListener("click", () => openAuthorProfile(c.user_id));
          }}
          const textEl = body.querySelector(".comment-text");
          setRichText(textEl, c.text);
          const actions = body.querySelector(".comment-actions");

          const replyBtn = document.createElement("button");
          replyBtn.type = "button";
          replyBtn.className = "link-btn";
          replyBtn.textContent = "Ответить";
          replyBtn.addEventListener("click", () => onReplyFn(c));
          actions.appendChild(replyBtn);

          if (state.user && c.user_id === state.user.id) {{
            const editBtn = document.createElement("button");
            editBtn.type = "button";
            editBtn.className = "link-btn";
            editBtn.textContent = "Изменить";
            editBtn.addEventListener("click", () => {{
              if (body.querySelector(".comment-edit-box")) return;
              const editBox = document.createElement("div");
              editBox.className = "comment-edit-box";
              editBox.innerHTML = `
                <input type="text" class="input" maxlength="500" value="${{escapeHtml(c.text || "")}}" />
                <div style="display:flex;gap:8px;">
                  <button type="button" class="mini-btn" data-act="save">Сохранить</button>
                  <button type="button" class="mini-btn" data-act="cancel">Отмена</button>
                </div>
              `;
              const inp = editBox.querySelector("input");
              editBox.querySelector('[data-act="cancel"]').addEventListener("click", () => editBox.remove());
              editBox.querySelector('[data-act="save"]').addEventListener("click", async () => {{
                const newTxt = inp.value.trim();
                if (!newTxt) {{ showToast("Текст комментария не может быть пустым"); return; }}
                try {{
                  await apiFetch(`/api/profile/${{targetUserId}}/comments/${{encodeURIComponent(c.id)}}`, {{
                    method: "PATCH",
                    headers: {{ "Content-Type": "application/json" }},
                    body: JSON.stringify({{ text: newTxt }}),
                  }});
                  showToast("Комментарий обновлён");
                  state.profileCache.delete(targetUserId);
                  onRefreshFn();
                }} catch (err) {{ showToast(err.message); }}
              }});
              textEl.after(editBox);
              inp.focus();
            }});
            actions.appendChild(editBtn);
          }}

          if (state.user && (c.user_id === state.user.id || isOwner)) {{
            const delBtn = document.createElement("button");
            delBtn.type = "button";
            delBtn.className = "link-btn";
            delBtn.style.color = "var(--danger)";
            delBtn.innerHTML = `${{iconSvg("trash", "ic ic-sm")}} Удалить`;
            delBtn.addEventListener("click", async () => {{
              try {{
                await apiFetch(`/api/profile/${{targetUserId}}/comments/${{encodeURIComponent(c.id)}}`, {{ method: "DELETE" }});
                showToast("Комментарий удалён");
                state.profileCache.delete(targetUserId);
                onRefreshFn();
              }} catch (err) {{ showToast(err.message); }}
            }});
            actions.appendChild(delBtn);
          }}

          const rxBar = document.createElement("div");
          rxBar.className = "comment-reactions";
          const counts = c.reaction_counts || {{}};
          REACTION_MAP.forEach((r) => {{
            const pill = document.createElement("button");
            pill.type = "button";
            pill.className = `comment-react-pill ${{c.my_reaction === r.key ? "active" : ""}}`;
            pill.innerHTML = `${{iconSvg(r.icon, "ic ic-sm")}}<span>${{counts[r.key] || 0}}</span>`;
            pill.addEventListener("click", async () => {{
              try {{
                await apiFetch(`/api/profile/${{targetUserId}}/comments/${{encodeURIComponent(c.id)}}/react`, {{
                  method: "POST",
                  headers: {{ "Content-Type": "application/json" }},
                  body: JSON.stringify({{ emoji: r.key }}),
                }});
                state.profileCache.delete(targetUserId);
                onRefreshFn();
              }} catch (err) {{ showToast(err.message); }}
            }});
            rxBar.appendChild(pill);
          }});
          body.appendChild(rxBar);
          row.appendChild(avWrap);
          row.appendChild(body);
          listEl.appendChild(row);
        }});
      }}

      function renderMyProfileComments(data) {{
        if (!state.user || !data) return;
        const commentsEnabled = data.profile_comments_enabled !== false;
        const noteEl = $("myCommentsDisabledNote");
        if (noteEl) noteEl.style.display = commentsEnabled ? "none" : "block";
        const formEl = $("myCommentForm");
        if (formEl) formEl.style.display = "flex";
        renderProfileCommentsList(
          $("myCommentsList"),
          $("myCommentsHeading"),
          state.user.id,
          data.profile_comments || [],
          true,
          (c) => {{
            state.myReplyToId = c.id;
            $("myReplyText").textContent = `Ответ для ${{c.author_name}}`;
            $("myReplyBanner").classList.add("open");
            $("myCommentInput").focus();
          }},
          () => loadMyRichProfile(false, true)
        );
      }}

      async function loadMyRichProfile(append = false, forceRefresh = false) {{
        if (!state.user) {{
          $("openProfileEditorBtn").style.display = "none";
          if ($("profileEditIconBtn")) $("profileEditIconBtn").style.display = "none";
          $("myProfileStatsBar").style.display = "none";
          return;
        }}
        $("openProfileEditorBtn").style.display = "inline-flex";
        if ($("profileEditIconBtn")) $("profileEditIconBtn").style.display = "inline-flex";
        const uid = state.user.id;
        const offset = append ? state.myPostsOffset : 0;
        let data = (!append && !forceRefresh) ? state.profileCache.get(uid) : null;
        if (data && !append && !forceRefresh && state.myProfileRenderedUid === uid && state.myProfileRenderedData === data) return;
        if (!data) {{
          const res = await apiFetch(`/api/authors/${{uid}}?offset=${{offset}}&limit=18${{forceRefresh ? `&_ts=${{Date.now()}}` : ""}}`, {{ cache: "no-store" }});
          data = res.author;
          if (!append) state.profileCache.set(uid, data);
        }}
        state.myProfileData = data;
        state.myPostsOffset = data.next_offset || (offset + (data.posts || []).length);
        state.myHasMore = Boolean(data.has_more);
        applyProfileVisuals(
          $("myProfileShell"), $("myProfileBgLayer"), $("myProfileBanner"), $("myProfileDecoRow"),
          $("profileAvWrap"), $("profileAvatar"), $("profileName"), $("profileUsername"),
          $("profileBio"), $("profileLinks"), data
        );
        $("userName").textContent = data.display_name || state.user.display_name;
        setAvatar($("userAvatar"), data.display_name, data.photo_url);
        $("myProfileStatsBar").style.display = "grid";
        const totalLikesVal = Math.max(Number(data.total_likes) || 0, computeTotalReceivedLikes());
        $("myProfileStatsBar").innerHTML = `
          <div class="prof-stat-pill"><div id="myProfileLikesStatNum" class="prof-stat-num">${{totalLikesVal}}</div><div class="prof-stat-lbl">Лайки</div></div>
          <div class="prof-stat-pill"><div class="prof-stat-num">${{data.followers_count || 0}}</div><div class="prof-stat-lbl">Подписчики</div></div>
          <div class="prof-stat-pill"><div class="prof-stat-num">${{data.total_views || 0}}</div><div class="prof-stat-lbl">Просмотры</div></div>
        `;
        renderTikTokGrid($("myProfileGrid"), $("myProfilePostsEmpty"), data.posts || [], append);
        if (!append) {{ state.myProfileRenderedUid = uid; state.myProfileRenderedData = data; }}
        $("myProfLoadMoreBtn").style.display = state.myHasMore ? "inline-flex" : "none";
        if (!append) {{
          FrankPhotoPrefetch.prefetchProfileAssets(data);
          renderProfileMusicPlayer($("myProfileMusicBox"), data);
          // Отрисовываем только открытую вкладку; остальные создаются при первом переходе.
          if (state.activeProfileTab === "saved") renderProfileSavedGrid();
          else if (state.activeProfileTab === "liked") renderProfileLikedGrid();
          else if (state.activeProfileTab === "comments") renderMyProfileComments(data);
          updateProfileLikesStats();
          renderNsfwSettingBtn();
        }}
      }}

      $("myCancelReplyBtn").addEventListener("click", () => {{
        state.myReplyToId = "";
        $("myReplyBanner").classList.remove("open");
      }});
      $("myCommentForm").addEventListener("submit", async (e) => {{
        e.preventDefault();
        if (!state.user) {{ showToast("Войдите через Telegram, чтобы комментировать"); return; }}
        if (state.commentSubmitting) return;
        const text = $("myCommentInput").value.trim();
        if (!text) return;
        state.commentSubmitting = true;
        const btn = $("myCommentSubmitBtn");
        if (btn) btn.disabled = true;
        try {{
          await apiFetch(`/api/profile/${{state.user.id}}/comments`, {{
            method: "POST",
            headers: {{ "Content-Type": "application/json" }},
            body: JSON.stringify({{ text, reply_to_id: state.myReplyToId }}),
          }});
          $("myCommentInput").value = "";
          state.myReplyToId = "";
          $("myReplyBanner").classList.remove("open");
          state.profileCache.delete(state.user.id);
          await loadMyRichProfile(false, true);
        }} catch (err) {{
          showToast(err.message);
        }} finally {{
          state.commentSubmitting = false;
          if (btn) btn.disabled = false;
        }}
      }});

      // Вкладки своего профиля (4 иконки): Публикации / Лайки / Сохранённое / Комментарии профиля
      const PROF_TABS = [
        ["myProfTabPosts", "myProfPostsPane", "posts"],
        ["myProfTabLiked", "myProfLikedPane", "liked"],
        ["myProfTabSaved", "myProfSavedPane", "saved"],
        ["myProfTabComments", "myProfCommentsPane", "comments"],
      ];
      PROF_TABS.forEach(([btnId, paneId, tabKey]) => {{
        $(btnId).addEventListener("click", () => {{
          state.activeProfileTab = tabKey;
          PROF_TABS.forEach(([id, pId]) => {{
            const isAct = id === btnId;
            $(id).classList.toggle("active", isAct);
            $(id).setAttribute("aria-selected", isAct ? "true" : "false");
            $(pId).style.display = isAct ? "block" : "none";
          }});
          if (tabKey === "saved") renderProfileSavedGrid();
          else if (tabKey === "liked") renderProfileLikedGrid();
          else if (tabKey === "comments") renderMyProfileComments(state.myProfileData);
        }});
      }});
      $("myProfLoadMoreBtn").addEventListener("click", () => loadMyRichProfile(true, true));

      // ===== Система контента 18+ (только при первой регистрации + настройки профиля, без ввода года рождения) =====
      function renderNsfwSettingBtn() {{
        const btn = $("nsfwSettingBtn");
        if (!btn) return;
        if (state.user && state.user.allow_nsfw) {{
          btn.textContent = "Разрешён (18+)";
          btn.classList.add("primary");
        }} else {{
          btn.textContent = "Не показывать";
          btn.classList.remove("primary");
        }}
      }}

      function openContentSettingsModal() {{
        const modal = $("contentSettingsModal");
        if (!modal) return;
        const allowOn = Boolean(state.user && state.user.allow_nsfw);
        $("csDisableNsfwBtn").classList.toggle("primary", !allowOn);
        $("csAllowNsfwBtn").classList.toggle("primary", allowOn);
        modal.classList.add("open");
      }}

      async function saveContentPreference(allowNsfw) {{
        if (!state.user) {{
          showToast("Сначала войдите через Telegram");
          return;
        }}
        try {{
          const res = await apiFetch("/api/settings/content", {{
            method: "POST",
            headers: {{ "Content-Type": "application/json" }},
            body: JSON.stringify({{
              allow_nsfw: Boolean(allowNsfw),
              onboarding_done: true,
            }}),
          }});
          if (res && res.user) {{
            state.user = {{ ...state.user, ...res.user }};
          }}
          try {{ localStorage.setItem(`fp_content_onb_done_${{state.user.id}}`, "1"); }} catch (_) {{}}
          renderNsfwSettingBtn();
          $("contentSettingsModal").classList.remove("open");
          showToast(state.user.allow_nsfw ? "Контент 18+ разрешён" : "Включён безопасный режим (без 18+)");
          await refreshLists(false);
        }} catch (err) {{
          showToast((err && err.message) || "Не удалось сохранить настройки контента");
        }}
      }}

      $("nsfwSettingBtn").addEventListener("click", () => openContentSettingsModal(false));
      $("csCloseBtn").addEventListener("click", () => $("contentSettingsModal").classList.remove("open"));
      $("csDisableNsfwBtn").addEventListener("click", () => saveContentPreference(false));
      $("csAllowNsfwBtn").addEventListener("click", () => saveContentPreference(true));

      // Вкладки чужого профиля + комментарии
      $("authorTabPosts").addEventListener("click", () => {{
        $("authorTabPosts").classList.add("active"); $("authorTabComments").classList.remove("active");
        $("authorPostsPane").style.display = "block"; $("authorCommentsPane").style.display = "none";
      }});
      $("authorTabComments").addEventListener("click", () => {{
        $("authorTabComments").classList.add("active"); $("authorTabPosts").classList.remove("active");
        $("authorPostsPane").style.display = "none"; $("authorCommentsPane").style.display = "block";
      }});
      $("authorLoadMoreBtn").addEventListener("click", () => loadAuthorProfilePage(state.currentAuthorId, true, true));
      $("authorCancelReplyBtn").addEventListener("click", () => {{ state.authorReplyToId = ""; $("authorReplyBanner").classList.remove("open"); }});
      $("authorCommentForm").addEventListener("submit", async (e) => {{
        e.preventDefault();
        if (!state.user) {{ showToast("Войдите через Telegram, чтобы комментировать"); return; }}
        if (!state.currentAuthorId || state.commentSubmitting) return;
        const text = $("authorCommentInput").value.trim();
        if (!text) return;
        state.commentSubmitting = true;
        const subBtn = $("authorCommentForm").querySelector('button[type="submit"]');
        if (subBtn) subBtn.disabled = true;
        try {{
          await apiFetch(`/api/profile/${{state.currentAuthorId}}/comments`, {{
            method: "POST",
            headers: {{ "Content-Type": "application/json" }},
            body: JSON.stringify({{ text, reply_to_id: state.authorReplyToId }}),
          }});
          $("authorCommentInput").value = "";
          state.authorReplyToId = "";
          $("authorReplyBanner").classList.remove("open");
          state.profileCache.delete(state.currentAuthorId);
          await loadAuthorProfilePage(state.currentAuthorId, false, true);
        }} catch (err) {{
          showToast(err.message);
        }} finally {{
          state.commentSubmitting = false;
          if (subBtn) subBtn.disabled = false;
        }}
      }});

      async function loadAuthorProfilePage(authorId, append = false, forceRefresh = false) {{
        const offset = append ? state.authorPostsOffset : 0;
        let a = (!append && !forceRefresh) ? state.profileCache.get(authorId) : null;
        if (!a) {{
          const res = await apiFetch(`/api/authors/${{encodeURIComponent(authorId)}}?offset=${{offset}}&limit=18`);
          a = res.author;
          if (!append) state.profileCache.set(authorId, a);
        }}
        state.authorProfileData = a;
        state.authorPostsOffset = a.next_offset || (offset + (a.posts || []).length);
        state.authorHasMore = Boolean(a.has_more);
        $("headerTitle").textContent = a.display_name || "Автор";
        applyProfileVisuals(
          $("authorShell"), $("authorBgLayer"), $("authorBanner"), $("authorDecoRow"),
          $("authorAvWrap"), $("authorViewAvatar"), $("authorViewName"), $("authorViewHandle"),
          $("authorViewBio"), $("authorViewLinks"), a
        );
        $("authorViewStats").innerHTML = `
          <div class="prof-stat-pill"><div class="prof-stat-num">${{a.posts_count || 0}}</div><div class="prof-stat-lbl">Публикации</div></div>
          <div class="prof-stat-pill"><div class="prof-stat-num">${{a.followers_count || 0}}</div><div class="prof-stat-lbl">Подписчики</div></div>
          <div class="prof-stat-pill"><div class="prof-stat-num">${{a.total_views || 0}}</div><div class="prof-stat-lbl">Просмотры</div></div>
        `;
        const fBtn = $("authorFollowBtn");
        const isSelf = Boolean(state.user && state.user.id === a.id);
        if (isSelf) {{
          fBtn.style.display = "none";
        }} else {{
          fBtn.style.display = "inline-flex";
          fBtn.classList.toggle("primary", !a.is_following);
          fBtn.innerHTML = a.is_following ? `${{iconSvg("check", "ic ic-sm")}} Вы подписаны` : `${{iconSvg("user-plus", "ic ic-sm")}} Подписаться`;
        }}
        renderTikTokGrid($("authorPostsGrid"), $("authorPostsEmpty"), a.posts || [], append);
        $("authorLoadMoreBtn").style.display = state.authorHasMore ? "inline-flex" : "none";
        if (!append) {{
          FrankPhotoPrefetch.prefetchProfileAssets(a);
          renderProfileMusicPlayer($("authorProfileMusicBox"), a);
          const canComment = a.profile_comments_enabled !== false || isSelf;
          $("authorCommentForm").style.display = canComment ? "flex" : "none";
          $("authorCommentsDisabledNote").style.display = canComment ? "none" : "block";
          renderProfileCommentsList(
            $("authorCommentsList"), $("authorCommentsHeading"), authorId, a.profile_comments || [], isSelf,
            (c) => {{
              state.authorReplyToId = c.id;
              $("authorReplyText").textContent = `Ответ для ${{c.author_name}}`;
              $("authorReplyBanner").classList.add("open");
              $("authorCommentInput").focus();
            }},
            () => loadAuthorProfilePage(authorId, false, true)
          );
        }}
      }}

      // ===== Редактор профиля, TikTok-аватар, обложка с безопасной областью и единая палитра (v57) =====
      const PALETTE_TARGETS = [
        {{ key: "cover", label: "Обложка" }},
        {{ key: "bg", label: "Фон" }},
        {{ key: "avatar", label: "Аватар / декор" }},
        {{ key: "frame", label: "Рамка" }},
        {{ key: "accent", label: "Акцент" }},
        {{ key: "text", label: "Текст" }},
        {{ key: "card", label: "Карточки" }},
      ];
      const PALETTE_SWATCHES = ["#38BDF8", "#A855F7", "#F43F5E", "#10B981", "#F59E0B", "#EC4899", "#0B0B0D", "#1E293B", "#F8FAFC"];
      let activePalTarget = "accent";

      function hexToRgbHsl(hex) {{
        const m = /^#([0-9a-f]{{6}})$/i.exec(String(hex || "").trim());
        if (!m) return "Авто (тема по умолчанию)";
        const n = parseInt(m[1], 16);
        const r = (n >> 16) & 255, g = (n >> 8) & 255, b = n & 255;
        const rn = r / 255, gn = g / 255, bn = b / 255;
        const mx = Math.max(rn, gn, bn), mn = Math.min(rn, gn, bn);
        const l = (mx + mn) / 2;
        let h = 0, s = 0;
        if (mx !== mn) {{
          const d = mx - mn;
          s = l > 0.5 ? d / (2 - mx - mn) : d / (mx + mn);
          if (mx === rn) h = ((gn - bn) / d + (gn < bn ? 6 : 0)) * 60;
          else if (mx === gn) h = ((bn - rn) / d + 2) * 60;
          else h = ((rn - gn) / d + 4) * 60;
        }}
        return `RGB(${{r}}, ${{g}}, ${{b}}) · HSL(${{Math.round(h)}}°, ${{Math.round(s * 100)}}%, ${{Math.round(l * 100)}}%)`;
      }}

      const peDraft = {{
        display_name: "", custom_username: "", bio: "", photo_url: "",
        avatar_pos_x: 50, avatar_pos_y: 50, avatar_zoom: 1.0,
        frame_id: "", custom_frame_url: "",
        banner_url: "", banner_preset: "", banner_pos_x: 50, banner_pos_y: 50, banner_zoom: 1.0,
        bg_url: "", bg_preset: "", theme_accent: "",
        theme_palette: {{}}, saved_palette: {{}},
        name_emoji: "", deco_emojis: [], links: [], profile_comments_enabled: true,
        reset_avatar: false, clear_banner: false, clear_banner_image: false, clear_bg: false, clear_bg_image: false,
      }};

      function renderPePreview() {{
        applyProfileVisuals(
          $("pePreviewShell"), $("pePrevBg"), $("pePrevBanner"), $("pePrevDeco"),
          $("pePrevAvWrap"), $("pePrevAvatar"), $("pePrevName"), $("pePrevHandle"),
          $("pePrevBio"), $("pePrevLinks"),
          {{ ...peDraft, username: peDraft.custom_username || (state.user && state.user.username) || "" }}
        );
      }}

      function syncPaletteEditorUI() {{
        const tRow = $("pePalTargetsRow");
        tRow.innerHTML = "";
        PALETTE_TARGETS.forEach((pt) => {{
          const col = peDraft.theme_palette[pt.key] || "";
          const b = document.createElement("button");
          b.type = "button";
          b.className = `mini-btn ${{activePalTarget === pt.key ? "active" : ""}}`;
          b.innerHTML = col
            ? `<span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:${{col}};border:1px solid rgba(255,255,255,0.4);"></span> ${{pt.label}}`
            : pt.label;
          b.addEventListener("click", () => {{ activePalTarget = pt.key; syncPaletteEditorUI(); }});
          tRow.appendChild(b);
        }});
        const curHex = peDraft.theme_palette[activePalTarget] || (activePalTarget === "accent" ? peDraft.theme_accent : "") || "";
        $("pePalPicker").value = /^#[0-9A-Fa-f]{{6}}$/.test(curHex) ? curHex : "#38BDF8";
        $("pePalHex").value = curHex;
        $("pePalMeta").textContent = curHex ? hexToRgbHsl(curHex) : "Авто (тема по умолчанию)";
        $("pePalLoadComboBtn").style.display = Object.keys(peDraft.saved_palette || {{}}).length ? "inline-flex" : "none";

        const swRow = $("peThemeSwatches");
        swRow.innerHTML = "";
        PALETTE_SWATCHES.forEach((hex) => {{
          const b = document.createElement("button");
          b.type = "button";
          b.className = `pe-swatch ${{curHex.toUpperCase() === hex ? "active" : ""}}`;
          b.style.background = hex;
          b.title = hex;
          b.addEventListener("click", () => {{ setPaletteColor(activePalTarget, hex); }});
          swRow.appendChild(b);
        }});
      }}

      function setPaletteColor(key, hex) {{
        const clean = String(hex || "").trim().toUpperCase();
        if (!clean) {{
          delete peDraft.theme_palette[key];
          if (key === "accent") peDraft.theme_accent = "";
        }} else if (/^#[0-9A-F]{{6}}$/.test(clean)) {{
          peDraft.theme_palette[key] = clean;
          if (key === "accent") peDraft.theme_accent = clean;
        }} else {{
          return;
        }}
        syncPaletteEditorUI();
        renderPePreview();
      }}

      function renderPeControls() {{
        const fRow = $("peFramesRow");
        fRow.innerHTML = "";
        const frames = peDraft.custom_frame_url ? PROFILE_FRAMES.concat([{{ id: "custom", label: "Своя рамка" }}]) : PROFILE_FRAMES;
        frames.forEach((fr) => {{
          const b = document.createElement("button");
          b.type = "button";
          b.className = `mini-btn ${{peDraft.frame_id === fr.id ? "active" : ""}}`;
          b.textContent = fr.label;
          b.addEventListener("click", () => {{ peDraft.frame_id = fr.id; renderPeControls(); renderPePreview(); }});
          fRow.appendChild(b);
        }});
        const bRow = $("peBannerPresets");
        bRow.innerHTML = "";
        BANNER_PRESETS.forEach((pr) => {{
          const b = document.createElement("button");
          b.type = "button";
          b.className = `mini-btn ${{(!peDraft.banner_url && peDraft.banner_preset === pr.id) ? "active" : ""}}`;
          b.textContent = pr.label;
          b.addEventListener("click", () => {{
            peDraft.banner_preset = pr.id; peDraft.banner_url = ""; peDraft.clear_banner_image = true; peDraft.clear_banner = false;
            delete peDraft.theme_palette.cover;
            renderPeControls(); renderPePreview();
          }});
          bRow.appendChild(b);
        }});
        const bgRow = $("peBgPresets");
        bgRow.innerHTML = "";
        BG_PRESETS.forEach((pr) => {{
          const b = document.createElement("button");
          b.type = "button";
          b.className = `mini-btn ${{(!peDraft.bg_url && peDraft.bg_preset === pr.id) ? "active" : ""}}`;
          b.textContent = pr.label;
          b.addEventListener("click", () => {{
            peDraft.bg_preset = pr.id; peDraft.bg_url = ""; peDraft.clear_bg_image = true; peDraft.clear_bg = false;
            renderPeControls(); renderPePreview();
          }});
          bgRow.appendChild(b);
        }});
        syncPaletteEditorUI();
        const neRow = $("peNameEmojiRow");
        neRow.innerHTML = "";
        const noneB = document.createElement("button");
        noneB.type = "button";
        noneB.className = `mini-btn ${{!peDraft.name_emoji ? "active" : ""}}`;
        noneB.textContent = "Нет";
        noneB.addEventListener("click", () => {{ peDraft.name_emoji = ""; renderPeControls(); renderPePreview(); }});
        neRow.appendChild(noneB);
        CUSTOM_EMOJIS.forEach((em) => {{
          const b = document.createElement("button");
          b.type = "button";
          b.className = `mini-btn ${{peDraft.name_emoji === em.token ? "active" : ""}}`;
          b.innerHTML = renderCustomEmojiHtml(em.token);
          b.addEventListener("click", () => {{ peDraft.name_emoji = em.token; renderPeControls(); renderPePreview(); }});
          neRow.appendChild(b);
        }});
        const deRow = $("peDecoEmojiRow");
        deRow.innerHTML = "";
        CUSTOM_EMOJIS.forEach((em) => {{
          const active = peDraft.deco_emojis.includes(em.token);
          const b = document.createElement("button");
          b.type = "button";
          b.className = `mini-btn ${{active ? "active" : ""}}`;
          b.innerHTML = renderCustomEmojiHtml(em.token);
          b.addEventListener("click", () => {{
            if (active) peDraft.deco_emojis = peDraft.deco_emojis.filter((x) => x !== em.token);
            else if (peDraft.deco_emojis.length < 6) peDraft.deco_emojis.push(em.token);
            else showToast("Максимум 6 декоративных эмодзи");
            renderPeControls(); renderPePreview();
          }});
          deRow.appendChild(b);
        }});
        const lList = $("peLinksList");
        lList.innerHTML = "";
        peDraft.links.forEach((lk, i) => {{
          const item = document.createElement("div");
          item.className = "pe-link-item";
          item.innerHTML = `<div style="min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;"><b>${{escapeHtml(lk.title)}}</b> · <span style="color:var(--muted);">${{escapeHtml(lk.url)}}</span></div>`;
          const btns = document.createElement("div");
          btns.style.display = "flex"; btns.style.gap = "4px";
          if (i > 0) {{
            const up = document.createElement("button"); up.type = "button"; up.className = "mini-btn"; up.textContent = "↑";
            up.addEventListener("click", () => {{ [peDraft.links[i - 1], peDraft.links[i]] = [peDraft.links[i], peDraft.links[i - 1]]; renderPeControls(); renderPePreview(); }});
            btns.appendChild(up);
          }}
          if (i < peDraft.links.length - 1) {{
            const dn = document.createElement("button"); dn.type = "button"; dn.className = "mini-btn"; dn.textContent = "↓";
            dn.addEventListener("click", () => {{ [peDraft.links[i + 1], peDraft.links[i]] = [peDraft.links[i], peDraft.links[i + 1]]; renderPeControls(); renderPePreview(); }});
            btns.appendChild(dn);
          }}
          const del = document.createElement("button"); del.type = "button"; del.className = "mini-btn"; del.style.color = "var(--danger)"; del.textContent = "×";
          del.addEventListener("click", () => {{ peDraft.links.splice(i, 1); renderPeControls(); renderPePreview(); }});
          btns.appendChild(del);
          item.appendChild(btns);
          lList.appendChild(item);
        }});
      }}

      function openProfileEditor() {{
        const src = state.myProfileData || state.user;
        if (!src) {{ showToast("Сначала войдите через Telegram"); return; }}
        Object.assign(peDraft, {{
          display_name: src.display_name || "",
          custom_username: src.custom_username || "",
          bio: src.bio || "",
          photo_url: src.photo_url || "",
          avatar_media_type: src.avatar_media_type || "photo",
          avatar_mime_type: src.avatar_mime_type || "image/jpeg",
          avatar_pos_x: Number(src.avatar_pos_x ?? 50),
          avatar_pos_y: Number(src.avatar_pos_y ?? 50),
          avatar_zoom: Number(src.avatar_zoom ?? 1.0),
          frame_id: src.frame_id || "",
          custom_frame_url: src.custom_frame_url || "",
          banner_url: src.banner_url || "",
          banner_media_type: src.banner_media_type || "photo",
          banner_mime_type: src.banner_mime_type || "image/jpeg",
          banner_preset: src.banner_preset || "",
          banner_pos_x: Number(src.banner_pos_x ?? 50),
          banner_pos_y: Number(src.banner_pos_y ?? 50),
          banner_zoom: Number(src.banner_zoom ?? 1.0),
          bg_url: src.bg_url || "",
          bg_preset: src.bg_preset || "",
          theme_accent: src.theme_accent || "",
          theme_palette: (src.theme_palette && typeof src.theme_palette === "object") ? {{ ...src.theme_palette }} : {{}},
          saved_palette: (src.saved_palette && typeof src.saved_palette === "object") ? {{ ...src.saved_palette }} : {{}},
          name_emoji: src.name_emoji || "",
          deco_emojis: Array.isArray(src.deco_emojis) ? [...src.deco_emojis] : [],
          links: Array.isArray(src.links) ? src.links.map((x) => ({{ ...x }})) : [],
          profile_comments_enabled: src.profile_comments_enabled !== false,
          profile_music_enabled: src.profile_music_enabled !== false,
          primary_track_id: src.primary_track_id || "",
          profile_tracks: Array.isArray(src.profile_tracks) ? src.profile_tracks.map((t) => ({{ ...t }})) : [],
          reset_avatar: false, clear_banner: false, clear_banner_image: false, clear_bg: false, clear_bg_image: false,
        }});
        if (peDraft.theme_accent && !peDraft.theme_palette.accent) peDraft.theme_palette.accent = peDraft.theme_accent;
        $("peDisplayName").value = peDraft.display_name;
        $("peUsername").value = peDraft.custom_username;
        $("peBio").value = peDraft.bio;
        $("peCommentsEnabled").checked = peDraft.profile_comments_enabled;
        if ($("peMusicEnabled")) $("peMusicEnabled").checked = peDraft.profile_music_enabled;
        pePendingAudioFile = null;
        pePendingCoverFile = null;
        if ($("peTrackAudioFile")) $("peTrackAudioFile").value = "";
        if ($("peTrackCoverFile")) $("peTrackCoverFile").value = "";
        if ($("peTrackTitle")) $("peTrackTitle").value = "";
        if ($("peTrackArtist")) $("peTrackArtist").value = "";
        _updatePeTrackFileInfo();
        renderPeTracksList();
        renderPeControls();
        renderPePreview();
        $("profileEditorModal").classList.add("open");
        if (state.user && (!state.myProfileData || !Array.isArray(state.myProfileData.profile_tracks))) {{
          apiFetch(`/api/authors/${{state.user.id}}?offset=0&limit=1&_ts=${{Date.now()}}`, {{ cache: "no-store" }})
            .then((r) => {{
              if (r && r.author) {{
                state.myProfileData = {{ ...(state.myProfileData || {{}}), ...r.author }};
                peDraft.profile_tracks = Array.isArray(r.author.profile_tracks) ? r.author.profile_tracks.map((t) => ({{ ...t }})) : [];
                peDraft.primary_track_id = r.author.primary_track_id || "";
                peDraft.profile_music_enabled = r.author.profile_music_enabled !== false;
                if ($("peMusicEnabled")) $("peMusicEnabled").checked = peDraft.profile_music_enabled;
                renderPeTracksList();
              }}
            }})
            .catch(() => {{}});
        }}
      }}

      $("openProfileEditorBtn").addEventListener("click", openProfileEditor);
      $("peCloseBtn").addEventListener("click", () => $("profileEditorModal").classList.remove("open"));
      $("peCancelBtn").addEventListener("click", () => $("profileEditorModal").classList.remove("open"));

      $("peDisplayName").addEventListener("input", (e) => {{ peDraft.display_name = e.target.value; renderPePreview(); }});
      $("peUsername").addEventListener("input", (e) => {{ peDraft.custom_username = e.target.value.replace(/^@/, ""); renderPePreview(); }});
      $("peBio").addEventListener("input", (e) => {{ peDraft.bio = e.target.value; renderPePreview(); }});
      $("peCommentsEnabled").addEventListener("change", (e) => {{ peDraft.profile_comments_enabled = e.target.checked; }});
      if ($("peMusicEnabled")) {{
        $("peMusicEnabled").addEventListener("change", (e) => {{ peDraft.profile_music_enabled = e.target.checked; }});
      }}

      let pePendingAudioFile = null;
      let pePendingCoverFile = null;
      function _updatePeTrackFileInfo(customMsg, isError) {{
        const info = $("peTrackFileInfo");
        const addBtn = $("peUploadTrackBtn");
        if (!info) return;
        if (customMsg) {{
          info.style.display = "block";
          info.style.color = isError ? "var(--danger, #f43f5e)" : "var(--accent, #38bdf8)";
          info.textContent = customMsg;
          return;
        }}
        const parts = [];
        if (pePendingAudioFile) parts.push(`Аудио: ${{pePendingAudioFile.name}} (${{(pePendingAudioFile.size / (1024 * 1024)).toFixed(1)}} МБ)`);
        if (pePendingCoverFile) parts.push(`Обложка: ${{pePendingCoverFile.name}}`);
        if (parts.length) {{
          info.style.display = "block";
          info.style.color = pePendingAudioFile ? "var(--accent, #38bdf8)" : "var(--muted)";
          info.textContent = pePendingAudioFile
            ? `${{parts.join(" • ")}} — нажмите «Добавить трек», чтобы сохранить в профиль`
            : parts.join(" • ");
          if (addBtn && pePendingAudioFile) addBtn.style.boxShadow = "0 0 0 2px var(--accent, #38bdf8)";
        }} else {{
          info.style.display = "none";
          info.style.color = "var(--muted)";
          info.textContent = "";
          if (addBtn) addBtn.style.boxShadow = "";
        }}
      }}

      function renderPeTracksList() {{
        const box = $("peTracksList");
        if (!box) return;
        const tracks = Array.isArray(peDraft.profile_tracks) ? peDraft.profile_tracks : [];
        box.innerHTML = "";
        if (!tracks.length) {{
          box.innerHTML = `<div style="font-size:12px;color:var(--muted);">Треков пока нет. Загрузите MP3, M4A, OGG, WAV или FLAC.</div>`;
          return;
        }}
        tracks.forEach((tr, i) => {{
          const isPrimary = (peDraft.primary_track_id && peDraft.primary_track_id === tr.id) || (!peDraft.primary_track_id && i === 0);
          const item = document.createElement("div");
          item.className = "pe-track-item" + (isPrimary ? " primary" : "");
          const covHtml = tr.cover_url
            ? `<div class="prof-music-cover" style="width:36px;height:36px;flex:0 0 36px;"><img src="${{escapeHtml(tr.cover_url)}}" alt="" /></div>`
            : `<div class="prof-music-cover" style="width:36px;height:36px;flex:0 0 36px;">${{FP_MUSIC_ICONS.music}}</div>`;
          item.innerHTML = `
            ${{covHtml}}
            <div class="pe-track-info">
              <div class="prof-music-title" style="font-size:12.5px;">${{escapeHtml(tr.title || "Без названия")}}</div>
              <div class="prof-music-artist">${{escapeHtml(tr.artist || "Без исполнителя")}}</div>
            </div>
            <div class="pe-track-actions">
              <button type="button" class="mini-btn" data-act="primary" title="Главный трек">${{isPrimary ? FP_MUSIC_ICONS.starFilled : FP_MUSIC_ICONS.star}}</button>
              <button type="button" class="mini-btn" data-act="up" title="Выше" ${{i === 0 ? "disabled" : ""}}>${{FP_MUSIC_ICONS.up}}</button>
              <button type="button" class="mini-btn" data-act="down" title="Ниже" ${{i === tracks.length - 1 ? "disabled" : ""}}>${{FP_MUSIC_ICONS.down}}</button>
              <button type="button" class="mini-btn" data-act="del" style="color:var(--danger);" title="Удалить">${{FP_MUSIC_ICONS.trash}}</button>
            </div>
          `;
          const applyServerUser = (u) => {{
            if (!u) return;
            state.user = {{ ...state.user, ...u }};
            state.myProfileData = {{ ...(state.myProfileData || {{}}), ...u }};
            peDraft.profile_tracks = Array.isArray(u.profile_tracks) ? u.profile_tracks.map((x) => ({{ ...x }})) : [];
            peDraft.primary_track_id = u.primary_track_id || "";
            state.profileCache.delete(state.user.id);
            renderPeTracksList();
            renderProfileMusicPlayer($("myProfileMusicBox"), state.myProfileData);
          }};
          item.querySelector('[data-act="primary"]').addEventListener("click", async () => {{
            try {{
              const r = await apiFetch(`/api/profile/tracks/${{encodeURIComponent(tr.id)}}`, {{
                method: "PATCH",
                headers: {{ "Content-Type": "application/json" }},
                body: JSON.stringify({{ set_primary: true }}),
              }});
              applyServerUser(r.user);
              showToast("Выбран главный трек профиля");
            }} catch (err) {{ showToast(err.message); }}
          }});
          item.querySelector('[data-act="up"]').addEventListener("click", async () => {{
            try {{
              const r = await apiFetch(`/api/profile/tracks/${{encodeURIComponent(tr.id)}}`, {{
                method: "PATCH",
                headers: {{ "Content-Type": "application/json" }},
                body: JSON.stringify({{ move: "up" }}),
              }});
              applyServerUser(r.user);
            }} catch (err) {{ showToast(err.message); }}
          }});
          item.querySelector('[data-act="down"]').addEventListener("click", async () => {{
            try {{
              const r = await apiFetch(`/api/profile/tracks/${{encodeURIComponent(tr.id)}}`, {{
                method: "PATCH",
                headers: {{ "Content-Type": "application/json" }},
                body: JSON.stringify({{ move: "down" }}),
              }});
              applyServerUser(r.user);
            }} catch (err) {{ showToast(err.message); }}
          }});
          item.querySelector('[data-act="del"]').addEventListener("click", async () => {{
            try {{
              const r = await apiFetch(`/api/profile/tracks/${{encodeURIComponent(tr.id)}}`, {{ method: "DELETE" }});
              applyServerUser(r.user);
              showToast("Трек удалён");
            }} catch (err) {{ showToast(err.message); }}
          }});
          box.appendChild(item);
        }});
      }}

      if ($("pePickTrackAudioBtn")) {{
        $("pePickTrackAudioBtn").addEventListener("click", () => $("peTrackAudioFile").click());
        $("peTrackAudioFile").addEventListener("change", (e) => {{
          const f = e.target.files && e.target.files[0];
          if (!f) return;
          pePendingAudioFile = f;
          if (!$("peTrackTitle").value.trim()) {{
            $("peTrackTitle").value = (f.name || "").replace(/\.[^.]+$/, "").slice(0, 80);
          }}
          _updatePeTrackFileInfo();
        }});
      }}
      if ($("pePickTrackCoverBtn")) {{
        $("pePickTrackCoverBtn").addEventListener("click", () => $("peTrackCoverFile").click());
        $("peTrackCoverFile").addEventListener("change", (e) => {{
          const f = e.target.files && e.target.files[0];
          if (!f) return;
          pePendingCoverFile = f;
          _updatePeTrackFileInfo();
        }});
      }}
      if ($("peUploadTrackBtn")) {{
        $("peUploadTrackBtn").addEventListener("click", async () => {{
          if (!pePendingAudioFile) {{
            showToast("Сначала выберите аудиофайл");
            return;
          }}
          const btn = $("peUploadTrackBtn");
          btn.disabled = true;
          btn.textContent = "Загрузка…";
          try {{
            const audioUpId = await uploadProfileFileChunked(pePendingAudioFile, (pct) => {{
              btn.textContent = `Загрузка ${{pct}}%`;
            }});
            let coverUpId = "";
            if (pePendingCoverFile) {{
              btn.textContent = "Обложка…";
              coverUpId = await uploadProfileFileChunked(pePendingCoverFile, () => {{}});
            }}
            btn.textContent = "Сохранение…";
            _updatePeTrackFileInfo("Сохранение трека в базе данных…", false);
            const r = await apiFetch("/api/profile/tracks", {{
              method: "POST",
              retryOnBusy: true,
              headers: {{ "Content-Type": "application/json" }},
              body: JSON.stringify({{
                upload_id: audioUpId,
                cover_upload_id: coverUpId,
                title: $("peTrackTitle").value.trim(),
                artist: $("peTrackArtist").value.trim(),
              }}),
            }});
            if (!r || !r.user || !Array.isArray(r.user.profile_tracks)) {{
              throw new Error("Сервер не вернул обновлённый список треков");
            }}
            state.user = {{ ...state.user, ...r.user }};
            state.myProfileData = {{ ...(state.myProfileData || {{}}), ...r.user }};
            peDraft.profile_tracks = r.user.profile_tracks.map((x) => ({{ ...x }}));
            peDraft.primary_track_id = r.user.primary_track_id || "";
            state.profileCache.delete(state.user.id);
            pePendingAudioFile = null;
            pePendingCoverFile = null;
            $("peTrackAudioFile").value = "";
            $("peTrackCoverFile").value = "";
            $("peTrackTitle").value = "";
            $("peTrackArtist").value = "";
            _updatePeTrackFileInfo();
            renderPeTracksList();
            renderProfileMusicPlayer($("myProfileMusicBox"), state.myProfileData);
            if (state.currentAuthorId && state.currentAuthorId === state.user.id) {{
              renderProfileMusicPlayer($("authorProfileMusicBox"), state.myProfileData);
            }}
            showToast("Трек добавлен в профиль!");
          }} catch (err) {{
            const msg = (err && err.message) || "Ошибка загрузки трека";
            _updatePeTrackFileInfo("Ошибка: " + msg, true);
            showToast(msg);
          }} finally {{
            btn.disabled = false;
            btn.textContent = "Добавить трек";
          }}
        }});
      }}

      // Палитра: color picker, HEX, сохранить/загрузить/сбросить
      $("pePalPicker").addEventListener("input", (e) => {{ setPaletteColor(activePalTarget, e.target.value); }});
      $("pePalHex").addEventListener("input", (e) => {{
        let v = e.target.value.trim();
        if (v && !v.startsWith("#")) v = "#" + v;
        if (/^#[0-9A-Fa-f]{{6}}$/.test(v)) setPaletteColor(activePalTarget, v);
      }});
      $("pePalClearTargetBtn").addEventListener("click", () => {{ setPaletteColor(activePalTarget, ""); }});
      $("pePalSaveComboBtn").addEventListener("click", () => {{
        peDraft.saved_palette = {{ ...peDraft.theme_palette }};
        syncPaletteEditorUI();
        showToast("Цветовая комбинация сохранена (нажмите «Сохранить профиль»)");
      }});
      $("pePalLoadComboBtn").addEventListener("click", () => {{
        if (!Object.keys(peDraft.saved_palette || {{}}).length) return;
        peDraft.theme_palette = {{ ...peDraft.saved_palette }};
        peDraft.theme_accent = peDraft.theme_palette.accent || "";
        syncPaletteEditorUI();
        renderPePreview();
        showToast("Сохранённая палитра применена");
      }});
      $("pePalResetAllBtn").addEventListener("click", () => {{
        peDraft.theme_palette = {{}};
        peDraft.theme_accent = "";
        syncPaletteEditorUI();
        renderPePreview();
        showToast("Оформление сброшено к стандартному");
      }});

      // ===== Полноценный редактор аватарки (TikTok-стиль: круг, drag, pinch-to-zoom, EXIF/canvas) =====
      const avCrop = {{ file: null, objUrl: "", zoom: 1.0, posX: 50, posY: 50, natW: 0, natH: 0 }};
      function renderAvCropTransform() {{
        const img = $("avCropImg");
        const stage = $("avCropStage");
        if (!img || !stage || !avCrop.natW || !avCrop.natH) return;
        const box = 212;
        const baseScale = Math.max(box / avCrop.natW, box / avCrop.natH);
        const effScale = baseScale * avCrop.zoom;
        const drawW = avCrop.natW * effScale;
        const drawH = avCrop.natH * effScale;
        const maxShiftX = Math.max(0, (drawW - box) / 2);
        const maxShiftY = Math.max(0, (drawH - box) / 2);
        const tx = ((50 - avCrop.posX) / 50) * maxShiftX;
        const ty = ((50 - avCrop.posY) / 50) * maxShiftY;
        img.style.width = `${{drawW}}px`;
        img.style.height = `${{drawH}}px`;
        img.style.transform = `translate(-50%, -50%) translate3d(${{tx.toFixed(1)}}px, ${{ty.toFixed(1)}}px, 0)`;
        $("avCropZoom").value = String(Math.round(avCrop.zoom * 100));
        $("avCropZoomVal").textContent = `${{Math.round(avCrop.zoom * 100)}}%`;
        $("avCropPosX").value = String(Math.round(avCrop.posX));
        $("avCropPosY").value = String(Math.round(avCrop.posY));
      }}
      function openAvatarCropEditor(fileOrUrl) {{
        if (avCrop.objUrl) {{ URL.revokeObjectURL(avCrop.objUrl); avCrop.objUrl = ""; }}
        avCrop.file = (fileOrUrl instanceof File) ? fileOrUrl : null;
        avCrop.zoom = avCrop.file ? 1.0 : Number(peDraft.avatar_zoom || 1.0);
        avCrop.posX = avCrop.file ? 50 : Number(peDraft.avatar_pos_x ?? 50);
        avCrop.posY = avCrop.file ? 50 : Number(peDraft.avatar_pos_y ?? 50);
        const srcUrl = avCrop.file ? (avCrop.objUrl = URL.createObjectURL(avCrop.file)) : String(fileOrUrl || peDraft.photo_url || "");
        if (!srcUrl) {{ showToast("Сначала загрузите изображение аватара"); return; }}
        const img = $("avCropImg");
        img.onload = () => {{
          avCrop.natW = img.naturalWidth || 512;
          avCrop.natH = img.naturalHeight || 512;
          renderAvCropTransform();
        }};
        img.src = srcUrl;
        $("avatarCropModal").classList.add("open");
      }}
      function closeAvatarCropEditor() {{
        $("avatarCropModal").classList.remove("open");
        if (avCrop.objUrl) {{ URL.revokeObjectURL(avCrop.objUrl); avCrop.objUrl = ""; }}
        avCrop.file = null;
      }}
      function bindCropGestures(stageEl, stateObj, maxZoom, onUpdate) {{
        let dragging = false, lx = 0, ly = 0, pinchDist = 0, pinchStartZoom = 1;
        stageEl.addEventListener("pointerdown", (e) => {{
          if (e.pointerType === "touch") return;
          dragging = true; lx = e.clientX; ly = e.clientY;
          try {{ stageEl.setPointerCapture(e.pointerId); }} catch (_) {{}}
        }});
        stageEl.addEventListener("pointermove", (e) => {{
          if (!dragging) return;
          const dx = e.clientX - lx, dy = e.clientY - ly;
          lx = e.clientX; ly = e.clientY;
          stateObj.posX = Math.max(0, Math.min(100, stateObj.posX - dx * 0.45));
          stateObj.posY = Math.max(0, Math.min(100, stateObj.posY - dy * 0.45));
          onUpdate();
        }});
        stageEl.addEventListener("pointerup", () => {{ dragging = false; }});
        stageEl.addEventListener("pointercancel", () => {{ dragging = false; }});
        stageEl.addEventListener("touchstart", (e) => {{
          if (e.touches.length === 1) {{
            dragging = true; lx = e.touches[0].clientX; ly = e.touches[0].clientY; pinchDist = 0;
          }} else if (e.touches.length === 2) {{
            dragging = false;
            pinchDist = Math.hypot(e.touches[0].clientX - e.touches[1].clientX, e.touches[0].clientY - e.touches[1].clientY);
            pinchStartZoom = stateObj.zoom;
          }}
        }}, {{ passive: true }});
        stageEl.addEventListener("touchmove", (e) => {{
          if (e.touches.length === 1 && dragging) {{
            e.preventDefault();
            const dx = e.touches[0].clientX - lx, dy = e.touches[0].clientY - ly;
            lx = e.touches[0].clientX; ly = e.touches[0].clientY;
            stateObj.posX = Math.max(0, Math.min(100, stateObj.posX - dx * 0.45));
            stateObj.posY = Math.max(0, Math.min(100, stateObj.posY - dy * 0.45));
            onUpdate();
          }} else if (e.touches.length === 2 && pinchDist > 0) {{
            e.preventDefault();
            const d = Math.hypot(e.touches[0].clientX - e.touches[1].clientX, e.touches[0].clientY - e.touches[1].clientY);
            stateObj.zoom = Math.max(1.0, Math.min(maxZoom, pinchStartZoom * (d / pinchDist)));
            onUpdate();
          }}
        }}, {{ passive: false }});
        stageEl.addEventListener("touchend", () => {{ dragging = false; pinchDist = 0; }}, {{ passive: true }});
      }}
      bindCropGestures($("avCropStage"), avCrop, 3.0, renderAvCropTransform);
      $("avCropZoom").addEventListener("input", (e) => {{ avCrop.zoom = Number(e.target.value) / 100; renderAvCropTransform(); }});
      $("avCropPosX").addEventListener("input", (e) => {{ avCrop.posX = Number(e.target.value); renderAvCropTransform(); }});
      $("avCropPosY").addEventListener("input", (e) => {{ avCrop.posY = Number(e.target.value); renderAvCropTransform(); }});
      $("avCropResetBtn").addEventListener("click", () => {{ avCrop.zoom = 1.0; avCrop.posX = 50; avCrop.posY = 50; renderAvCropTransform(); }});
      $("avCropCloseBtn").addEventListener("click", closeAvatarCropEditor);
      $("avCropCancelBtn").addEventListener("click", closeAvatarCropEditor);

      async function renderOrientedAvatarBlob(file) {{
        const mime = /^image\/(png|webp)$/i.test(file.type || "") ? file.type : "image/jpeg";
        try {{
          const bmp = typeof createImageBitmap === "function"
            ? await createImageBitmap(file, {{ imageOrientation: "from-image" }})
            : null;
          if (bmp) {{
            const maxDim = 1024;
            const sc = Math.min(1, maxDim / Math.max(bmp.width, bmp.height));
            const cw = Math.max(64, Math.round(bmp.width * sc));
            const ch = Math.max(64, Math.round(bmp.height * sc));
            const canvas = document.createElement("canvas");
            canvas.width = cw; canvas.height = ch;
            canvas.getContext("2d").drawImage(bmp, 0, 0, cw, ch);
            bmp.close && bmp.close();
            const blob = await new Promise((res) => canvas.toBlob(res, mime, 0.9));
            if (blob) return new File([blob], file.name || "avatar.jpg", {{ type: mime }});
          }}
        }} catch (_) {{}}
        return file;
      }}

      $("avCropSaveBtn").addEventListener("click", async () => {{
        const btn = $("avCropSaveBtn");
        btn.disabled = true; btn.textContent = "Сохранение…";
        try {{
          if (avCrop.file) {{
            const readyFile = await renderOrientedAvatarBlob(avCrop.file);
            await uploadProfileSlot("avatar", readyFile);
          }}
          peDraft.avatar_zoom = Math.round(avCrop.zoom * 100) / 100;
          peDraft.avatar_pos_x = Math.round(avCrop.posX);
          peDraft.avatar_pos_y = Math.round(avCrop.posY);
          peDraft.reset_avatar = false;
          renderPePreview();
          closeAvatarCropEditor();
          showToast("Аватар настроен");
        }} catch (err) {{
          showToast((err && err.message) || "Ошибка сохранения аватара");
        }} finally {{
          btn.disabled = false; btn.textContent = "Сохранить";
        }}
      }});

      // ===== Редактор обложки профиля (drag, zoom, безопасная область, сохранение позиции) =====
      const bnCrop = {{ file: null, objUrl: "", zoom: 1.0, posX: 50, posY: 50, natW: 0, natH: 0 }};
      function renderBnCropTransform() {{
        const img = $("bnCropImg");
        const stage = $("bnCropStage");
        if (!img || !stage || !bnCrop.natW || !bnCrop.natH) return;
        const sw = stage.clientWidth || 360, sh = stage.clientHeight || 156;
        const baseScale = Math.max(sw / bnCrop.natW, sh / bnCrop.natH);
        const effScale = baseScale * bnCrop.zoom;
        const drawW = bnCrop.natW * effScale;
        const drawH = bnCrop.natH * effScale;
        const maxShiftX = Math.max(0, (drawW - sw) / 2);
        const maxShiftY = Math.max(0, (drawH - sh) / 2);
        const tx = ((50 - bnCrop.posX) / 50) * maxShiftX;
        const ty = ((50 - bnCrop.posY) / 50) * maxShiftY;
        img.style.width = `${{drawW}}px`;
        img.style.height = `${{drawH}}px`;
        img.style.transform = `translate(-50%, -50%) translate3d(${{tx.toFixed(1)}}px, ${{ty.toFixed(1)}}px, 0)`;
        $("bnCropZoom").value = String(Math.round(bnCrop.zoom * 100));
        $("bnCropZoomVal").textContent = `${{Math.round(bnCrop.zoom * 100)}}%`;
        $("bnCropPosX").value = String(Math.round(bnCrop.posX));
        $("bnCropPosY").value = String(Math.round(bnCrop.posY));
      }}
      function openBannerCropEditor(fileOrUrl) {{
        if (bnCrop.objUrl) {{ URL.revokeObjectURL(bnCrop.objUrl); bnCrop.objUrl = ""; }}
        bnCrop.file = (fileOrUrl instanceof File) ? fileOrUrl : null;
        bnCrop.zoom = bnCrop.file ? 1.0 : Number(peDraft.banner_zoom || 1.0);
        bnCrop.posX = bnCrop.file ? 50 : Number(peDraft.banner_pos_x ?? 50);
        bnCrop.posY = bnCrop.file ? 50 : Number(peDraft.banner_pos_y ?? 50);
        const srcUrl = bnCrop.file ? (bnCrop.objUrl = URL.createObjectURL(bnCrop.file)) : String(fileOrUrl || peDraft.banner_url || "");
        if (!srcUrl) {{ showToast("Сначала загрузите изображение обложки"); return; }}
        const img = $("bnCropImg");
        img.onload = () => {{
          bnCrop.natW = img.naturalWidth || 1200;
          bnCrop.natH = img.naturalHeight || 400;
          renderBnCropTransform();
        }};
        img.src = srcUrl;
        $("bannerCropModal").classList.add("open");
      }}
      function closeBannerCropEditor() {{
        $("bannerCropModal").classList.remove("open");
        if (bnCrop.objUrl) {{ URL.revokeObjectURL(bnCrop.objUrl); bnCrop.objUrl = ""; }}
        bnCrop.file = null;
      }}
      bindCropGestures($("bnCropStage"), bnCrop, 2.5, renderBnCropTransform);
      $("bnCropZoom").addEventListener("input", (e) => {{ bnCrop.zoom = Number(e.target.value) / 100; renderBnCropTransform(); }});
      $("bnCropPosX").addEventListener("input", (e) => {{ bnCrop.posX = Number(e.target.value); renderBnCropTransform(); }});
      $("bnCropPosY").addEventListener("input", (e) => {{ bnCrop.posY = Number(e.target.value); renderBnCropTransform(); }});
      $("bnCropResetBtn").addEventListener("click", () => {{ bnCrop.zoom = 1.0; bnCrop.posX = 50; bnCrop.posY = 50; renderBnCropTransform(); }});
      $("bnCropCloseBtn").addEventListener("click", closeBannerCropEditor);
      $("bnCropCancelBtn").addEventListener("click", closeBannerCropEditor);
      $("bnCropSaveBtn").addEventListener("click", async () => {{
        const btn = $("bnCropSaveBtn");
        btn.disabled = true; btn.textContent = "Сохранение…";
        try {{
          if (bnCrop.file) {{
            const readyFile = await renderOrientedAvatarBlob(bnCrop.file);
            await uploadProfileSlot("banner", readyFile);
          }}
          peDraft.banner_zoom = Math.round(bnCrop.zoom * 100) / 100;
          peDraft.banner_pos_x = Math.round(bnCrop.posX);
          peDraft.banner_pos_y = Math.round(bnCrop.posY);
          peDraft.clear_banner = false;
          peDraft.clear_banner_image = false;
          renderPePreview();
          closeBannerCropEditor();
          showToast("Обложка настроена");
        }} catch (err) {{
          showToast((err && err.message) || "Ошибка сохранения обложки");
        }} finally {{
          btn.disabled = false; btn.textContent = "Сохранить";
        }}
      }});

      async function uploadProfileFileChunked(file, onPct) {{
        const initRes = await apiFetch("/api/uploads/init", {{
          method: "POST",
          retryOnBusy: true,
          headers: {{ "Content-Type": "application/json" }},
          body: JSON.stringify({{
            filename: file.name || "profile_media.mp4",
            mime_type: file.type || (isVideoFile(file) ? "video/mp4" : (/\.(mp3|m4a|aac|ogg|oga|opus|wav|flac|webm|amr|wma)$/i.test(file.name || "") ? "audio/mpeg" : "application/octet-stream")),
            total_size: file.size,
          }}),
        }});
        const uploadId = initRes.upload_id;
        const chunkSize = initRes.chunk_size || (2 * 1024 * 1024);
        const totalChunks = initRes.total_chunks || Math.max(1, Math.ceil(file.size / chunkSize));
        for (let ci = 0; ci < totalChunks; ci++) {{
          const start = ci * chunkSize;
          const end = Math.min(file.size, start + chunkSize);
          const slice = file.slice(start, end);
          let sent = false;
          let lastErr = null;
          for (let attempt = 0; attempt < 4; attempt++) {{
            try {{
              await new Promise((resolve, reject) => {{
                const xhr = new XMLHttpRequest();
                xhr.open("POST", `/api/uploads/${{encodeURIComponent(uploadId)}}/chunk?index=${{ci}}`);
                if (state.initData) xhr.setRequestHeader("X-Telegram-Init-Data", state.initData);
                if (state.authToken) xhr.setRequestHeader("X-Telegram-Auth-Token", state.authToken);
                xhr.setRequestHeader("Content-Type", "application/octet-stream");
                xhr.upload.onprogress = (ev) => {{
                  if (ev.lengthComputable && typeof onPct === "function") {{
                    const pct = Math.min(99, Math.round(((ci + ev.loaded / Math.max(1, ev.total)) / totalChunks) * 100));
                    onPct(pct);
                  }}
                }};
                xhr.onload = () => {{
                  if (xhr.status >= 200 && xhr.status < 300) resolve();
                  else {{
                    let msg = `Ошибка фрагмента ${{ci + 1}}/${{totalChunks}} (код ${{xhr.status}})`;
                    try {{ const j = JSON.parse(xhr.responseText); if (j && j.error) msg = j.error; }} catch (_) {{}}
                    reject(new Error(msg));
                  }}
                }};
                xhr.onerror = () => reject(new Error("Обрыв сети при загрузке фрагмента"));
                xhr.send(slice);
              }});
              sent = true;
              if (typeof onPct === "function") onPct(Math.min(99, Math.round(((ci + 1) / totalChunks) * 100)));
              break;
            }} catch (err) {{
              lastErr = err;
              if (attempt < 3) await new Promise((r) => setTimeout(r, 700 * (attempt + 1)));
            }}
          }}
          if (!sent) throw lastErr || new Error("Не удалось загрузить часть файла");
        }}
        return uploadId;
      }}

      async function uploadProfileSlot(slot, file) {{
        if (!file) return;
        const isVid = isVideoFile(file);
        // Мгновенный локальный предпросмотр до завершения загрузки (без загрузки файла целиком в RAM)
        let previewBlobUrl = "";
        if (isVid && (slot === "avatar" || slot === "banner")) {{
          try {{
            previewBlobUrl = URL.createObjectURL(file);
            if (slot === "avatar") {{
              peDraft.photo_url = previewBlobUrl;
              peDraft.avatar_media_type = "video";
              peDraft.avatar_mime_type = file.type || "video/mp4";
              peDraft.reset_avatar = false;
            }} else if (slot === "banner") {{
              peDraft.banner_url = previewBlobUrl;
              peDraft.banner_media_type = "video";
              peDraft.banner_mime_type = file.type || "video/mp4";
              peDraft.clear_banner = false;
              peDraft.clear_banner_image = false;
            }}
            renderPePreview();
          }} catch (_) {{}}
        }}
        const slotBtn = slot === "avatar"
          ? (isVid ? $("peUploadVideoAvatarBtn") : $("peUploadAvatarBtn"))
          : (slot === "banner" ? (isVid ? $("peUploadVideoBannerBtn") : $("peUploadBannerBtn")) : null);
        const origBtnHtml = slotBtn ? slotBtn.innerHTML : "";
        if (slotBtn) slotBtn.disabled = true;
        showToast(isVid ? "Загрузка видео в профиль…" : "Загрузка файла…");
        try {{
          let res;
          if (isVid || file.size > 4 * 1024 * 1024) {{
            const upId = await uploadProfileFileChunked(file, (pct) => {{
              if (slotBtn) slotBtn.textContent = `Загрузка ${{pct}}%…`;
            }});
            if (slotBtn) slotBtn.textContent = "Сохранение…";
            res = await apiFetch("/api/profile/media", {{
              method: "POST",
              retryOnBusy: true,
              headers: {{ "Content-Type": "application/json" }},
              body: JSON.stringify({{ slot, upload_id: upId }}),
            }});
          }} else {{
            const fd = new FormData();
            fd.append("slot", slot);
            fd.append("file", file, file.name);
            res = await apiFetch("/api/profile/media", {{ method: "POST", body: fd, retryOnBusy: true }});
          }}
          if (res && res.user) {{
            state.user = {{ ...state.user, ...res.user }};
            state.profileCache.delete(state.user.id);
            if (slot === "avatar") {{
              peDraft.photo_url = res.user.photo_url;
              peDraft.avatar_media_type = res.user.avatar_media_type || (isVid ? "video" : "photo");
              peDraft.avatar_mime_type = res.user.avatar_mime_type || "";
              peDraft.reset_avatar = false;
              setAvatar($("userAvatar"), state.user.display_name, state.user.photo_url, peDraft.avatar_media_type === "video");
            }}
            if (slot === "banner") {{
              peDraft.banner_url = res.user.banner_url;
              peDraft.banner_media_type = res.user.banner_media_type || (isVid ? "video" : "photo");
              peDraft.banner_mime_type = res.user.banner_mime_type || "";
              peDraft.clear_banner = false;
              peDraft.clear_banner_image = false;
            }}
            if (slot === "bg") {{ peDraft.bg_url = res.user.bg_url; peDraft.clear_bg = false; peDraft.clear_bg_image = false; }}
            if (slot === "custom_frame") {{ peDraft.custom_frame_url = res.user.custom_frame_url; peDraft.frame_id = "custom"; }}
            renderPeControls();
            renderPePreview();
            showToast(isVid ? "Видео сохранено в профиль" : "Изображение обновлено");
          }}
        }} finally {{
          if (slotBtn) {{
            slotBtn.disabled = false;
            slotBtn.innerHTML = origBtnHtml;
          }}
          if (previewBlobUrl) {{
            setTimeout(() => {{ try {{ URL.revokeObjectURL(previewBlobUrl); }} catch (_) {{}} }}, 3000);
          }}
        }}
      }}
      $("peUploadAvatarBtn").addEventListener("click", () => $("peAvatarFile").click());
      $("peUploadVideoAvatarBtn").addEventListener("click", () => $("peVideoAvatarFile").click());
      $("peEditAvatarPosBtn").addEventListener("click", () => {{
        if (peDraft.avatar_media_type === "video") {{ showToast("Для видеоаватара центрирование применяется автоматически"); return; }}
        openAvatarCropEditor(peDraft.photo_url);
      }});
      $("peAvatarFile").addEventListener("change", (e) => {{
        const f = e.target.files && e.target.files[0];
        e.target.value = "";
        if (!f) return;
        if (isVideoFile(f)) {{
          uploadProfileSlot("avatar", f).catch((err) => showToast((err && err.message) || "Ошибка загрузки видеоаватара"));
        }} else {{
          openAvatarCropEditor(f);
        }}
      }});
      $("peVideoAvatarFile").addEventListener("change", (e) => {{
        const f = e.target.files && e.target.files[0];
        e.target.value = "";
        if (f) uploadProfileSlot("avatar", f).catch((err) => showToast((err && err.message) || "Ошибка загрузки видеоаватара"));
      }});
      $("peResetAvatarBtn").addEventListener("click", () => {{
        peDraft.reset_avatar = true;
        peDraft.photo_url = (state.user && state.user.telegram_photo_url) || "";
        peDraft.avatar_media_type = "photo";
        peDraft.avatar_mime_type = "image/jpeg";
        peDraft.avatar_pos_x = 50;
        peDraft.avatar_pos_y = 50;
        peDraft.avatar_zoom = 1.0;
        renderPePreview();
      }});
      $("peUploadFrameBtn").addEventListener("click", () => $("peCustomFrameFile").click());
      $("peCustomFrameFile").addEventListener("change", (e) => {{ uploadProfileSlot("custom_frame", e.target.files[0]).catch((err) => showToast(err.message)); e.target.value = ""; }});
      $("peUploadBannerBtn").addEventListener("click", () => $("peBannerFile").click());
      $("peUploadVideoBannerBtn").addEventListener("click", () => $("peVideoBannerFile").click());
      $("peEditBannerPosBtn").addEventListener("click", () => {{
        if (peDraft.banner_media_type === "video") {{ showToast("Видеообложка автоматически заполняет всю площадь профиля"); return; }}
        openBannerCropEditor(peDraft.banner_url);
      }});
      $("peBannerFile").addEventListener("change", (e) => {{
        const f = e.target.files && e.target.files[0];
        e.target.value = "";
        if (!f) return;
        if (isVideoFile(f)) {{
          uploadProfileSlot("banner", f).catch((err) => showToast((err && err.message) || "Ошибка загрузки видеообложки"));
        }} else {{
          openBannerCropEditor(f);
        }}
      }});
      $("peVideoBannerFile").addEventListener("change", (e) => {{
        const f = e.target.files && e.target.files[0];
        e.target.value = "";
        if (f) uploadProfileSlot("banner", f).catch((err) => showToast((err && err.message) || "Ошибка загрузки видеообложки"));
      }});
      $("peClearBannerBtn").addEventListener("click", () => {{
        peDraft.clear_banner = true;
        peDraft.banner_url = "";
        peDraft.banner_media_type = "photo";
        peDraft.banner_mime_type = "image/jpeg";
        peDraft.banner_preset = "";
        peDraft.banner_pos_x = 50;
        peDraft.banner_pos_y = 50;
        peDraft.banner_zoom = 1.0;
        renderPeControls();
        renderPePreview();
      }});
      $("peUploadBgBtn").addEventListener("click", () => $("peBgFile").click());
      $("peBgFile").addEventListener("change", (e) => {{ uploadProfileSlot("bg", e.target.files[0]).catch((err) => showToast(err.message)); e.target.value = ""; }});
      $("peClearBgBtn").addEventListener("click", () => {{ peDraft.clear_bg = true; peDraft.bg_url = ""; peDraft.bg_preset = ""; renderPeControls(); renderPePreview(); }});

      $("peAddLinkBtn").addEventListener("click", () => {{
        if (peDraft.links.length >= 8) {{ showToast("Максимум 8 ссылок"); return; }}
        const rawUrl = ($("peNewLinkUrl").value || "").trim();
        if (!rawUrl) {{ showToast("Введите адрес ссылки"); return; }}
        if (/^(javascript|data|vbscript):/i.test(rawUrl)) {{ showToast("Небезопасная ссылка отклонена"); return; }}
        const safeUrl = /^https?:\/\//i.test(rawUrl) ? rawUrl.replace(/^http:\/\//i, "https://") : `https://${{rawUrl}}`;
        const icon = $("peNewLinkIcon").value || "globe";
        const title = ($("peNewLinkTitle").value || "").trim() || LINK_LABELS[icon] || "Ссылка";
        peDraft.links.push({{ id: "lk_" + Date.now().toString(36), title, url: safeUrl, icon }});
        $("peNewLinkTitle").value = "";
        $("peNewLinkUrl").value = "";
        renderPeControls();
        renderPePreview();
      }});

      $("peSaveBtn").addEventListener("click", async () => {{
        if (pePendingAudioFile) {{
          _updatePeTrackFileInfo("Вы выбрали аудиофайл, но не нажали «Добавить трек»! Нажмите «Добавить трек» перед сохранением профиля.", true);
          showToast("Сначала нажмите «Добавить трек», чтобы сохранить выбранное аудио");
          if ($("peUploadTrackBtn")) $("peUploadTrackBtn").scrollIntoView({{ behavior: "smooth", block: "center" }});
          return;
        }}
        const btn = $("peSaveBtn");
        const rawUserCheck = String(peDraft.custom_username || "").replace(/^@+/, "");
        if (rawUserCheck) {{
          if (/\s/.test(rawUserCheck)) {{
            showToast("Юзернейм не должен содержать пробелы");
            return;
          }}
          if (!/^[\x21-\x7E]{{1,32}}$/.test(rawUserCheck)) {{
            showToast("Юзернейм может содержать только английские буквы (A–Z, a–z) и символы");
            return;
          }}
        }}
        btn.disabled = true;
        btn.textContent = "Сохранение…";
        try {{
          const res = await apiFetch("/api/profile", {{
            method: "PATCH",
            headers: {{ "Content-Type": "application/json" }},
            body: JSON.stringify({{
              display_name: peDraft.display_name,
              custom_username: peDraft.custom_username,
              bio: peDraft.bio,
              avatar_pos_x: peDraft.avatar_pos_x,
              avatar_pos_y: peDraft.avatar_pos_y,
              avatar_zoom: peDraft.avatar_zoom,
              reset_avatar: peDraft.reset_avatar,
              frame_id: peDraft.frame_id,
              banner_preset: peDraft.banner_preset,
              banner_pos_x: peDraft.banner_pos_x,
              banner_pos_y: peDraft.banner_pos_y,
              banner_zoom: peDraft.banner_zoom,
              clear_banner: peDraft.clear_banner,
              clear_banner_image: peDraft.clear_banner_image,
              bg_preset: peDraft.bg_preset,
              clear_bg: peDraft.clear_bg,
              clear_bg_image: peDraft.clear_bg_image,
              theme_accent: peDraft.theme_palette.accent || peDraft.theme_accent || "",
              theme_palette: peDraft.theme_palette,
              saved_palette: peDraft.saved_palette,
              name_emoji: peDraft.name_emoji,
              deco_emojis: peDraft.deco_emojis,
              links: peDraft.links,
              profile_comments_enabled: peDraft.profile_comments_enabled,
              profile_music_enabled: peDraft.profile_music_enabled,
              primary_track_id: peDraft.primary_track_id,
            }}),
          }});
          if (res && res.user) {{
            state.user = {{ ...state.user, ...res.user }};
            state.myProfileData = {{ ...(state.myProfileData || {{}}), ...res.user }};
            state.profileCache.delete(state.user.id);
            applyProfileVisuals(
              $("myProfileShell"), $("myProfileBgLayer"), $("myProfileBanner"), $("myProfileDecoRow"),
              $("profileAvWrap"), $("profileAvatar"), $("profileName"), $("profileUsername"),
              $("profileBio"), $("profileLinks"), state.myProfileData
            );
            $("userName").textContent = state.user.display_name || "Пользователь";
            setAvatar($("userAvatar"), state.user.display_name, state.user.photo_url);
            renderProfileMusicPlayer($("myProfileMusicBox"), state.myProfileData);
            if (state.currentAuthorId && state.currentAuthorId === state.user.id) {{
              renderProfileMusicPlayer($("authorProfileMusicBox"), state.myProfileData);
            }}
          }}
          $("profileEditorModal").classList.remove("open");
          await loadMyRichProfile(false, true);
          showToast("Профиль сохранён!");
        }} catch (err) {{
          showToast(err.message);
        }} finally {{
          btn.disabled = false;
          btn.textContent = "Сохранить профиль";
        }}
      }});

      async function boot() {{
        PlatformBridge.initApp();
        PlatformBridge.syncThemeColors(document.documentElement.getAttribute("data-theme") || "dark");
        const rawStart = extractStartParam();
        if (rawStart) {{
          // Ссылка открывает публикацию всегда с первого фото/видео. Позиция просмотра
          // никогда не переносится из чужого URL или предыдущего состояния клиента.
          const targetCode = rawStart.replace(/_p\d+$/, "");
          state.lastViewSource = "direct";
          await authenticateTelegram(false);
          await openAlbum(targetCode, 0);
          refreshLists().catch(() => {{}});
          return;
        }}
        await loadAuthAndFeed();
      }}

      if (document.readyState === "loading") {{
        document.addEventListener("DOMContentLoaded", boot);
      }} else {{
        boot();
      }}
    }})();
  </script>
  <script>{editor_js_inline}</script>
</body>
</html>
"""
