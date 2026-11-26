"""Telegram Photo Mini App — современный мобильный интерфейс в стиле фотогалереи.

Разделы (SPA без перезагрузок):
1. Галерея (общая лента публикаций с обложками, названием, автором и реакциями).
2. Мои публикации (управление своими альбомами + редактирование + удаление через крестик ×).
3. Страница альбома (крупные фото, свайпы, счётчик, полноэкранный просмотр, оригинал,
   реакции ❤️🔥👍😂😍, комментарии с ответами и удалением, удаление фото через ×).
4. Загрузка альбома (выбор из галереи телефона, порядок ↑/↓, обложка, название, описание).
5. Профиль (Telegram-аккаунт, аватар, статистика и быстрый переход к публикациям).
"""

from __future__ import annotations

import html


def render_miniapp_html(initial_album_code: str = "") -> str:
    """Возвращает полный self-contained HTML/CSS/JS интерфейс Telegram Mini App."""
    safe_code = html.escape(initial_album_code, quote=True)
    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover" />
  <meta name="theme-color" content="#0b0b0d" />
  <title>Photo App</title>
  <script defer src="https://telegram.org/js/telegram-web-app.js"></script>
  <style>
    :root {{
      --bg: #0b0b0d;
      --surface: #141418;
      --surface-2: #1c1c22;
      --border: rgba(255, 255, 255, 0.09);
      --border-strong: rgba(255, 255, 255, 0.22);
      --text: #f5f5f7;
      --muted: #8e909b;
      --accent: #ffffff;
      --danger: #ff4d4f;
      --radius: 16px;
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
    }}

    body {{
      padding-bottom: calc(76px + env(safe-area-inset-bottom));
    }}

    .header {{
      position: sticky;
      top: 0;
      z-index: 30;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      padding: max(12px, env(safe-area-inset-top)) 16px 12px;
      background: rgba(11, 11, 13, 0.88);
      backdrop-filter: blur(14px);
      border-bottom: 1px solid var(--border);
    }}

    .header-left {{
      display: flex;
      align-items: center;
      gap: 10px;
      min-width: 0;
    }}

    .back-btn {{
      width: 34px;
      height: 34px;
      border-radius: 999px;
      border: 1px solid var(--border-strong);
      background: var(--surface);
      color: var(--text);
      font-size: 16px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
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
      display: inline-flex;
      align-items: center;
      justify-content: center;
      font-size: 12px;
      font-weight: 600;
      overflow: hidden;
      flex-shrink: 0;
    }}

    .avatar img {{
      width: 100%;
      height: 100%;
      object-fit: cover;
    }}

    .user-chip span {{
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }}

    .container {{
      max-width: 780px;
      margin: 0 auto;
      padding: 14px 14px 24px;
    }}

    .view {{
      display: none;
      animation: fadeIn 0.18s ease;
    }}

    .view.active {{
      display: block;
    }}

    @keyframes fadeIn {{
      from {{ opacity: 0; transform: translateY(4px); }}
      to {{ opacity: 1; transform: translateY(0); }}
    }}

    /* Сетка карточек альбомов */
    .grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 12px;
    }}

    @media (min-width: 640px) {{
      .grid {{
        grid-template-columns: repeat(3, minmax(0, 1fr));
      }}
    }}

    .card {{
      position: relative;
      border-radius: var(--radius);
      background: var(--surface);
      border: 1px solid var(--border);
      overflow: hidden;
      cursor: pointer;
      transition: transform 0.15s ease, border-color 0.15s ease;
    }}

    .card:active {{
      transform: scale(0.985);
    }}

    .card-cover {{
      position: relative;
      aspect-ratio: 4 / 5;
      background: #101014;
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
      border: 1px solid rgba(255, 255, 255, 0.25);
      background: rgba(15, 15, 18, 0.82);
      color: #fff;
      font-size: 16px;
      line-height: 1;
      display: flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
    }}

    .card-body {{
      padding: 10px 11px 11px;
    }}

    .card-title {{
      margin: 0;
      font-size: 13.5px;
      font-weight: 600;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }}

    .card-sub {{
      margin-top: 4px;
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

    /* Страница отдельного альбома */
    .album-stage {{
      position: relative;
      background: #050506;
      border: 1px solid var(--border);
      border-radius: var(--radius);
      overflow: hidden;
      display: flex;
      align-items: center;
      justify-content: center;
      min-height: 280px;
      max-height: 62dvh;
      touch-action: pan-y;
    }}

    .album-stage img {{
      max-width: 100%;
      max-height: 62dvh;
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
      border: 1px solid var(--border-strong);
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
      border: 1px solid var(--border-strong);
      background: rgba(20, 20, 24, 0.75);
      color: #fff;
      font-size: 18px;
      cursor: pointer;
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

    .thumb-wrap {{
      position: relative;
      flex: 0 0 auto;
    }}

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

    .thumb-btn.active {{
      opacity: 1;
      border-color: var(--accent);
    }}

    .thumb-btn img {{
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
    }}

    .thumb-del-x {{
      position: absolute;
      top: -5px;
      right: -5px;
      width: 20px;
      height: 20px;
      border-radius: 999px;
      border: 1px solid rgba(255, 255, 255, 0.3);
      background: #1b1b20;
      color: #fff;
      font-size: 13px;
      line-height: 1;
      display: flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
    }}

    .album-info {{
      margin-top: 12px;
      padding: 14px;
      border-radius: var(--radius);
      background: var(--surface);
      border: 1px solid var(--border);
    }}

    .album-info-head {{
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 10px;
    }}

    .album-name {{
      margin: 0;
      font-size: 18px;
      font-weight: 600;
    }}

    .album-desc {{
      margin: 8px 0 0;
      font-size: 14px;
      color: #d0d1d8;
      line-height: 1.45;
      white-space: pre-wrap;
    }}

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
      color: #0b0b0d;
      border-color: var(--accent);
    }}

    .btn.danger {{
      border-color: rgba(255, 77, 79, 0.45);
      color: #ff7875;
    }}

    /* Реакции */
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
      transition: transform 0.12s ease, border-color 0.15s ease;
    }}

    .react-pill.active {{
      border-color: var(--accent);
      background: rgba(255, 255, 255, 0.14);
    }}

    /* Комментарии */
    .comments-box {{
      margin-top: 12px;
      padding: 14px;
      border-radius: var(--radius);
      background: var(--surface);
      border: 1px solid var(--border);
    }}

    .comments-title {{
      margin: 0 0 10px;
      font-size: 15px;
      font-weight: 600;
    }}

    .comment-form {{
      display: flex;
      flex-direction: column;
      gap: 8px;
      margin-bottom: 12px;
    }}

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

    .comment-input-row {{
      display: flex;
      gap: 8px;
    }}

    .input, .textarea {{
      width: 100%;
      border-radius: 12px;
      border: 1px solid var(--border-strong);
      background: #0f0f13;
      color: var(--text);
      padding: 10px 12px;
      font-size: 14px;
      font-family: inherit;
      outline: none;
    }}

    .textarea {{
      min-height: 76px;
      resize: vertical;
    }}

    .comment-item {{
      display: flex;
      gap: 10px;
      padding: 10px 0;
      border-top: 1px solid var(--border);
    }}

    .comment-body {{
      flex: 1;
      min-width: 0;
    }}

    .comment-meta {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      font-size: 12.5px;
    }}

    .comment-author {{
      font-weight: 600;
      color: var(--text);
    }}

    .comment-reply-quote {{
      margin-top: 3px;
      font-size: 11.5px;
      color: var(--muted);
    }}

    .comment-text {{
      margin-top: 4px;
      font-size: 13.5px;
      line-height: 1.4;
      word-break: break-word;
    }}

    .comment-actions {{
      margin-top: 5px;
      display: flex;
      gap: 12px;
      font-size: 11.5px;
      color: var(--muted);
    }}

    .link-btn {{
      background: none;
      border: none;
      color: var(--muted);
      padding: 0;
      font-size: 12px;
      cursor: pointer;
    }}

    /* Форма загрузки и редактирования */
    .panel {{
      padding: 14px;
      border-radius: var(--radius);
      background: var(--surface);
      border: 1px solid var(--border);
      display: flex;
      flex-direction: column;
      gap: 12px;
    }}

    .field-label {{
      font-size: 12.5px;
      color: var(--muted);
      margin-bottom: 5px;
      display: block;
    }}

    .upload-drop {{
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 6px;
      padding: 22px 14px;
      border-radius: 14px;
      border: 1.5px dashed var(--border-strong);
      background: #101014;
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
      background: #101014;
    }}

    .upload-item img {{
      width: 100%;
      aspect-ratio: 1 / 1;
      object-fit: cover;
      display: block;
    }}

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
      cursor: pointer;
    }}

    .mini-btn.active {{
      background: var(--accent);
      color: #0b0b0d;
      border-color: var(--accent);
    }}

    /* Нижняя навигация Mini App */
    .tabbar {{
      position: fixed;
      left: 0;
      right: 0;
      bottom: 0;
      z-index: 40;
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      padding: 6px 8px calc(8px + env(safe-area-inset-bottom));
      background: rgba(14, 14, 18, 0.94);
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
      gap: 3px;
      font-size: 11px;
      padding: 4px 0;
      cursor: pointer;
    }}

    .tab-btn.active {{
      color: var(--text);
      font-weight: 600;
    }}

    .tab-icon {{
      font-size: 18px;
      line-height: 1.1;
    }}

    /* Модальные окна (подтверждение удаления, редактирование, полноэкран) */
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

    .lightbox {{
      position: fixed;
      inset: 0;
      z-index: 120;
      background: #000;
      display: none;
      align-items: center;
      justify-content: center;
    }}

    .lightbox.open {{ display: flex; }}
    .lightbox img {{ max-width: 100%; max-height: 100%; object-fit: contain; }}

    .toast {{
      position: fixed;
      bottom: 84px;
      left: 50%;
      transform: translateX(-50%) translateY(10px);
      background: var(--accent);
      color: #0b0b0d;
      padding: 8px 16px;
      border-radius: 999px;
      font-size: 13px;
      font-weight: 500;
      opacity: 0;
      pointer-events: none;
      transition: opacity 0.2s ease, transform 0.2s ease;
      z-index: 150;
    }}

    .toast.show {{
      opacity: 1;
      transform: translateX(-50%) translateY(0);
    }}

    .empty {{
      text-align: center;
      padding: 40px 16px;
      color: var(--muted);
    }}
  </style>
