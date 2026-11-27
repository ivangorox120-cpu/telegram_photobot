"""Telegram Photo Mini App v4 — единая система SVG-иконок, поиск, тёмная/светлая тема.

Ни одного разношёрстного эмодзи в интерфейсе: все иконки подключены через единый
встроенный SVG-спрайт (`bot/web/icons/*.svg` + `bot/web/icon_system.py`) с
одинаковой толщиной линий (1.75px), геометрией и адаптацией под тёмную/светлую тему.
"""

from __future__ import annotations

import html

from bot.web.icon_system import build_svg_sprite, icon_tag


def render_miniapp_html(initial_album_code: str = "", bot_username: str = "") -> str:
    """Возвращает self-contained HTML/CSS/JS интерфейс Telegram Photo Mini App."""
    safe_code = html.escape(initial_album_code, quote=True)
    safe_bot = html.escape(bot_username.lstrip("@"), quote=True)
    sprite = build_svg_sprite()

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
    ic_bookmark = icon_tag("bookmark")
    ic_lock = icon_tag("lock", "ic ic-sm")
    ic_globe = icon_tag("globe", "ic ic-sm")
    ic_link = icon_tag("link", "ic ic-sm")

    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover" />
  <meta name="theme-color" content="#0b0b0d" />
  <title>FrankPhoto Mini App</title>
  <script defer src="https://telegram.org/js/telegram-web-app.js"></script>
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

    .avatar img {{ width: 100%; height: 100%; object-fit: cover; }}
    .user-chip span {{ overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}

    .container {{
      max-width: 780px;
      margin: 0 auto;
      padding: 12px 14px 24px;
    }}

    .view {{ display: none; animation: fadeIn 0.18s ease; }}
    .view.active {{ display: block; }}

    @keyframes fadeIn {{
      from {{ opacity: 0; transform: translateY(4px); }}
      to {{ opacity: 1; transform: translateY(0); }}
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
      backdrop-filter: blur(6px);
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
      min-height: 280px;
      max-height: 62dvh;
    }}
    .carousel-track {{
      display: flex;
      width: 100%;
      height: 100%;
      overflow-x: auto;
      overflow-y: hidden;
      scroll-snap-type: x mandatory;
      scroll-behavior: smooth;
      -webkit-overflow-scrolling: touch;
      scrollbar-width: none;
    }}
    .carousel-track::-webkit-scrollbar {{ display: none; }}
    .carousel-slide {{
      position: relative;
      flex: 0 0 100%;
      width: 100%;
      min-height: 280px;
      max-height: 62dvh;
      scroll-snap-align: center;
      scroll-snap-stop: always;
      display: flex;
      align-items: center;
      justify-content: center;
      background: #050506;
    }}
    .carousel-slide img {{
      max-width: 100%;
      max-height: 62dvh;
      width: auto;
      height: auto;
      object-fit: contain;
      display: block;
      cursor: zoom-in;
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
    .video-fs-btn {{
      position: absolute;
      top: 12px;
      left: 12px;
      z-index: 6;
      width: 38px;
      height: 38px;
      border-radius: 50%;
      border: 1px solid rgba(255, 255, 255, 0.22);
      background: rgba(12, 12, 14, 0.72);
      color: #fff;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      backdrop-filter: blur(8px);
    }}
    .dots-bar {{
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 6px;
      padding: 8px 0 2px;
    }}
    .dot {{
      width: 6px;
      height: 6px;
      border-radius: 999px;
      background: var(--border-strong);
      transition: width 0.18s ease, background 0.18s ease;
    }}
    .dot.active {{
      width: 18px;
      background: var(--accent);
    }}
    .upload-video-preview {{
      width: 100%;
      aspect-ratio: 1 / 1;
      object-fit: cover;
      display: block;
      background: #000;
    }}

    .album-stage img {{
      max-width: 100%;
      max-height: 60dvh;
      object-fit: contain;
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

    .comment-input-row {{ display: flex; gap: 8px; }}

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

    .textarea {{ min-height: 76px; resize: vertical; }}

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
      grid-template-columns: repeat(4, 1fr);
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
      display: none;
      align-items: center;
      justify-content: center;
      padding: 16px;
    }}
    .modal-backdrop.open {{ display: flex; }}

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
      max-height: 60dvh;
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
  </style>
</head>
<body>
  {sprite}

  <header class="header">
    <div class="header-left">
      <button id="headerBackBtn" class="icon-btn" style="display:none;" aria-label="Назад">{ic_arrow_left}</button>
      <h1 id="headerTitle" class="header-title">Галерея</h1>
    </div>
    <div class="header-right">
      <div class="bell-wrap">
        <button id="notifBtn" class="icon-btn" type="button" aria-label="Уведомления">{ic_bell}</button>
        <span id="notifBadge" class="bell-badge">0</span>
      </div>
      <div id="userChip" class="user-chip">
        <div id="userAvatar" class="avatar">?</div>
        <span id="userName">Вход…</span>
      </div>
    </div>
  </header>

  <main class="container">
    <!-- 1. Главная галерея + поиск -->
    <section id="viewFeed" class="view active">
      <div class="search-box">
        <span class="search-ic">{ic_search}</span>
        <input id="feedSearch" class="search-input" type="search" placeholder="Поиск по названию или автору…" />
      </div>
      <div id="feedGrid" class="grid"></div>
      <div id="feedEmpty" class="empty" style="display:none;">
        {ic_empty}
        <div>Пока нет публикаций. Загрузите первый альбом!</div>
      </div>
    </section>

    <!-- 2. Мои публикации и сохранённые -->
    <section id="viewMine" class="view">
      <div class="seg-row" style="margin-bottom:12px;">
        <button id="mineTabOwn" class="seg-btn active" type="button">{ic_album} Мои альбомы</button>
        <button id="mineTabSaved" class="seg-btn" type="button">{ic_bookmark} Сохранённые</button>
      </div>
      <div id="mineGrid" class="grid"></div>
      <div id="mineEmpty" class="empty" style="display:none;">
        {ic_empty}
        <div id="mineEmptyText">У вас пока нет альбомов. Нажмите «Загрузить» внизу.</div>
      </div>
    </section>

    <!-- 3. Загрузка нового альбома -->
    <section id="viewUpload" class="view">
      <div class="panel">
        <label class="upload-drop">
          <input id="fileInput" type="file" accept="image/*,video/*,audio/*" multiple hidden />
          {ic_upload}
          <strong style="font-size:15px;">Выбрать фото, видео или музыку</strong>
          <span style="font-size:12.5px;color:var(--muted);">Без ограничений по количеству (до 20 МБ на файл — лимит Telegram)</span>
        </label>

        <div>
          <label class="field-label" for="uploadTitle">Название публикации</label>
          <input id="uploadTitle" class="input" type="text" maxlength="120" placeholder="Например: Скрины с прогулки" />
        </div>

        <div>
          <label class="field-label" for="uploadDesc">Описание</label>
          <textarea id="uploadDesc" class="textarea" maxlength="900" placeholder="Пара слов об альбоме (необязательно)"></textarea>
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

        <div id="uploadPreviewList" class="upload-list"></div>

        <div class="actions-row" style="margin-top:4px;">
          <button id="publishBtn" class="btn primary" type="button">Опубликовать альбом</button>
          <button id="cancelUploadBtn" class="btn" type="button">Отменить</button>
        </div>
      </div>
    </section>

    <!-- 4. Страница альбома -->
    <section id="viewAlbum" class="view">
      <div id="albumStage" class="album-stage">
        <span id="stageCounter" class="stage-counter" style="z-index:10;">1 / 1</span>
        <button id="stagePrev" class="stage-nav stage-prev" style="z-index:10;" aria-label="Назад">{ic_arrow_left}</button>
        <div id="stageTrack" class="carousel-track"></div>
        <button id="stageNext" class="stage-nav stage-next" style="z-index:10;" aria-label="Вперёд">{ic_arrow_right}</button>
      </div>
      <div id="stageDots" class="dots-bar"></div>
      <div id="albumThumbs" class="thumbs-row"></div>
      <div id="albumAudioList" class="audio-list"></div>

      <div class="album-info">
        <div class="album-info-head">
          <h2 id="albumTitle" class="album-name"></h2>
        </div>
        <p id="albumDesc" class="album-desc" style="display:none;"></p>
        <div class="album-author-row">
          <span id="albumAuthor"></span>
          <span id="albumDate"></span>
        </div>

        <div id="reactionsBar" class="reactions-bar"></div>

        <div class="actions-row">
          <button id="saveAlbumBtn" class="btn" type="button">{ic_bookmark} <span id="saveAlbumText">Сохранить</span></button>
          <a id="openOriginalBtn" class="btn primary" target="_blank" rel="noopener">{ic_download} Оригинал</a>
          <span id="noDownloadBadge" class="btn" style="display:none;opacity:0.7;cursor:default;">{ic_lock} Скачивание запрещено</span>
          <button id="shareAlbumBtn" class="btn" type="button">{ic_share} Поделиться</button>
          <button id="editAlbumBtn" class="btn" type="button" style="display:none;">{ic_edit} Редактировать</button>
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
            <input id="commentInput" class="input" type="text" maxlength="500" placeholder="Написать комментарий…" />
            <button class="btn primary" type="submit">Отправить</button>
          </div>
        </form>
        <div id="commentsList"></div>
      </div>
    </section>

    <!-- 5. Профиль и настройки -->
    <section id="viewProfile" class="view">
      <div class="panel">
        <div style="display:flex;align-items:center;gap:14px;">
          <div id="profileAvatar" class="avatar" style="width:56px;height:56px;font-size:22px;">?</div>
          <div>
            <div id="profileName" style="font-size:18px;font-weight:600;">—</div>
            <div id="profileUsername" style="font-size:13px;color:var(--muted);"></div>
            <div id="profileId" style="font-size:12px;color:var(--muted);margin-top:2px;"></div>
          </div>
        </div>
        <div id="profileStats" style="font-size:14px;color:var(--muted);"></div>
        <button id="tgLoginBtn" class="btn primary" type="button" style="display:none;">{ic_profile} Войти / зарегистрироваться через Telegram</button>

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
        <div style="font-size:12px;color:var(--muted);text-align:right;margin-top:4px;">Версия: v16</div>
      </div>
    </section>
  </main>

  <nav class="tabbar">
    <button class="tab-btn active" data-tab="feed">{ic_home}<span>Галерея</span></button>
    <button class="tab-btn" data-tab="upload">{ic_plus}<span>Загрузить</span></button>
    <button class="tab-btn" data-tab="mine">{ic_album}<span>Мои</span></button>
    <button class="tab-btn" data-tab="profile">{ic_profile}<span>Профиль</span></button>
  </nav>

  <!-- Подтверждение удаления -->
  <div id="confirmModal" class="modal-backdrop">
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
      </div>
      <div>
        <label class="field-label" for="editDescInput">Описание</label>
        <textarea id="editDescInput" class="textarea" maxlength="900"></textarea>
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
    <span id="lightboxCounter" class="lightbox-counter">1 / 1</span>
    <button id="lightboxClose" class="card-delete-x" style="top:16px;right:16px;width:38px;height:38px;z-index:130;" aria-label="Закрыть">{ic_close}</button>
    <button id="lightboxPrev" class="stage-nav stage-prev" style="z-index:130;" aria-label="Назад">{ic_arrow_left}</button>
    <div id="lightboxTrack" class="carousel-track"></div>
    <button id="lightboxNext" class="stage-nav stage-next" style="z-index:130;" aria-label="Вперёд">{ic_arrow_right}</button>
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

  <div id="toast" class="toast"></div>

  <script>
    (function () {{
      const INITIAL_CODE = "{safe_code}";
      const BOT_USERNAME = "{safe_bot}";
      function getTelegramWebApp() {{
        return window.Telegram && window.Telegram.WebApp ? window.Telegram.WebApp : null;
      }}

      function extractInitData() {{
        const tgApp = getTelegramWebApp();
        if (tgApp && tgApp.initData) {{
          return tgApp.initData;
        }}
        // Резервное извлечение подписанного tgWebAppData прямо из URL-хэша Telegram WebView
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

      const iconSvg = (name, cls = "ic") =>
        `<svg class="${{cls}}" aria-hidden="true"><use href="#ic-${{name}}"></use></svg>`;

      const REACTION_MAP = [
        {{ key: "👍", icon: "thumb-up", label: "Лайк" }},
        {{ key: "👎", icon: "thumb-down", label: "Дизлайк" }},
      ];

      const state = {{
        initData: "",
        authToken: "",
        user: null,
        feed: [],
        mine: [],
        saved: [],
        mineSubTab: "own",
        uploadVisibility: "public",
        searchQuery: "",
        currentAlbum: null,
        currentPhotoIdx: 0,
        previousTab: "feed",
        uploadFiles: [],
        coverIndex: 0,
        coverFile: null,
        coverPreviewUrl: "",
        replyToId: "",
        confirmAction: null,
      }};

      const $ = (id) => document.getElementById(id);

      // Тема (тёмная / светлая)
      function applyTheme(theme) {{
        document.documentElement.setAttribute("data-theme", theme);
        localStorage.setItem("photobot_theme", theme);
        const btn = $("themeToggleBtn");
        btn.innerHTML = theme === "light"
          ? `${{iconSvg("moon")}} Тёмная`
          : `${{iconSvg("sun")}} Светлая`;
      }}
      applyTheme(localStorage.getItem("photobot_theme") || "dark");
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

      function showToast(msg) {{
        const t = $("toast");
        t.textContent = msg;
        t.classList.add("show");
        setTimeout(() => t.classList.remove("show"), 2000);
      }}

      async function apiFetch(url, options = {{}}) {{
        const headers = new Headers(options.headers || {{}});
        if (state.initData) {{
          headers.set("X-Telegram-Init-Data", state.initData);
        }}
        if (state.authToken) {{
          headers.set("X-Telegram-Auth-Token", state.authToken);
        }}
        const res = await fetch(url, {{ ...options, headers }});
        let data = null;
        try {{ data = await res.json(); }} catch (_) {{}}
        if (!res.ok) {{
          throw new Error((data && data.error) || "Ошибка запроса");
        }}
        return data;
      }}

      function setAvatar(el, name, photoUrl) {{
        if (photoUrl) {{
          el.innerHTML = `<img src="${{photoUrl}}" alt="" />`;
        }} else {{
          el.textContent = (name || "?").trim().charAt(0).toUpperCase() || "?";
        }}
      }}

      function switchView(name, title) {{
        document.querySelectorAll(".view").forEach((v) => v.classList.remove("active"));
        const map = {{
          feed: "viewFeed",
          mine: "viewMine",
          upload: "viewUpload",
          album: "viewAlbum",
          profile: "viewProfile",
        }};
        $(map[name]).classList.add("active");
        $("headerTitle").textContent = title;
        $("headerBackBtn").style.display = name === "album" ? "inline-flex" : "none";
        document.querySelectorAll(".tab-btn").forEach((btn) => {{
          btn.classList.toggle("active", btn.dataset.tab === name);
        }});
      }}

      function renderCards(container, emptyEl, items, allowDelete) {{
        container.innerHTML = "";
        if (!items.length) {{
          emptyEl.style.display = "flex";
          return;
        }}
        emptyEl.style.display = "none";

        items.forEach((item) => {{
          const card = document.createElement("article");
          card.className = "card";
          card.innerHTML = `
            <div class="card-cover">
              ${{item.cover_type === "audio"
                ? `<div class="media-placeholder">${{iconSvg("music", "ic ic-xl")}}<span>Музыка</span></div>`
                : item.cover_type === "video"
                  ? `<div class="media-placeholder">${{iconSvg("video", "ic ic-xl")}}<span>Видео</span></div>`
                  : `<img src="${{item.cover_url}}" loading="lazy" alt="" />`}}
              ${{allowDelete && item.visibility === "link_only" ? `<span class="badge-vis">${{iconSvg("link", "ic ic-sm")}}По ссылке</span>` : ""}}
              ${{item.count > 1 ? `<span class="badge-count">${{item.count}} фото</span>` : ""}}
            </div>
            <div class="card-body">
              <h3 class="card-title"></h3>
              <div class="card-sub">
                <span class="card-author"></span>
                <span class="card-stats">
                  <span class="stat-pair">${{iconSvg("thumb-up", "ic ic-sm")}}${{item.likes_count || 0}}</span>
                  <span class="stat-pair">${{iconSvg("comment", "ic ic-sm")}}${{item.comments_count || 0}}</span>
                </span>
              </div>
            </div>
          `;
          card.querySelector(".card-title").textContent = item.title || (item.count > 1 ? "Альбом" : "Фотография");
          card.querySelector(".card-author").textContent = item.author_name || "Автор";



          card.addEventListener("click", () => openAlbum(item.code));
          container.appendChild(card);
        }});
      }}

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

      async function authenticateTelegram(showSuccessToast = false) {{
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
            const loginLink = `https://t.me/${{BOT_USERNAME}}?start=login`;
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
          if (me.session_token) {{
            state.authToken = me.session_token;
            try {{ localStorage.setItem("photobot_auth_token", me.session_token); }} catch (_) {{}}
          }}
          updateNotifBadge(me.unread_notifications || 0);
          renderNotifToggle(state.user.notifications_enabled !== false);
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
          $("userName").textContent = "Гость";
          $("tgLoginBtn").style.display = "inline-flex";
          showToast(err.message);
          return false;
        }}
      }}

      $("tgLoginBtn").addEventListener("click", async () => {{
        const ok = await authenticateTelegram(true);
        if (ok) await refreshLists();
      }});

      async function loadAuthAndFeed() {{
        await authenticateTelegram(false);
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

      function renderMineView() {{
        const isOwn = state.mineSubTab === "own";
        $("mineTabOwn").classList.toggle("active", isOwn);
        $("mineTabSaved").classList.toggle("active", !isOwn);
        $("mineEmptyText").textContent = isOwn
          ? "У вас пока нет альбомов. Нажмите «Загрузить» внизу."
          : "У вас пока нет сохранённых альбомов.";
        renderCards($("mineGrid"), $("mineEmpty"), isOwn ? state.mine : state.saved, isOwn);
      }}

      async function refreshLists() {{
        const data = await apiFetch("/api/feed");
        state.feed = data.items || [];
        renderFilteredFeed();
        if (state.user) {{
          try {{
            const myData = await apiFetch("/api/my-albums");
            state.mine = myData.mine || [];
            state.saved = myData.saved || [];
          }} catch (_) {{
            state.mine = state.feed.filter((x) => x.owner_id === state.user.id);
            state.saved = [];
          }}
          $("profileStats").textContent = `Опубликовано альбомов: ${{state.mine.length}} · Сохранено: ${{state.saved.length}}`;
        }} else {{
          state.mine = [];
          state.saved = [];
          $("profileStats").textContent = "Откройте приложение внутри Telegram для управления публикациями.";
        }}
        renderMineView();
      }}

      async function openAlbum(code) {{
        const activeTab = document.querySelector(".tab-btn.active");
        if (activeTab) state.previousTab = activeTab.dataset.tab || "feed";
        const data = await apiFetch(`/api/album/${{encodeURIComponent(code)}}`);
        state.currentAlbum = data;
        state.currentPhotoIdx = 0;
        state.replyToId = "";
        $("replyBanner").classList.remove("open");
        switchView("album", data.title || "Альбом");
        renderAlbumPage();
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
          const counterText = `${{state.currentPhotoIdx + 1}} / ${{visuals.length}}`;
          $("stageCounter").textContent = counterText;
          $("lightboxCounter").textContent = counterText;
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
              if (item.media_type === "video") {{
                const v = document.createElement("video");
                v.src = item.url;
                v.controls = true;
                v.playsInline = true;
                v.preload = "metadata";
                v.dataset.slideIdx = String(idx);
                v.setAttribute("controlsList", canDownload ? "nofullscreen" : "nodownload nofullscreen");
                if (!canDownload) {{
                  v.addEventListener("contextmenu", (e) => {{ e.preventDefault(); showToast("Автор запретил скачивание"); }});
                }}
                slide.appendChild(v);
                const fsBtn = document.createElement("button");
                fsBtn.type = "button";
                fsBtn.className = "video-fs-btn";
                fsBtn.title = "Во весь экран";
                fsBtn.innerHTML = iconSvg("fullscreen", "ic");
                fsBtn.addEventListener("click", (e) => {{
                  e.stopPropagation();
                  openLightbox();
                }});
                slide.appendChild(fsBtn);
              }} else {{
                const im = document.createElement("img");
                im.src = item.url;
                im.alt = `Фото ${{idx + 1}}`;
                im.draggable = canDownload;
                if (!canDownload) im.classList.add("protected-img");
                else im.addEventListener("click", openLightbox);
                slide.appendChild(im);
                if (!canDownload) {{
                  const sh = document.createElement("div");
                  sh.className = "stage-shield active";
                  sh.addEventListener("click", openLightbox);
                  sh.addEventListener("contextmenu", (e) => {{ e.preventDefault(); showToast("Автор запретил скачивание фото"); }});
                  slide.appendChild(sh);
                }}
              }}
              stageTrack.appendChild(slide);

              // Слайд для полноэкранного TikTok-просмотра
              const lbSlide = document.createElement("div");
              lbSlide.className = "carousel-slide";
              if (item.media_type === "video") {{
                const lv = document.createElement("video");
                lv.src = item.url;
                lv.controls = true;
                lv.playsInline = true;
                lv.preload = "metadata";
                lv.dataset.slideIdx = String(idx);
                lv.setAttribute("controlsList", canDownload ? "nofullscreen" : "nodownload nofullscreen");
                if (!canDownload) {{
                  lv.addEventListener("contextmenu", (e) => {{ e.preventDefault(); showToast("Автор запретил скачивание"); }});
                }}
                lbSlide.appendChild(lv);
              }} else {{
                const lim = document.createElement("img");
                lim.src = item.url;
                lim.alt = `Фото ${{idx + 1}}`;
                lim.draggable = canDownload;
                if (!canDownload) lim.classList.add("protected-img");
                lbSlide.appendChild(lim);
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
                dotsBar.appendChild(dot);
              }}
            }});
          }}

          dotsBar.style.display = visuals.length > 1 ? "flex" : "none";
          $("openOriginalBtn").style.display = canDownload ? "inline-flex" : "none";
          $("noDownloadBadge").style.display = canDownload ? "none" : "inline-flex";
          const navDisp = visuals.length > 1 ? "inline-flex" : "none";
          $("stagePrev").style.display = navDisp;
          $("stageNext").style.display = navDisp;
          $("lightboxPrev").style.display = navDisp;
          $("lightboxNext").style.display = navDisp;

          updateActiveSlideUI(state.currentPhotoIdx);
          stageTrack.scrollTo({{ left: state.currentPhotoIdx * stageTrack.clientWidth, behavior: "instant" }});
          lbTrack.scrollTo({{ left: state.currentPhotoIdx * lbTrack.clientWidth, behavior: "instant" }});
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

        $("albumTitle").textContent = album.title || (photos.length > 1 ? "Альбом" : "Фотография");
        if (album.description) {{
          $("albumDesc").style.display = "block";
          setRichText($("albumDesc"), album.description);
        }} else {{
          $("albumDesc").style.display = "none";
        }}
        $("albumAuthor").textContent = `Автор: ${{album.author_name || "Пользователь"}}`;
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
            ? `<div class="media-placeholder">${{iconSvg("video", "ic")}}</div>`
            : `<img src="${{p.url}}" alt="" />`;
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
            try {{
              const updated = await apiFetch(`/api/albums/${{encodeURIComponent(album.code)}}/react`, {{
                method: "POST",
                headers: {{ "Content-Type": "application/json" }},
                body: JSON.stringify({{ emoji: r.key }}),
              }});
              state.currentAlbum.reaction_counts = updated.reaction_counts;
              state.currentAlbum.my_reaction = updated.my_reaction;
              renderAlbumPage();
            }} catch (err) {{
              showToast(err.message);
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
            const av = document.createElement("div");
            av.className = "avatar";
            setAvatar(av, c.author_name, c.author_photo_url);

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
            body.querySelector(".comment-author").textContent = c.author_name;
            setRichText(body.querySelector(".comment-text"), c.text);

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

            row.appendChild(av);
            row.appendChild(body);
            cList.appendChild(row);
          }});
        }}
      }}

      function scrollToSlide(idx) {{
        const visLen = state.currentAlbum ? state.currentAlbum.photos.filter((m) => m.media_type !== "audio").length : 0;
        if (idx < 0 || idx >= visLen) return;
        state.currentPhotoIdx = idx;
        const st = $("stageTrack");
        const lt = $("lightboxTrack");
        if (st.clientWidth) st.scrollTo({{ left: idx * st.clientWidth, behavior: "smooth" }});
        if (lt.clientWidth) lt.scrollTo({{ left: idx * lt.clientWidth, behavior: "smooth" }});
        const counterText = `${{idx + 1}} / ${{visLen}}`;
        $("stageCounter").textContent = counterText;
        $("lightboxCounter").textContent = counterText;
        $("stageDots").querySelectorAll(".dot").forEach((d, i) => d.classList.toggle("active", i === idx));
        $("albumThumbs").querySelectorAll(".thumb-btn").forEach((b, i) => b.classList.toggle("active", i === idx));
      }}

      function prevPhoto() {{ scrollToSlide(state.currentPhotoIdx - 1); }}
      function nextPhoto() {{ scrollToSlide(state.currentPhotoIdx + 1); }}

      $("stagePrev").addEventListener("click", prevPhoto);
      $("stageNext").addEventListener("click", nextPhoto);
      $("lightboxPrev").addEventListener("click", (e) => {{ e.stopPropagation(); prevPhoto(); }});
      $("lightboxNext").addEventListener("click", (e) => {{ e.stopPropagation(); nextPhoto(); }});

      function bindCarouselScroll(trackEl) {{
        let rafId = 0;
        trackEl.addEventListener("scroll", () => {{
          if (rafId) return;
          rafId = requestAnimationFrame(() => {{
            rafId = 0;
            const w = trackEl.clientWidth;
            if (!w || !state.currentAlbum) return;
            const vis = state.currentAlbum.photos.filter((m) => m.media_type !== "audio");
            if (!vis.length) return;
            const idx = Math.max(0, Math.min(Math.round(trackEl.scrollLeft / w), vis.length - 1));
            if (idx !== state.currentPhotoIdx) {{
              state.currentPhotoIdx = idx;
              const counterText = `${{idx + 1}} / ${{vis.length}}`;
              $("stageCounter").textContent = counterText;
              $("lightboxCounter").textContent = counterText;
              $("stageDots").querySelectorAll(".dot").forEach((d, i) => d.classList.toggle("active", i === idx));
              $("albumThumbs").querySelectorAll(".thumb-btn").forEach((b, i) => b.classList.toggle("active", i === idx));
              trackEl.querySelectorAll("video").forEach((v, vi) => {{
                if (Number(v.dataset.slideIdx) !== idx) v.pause();
              }});
            }}
          }});
        }}, {{ passive: true }});
      }}
      bindCarouselScroll($("stageTrack"));
      bindCarouselScroll($("lightboxTrack"));

      function openLightbox() {{
        if (!state.currentAlbum || !state.currentAlbum.photos.length) return;
        const st = $("stageTrack");
        const lt = $("lightboxTrack");
        const sv = st.querySelector(`video[data-slide-idx="${{state.currentPhotoIdx}}"]`);
        const lv = lt.querySelector(`video[data-slide-idx="${{state.currentPhotoIdx}}"]`);
        let wasPlaying = false;
        let savedTime = 0;
        if (sv) {{
          wasPlaying = !sv.paused;
          savedTime = sv.currentTime || 0;
          sv.pause();
        }}
        $("lightbox").classList.add("open");
        document.body.classList.add("lightbox-open");
        setTimeout(() => {{
          if (lt.clientWidth) lt.scrollTo({{ left: state.currentPhotoIdx * lt.clientWidth, behavior: "instant" }});
          if (lv) {{
            try {{ if (savedTime > 0) lv.currentTime = savedTime; }} catch (_) {{}}
            if (wasPlaying) lv.play().catch(() => {{}});
          }}
        }}, 25);
        const tgApp = getTelegramWebApp();
        if (tgApp) {{
          try {{ tgApp.expand(); }} catch (_) {{}}
          try {{
            if (typeof tgApp.requestFullscreen === "function" && !tgApp.isFullscreen) {{
              tgApp.requestFullscreen();
            }}
          }} catch (_) {{}}
        }}
      }}

      function closeLightbox() {{
        const st = $("stageTrack");
        const lt = $("lightboxTrack");
        const lv = lt.querySelector(`video[data-slide-idx="${{state.currentPhotoIdx}}"]`);
        const sv = st.querySelector(`video[data-slide-idx="${{state.currentPhotoIdx}}"]`);
        if (lv && sv) {{
          try {{ sv.currentTime = lv.currentTime || 0; }} catch (_) {{}}
        }}
        lt.querySelectorAll("video").forEach((v) => v.pause());
        $("lightbox").classList.remove("open");
        document.body.classList.remove("lightbox-open");
        const tgApp = getTelegramWebApp();
        if (tgApp) {{
          try {{
            if (typeof tgApp.exitFullscreen === "function" && tgApp.isFullscreen) {{
              tgApp.exitFullscreen();
            }}
          }} catch (_) {{}}
        }}
      }}

      function handleOrientationChange() {{
        const isLandscape = window.innerWidth > window.innerHeight;
        const inAlbum = $("viewAlbum").classList.contains("active");
        const tgApp = getTelegramWebApp();
        if (isLandscape && inAlbum && state.currentAlbum && state.currentAlbum.photos.length) {{
          openLightbox();
        }} else if (tgApp && $("lightbox").classList.contains("open")) {{
          try {{ tgApp.expand(); }} catch (_) {{}}
        }}
      }}

      window.addEventListener("orientationchange", () => setTimeout(handleOrientationChange, 120));
      window.addEventListener("resize", () => {{
        if ($("lightbox").classList.contains("open")) {{
          const tgApp = getTelegramWebApp();
          if (tgApp) {{ try {{ tgApp.expand(); }} catch (_) {{}} }}
        }}
      }});

      $("lightboxClose").addEventListener("click", closeLightbox);
      $("lightbox").addEventListener("click", (e) => {{
        if (e.target === $("lightbox")) closeLightbox();
      }});

      document.addEventListener("keydown", (e) => {{
        if (!$("viewAlbum").classList.contains("active")) return;
        if (e.key === "ArrowLeft") prevPhoto();
        else if (e.key === "ArrowRight") nextPhoto();
        else if (e.key === "Escape") closeLightbox();
      }});
      $("albumStage").addEventListener("touchend", (e) => {{
        if (e.changedTouches.length !== 1 || !state.currentAlbum) return;
        const dx = e.changedTouches[0].clientX - touchX;
        if (dx < -40 && state.currentPhotoIdx < state.currentAlbum.photos.length - 1) {{
          state.currentPhotoIdx++; renderAlbumPage();
        }} else if (dx > 40 && state.currentPhotoIdx > 0) {{
          state.currentPhotoIdx--; renderAlbumPage();
        }}
      }}, {{ passive: true }});



      $("shareAlbumBtn").addEventListener("click", async () => {{
        if (!state.currentAlbum) return;
        const shareUrl = `${{window.location.origin}}/app?startapp=${{state.currentAlbum.code}}`;
        try {{
          await navigator.clipboard.writeText(shareUrl);
          showToast("Ссылка на альбом скопирована");
        }} catch (_) {{
          showToast(shareUrl);
        }}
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

      $("mineTabOwn").addEventListener("click", () => {{ state.mineSubTab = "own"; renderMineView(); }});
      $("mineTabSaved").addEventListener("click", () => {{ state.mineSubTab = "saved"; renderMineView(); }});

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

      function renderEditPhotosGrid() {{
        const grid = $("editPhotosGrid");
        grid.innerHTML = "";
        const album = state.currentAlbum;
        if (!album || !album.photos) return;
        album.photos.forEach((p, idx) => {{
          const tile = document.createElement("div");
          tile.className = "edit-photo-tile";
          const tileMedia = p.media_type === "video"
            ? `<div class="media-placeholder">${{iconSvg("video", "ic")}}<span>Видео</span></div>`
            : p.media_type === "audio"
              ? `<div class="media-placeholder">${{iconSvg("music", "ic")}}<span>Музыка</span></div>`
              : `<img src="${{p.url}}" alt="" />`;
          tile.innerHTML = `
            ${{tileMedia}}
            <button type="button" class="card-delete-x" style="width:24px;height:24px;top:4px;right:4px;" title="Удалить">${{iconSvg("close", "ic ic-sm")}}</button>
          `;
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

      $("editAlbumBtn").addEventListener("click", () => {{
        if (!state.currentAlbum) return;
        $("editTitleInput").value = state.currentAlbum.title || "";
        $("editDescInput").value = state.currentAlbum.description || "";
        $("editVisibilitySelect").value = state.currentAlbum.visibility || "public";
        $("editAllowDownload").checked = state.currentAlbum.allow_download !== false;
        renderEditPhotosGrid();
        $("editModal").classList.add("open");
      }});
      $("editCancelBtn").addEventListener("click", () => $("editModal").classList.remove("open"));
      $("editCloseTopBtn").addEventListener("click", () => $("editModal").classList.remove("open"));

      $("editAddPhotosBtn").addEventListener("click", () => $("editAddPhotosInput").click());
      $("editAddPhotosInput").addEventListener("change", async (e) => {{
        const files = Array.from(e.target.files || []);
        e.target.value = "";
        if (!files.length || !state.currentAlbum) return;
        const addBtn = $("editAddPhotosBtn");
        addBtn.disabled = true;
        const CHUNK_SIZE = 2;
        try {{
          for (let offset = 0; offset < files.length; offset += CHUNK_SIZE) {{
            const chunk = files.slice(offset, offset + CHUNK_SIZE);
            addBtn.textContent = `Загрузка ${{offset + chunk.length}}/${{files.length}}…`;
            const fd = new FormData();
            chunk.forEach((f) => fd.append("photos", f, f.name));
            const res = await apiFetch(`/api/albums/${{encodeURIComponent(state.currentAlbum.code)}}/photos`, {{
              method: "POST",
              body: fd,
            }});
            state.currentAlbum = res.album;
          }}
          renderAlbumPage();
          renderEditPhotosGrid();
          await refreshLists();
          showToast("Фото добавлены в пост");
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
      $("editSaveBtn").addEventListener("click", async () => {{
        if (!state.currentAlbum) return;
        try {{
          const updated = await apiFetch(`/api/albums/${{encodeURIComponent(state.currentAlbum.code)}}`, {{
            method: "PATCH",
            headers: {{ "Content-Type": "application/json" }},
            body: JSON.stringify({{
              title: $("editTitleInput").value,
              description: $("editDescInput").value,
              visibility: $("editVisibilitySelect").value,
              allow_download: $("editAllowDownload").checked,
            }}),
          }});
          state.currentAlbum.title = updated.title;
          state.currentAlbum.description = updated.description;
          state.currentAlbum.visibility = updated.visibility;
          state.currentAlbum.allow_download = updated.allow_download;
          $("editModal").classList.remove("open");
          renderAlbumPage();
          await refreshLists();
          showToast("Сохранено");
        }} catch (err) {{
          showToast(err.message);
        }}
      }});

      $("cancelReplyBtn").addEventListener("click", () => {{
        state.replyToId = "";
        $("replyBanner").classList.remove("open");
      }});
      $("commentForm").addEventListener("submit", async (e) => {{
        e.preventDefault();
        if (!state.currentAlbum) return;
        const text = $("commentInput").value.trim();
        if (!text) return;
        try {{
          const res = await apiFetch(`/api/albums/${{encodeURIComponent(state.currentAlbum.code)}}/comments`, {{
            method: "POST",
            headers: {{ "Content-Type": "application/json" }},
            body: JSON.stringify({{ text, reply_to_id: state.replyToId }}),
          }});
          state.currentAlbum.comments.push(res.comment);
          $("commentInput").value = "";
          state.replyToId = "";
          $("replyBanner").classList.remove("open");
          renderAlbumPage();
          await refreshLists();
        }} catch (err) {{
          showToast(err.message);
        }}
      }});

      function renderUploadPreview() {{
        const list = $("uploadPreviewList");
        list.innerHTML = "";
        state.uploadFiles.forEach((entry, idx) => {{
          const card = document.createElement("div");
          card.className = "upload-item";
          const ftype = (entry.file.type || "").toLowerCase();
          const fname = (entry.file.name || "").toLowerCase();
          const isVid = ftype.startsWith("video/") || /\.(mp4|mov|webm|mkv|m4v|avi|3gp)$/i.test(fname);
          const isAud = ftype.startsWith("audio/") || /\.(mp3|ogg|wav|m4a|flac|aac|opus)$/i.test(fname);
          const previewBody = isVid
            ? `<video class="upload-video-preview" src="${{entry.url}}#t=0.1" muted playsinline preload="auto"></video><span class="badge-vis" style="left:8px;top:8px;">${{iconSvg("video", "ic ic-sm")}}Видео</span>`
            : isAud
              ? `<div class="media-placeholder" style="aspect-ratio:1/1;">${{iconSvg("music", "ic ic-lg")}}<span style="word-break:break-word;">${{escapeHtml(entry.file.name.slice(0, 28))}}</span></div>`
              : `<img src="${{entry.url}}" alt="" />`;
          card.innerHTML = `
            ${{previewBody}}
            <button type="button" class="card-delete-x" title="Убрать">${{iconSvg("close", "ic ic-sm")}}</button>
          `;
          const vidEl = card.querySelector("video.upload-video-preview");
          if (vidEl) {{
            vidEl.addEventListener("loadeddata", () => {{
              try {{ if (vidEl.currentTime < 0.05) vidEl.currentTime = Math.min(0.1, vidEl.duration || 0.1); }} catch (_) {{}}
            }}, {{ once: true }});
          }}
          card.querySelector(".card-delete-x").addEventListener("click", () => {{
            URL.revokeObjectURL(entry.url);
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

      $("fileInput").addEventListener("change", (e) => {{
        const files = Array.from(e.target.files || []);
        files.forEach((file) => {{
          state.uploadFiles.push({{ file, url: URL.createObjectURL(file) }});
        }});
        e.target.value = "";
        renderUploadPreview();
      }});

      function resetUploadForm() {{
        state.uploadFiles.forEach((f) => URL.revokeObjectURL(f.url));
        state.uploadFiles = [];
        state.coverIndex = 0;
        if (state.coverPreviewUrl) URL.revokeObjectURL(state.coverPreviewUrl);
        state.coverFile = null;
        state.coverPreviewUrl = "";
        $("uploadTitle").value = "";
        $("uploadDesc").value = "";
        $("coverFileInput").value = "";
        renderCoverPreview();
        renderUploadPreview();
      }}

      $("cancelUploadBtn").addEventListener("click", () => {{
        resetUploadForm();
        switchView("feed", "Галерея");
      }});

      $("publishBtn").addEventListener("click", async () => {{
        if (!state.uploadFiles.length) {{
          showToast("Выберите хотя бы одно фото");
          return;
        }}
        const btn = $("publishBtn");
        btn.disabled = true;
        const total = state.uploadFiles.length;
        const CHUNK_SIZE = 2;
        try {{
          const firstBatch = state.uploadFiles.slice(0, CHUNK_SIZE);
          btn.textContent = total > CHUNK_SIZE ? `Загрузка 1–${{firstBatch.length}} из ${{total}}…` : "Публикация…";

          const fd = new FormData();
          fd.append("title", $("uploadTitle").value.trim());
          fd.append("description", $("uploadDesc").value.trim());
          fd.append("cover_index", "0");
          fd.append("visibility", state.uploadVisibility);
          fd.append("allow_download", $("uploadAllowDownload").checked ? "1" : "0");
          firstBatch.forEach((entry) => fd.append("photos", entry.file, entry.file.name));
          if (state.coverFile) fd.append("cover", state.coverFile, state.coverFile.name);

          const uploadWithProgress = (url, formData, labelPrefix) => new Promise((resolve, reject) => {{
            const xhr = new XMLHttpRequest();
            xhr.open("POST", url);
            if (state.initData) xhr.setRequestHeader("X-Telegram-Init-Data", state.initData);
            if (state.authToken) xhr.setRequestHeader("X-Telegram-Auth-Token", state.authToken);
            xhr.upload.onprogress = (ev) => {{
              if (ev.lengthComputable) {{
                const pct = Math.min(99, Math.round((ev.loaded / ev.total) * 100));
                btn.textContent = `${{labelPrefix}} ${{pct}}%…`;
              }}
            }};
            xhr.onload = () => {{
              let parsed = null;
              try {{ parsed = JSON.parse(xhr.responseText); }} catch (_) {{}}
              if (xhr.status >= 200 && xhr.status < 300) resolve(parsed);
              else reject(new Error((parsed && parsed.error) || "Ошибка загрузки"));
            }};
            xhr.onerror = () => reject(new Error("Ошибка сети при загрузке"));
            xhr.send(formData);
          }});

          const res = await uploadWithProgress("/api/upload", fd, total > CHUNK_SIZE ? `Часть 1:` : "Загрузка:");
          const albumCode = res.album.code;

          for (let offset = CHUNK_SIZE; offset < total; offset += CHUNK_SIZE) {{
            const chunk = state.uploadFiles.slice(offset, offset + CHUNK_SIZE);
            btn.textContent = `Загрузка ${{offset + chunk.length}} из ${{total}}…`;
            const chunkFd = new FormData();
            chunk.forEach((entry) => chunkFd.append("photos", entry.file, entry.file.name));
            await uploadWithProgress(
              `/api/albums/${{encodeURIComponent(albumCode)}}/photos`,
              chunkFd,
              `Файлы ${{offset + 1}}–${{offset + chunk.length}}/${{total}}:`
            );
          }}

          resetUploadForm();
          showToast("Альбом опубликован!");
          await refreshLists();
          await openAlbum(albumCode);
        }} catch (err) {{
          showToast(err.message);
        }} finally {{
          btn.disabled = false;
          btn.textContent = "Опубликовать альбом";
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
        $("confirmModal").classList.remove("open");
        state.confirmAction = null;
        if (fn) {{
          try {{ await fn(); }} catch (err) {{ showToast(err.message); }}
        }}
      }});

      document.querySelectorAll(".tab-btn").forEach((btn) => {{
        btn.addEventListener("click", () => {{
          const tab = btn.dataset.tab;
          const titles = {{
            feed: "Галерея",
            upload: "Новый альбом",
            mine: "Мои публикации",
            profile: "Профиль",
          }};
          switchView(tab, titles[tab] || "Галерея");
        }});
      }});
      $("userChip").addEventListener("click", () => switchView("profile", "Профиль"));
      $("headerBackBtn").addEventListener("click", () => {{
        const back = state.previousTab === "mine" ? "mine" : "feed";
        switchView(back, back === "mine" ? "Мои публикации" : "Галерея");
      }});

      async function boot() {{
        await loadAuthAndFeed();
        const tgApp = getTelegramWebApp();
        const urlParams = new URLSearchParams(window.location.search);
        const startParam = (tgApp && tgApp.initDataUnsafe && tgApp.initDataUnsafe.start_param)
          || urlParams.get("startapp")
          || INITIAL_CODE;
        if (startParam) {{
          try {{ await openAlbum(startParam); }} catch (_) {{}}
        }}
      }}

      if (document.readyState === "loading") {{
        document.addEventListener("DOMContentLoaded", boot);
      }} else {{
        boot();
      }}
    }})();
  </script>
</body>
</html>
"""
