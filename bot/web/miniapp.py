"""Telegram Photo Mini App v4 — единая система SVG-иконок, поиск, тёмная/светлая тема.

Ни одного разношёрстного эмодзи в интерфейсе: все иконки подключены через единый
встроенный SVG-спрайт (`bot/web/icons/*.svg` + `bot/web/icon_system.py`) с
одинаковой толщиной линий (1.75px), геометрией и адаптацией под тёмную/светлую тему.
"""

from __future__ import annotations

import html

from bot.web.icon_system import build_svg_sprite, icon_tag


def render_miniapp_html(initial_album_code: str = "", bot_username: str = "", miniapp_short_name: str = "") -> str:
    """Возвращает self-contained HTML/CSS/JS интерфейс Telegram Photo Mini App."""
    safe_code = html.escape(initial_album_code, quote=True)
    safe_bot = html.escape(bot_username.lstrip("@"), quote=True)
    safe_short = html.escape(miniapp_short_name.strip().strip("/"), quote=True)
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
    ic_upload = icon_tag("upload", "ic ic-lg")
    ic_empty = icon_tag("gallery", "ic ic-xl")
    ic_sun = icon_tag("sun")
    ic_moon = icon_tag("moon")
    ic_bell = icon_tag("bell")
    ic_bookmark = icon_tag("bookmark")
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
  <title>FrankPhoto Mini App</title>
  <script src="https://telegram.org/js/telegram-web-app.js"></script>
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
      min-height: 280px;
      max-height: 62dvh;
    }}
    .carousel-track {{
      display: flex;
      width: 100%;
      height: 100%;
      overflow: visible;
      touch-action: pan-y;
      will-change: transform;
      transition: transform 0.24s cubic-bezier(0.22, 1, 0.36, 1);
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
    .album-stage {{
      touch-action: none;
      transition: transform 0.22s cubic-bezier(0.22, 1, 0.36, 1), opacity 0.2s ease;
      will-change: transform, opacity;
    }}
    .album-stage.swiping {{
      transition: none;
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
      min-height: 280px;
      max-height: 62dvh;
    }}
    .carousel-track {{
      display: flex;
      width: 100%;
      height: 100%;
      overflow: visible;
      touch-action: pan-y;
      will-change: transform;
      transition: transform 0.24s cubic-bezier(0.22, 1, 0.36, 1);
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
  </style>
</head>
<body>
  {sprite}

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

    <!-- Профиль другого автора -->
    <section id="viewAuthor" class="view">
      <div class="panel" style="margin-bottom:12px;">
        <div style="display:flex;align-items:center;justify-content:space-between;gap:12px;">
          <div style="display:flex;align-items:center;gap:12px;min-width:0;">
            <div id="authorViewAvatar" class="avatar" style="width:52px;height:52px;font-size:20px;">?</div>
            <div style="min-width:0;">
              <div id="authorViewName" style="font-size:17px;font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">—</div>
              <div id="authorViewStats" style="font-size:12.5px;color:var(--muted);margin-top:2px;"></div>
            </div>
          </div>
          <button id="authorFollowBtn" class="btn primary" type="button">{ic_user_plus} Подписаться</button>
        </div>
      </div>
      <div id="authorPostsGrid" class="grid"></div>
      <div id="authorPostsEmpty" class="empty" style="display:none;">
        {ic_empty}
        <div>У этого автора пока нет публичных публикаций.</div>
      </div>
    </section>

    <!-- 2. Сохранённое -->
    <section id="viewSaved" class="view">
      <div id="savedGrid" class="grid"></div>
      <div id="savedEmpty" class="empty" style="display:none;">
        {ic_empty}
        <div id="savedEmptyText">У вас пока нет сохранённых публикаций.</div>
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
        <label class="upload-drop">
          <input id="fileInput" type="file" accept="image/*,video/*,audio/*" multiple hidden />
          {ic_upload}
          <strong style="font-size:15px;">Выбрать фото, видео или музыку</strong>
          <span style="font-size:12.5px;color:var(--muted);">Без ограничений по количеству (до 20 МБ на файл — лимит Telegram)</span>
        </label>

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
      <div id="albumLoading" class="empty" style="display:none;padding:64px 16px;">Загрузка публикации…</div>
      <div id="albumErrorBox" class="empty" style="display:none;padding:56px 16px;">
        <div id="albumErrorText" style="font-size:15px;color:var(--text);">Публикация не найдена или была удалена.</div>
        <button id="albumErrorHomeBtn" class="btn primary" type="button" style="margin-top:8px;">Открыть ленту</button>
      </div>
      <div id="albumContentWrap">
      <div id="albumStage" class="album-stage">
        <span id="stageCounter" class="stage-counter" style="z-index:10;">1 / 1</span>
        <span id="swipeHintPill" class="swipe-hint-pill"></span>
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
            <input id="commentInput" class="input" type="text" maxlength="500" placeholder="Написать комментарий…" />
            <button class="btn primary" type="submit">Отправить</button>
          </div>
        </form>
        <div id="commentsList"></div>
      </div>
      <div id="similarSection" class="similar-box" style="display:none;">
        <h3 class="similar-title">Похожие публикации</h3>
        <div id="similarGrid" class="grid"></div>
      </div>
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
        <button id="openAdminBtn" class="btn" type="button" style="display:none;justify-content:center;">{ic_lock} Админ-панель (жалобы и блокировки)</button>

        <div id="authorAnalyticsCard" style="display:none;margin-top:6px;padding-top:10px;border-top:1px solid var(--border);">
          <div style="display:flex;align-items:center;gap:6px;font-size:14px;font-weight:600;margin-bottom:8px;">
            {ic_chart} Статистика ваших публикаций
          </div>
          <div id="analyticsSummaryGrid" class="analytics-grid"></div>
          <div id="analyticsSourcesBox" style="font-size:12px;color:var(--muted);margin-top:8px;line-height:1.5;"></div>
          <div id="analyticsTopTags" class="tags-bar" style="margin-top:8px;margin-bottom:0;"></div>
        </div>
        <div style="font-size:12px;color:var(--muted);text-align:right;margin-top:4px;">Версия: v33</div>
      </div>
    </section>

    <!-- Админ-панель (видна только администраторам) -->
    <section id="viewAdmin" class="view">
      <div class="seg-row" style="margin-bottom:12px;">
        <button id="adminTabReports" class="seg-btn active" type="button">{ic_flag} Жалобы</button>
        <button id="adminTabBlocked" class="seg-btn" type="button">{ic_lock} Заблокированные</button>
      </div>
      <div id="adminReportsPane" class="panel">
        <div id="adminReportsList"></div>
      </div>
      <div id="adminBlockedPane" class="panel" style="display:none;">
        <div class="comment-input-row">
          <input id="adminBlockIdInput" class="input" type="number" placeholder="Telegram ID пользователя для блокировки…" />
          <button id="adminBlockManualBtn" class="btn danger" type="button">Заблокировать</button>
        </div>
        <div id="adminBlockedList"></div>
      </div>
    </section>
  </main>

  <nav class="tabbar">
    <button class="tab-btn active" data-tab="feed">{ic_home}<span>Лента</span></button>
    <button class="tab-btn" data-tab="saved">{ic_bookmark}<span>Сохранённое</span></button>
    <button class="tab-btn" data-tab="upload">{ic_plus}<span>Загрузить</span></button>
    <button class="tab-btn" data-tab="mine">{ic_album}<span>Мои</span></button>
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
    <button id="lightboxPrev" class="stage-nav stage-prev" style="display:none !important;" aria-label="Назад">{ic_arrow_left}</button>
    <div id="lightboxTrack" class="carousel-track"></div>
    <button id="lightboxNext" class="stage-nav stage-next" style="display:none !important;" aria-label="Вперёд">{ic_arrow_right}</button>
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

  <div id="toast" class="toast"></div>

  <script>
    (function () {{
      const INITIAL_CODE = "{safe_code}";
      const BOT_USERNAME = "{safe_bot}";
      const MINIAPP_SHORT_NAME = "{safe_short}";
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
        isAdmin: false,
        feed: [],
        photos: [],
        mine: [],
        saved: [],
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
        currentPhotoIdx: 0,
        isSwipingPost: false,
        previousTab: "feed",
        currentView: "feed",
        albumCache: new Map(),
        movePhotoIdx: -1,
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

      function syncTelegramBackButton() {{
        const tgApp = getTelegramWebApp();
        if (!tgApp || !tgApp.BackButton) return;
        const needBack = $("lightbox").classList.contains("open")
          || state.currentView === "album"
          || state.currentView === "author"
          || state.currentView === "admin"
          || state.currentView === "profile";
        try {{
          if (needBack) tgApp.BackButton.show();
          else tgApp.BackButton.hide();
        }} catch (_) {{}}
      }}

      function switchView(name, title) {{
        if (state.currentView === "feed" && name !== "feed") {{
          state.feedScrollY = window.scrollY || 0;
        }}
        state.currentView = name;
        document.querySelectorAll(".view").forEach((v) => v.classList.remove("active"));
        const map = {{
          feed: "viewFeed",
          saved: "viewSaved",
          mine: "viewMine",
          upload: "viewUpload",
          album: "viewAlbum",
          author: "viewAuthor",
          admin: "viewAdmin",
          profile: "viewProfile",
        }};
        if ($(map[name])) $(map[name]).classList.add("active");
        $("headerTitle").textContent = title;
        $("headerBackBtn").style.display = (name === "album" || name === "profile" || name === "author" || name === "admin") ? "inline-flex" : "none";
        document.querySelectorAll(".tab-btn").forEach((btn) => {{
          btn.classList.toggle("active", btn.dataset.tab === name);
        }});
        if (name !== "album") {{
          cancelPendingView();
          releaseAlbumVideos();
        }}
        if (name === "feed" || name === "saved" || name === "upload" || name === "mine") {{
          syncUrlForAlbum("", 0);
        }}
        if (name === "feed" && state.feedScrollY > 0) {{
          requestAnimationFrame(() => window.scrollTo(0, state.feedScrollY));
        }}
        if (name === "profile" && state.user) {{ loadAuthorAnalytics(); }}
        syncTelegramBackButton();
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
                  ? (item.cover_has_thumb
                      ? `<img src="${{item.cover_url}}" loading="lazy" decoding="async" alt="" /><span class="video-play-badge">${{iconSvg("play", "ic ic-xs")}}</span>`
                      : `<video class="card-video-thumb" src="${{item.cover_url}}#t=0.1" muted playsinline preload="metadata"></video><span class="video-play-badge">${{iconSvg("play", "ic ic-xs")}}</span>`)
                  : `<img src="${{item.cover_url}}" loading="lazy" decoding="async" alt="" />${{item.has_video ? `<span class="video-play-badge">${{iconSvg("play", "ic ic-xs")}}</span>` : ""}}`}}
              ${{allowDelete && item.visibility === "link_only" ? `<span class="badge-vis">${{iconSvg("link", "ic ic-sm")}}По ссылке</span>` : ""}}
              ${{item.count > 1 ? `<span class="badge-count">${{item.count}} файл.</span>` : ""}}
            </div>
            <div class="card-body">
              ${{item.game ? `<div class="card-game-tag">${{iconSvg("gamepad", "ic ic-sm")}}${{escapeHtml(item.game)}}</div>` : ""}}
              ${{(item.hashtags && item.hashtags.length) ? `<div style="font-size:11px;color:var(--muted);margin-bottom:3px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${{item.hashtags.slice(0, 3).map((t) => "#" + escapeHtml(t)).join(" ")}}</div>` : ""}}
              <h3 class="card-title"></h3>
              <div class="card-sub">
                <span class="card-author"></span>
                <span class="card-stats">
                  <span class="stat-pair">${{iconSvg("eye", "ic ic-sm")}}<span data-views-code="${{item.code}}">${{item.views_count || 0}}</span></span>
                  <span class="stat-pair">${{iconSvg("thumb-up", "ic ic-sm")}}${{item.likes_count || 0}}</span>
                  <span class="stat-pair">${{iconSvg("comment", "ic ic-sm")}}${{item.comments_count || 0}}</span>
                  <span class="stat-pair">${{iconSvg("download", "ic ic-sm")}}<span data-downloads-code="${{item.code}}">${{item.downloads_count || 0}}</span></span>
                  <span class="stat-pair">${{iconSvg("share", "ic ic-sm")}}<span data-shares-code="${{item.code}}">${{item.shares_count || 0}}</span></span>
                </span>
              </div>
            </div>
          `;
          card.querySelector(".card-title").textContent = item.title || (item.count > 1 ? "Альбом" : "Фотография");
          card.querySelector(".card-author").textContent = item.author_name || "Автор";



          const cardVid = card.querySelector("video.card-video-thumb");
          if (cardVid) {{
            cardVid.addEventListener("loadeddata", () => {{
              try {{ if (cardVid.currentTime < 0.05) cardVid.currentTime = Math.min(0.15, cardVid.duration || 0.15); }} catch (_) {{}}
            }}, {{ once: true }});
          }}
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
          state.isAdmin = false;
          $("openAdminBtn").style.display = "none";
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
          state.isAdmin = Boolean(me.is_admin);
          $("openAdminBtn").style.display = state.isAdmin ? "inline-flex" : "none";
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
          state.isAdmin = false;
          $("openAdminBtn").style.display = "none";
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
        $("mineEmptyText").textContent = state.user
          ? "У вас пока нет публикаций. Нажмите «Загрузить» внизу."
          : "Войдите через Telegram, чтобы видеть свои публикации.";
        renderCards($("mineGrid"), $("mineEmpty"), state.mine, true);
        $("savedEmptyText").textContent = state.user
          ? "У вас пока нет сохранённых публикаций."
          : "Войдите через Telegram, чтобы сохранять публикации.";
        renderCards($("savedGrid"), $("savedEmpty"), state.saved, false);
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
          if (v !== exceptEl && !v.paused) {{
            try {{ v.pause(); }} catch (_) {{}}
          }}
        }});
      }}
      function releaseAlbumVideos() {{
        ["stageTrack", "lightboxTrack"].forEach((id) => {{
          const el = $(id);
          if (!el) return;
          el.querySelectorAll("video").forEach((v) => {{
            try {{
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

      function buildCustomVideoPlayer(item, idx, canDownload) {{
        const wrap = document.createElement("div");
        wrap.className = "fp-video-wrap";

        const v = document.createElement("video");
        v.src = item.url;
        if (item.thumb_url) v.poster = item.thumb_url;
        v.controls = false;
        v.removeAttribute("controls");
        v.removeAttribute("muted");
        v.defaultMuted = false;
        v.playsInline = true;
        v.setAttribute("playsinline", "");
        v.setAttribute("webkit-playsinline", "");
        v.preload = "auto";
        v.muted = getVideoMutedPref();
        v.volume = 1.0;
        v.dataset.slideIdx = String(idx);
        if (!canDownload) {{
          v.addEventListener("contextmenu", (e) => {{ e.preventDefault(); showToast("Автор запретил скачивание"); }});
        }}
        wrap.appendChild(v);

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

        const seek = document.createElement("input");
        seek.type = "range";
        seek.className = "fp-video-seek";
        seek.min = "0";
        seek.max = "1000";
        seek.value = "0";
        seek.step = "1";

        const timeEl = document.createElement("span");
        timeEl.className = "fp-video-time";
        timeEl.textContent = "0:00 / 0:00";

        const soundBtn = document.createElement("button");
        soundBtn.type = "button";
        soundBtn.className = "fp-video-btn video-sound-btn-inline";
        const initMuted = getVideoMutedPref();
        soundBtn.setAttribute("aria-label", initMuted ? "Включить звук" : "Выключить звук");
        soundBtn.innerHTML = iconSvg(initMuted ? "volume-off" : "volume-on", "ic");

        bar.appendChild(playBtn);
        bar.appendChild(seek);
        bar.appendChild(timeEl);
        bar.appendChild(soundBtn);
        wrap.appendChild(bar);

        let seeking = false;
        let detectedNoAudio = false;
        let checkedNoAudio = false;

        const syncPlayUI = () => {{
          const playing = !v.paused && !v.ended;
          wrap.classList.toggle("is-playing", playing);
          playBtn.innerHTML = iconSvg(playing ? "pause" : "play", "ic");
          playBtn.setAttribute("aria-label", playing ? "Пауза" : "Воспроизвести");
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
        const startPlayback = (fromUserGesture = false) => {{
          pauseAllVideos(v);
          const wantMuted = getVideoMutedPref();
          v.defaultMuted = false;
          v.muted = wantMuted;
          v.volume = 1.0;
          syncSoundIcon();
          const pr = v.play();
          if (pr && typeof pr.catch === "function") {{
            pr.catch(() => {{
              if (!fromUserGesture && !v.muted) {{
                // Автозапуск со звуком запрещён WebView — запускаем без звука, НЕ меняя настройку пользователя
                v.muted = true;
                syncSoundIcon();
                const pr2 = v.play();
                if (pr2 && typeof pr2.catch === "function") pr2.catch(() => {{}});
              }}
            }});
          }}
        }};
        const togglePlay = () => {{
          if (v.paused || v.ended) {{
            startPlayback(true);
          }} else {{
            v.pause();
          }}
        }};

        v._fpAutoStart = () => startPlayback(false);

        v.addEventListener("click", (e) => {{
          if (state.isSwipingPost) return;
          e.stopPropagation();
          togglePlay();
        }});
        centerBtn.addEventListener("click", (e) => {{ e.stopPropagation(); togglePlay(); }});
        playBtn.addEventListener("click", (e) => {{ e.stopPropagation(); togglePlay(); }});

        soundBtn.addEventListener("click", (e) => {{
          e.stopPropagation();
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
          if (!nextMuted && v.paused) {{
            startPlayback(true);
          }}
        }});

        v.addEventListener("loadedmetadata", () => {{
          timeEl.textContent = `${{formatVideoTime(v.currentTime)}} / ${{formatVideoTime(v.duration)}}`;
          if (v.audioTracks && typeof v.audioTracks.length === "number" && v.audioTracks.length === 0) {{
            detectedNoAudio = true;
            syncSoundIcon();
          }}
        }});
        v.addEventListener("timeupdate", () => {{
          if (!seeking && Number.isFinite(v.duration) && v.duration > 0) {{
            seek.value = String(Math.round((v.currentTime / v.duration) * 1000));
          }}
          timeEl.textContent = `${{formatVideoTime(v.currentTime)}} / ${{formatVideoTime(v.duration)}}`;
          if (!checkedNoAudio && !v.muted && v.currentTime > 0.55) {{
            checkedNoAudio = true;
            if (!hasAudioTrack()) {{
              detectedNoAudio = true;
              syncSoundIcon();
              showToast("В этом видео нет звуковой дорожки");
            }}
          }}
        }});
        v.addEventListener("play", () => {{
          pauseAllVideos(v);
          syncPlayUI();
        }});
        v.addEventListener("pause", syncPlayUI);
        v.addEventListener("ended", syncPlayUI);
        v.addEventListener("volumechange", syncSoundIcon);

        seek.addEventListener("input", () => {{
          seeking = true;
          if (Number.isFinite(v.duration) && v.duration > 0) {{
            const t = (Number(seek.value) / 1000) * v.duration;
            timeEl.textContent = `${{formatVideoTime(t)}} / ${{formatVideoTime(v.duration)}}`;
          }}
        }});
        seek.addEventListener("change", () => {{
          if (Number.isFinite(v.duration) && v.duration > 0) {{
            try {{ v.currentTime = (Number(seek.value) / 1000) * v.duration; }} catch (_) {{}}
          }}
          seeking = false;
        }});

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
          const res = await apiFetch(`/api/authors/${{encodeURIComponent(authorId)}}`);
          const a = res.author;
          $("headerTitle").textContent = a.display_name || "Автор";
          $("authorViewName").textContent = a.display_name || "Автор";
          setAvatar($("authorViewAvatar"), a.display_name, a.photo_url);
          $("authorViewStats").textContent = `Подписчики: ${{a.followers_count || 0}} · Публикации: ${{a.posts_count || 0}} · Просмотры: ${{a.total_views || 0}}`;
          const fBtn = $("authorFollowBtn");
          if (state.user && state.user.id === a.id) {{
            fBtn.style.display = "none";
          }} else {{
            fBtn.style.display = "inline-flex";
            fBtn.classList.toggle("primary", !a.is_following);
            fBtn.innerHTML = a.is_following ? `${{iconSvg("check", "ic ic-sm")}} Вы подписаны` : `${{iconSvg("user-plus", "ic ic-sm")}} Подписаться`;
          }}
          renderCards($("authorPostsGrid"), $("authorPostsEmpty"), a.posts || [], false);
        }} catch (err) {{
          showToast(err.message);
        }}
      }}

      async function loadSimilarPosts(code) {{
        const sec = $("similarSection");
        const grid = $("similarGrid");
        sec.style.display = "none";
        grid.innerHTML = "";
        try {{
          const res = await apiFetch(`/api/albums/${{encodeURIComponent(code)}}/similar`);
          const items = res.items || [];
          if (items.length) {{
            sec.style.display = "block";
            renderCards(grid, document.createElement("div"), items, false);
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
          feedData = await apiFetch(`/api/feed?${{params.toString()}}`, {{ signal: ctrl.signal }});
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
        renderCards($("feedGrid"), $("feedEmpty"), state.feed, false);
        if (!append) loadHashtagsBar();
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
          $("profileStats").textContent = "Просмотр доступен всем. Войдите через Telegram для загрузки и редактирования.";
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
        if (state.currentView !== "album") state.previousTab = state.currentView || "feed";
        pauseAllVideos();
        releaseAlbumVideos();
        $("albumErrorBox").style.display = "none";
        let data = state.albumCache.get(code);
        if (!data) {{
          $("albumContentWrap").style.display = "none";
          $("albumLoading").style.display = "flex";
          switchView("album", "Загрузка…");
          try {{
            data = await apiFetch(`/api/album/${{encodeURIComponent(code)}}`);
            state.albumCache.set(code, data);
          }} catch (err) {{
            $("albumLoading").style.display = "none";
            $("albumContentWrap").style.display = "none";
            $("albumErrorText").textContent = (err && err.message) || "Публикация не найдена или была удалена.";
            $("albumErrorBox").style.display = "flex";
            $("headerTitle").textContent = "Не найдено";
            return;
          }}
        }}
        $("albumLoading").style.display = "none";
        $("albumContentWrap").style.display = "block";
        state.currentAlbum = data;
        const maxIdx = Math.max(0, (data.photos || []).filter((p) => p.media_type !== "audio").length - 1);
        state.currentPhotoIdx = Math.max(0, Math.min(Number(photoIdx) || 0, maxIdx));
        state.replyToId = "";
        $("replyBanner").classList.remove("open");
        syncUrlForAlbum(code, state.currentPhotoIdx);
        switchView("album", data.title || "Альбом");
        renderAlbumPage();
        scheduleViewCount(code);
        sendSignal("open_album", {{ album_code: code }});
        loadSimilarPosts(code);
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
                slide.appendChild(buildCustomVideoPlayer(item, idx, canDownload));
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
                lbSlide.appendChild(buildCustomVideoPlayer(item, idx, canDownload));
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
                dot.addEventListener("click", () => scrollToSlide(idx));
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
          $("lightboxPrev").style.display = "none";
          $("lightboxNext").style.display = "none";

          updateActiveSlideUI(state.currentPhotoIdx);
          stageTrack.style.transition = "none";
          stageTrack.style.transform = `translate3d(-${{state.currentPhotoIdx * 100}}%, 0, 0)`;
          requestAnimationFrame(() => {{ stageTrack.style.transition = ""; }});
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
        const vis = state.currentAlbum ? state.currentAlbum.photos.filter((m) => m.media_type !== "audio") : [];
        const visLen = vis.length;
        if (idx < 0 || idx >= visLen) return;
        state.currentPhotoIdx = idx;
        const st = $("stageTrack");
        st.style.transform = `translate3d(-${{idx * 100}}%, 0, 0)`;
        const lt = $("lightboxTrack");
        if (lt) lt.style.transform = `translate3d(-${{idx * 100}}%, 0, 0)`;
        if (state.currentAlbum) sendSignal("flip_photo", {{ album_code: state.currentAlbum.code }});
        const cur = vis[idx];
        const canDownload = state.currentAlbum && state.currentAlbum.allow_download !== false;
        if (cur) $("openOriginalBtn").href = canDownload ? (cur.original_url || cur.url) : "#";
        const counterText = `${{idx + 1}} / ${{visLen}}`;
        $("stageCounter").textContent = counterText;
        $("lightboxCounter").textContent = counterText;
        $("stageDots").querySelectorAll(".dot").forEach((d, i) => d.classList.toggle("active", i === idx));
        $("albumThumbs").querySelectorAll(".thumb-btn").forEach((b, i) => b.classList.toggle("active", i === idx));
        if (state.currentAlbum) syncUrlForAlbum(state.currentAlbum.code, idx);
        st.querySelectorAll("video").forEach((v) => {{
          if (Number(v.dataset.slideIdx) !== idx) v.pause();
        }});
        if (lt) {{
          lt.querySelectorAll("video").forEach((v) => {{
            if (Number(v.dataset.slideIdx) !== idx) v.pause();
          }});
        }}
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


      function openLightbox() {{
        if (!state.currentAlbum || !state.currentAlbum.photos.length) return;
        const visuals = (state.currentAlbum.photos || []).filter((p) => p.media_type !== "audio");
        if (!visuals.length) return;
        pauseAllVideos();
        const st = $("stageTrack");
        const lt = $("lightboxTrack");
        const sv = st.querySelector(`video[data-slide-idx="${{state.currentPhotoIdx}}"]`);
        const lv = lt.querySelector(`video[data-slide-idx="${{state.currentPhotoIdx}}"]`);
        if (sv && lv) {{
          try {{ lv.currentTime = sv.currentTime || 0; lv.muted = getVideoMutedPref(); }} catch (_) {{}}
        }}
        $("lightbox").classList.add("open");
        document.body.classList.add("lightbox-open");
        const navDisp = visuals.length > 1 ? "inline-flex" : "none";
        $("lightboxPrev").style.display = navDisp;
        $("lightboxNext").style.display = navDisp;
        lt.style.transition = "none";
        lt.style.transform = `translate3d(-${{state.currentPhotoIdx * 100}}%, 0, 0)`;
        requestAnimationFrame(() => {{ lt.style.transition = ""; }});
        syncTelegramBackButton();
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
        syncTelegramBackButton();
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

      function getCurrentAlbumVisuals() {{
        if (!state.currentAlbum || !Array.isArray(state.currentAlbum.photos)) return [];
        return state.currentAlbum.photos.filter((m) => m.media_type !== "audio");
      }}

      async function swipeInsideCurrentAlbum(direction) {{
        const album = state.currentAlbum;
        if (!album || !album.code) return false;
        const visuals = getCurrentAlbumVisuals();
        if (visuals.length <= 1) return false;
        const nextIdx = state.currentPhotoIdx + direction;
        // Строго в пределах открытого альбома: никогда не переходим к другому альбому
        if (nextIdx < 0 || nextIdx >= visuals.length) {{
          return false;
        }}
        const inLightbox = $("lightbox").classList.contains("open");
        const stage = inLightbox ? $("lightbox") : $("albumStage");
        stage.classList.remove("swiping");
        if (!inLightbox) {{
          stage.style.transform = `translate3d(0, ${{direction > 0 ? "-32px" : "32px"}}, 0)`;
          stage.style.opacity = "0.35";
          await new Promise((r) => setTimeout(r, 100));
        }}
        // Гарантируем, что за время анимации альбом не сменился
        if (!state.currentAlbum || state.currentAlbum.code !== album.code) return false;
        scrollToSlide(nextIdx);
        if (!inLightbox) {{
          stage.classList.add("swiping");
          stage.style.transform = `translate3d(0, ${{direction > 0 ? "24px" : "-24px"}}, 0)`;
          stage.style.opacity = "0.45";
          requestAnimationFrame(() => {{
            stage.classList.remove("swiping");
            stage.style.transform = "";
            stage.style.opacity = "";
          }});
        }}
        // Если следующий элемент внутри альбома — видео, запускаем с учётом настроек звука
        const trackId = inLightbox ? "lightboxTrack" : "stageTrack";
        requestAnimationFrame(() => {{
          const activeVid = $(trackId).querySelector(`video[data-slide-idx="${{state.currentPhotoIdx}}"]`);
          if (activeVid && typeof activeVid._fpAutoStart === "function") {{
            activeVid._fpAutoStart();
          }}
        }});
        return true;
      }}

      function bindVerticalAlbumSwipe(targetEl) {{
        if (!targetEl) return;
        let startX = 0;
        let startY = 0;
        let startTime = 0;
        let lastDy = 0;
        let tracking = false;
        let lockedVertical = false;
        const interactiveSel = ".fp-video-bar, input, button, a, .stage-nav, .dots-bar";

        targetEl.addEventListener("touchstart", (e) => {{
          if (e.touches.length !== 1) return;
          if (e.target && e.target.closest && e.target.closest(interactiveSel)) return;
          if (getCurrentAlbumVisuals().length <= 1) return;
          tracking = true;
          lockedVertical = false;
          lastDy = 0;
          startX = e.touches[0].clientX;
          startY = e.touches[0].clientY;
          startTime = Date.now();
        }}, {{ passive: true }});

        targetEl.addEventListener("touchmove", (e) => {{
          if (!tracking || e.touches.length !== 1) return;
          const dx = e.touches[0].clientX - startX;
          const dy = e.touches[0].clientY - startY;
          if (!lockedVertical) {{
            if (Math.abs(dy) > 14 && Math.abs(dy) > Math.abs(dx) * 1.35) {{
              lockedVertical = true;
              state.isSwipingPost = true;
              if (targetEl === $("albumStage")) targetEl.classList.add("swiping");
            }} else if (Math.abs(dx) > 18) {{
              tracking = false;
              return;
            }}
          }}
          if (lockedVertical) {{
            const visuals = getCurrentAlbumVisuals();
            const dir = dy < 0 ? 1 : -1;
            const nextIdx = state.currentPhotoIdx + dir;
            const atEdge = nextIdx < 0 || nextIdx >= visuals.length;
            lastDy = dy;
            if (e.cancelable) e.preventDefault();
            if (targetEl === $("albumStage")) {{
              const factor = atEdge ? 0.14 : 0.42;
              const clamped = Math.max(-120, Math.min(120, dy * factor));
              targetEl.style.transform = `translate3d(0, ${{clamped}}px, 0)`;
              targetEl.style.opacity = atEdge ? "1" : String(Math.max(0.55, 1 - Math.abs(clamped) / 260));
            }}
            const hint = $("swipeHintPill");
            if (hint && Math.abs(dy) > 26 && !atEdge) {{
              hint.textContent = `${{nextIdx + 1}} / ${{visuals.length}}`;
              hint.classList.add("show");
            }} else if (hint) {{
              hint.classList.remove("show");
            }}
          }}
        }}, {{ passive: false }});

        const finishSwipe = () => {{
          if (!tracking) return;
          tracking = false;
          const hint = $("swipeHintPill");
          if (hint) hint.classList.remove("show");
          if (!lockedVertical) return;
          lockedVertical = false;
          const elapsed = Math.max(1, Date.now() - startTime);
          const velocity = Math.abs(lastDy) / elapsed;
          const triggered = Math.abs(lastDy) > 52 || (Math.abs(lastDy) > 26 && velocity > 0.35);
          const visuals = getCurrentAlbumVisuals();
          const dir = lastDy < 0 ? 1 : -1;
          const canMove = triggered && (state.currentPhotoIdx + dir >= 0) && (state.currentPhotoIdx + dir < visuals.length);
          if (canMove) {{
            swipeInsideCurrentAlbum(dir).finally(() => {{
              setTimeout(() => {{ state.isSwipingPost = false; }}, 120);
            }});
          }} else {{
            if (targetEl === $("albumStage")) {{
              targetEl.classList.remove("swiping");
              targetEl.style.transform = "";
              targetEl.style.opacity = "";
            }}
            setTimeout(() => {{ state.isSwipingPost = false; }}, 60);
          }}
        }};

        targetEl.addEventListener("touchend", finishSwipe, {{ passive: true }});
        targetEl.addEventListener("touchcancel", finishSwipe, {{ passive: true }});
      }}

      bindVerticalAlbumSwipe($("albumStage"));
      bindVerticalAlbumSwipe($("lightbox"));

      document.addEventListener("keydown", (e) => {{
        if (!$("viewAlbum").classList.contains("active")) return;
        if (e.key === "ArrowLeft" || e.key === "ArrowUp") {{ e.preventDefault(); swipeInsideCurrentAlbum(-1); }}
        else if (e.key === "ArrowRight" || e.key === "ArrowDown") {{ e.preventDefault(); swipeInsideCurrentAlbum(1); }}
        else if (e.key === "Escape") closeLightbox();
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

      function renderEditPhotosGrid() {{
        const grid = $("editPhotosGrid");
        grid.innerHTML = "";
        const album = state.currentAlbum;
        if (!album || !album.photos) return;
        album.photos.forEach((p, idx) => {{
          const tile = document.createElement("div");
          tile.className = "edit-photo-tile";
          const tileMedia = p.media_type === "video"
            ? (p.thumb_url
                ? `<img src="${{p.thumb_url}}" alt="" /><span class="thumb-play-dot">${{iconSvg("play", "ic ic-xs")}}</span>`
                : `<video class="thumb-video-preview" src="${{p.url}}#t=0.1" muted playsinline preload="metadata"></video><span class="thumb-play-dot">${{iconSvg("play", "ic ic-xs")}}</span>`)
            : p.media_type === "audio"
              ? `<div class="media-placeholder">${{iconSvg("music", "ic")}}<span>Музыка</span></div>`
              : `<img src="${{p.url}}" alt="" />`;
          tile.innerHTML = `
            ${{tileMedia}}
            <button type="button" class="card-delete-x" style="width:24px;height:24px;top:4px;right:4px;" title="Удалить">${{iconSvg("close", "ic ic-sm")}}</button>
            <button type="button" class="move-photo-btn" title="Переместить в другой альбом">${{iconSvg("move", "ic ic-sm")}}</button>
          `;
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

      $("editAlbumBtn").addEventListener("click", () => {{
        if (!state.currentAlbum) return;
        $("editTitleInput").value = state.currentAlbum.title || "";
        $("editGameInput").value = state.currentAlbum.game || "";
        $("editHashtagsInput").value = (state.currentAlbum.hashtags || []).map((t) => "#" + t).join(" ");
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
              game: $("editGameInput").value,
              hashtags: $("editHashtagsInput").value,
              description: $("editDescInput").value,
              visibility: $("editVisibilitySelect").value,
              allow_download: $("editAllowDownload").checked,
            }}),
          }});
          state.currentAlbum.title = updated.title;
          state.currentAlbum.game = updated.game || "";
          state.currentAlbum.hashtags = updated.hashtags || [];
          state.currentAlbum.description = updated.description;
          state.albumCache.delete(state.currentAlbum.code);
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

      function extractVideoThumbnail(objectUrl) {{
        return new Promise((resolve, reject) => {{
          const video = document.createElement("video");
          video.muted = true;
          video.playsInline = true;
          video.setAttribute("playsinline", "");
          video.preload = "auto";
          video.crossOrigin = "anonymous";
          let settled = false;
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
          const capture = () => {{
            if (settled) return;
            const vw = video.videoWidth || 0;
            const vh = video.videoHeight || 0;
            if (!vw || !vh) {{
              fail("Не удалось прочитать кадр видео");
              return;
            }}
            try {{
              const maxSide = 720;
              const scale = Math.min(1, maxSide / Math.max(vw, vh));
              const cw = Math.max(1, Math.round(vw * scale));
              const ch = Math.max(1, Math.round(vh * scale));
              const canvas = document.createElement("canvas");
              canvas.width = cw;
              canvas.height = ch;
              const ctx = canvas.getContext("2d");
              ctx.drawImage(video, 0, 0, cw, ch);
              canvas.toBlob((blob) => {{
                if (settled) return;
                if (!blob || !blob.size) {{
                  fail("Пустой кадр превью");
                  return;
                }}
                settled = true;
                clearTimeout(timer);
                cleanup();
                resolve({{ blob, thumbUrl: URL.createObjectURL(blob) }});
              }}, "image/jpeg", 0.84);
            }} catch (err) {{
              fail("Ошибка захвата кадра видео");
            }}
          }};
          const timer = setTimeout(() => {{
            if (video.readyState >= 2 && video.videoWidth > 0) capture();
            else fail("Превышено время обработки видео");
          }}, 7000);
          video.addEventListener("error", () => fail("Формат видео не поддерживается для превью"));
          video.addEventListener("loadedmetadata", () => {{
            const target = Number.isFinite(video.duration) && video.duration > 0.2
              ? Math.min(0.4, video.duration * 0.15)
              : 0.05;
            try {{ video.currentTime = target; }} catch (_) {{}}
          }}, {{ once: true }});
          video.addEventListener("seeked", () => capture(), {{ once: true }});
          video.addEventListener("loadeddata", () => {{
            setTimeout(() => {{ if (!settled && video.videoWidth > 0) capture(); }}, 350);
          }}, {{ once: true }});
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
          card.innerHTML = `
            ${{previewBody}}
            <button type="button" class="card-delete-x" title="Убрать">${{iconSvg("close", "ic ic-sm")}}</button>
          `;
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

      $("fileInput").addEventListener("change", (e) => {{
        const files = Array.from(e.target.files || []);
        files.forEach((file) => {{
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
          }};
          state.uploadFiles.push(entry);
          if (isVid) generateUploadThumb(entry);
        }});
        e.target.value = "";
        renderUploadPreview();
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
        $("coverFileInput").value = "";
        renderCoverPreview();
        renderUploadPreview();
      }}

      $("cancelUploadBtn").addEventListener("click", () => {{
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
        const CHUNK_SIZE = 2;
        try {{
          const firstBatch = state.uploadFiles.slice(0, CHUNK_SIZE);
          btn.textContent = total > CHUNK_SIZE ? `Загрузка 1–${{firstBatch.length}} из ${{total}}…` : "Публикация…";

          const fd = new FormData();
          fd.append("title", $("uploadTitle").value.trim());
          fd.append("game", $("uploadGame").value.trim());
          fd.append("hashtags", $("uploadHashtags").value.trim());
          fd.append("description", $("uploadDesc").value.trim());
          fd.append("cover_index", "0");
          fd.append("visibility", state.uploadVisibility);
          fd.append("allow_download", $("uploadAllowDownload").checked ? "1" : "0");
          firstBatch.forEach((entry, bIdx) => {{
            fd.append("photos", entry.file, entry.file.name);
            if (entry.thumbBlob) fd.append(`thumb_${{bIdx}}`, entry.thumbBlob, `thumb_${{bIdx}}.jpg`);
          }});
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
            chunk.forEach((entry, cIdx) => {{
              chunkFd.append("photos", entry.file, entry.file.name);
              if (entry.thumbBlob) chunkFd.append(`thumb_${{cIdx}}`, entry.thumbBlob, `thumb_${{cIdx}}.jpg`);
            }});
            await uploadWithProgress(
              `/api/albums/${{encodeURIComponent(albumCode)}}/photos`,
              chunkFd,
              `Файлы ${{offset + 1}}–${{offset + chunk.length}}/${{total}}:`
            );
          }}

          resetUploadForm();
          showToast("Публикация добавлена!");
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

      async function loadAdminPanel() {{
        if (!state.isAdmin) return;
        try {{
          const data = await apiFetch("/api/admin/overview");
          const rList = $("adminReportsList");
          const reports = data.reports || [];
          rList.innerHTML = "";
          if (!reports.length) {{
            rList.innerHTML = `<div style="font-size:13.5px;color:var(--muted);padding:8px 0;">Новых жалоб нет.</div>`;
          }} else {{
            reports.forEach((r) => {{
              const card = document.createElement("div");
              card.className = "notif-item";
              card.style.cursor = "default";
              card.innerHTML = `
                <div style="font-size:14px;font-weight:600;">${{escapeHtml(r.album_title || "Публикация")}}</div>
                <div style="font-size:12.5px;color:var(--muted);margin-top:3px;">
                  Автор: <b>${{escapeHtml(r.author_name)}}</b> (ID: ${{r.author_id}}) · Жалоба от: ${{escapeHtml(r.reporter_name)}}
                </div>
                <div style="font-size:12.5px;margin-top:4px;">Причина: ${{escapeHtml(r.reason)}}</div>
                <div class="actions-row" style="margin-top:8px;">
                  <button type="button" class="mini-btn js-adm-open">Открыть</button>
                  <button type="button" class="mini-btn js-adm-dismiss">Отклонить</button>
                  <button type="button" class="mini-btn js-adm-del" style="color:var(--danger);">Удалить пост</button>
                  <button type="button" class="mini-btn js-adm-ban" style="color:var(--danger);">Заблокировать автора</button>
                </div>
              `;
              card.querySelector(".js-adm-open").addEventListener("click", () => openAlbum(r.album_code));
              card.querySelector(".js-adm-dismiss").addEventListener("click", async () => {{
                await apiFetch(`/api/admin/reports/${{encodeURIComponent(r.id)}}/dismiss`, {{ method: "POST" }});
                showToast("Жалоба отклонена");
                loadAdminPanel();
              }});
              card.querySelector(".js-adm-del").addEventListener("click", async () => {{
                await apiFetch(`/api/admin/albums/${{encodeURIComponent(r.album_code)}}/delete`, {{ method: "POST" }});
                showToast("Пост удалён администратором");
                loadAdminPanel();
                refreshLists(false);
              }});
              card.querySelector(".js-adm-ban").addEventListener("click", async () => {{
                await apiFetch(`/api/admin/users/${{r.author_id}}/block`, {{ method: "POST" }});
                showToast(`Пользователь ${{r.author_id}} заблокирован`);
                loadAdminPanel();
                refreshLists(false);
              }});
              rList.appendChild(card);
            }});
          }}

          const bList = $("adminBlockedList");
          const blocked = data.blocked_users || [];
          bList.innerHTML = "";
          if (!blocked.length) {{
            bList.innerHTML = `<div style="font-size:13.5px;color:var(--muted);padding:8px 0;">Заблокированных пользователей нет.</div>`;
          }} else {{
            blocked.forEach((u) => {{
              const row = document.createElement("div");
              row.className = "setting-row";
              row.innerHTML = `
                <div>
                  <div style="font-size:14px;font-weight:600;">${{escapeHtml(u.display_name)}}</div>
                  <div style="font-size:12px;color:var(--muted);">ID: ${{u.id}}${{u.username ? " · @" + escapeHtml(u.username) : ""}}</div>
                </div>
                <button type="button" class="btn">Разблокировать</button>
              `;
              row.querySelector("button").addEventListener("click", async () => {{
                await apiFetch(`/api/admin/users/${{u.id}}/unblock`, {{ method: "POST" }});
                showToast("Пользователь разблокирован");
                loadAdminPanel();
                refreshLists(false);
              }});
              bList.appendChild(row);
            }});
          }}
        }} catch (err) {{
          showToast(err.message);
        }}
      }}

      $("openAdminBtn").addEventListener("click", () => {{
        state.previousTab = "profile";
        switchView("admin", "Админ-панель");
        loadAdminPanel();
      }});
      $("adminTabReports").addEventListener("click", () => {{
        $("adminTabReports").classList.add("active");
        $("adminTabBlocked").classList.remove("active");
        $("adminReportsPane").style.display = "flex";
        $("adminBlockedPane").style.display = "none";
      }});
      $("adminTabBlocked").addEventListener("click", () => {{
        $("adminTabBlocked").classList.add("active");
        $("adminTabReports").classList.remove("active");
        $("adminBlockedPane").style.display = "flex";
        $("adminReportsPane").style.display = "none";
      }});
      $("adminBlockManualBtn").addEventListener("click", async () => {{
        const rawId = ($("adminBlockIdInput").value || "").trim();
        if (!/^\d+$/.test(rawId)) {{
          showToast("Введите числовой Telegram ID");
          return;
        }}
        try {{
          await apiFetch(`/api/admin/users/${{rawId}}/block`, {{ method: "POST" }});
          $("adminBlockIdInput").value = "";
          showToast(`Пользователь ${{rawId}} заблокирован`);
          loadAdminPanel();
          refreshLists(false);
        }} catch (err) {{
          showToast(err.message);
        }}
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
          mine: "Мои публикации",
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
            mine: "Мои публикации",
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

      async function boot() {{
        const tgApp = getTelegramWebApp();
        if (tgApp && tgApp.BackButton && typeof tgApp.BackButton.onClick === "function") {{
          try {{ tgApp.BackButton.onClick(handleBackNavigation); }} catch (_) {{}}
        }}
        const urlParams = new URLSearchParams(window.location.search);
        const rawStart = extractStartParam();
        const urlPhoto = urlParams.get("photo");
        if (rawStart) {{
          let targetCode = rawStart;
          let targetPhoto = urlPhoto !== null ? parseInt(urlPhoto, 10) : 0;
          const pMatch = /^(.+)_p(\d+)$/.exec(rawStart);
          if (pMatch) {{
            targetCode = pMatch[1];
            targetPhoto = parseInt(pMatch[2], 10);
          }}
          // Сразу открываем нужный пост без показа главной страницы; авторизация и фоновая лента грузятся параллельно
          state.lastViewSource = "direct";
          await authenticateTelegram(false);
          await openAlbum(targetCode, Math.max(0, Number.isFinite(targetPhoto) ? targetPhoto : 0));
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
</body>
</html>
"""