</head>
<body>
  <header class="header">
    <div class="header-left">
      <button id="headerBackBtn" class="back-btn" style="display:none;" aria-label="Назад">&#8592;</button>
      <h1 id="headerTitle" class="header-title">Галерея</h1>
    </div>
    <div id="userChip" class="user-chip">
      <div id="userAvatar" class="avatar">?</div>
      <span id="userName">Вход…</span>
    </div>
  </header>

  <main class="container">
    <!-- 1. Общая галерея -->
    <section id="viewFeed" class="view active">
      <div id="feedGrid" class="grid"></div>
      <div id="feedEmpty" class="empty" style="display:none;">Пока нет публикаций. Загрузите первый альбом!</div>
    </section>

    <!-- 2. Мои публикации -->
    <section id="viewMine" class="view">
      <div id="mineGrid" class="grid"></div>
      <div id="mineEmpty" class="empty" style="display:none;">У вас пока нет альбомов. Нажмите «Загрузить» внизу.</div>
    </section>

    <!-- 3. Загрузка нового альбома -->
    <section id="viewUpload" class="view">
      <div class="panel">
        <label class="upload-drop">
          <input id="fileInput" type="file" accept="image/jpeg,image/png,image/webp,image/gif" multiple hidden />
          <strong style="font-size:15px;">+ Выбрать фото из галереи</strong>
          <span style="font-size:12.5px;color:var(--muted);">1 фото или альбом до 10 снимков в оригинальном качестве</span>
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
          <label class="field-label">Отдельная обложка (необязательно — иначе выберите ниже из фото)</label>
          <input id="coverFileInput" type="file" accept="image/jpeg,image/png,image/webp" class="input" />
        </div>

        <div id="uploadPreviewList" class="upload-list"></div>

        <div class="actions-row">
          <button id="publishBtn" class="btn primary" type="button">Опубликовать альбом</button>
          <button id="cancelUploadBtn" class="btn" type="button">Отменить</button>
        </div>
      </div>
    </section>

    <!-- 4. Страница отдельного альбома -->
    <section id="viewAlbum" class="view">
      <div id="albumStage" class="album-stage">
        <span id="stageCounter" class="stage-counter">1 из 1</span>
        <button id="stagePrev" class="stage-nav stage-prev">&#8592;</button>
        <img id="stageImg" alt="Фотография альбома" />
        <button id="stageNext" class="stage-nav stage-next">&#8594;</button>
      </div>

      <div id="albumThumbs" class="thumbs-row"></div>

      <div class="album-info">
        <div class="album-info-head">
          <h2 id="albumTitle" class="album-name"></h2>
          <button id="albumDeleteX" class="card-delete-x" style="position:static;display:none;" title="Удалить альбом">&times;</button>
        </div>
        <p id="albumDesc" class="album-desc" style="display:none;"></p>
        <div class="album-author-row">
          <span id="albumAuthor"></span>
          <span id="albumDate"></span>
        </div>

        <div id="reactionsBar" class="reactions-bar"></div>

        <div class="actions-row">
          <a id="openOriginalBtn" class="btn primary" target="_blank" rel="noopener">Оригинал</a>
          <button id="shareAlbumBtn" class="btn" type="button">Поделиться</button>
          <button id="editAlbumBtn" class="btn" type="button" style="display:none;">Редактировать</button>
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

    <!-- 5. Профиль пользователя -->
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
        <div id="profileStats" style="font-size:14px;color:#d0d1d8;"></div>
        <button id="goMineFromProfile" class="btn primary" type="button">Перейти к моим публикациям</button>
      </div>
    </section>
  </main>

  <nav class="tabbar">
    <button class="tab-btn active" data-tab="feed">
      <span class="tab-icon">🖼</span><span>Галерея</span>
    </button>
    <button class="tab-btn" data-tab="upload">
      <span class="tab-icon">➕</span><span>Загрузить</span>
    </button>
    <button class="tab-btn" data-tab="mine">
      <span class="tab-icon">📁</span><span>Мои</span>
    </button>
    <button class="tab-btn" data-tab="profile">
      <span class="tab-icon">👤</span><span>Профиль</span>
    </button>
  </nav>

  <!-- Модальное окно подтверждения удаления -->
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

  <!-- Модальное окно редактирования альбома -->
  <div id="editModal" class="modal-backdrop">
    <div class="modal-card">
      <h3 style="margin:0;font-size:17px;">Редактировать альбом</h3>
      <div>
        <label class="field-label" for="editTitleInput">Название</label>
        <input id="editTitleInput" class="input" type="text" maxlength="120" />
      </div>
      <div>
        <label class="field-label" for="editDescInput">Описание</label>
        <textarea id="editDescInput" class="textarea" maxlength="900"></textarea>
      </div>
      <div class="actions-row" style="justify-content:flex-end;margin-top:4px;">
        <button id="editCancelBtn" class="btn" type="button">Отмена</button>
        <button id="editSaveBtn" class="btn primary" type="button">Сохранить</button>
      </div>
    </div>
  </div>

  <!-- Полноэкранный просмотр -->
  <div id="lightbox" class="lightbox">
    <button id="lightboxClose" class="card-delete-x" style="top:16px;right:16px;width:38px;height:38px;font-size:20px;">&times;</button>
    <img id="lightboxImg" alt="Полноэкранный просмотр" />
  </div>

  <div id="toast" class="toast"></div>

  <script>
    (function () {{
      const INITIAL_CODE = "{safe_code}";
      const tg = window.Telegram && window.Telegram.WebApp ? window.Telegram.WebApp : null;
      if (tg) {{
        try {{ tg.ready(); tg.expand(); }} catch (_) {{}}
      }}

      const state = {{
        initData: tg ? (tg.initData || "") : "",
        user: null,
        feed: [],
        mine: [],
        currentAlbum: null,
        currentPhotoIdx: 0,
        previousTab: "feed",
        uploadFiles: [],
        coverIndex: 0,
        replyToId: "",
        confirmAction: null,
      }};

      const $ = (id) => document.getElementById(id);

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
          emptyEl.style.display = "block";
          return;
        }}
        emptyEl.style.display = "none";

        items.forEach((item) => {{
          const card = document.createElement("article");
          card.className = "card";
          card.innerHTML = `
            <div class="card-cover">
              <img src="${{item.cover_url}}" loading="lazy" alt="" />
              ${{item.count > 1 ? `<span class="badge-count">${{item.count}} фото</span>` : ""}}
            </div>
            <div class="card-body">
              <h3 class="card-title"></h3>
              <div class="card-sub">
                <span class="card-author"></span>
                <span>❤️ ${{item.total_reactions || 0}} · 💬 ${{item.comments_count || 0}}</span>
              </div>
            </div>
          `;
          card.querySelector(".card-title").textContent = item.title || (item.count > 1 ? "Альбом" : "Фотография");
          card.querySelector(".card-author").textContent = item.author_name || "Автор";

          if (allowDelete && state.user && item.owner_id === state.user.id) {{
            const delBtn = document.createElement("button");
            delBtn.className = "card-delete-x";
            delBtn.type = "button";
            delBtn.innerHTML = "&times;";
            delBtn.title = "Удалить публикацию";
            delBtn.addEventListener("click", (e) => {{
              e.stopPropagation();
              askConfirm(
                "Удалить публикацию?",
                "Все фотографии этого альбома будут удалены из хранилища.",
                async () => {{
                  await apiFetch(`/api/albums/${{encodeURIComponent(item.code)}}`, {{ method: "DELETE" }});
                  showToast("Публикация удалена");
                  await refreshLists();
                }}
              );
            }});
            card.querySelector(".card-cover").appendChild(delBtn);
          }}

          card.addEventListener("click", () => openAlbum(item.code));
          container.appendChild(card);
        }});
      }}

      async function loadAuthAndFeed() {{
        try {{
          if (state.initData) {{
            const me = await apiFetch("/api/me");
            state.user = me.user;
            $("userName").textContent = state.user.display_name;
            setAvatar($("userAvatar"), state.user.display_name, state.user.photo_url);
            $("profileName").textContent = state.user.display_name;
            $("profileUsername").textContent = state.user.username ? `@${{state.user.username}}` : "Без username";
            $("profileId").textContent = `Telegram ID: ${{state.user.id}}`;
            setAvatar($("profileAvatar"), state.user.display_name, state.user.photo_url);
          }} else {{
            $("userName").textContent = "Гость";
          }}
        }} catch (err) {{
          $("userName").textContent = "Гость";
          showToast(err.message);
        }}
        await refreshLists();
      }}

      async function refreshLists() {{
        const data = await apiFetch("/api/feed");
        state.feed = data.items || [];
        renderCards($("feedGrid"), $("feedEmpty"), state.feed, false);
        if (state.user) {{
          state.mine = state.feed.filter((x) => x.owner_id === state.user.id);
          $("profileStats").textContent = `Опубликовано альбомов: ${{state.mine.length}}`;
        }} else {{
          state.mine = [];
          $("profileStats").textContent = "Откройте приложение внутри Telegram для управления публикациями.";
        }}
        renderCards($("mineGrid"), $("mineEmpty"), state.mine, true);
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
        const photos = album.photos;
        if (state.currentPhotoIdx >= photos.length) state.currentPhotoIdx = photos.length - 1;
        const cur = photos[state.currentPhotoIdx];

        $("stageCounter").textContent = `${{state.currentPhotoIdx + 1}} из ${{photos.length}}`;
        $("stageImg").src = cur.url;
        $("lightboxImg").src = cur.url;
        $("openOriginalBtn").href = cur.original_url;
        $("stagePrev").style.display = photos.length > 1 ? "block" : "none";
        $("stageNext").style.display = photos.length > 1 ? "block" : "none";

        $("albumTitle").textContent = album.title || (photos.length > 1 ? "Альбом" : "Фотография");
        if (album.description) {{
          $("albumDesc").style.display = "block";
          $("albumDesc").textContent = album.description;
        }} else {{
          $("albumDesc").style.display = "none";
        }}
        $("albumAuthor").textContent = `Автор: ${{album.author_name || "Пользователь"}}`;
        $("albumDate").textContent = album.created_at ? album.created_at.slice(0, 10) : "";

        $("albumDeleteX").style.display = isOwner ? "inline-flex" : "none";
        $("editAlbumBtn").style.display = isOwner ? "inline-flex" : "none";

        // Миниатюры + удаление отдельной фотографии через крестик ×
        const thumbs = $("albumThumbs");
        thumbs.innerHTML = "";
        photos.forEach((p, idx) => {{
          const wrap = document.createElement("div");
          wrap.className = "thumb-wrap";

          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = `thumb-btn ${{idx === state.currentPhotoIdx ? "active" : ""}}`;
          btn.innerHTML = `<img src="${{p.url}}" alt="" />`;
          btn.addEventListener("click", () => {{
            state.currentPhotoIdx = idx;
            renderAlbumPage();
          }});
          wrap.appendChild(btn);

          if (isOwner) {{
            const x = document.createElement("button");
            x.type = "button";
            x.className = "thumb-del-x";
            x.innerHTML = "&times;";
            x.title = "Удалить это фото";
            x.addEventListener("click", (e) => {{
              e.stopPropagation();
              const msg = photos.length === 1
                ? "Это последнее фото — будет удалена вся публикация."
                : `Удалить фотографию #${{idx + 1}} из альбома?`;
              askConfirm("Удалить фотографию?", msg, async () => {{
                const res = await apiFetch(
                  `/api/albums/${{encodeURIComponent(album.code)}}/photos/${{idx}}`,
                  {{ method: "DELETE" }}
                );
                showToast("Фото удалено");
                await refreshLists();
                if (res.deleted_album) {{
                  switchView("mine", "Мои публикации");
                }} else {{
                  await openAlbum(album.code);
                }}
              }});
            }});
            wrap.appendChild(x);
          }}

          thumbs.appendChild(wrap);
        }});

        // Реакции
        const rBar = $("reactionsBar");
        rBar.innerHTML = "";
        const counts = album.reaction_counts || {{}};
        const myReact = album.my_reaction || "";
        ["❤️", "🔥", "👍", "😂", "😍"].forEach((emoji) => {{
          const pill = document.createElement("button");
          pill.type = "button";
          pill.className = `react-pill ${{myReact === emoji ? "active" : ""}}`;
          pill.textContent = `${{emoji}} ${{counts[emoji] || 0}}`;
          pill.addEventListener("click", async () => {{
            try {{
              const updated = await apiFetch(`/api/albums/${{encodeURIComponent(album.code)}}/react`, {{
                method: "POST",
                headers: {{ "Content-Type": "application/json" }},
                body: JSON.stringify({{ emoji }}),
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
        $("commentsHeading").textContent = `Комментарии (${{comments.length}})`;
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
            body.querySelector(".comment-text").textContent = c.text;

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
              delC.style.color = "#ff7875";
              delC.textContent = "Удалить";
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

            row.appendChild(av);
            row.appendChild(body);
            cList.appendChild(row);
          }});
        }}
      }}

      // Навигация и свайпы в альбоме
      $("stagePrev").addEventListener("click", () => {{
        if (state.currentPhotoIdx > 0) {{ state.currentPhotoIdx--; renderAlbumPage(); }}
      }});
      $("stageNext").addEventListener("click", () => {{
        if (state.currentAlbum && state.currentPhotoIdx < state.currentAlbum.photos.length - 1) {{
          state.currentPhotoIdx++;
          renderAlbumPage();
        }}
      }});
      $("stageImg").addEventListener("click", () => $("lightbox").classList.add("open"));
      $("lightboxClose").addEventListener("click", () => $("lightbox").classList.remove("open"));
      $("lightbox").addEventListener("click", (e) => {{
        if (e.target === $("lightbox")) $("lightbox").classList.remove("open");
      }});

      let touchX = 0;
      $("albumStage").addEventListener("touchstart", (e) => {{
        if (e.touches.length === 1) touchX = e.touches[0].clientX;
      }}, {{ passive: true }});
      $("albumStage").addEventListener("touchend", (e) => {{
        if (e.changedTouches.length !== 1 || !state.currentAlbum) return;
        const dx = e.changedTouches[0].clientX - touchX;
        if (dx < -40 && state.currentPhotoIdx < state.currentAlbum.photos.length - 1) {{
          state.currentPhotoIdx++; renderAlbumPage();
        }} else if (dx > 40 && state.currentPhotoIdx > 0) {{
          state.currentPhotoIdx--; renderAlbumPage();
        }}
      }}, {{ passive: true }});

      $("albumDeleteX").addEventListener("click", () => {{
        if (!state.currentAlbum) return;
        askConfirm("Удалить альбом?", "Альбом и все его фотографии будут удалены.", async () => {{
          await apiFetch(`/api/albums/${{encodeURIComponent(state.currentAlbum.code)}}`, {{ method: "DELETE" }});
          showToast("Альбом удалён");
          await refreshLists();
          switchView("mine", "Мои публикации");
        }});
      }});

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

      // Редактирование альбома
      $("editAlbumBtn").addEventListener("click", () => {{
        if (!state.currentAlbum) return;
        $("editTitleInput").value = state.currentAlbum.title || "";
        $("editDescInput").value = state.currentAlbum.description || "";
        $("editModal").classList.add("open");
      }});
      $("editCancelBtn").addEventListener("click", () => $("editModal").classList.remove("open"));
      $("editSaveBtn").addEventListener("click", async () => {{
        if (!state.currentAlbum) return;
        try {{
          const updated = await apiFetch(`/api/albums/${{encodeURIComponent(state.currentAlbum.code)}}`, {{
            method: "PATCH",
            headers: {{ "Content-Type": "application/json" }},
            body: JSON.stringify({{
              title: $("editTitleInput").value,
              description: $("editDescInput").value,
            }}),
          }});
          state.currentAlbum.title = updated.title;
          state.currentAlbum.description = updated.description;
          $("editModal").classList.remove("open");
          renderAlbumPage();
          await refreshLists();
          showToast("Сохранено");
        }} catch (err) {{
          showToast(err.message);
        }}
      }});

      // Комментарии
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

      // Загрузка фото (выбор, порядок, обложка, отмена, публикация)
      function renderUploadPreview() {{
        const list = $("uploadPreviewList");
        list.innerHTML = "";
        state.uploadFiles.forEach((entry, idx) => {{
          const card = document.createElement("div");
          card.className = "upload-item";
          card.innerHTML = `
            <img src="${{entry.url}}" alt="" />
            <button type="button" class="card-delete-x" title="Убрать">&times;</button>
            <div class="upload-item-bar">
              <div>
                <button type="button" class="mini-btn move-left">←</button>
                <button type="button" class="mini-btn move-right">→</button>
              </div>
              <button type="button" class="mini-btn cover-btn ${{idx === state.coverIndex ? "active" : ""}}">Обложка</button>
            </div>
          `;
          card.querySelector(".card-delete-x").addEventListener("click", () => {{
            URL.revokeObjectURL(entry.url);
            state.uploadFiles.splice(idx, 1);
            if (state.coverIndex >= state.uploadFiles.length) state.coverIndex = 0;
            renderUploadPreview();
          }});
          card.querySelector(".move-left").addEventListener("click", () => {{
            if (idx === 0) return;
            [state.uploadFiles[idx - 1], state.uploadFiles[idx]] = [state.uploadFiles[idx], state.uploadFiles[idx - 1]];
            if (state.coverIndex === idx) state.coverIndex = idx - 1;
            else if (state.coverIndex === idx - 1) state.coverIndex = idx;
            renderUploadPreview();
          }});
          card.querySelector(".move-right").addEventListener("click", () => {{
            if (idx >= state.uploadFiles.length - 1) return;
            [state.uploadFiles[idx + 1], state.uploadFiles[idx]] = [state.uploadFiles[idx], state.uploadFiles[idx + 1]];
            if (state.coverIndex === idx) state.coverIndex = idx + 1;
            else if (state.coverIndex === idx + 1) state.coverIndex = idx;
            renderUploadPreview();
          }});
          card.querySelector(".cover-btn").addEventListener("click", () => {{
            state.coverIndex = idx;
            renderUploadPreview();
          }});
          list.appendChild(card);
        }});
      }}

      $("fileInput").addEventListener("change", (e) => {{
        const files = Array.from(e.target.files || []).slice(0, 10 - state.uploadFiles.length);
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
        $("uploadTitle").value = "";
        $("uploadDesc").value = "";
        $("coverFileInput").value = "";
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
        btn.textContent = "Публикация…";
        try {{
          const fd = new FormData();
          fd.append("title", $("uploadTitle").value.trim());
          fd.append("description", $("uploadDesc").value.trim());
          fd.append("cover_index", String(state.coverIndex));
          state.uploadFiles.forEach((entry) => fd.append("photos", entry.file, entry.file.name));
          const customCover = $("coverFileInput").files && $("coverFileInput").files[0];
          if (customCover) fd.append("cover", customCover, customCover.name);

          const res = await apiFetch("/api/upload", {{ method: "POST", body: fd }});
          resetUploadForm();
          showToast("Альбом опубликован!");
          await refreshLists();
          await openAlbum(res.album.code);
        }} catch (err) {{
          showToast(err.message);
        }} finally {{
          btn.disabled = false;
          btn.textContent = "Опубликовать альбом";
        }}
      }});

      // Модальное окно подтверждения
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

      // Переключение табов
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
      $("goMineFromProfile").addEventListener("click", () => switchView("mine", "Мои публикации"));
      $("headerBackBtn").addEventListener("click", () => {{
        const back = state.previousTab === "mine" ? "mine" : "feed";
        switchView(back, back === "mine" ? "Мои публикации" : "Галерея");
      }});

      async function boot() {{
        await loadAuthAndFeed();
        const urlParams = new URLSearchParams(window.location.search);
        const startParam = (tg && tg.initDataUnsafe && tg.initDataUnsafe.start_param)
          || urlParams.get("startapp")
          || INITIAL_CODE;
        if (startParam) {{
          try {{ await openAlbum(startParam); }} catch (_) {{}}
        }}
      }}

      boot();
    }})();
  </script>
</body>
</html>
"""
