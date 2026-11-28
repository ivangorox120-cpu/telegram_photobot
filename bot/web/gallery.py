"""Минималистичная тёмная веб-галерея в стиле Skrini (адаптация под Android, iPhone, ПК и Telegram).

Особенности:
- Тёмная OLED-тема (#0b0b0c), чистая типографика, минимум лишних элементов.
- Крупное отображение фото, свайпы на телефоне, стрелки клавиатуры на ПК.
- Кнопки «Назад» и «Вперёд», счётчик «3 из 10», лента миниатюр.
- Полноэкранный просмотр (тап по фото или кнопка) и открытие 100% оригинала.
- Нативная поддержка Telegram WebApp (кнопка «Открыть альбом» внутри Telegram)
  и обычных браузеров по внешней ссылке.
"""

from __future__ import annotations

import html


def render_album_page_html(code: str) -> str:
    """Возвращает self-contained HTML5-страницу галереи для указанного кода альбома."""
    safe_code = html.escape(code, quote=True)
    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=5.0, viewport-fit=cover" />
  <meta name="theme-color" content="#0b0b0c" />
  <title>Альбом — Photo Viewer</title>
  <script src="https://telegram.org/js/telegram-web-app.js"></script>
  <style>
    :root {{
      --bg: #0b0b0c;
      --surface: #141417;
      --surface-2: #1c1c21;
      --border: rgba(255, 255, 255, 0.10);
      --border-strong: rgba(255, 255, 255, 0.24);
      --text: #f4f4f6;
      --muted: #8f9099;
      --accent: #ffffff;
    }}

    * {{
      box-sizing: border-box;
      -webkit-tap-highlight-color: transparent;
    }}

    html, body {{
      margin: 0;
      padding: 0;
      height: 100%;
      background: var(--bg);
      color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, Helvetica, Arial, sans-serif;
      overscroll-behavior: none;
    }}

    body {{
      display: flex;
      flex-direction: column;
      min-height: 100dvh;
    }}

    .topbar {{
      position: sticky;
      top: 0;
      z-index: 20;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      padding: max(12px, env(safe-area-inset-top)) 16px 12px;
      background: rgba(11, 11, 12, 0.88);
      backdrop-filter: blur(12px);
      border-bottom: 1px solid var(--border);
    }}

    .brand-block {{
      min-width: 0;
      flex: 1;
    }}

    .album-title {{
      margin: 0;
      font-size: 16px;
      font-weight: 600;
      letter-spacing: -0.01em;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }}

    .album-meta {{
      margin-top: 2px;
      font-size: 12px;
      color: var(--muted);
    }}

    .counter-pill {{
      flex-shrink: 0;
      padding: 6px 12px;
      border-radius: 999px;
      border: 1px solid var(--border-strong);
      background: var(--surface);
      font-size: 13px;
      font-weight: 500;
      font-variant-numeric: tabular-nums;
      color: var(--text);
    }}

    .stage-wrap {{
      position: relative;
      flex: 1;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 12px;
      overflow: hidden;
      user-select: none;
      touch-action: pan-y;
    }}

    .stage-img {{
      max-width: 100%;
      max-height: calc(100dvh - 210px);
      width: auto;
      height: auto;
      object-fit: contain;
      border-radius: 10px;
      background: #111114;
      cursor: zoom-in;
      transition: opacity 0.16s ease;
    }}

    .stage-img.loading {{
      opacity: 0.35;
    }}

    .nav-btn {{
      position: absolute;
      top: 50%;
      transform: translateY(-50%);
      z-index: 10;
      width: 44px;
      height: 44px;
      border-radius: 999px;
      border: 1px solid var(--border-strong);
      background: rgba(20, 20, 23, 0.78);
      color: var(--text);
      font-size: 20px;
      display: flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      backdrop-filter: blur(8px);
      transition: background 0.15s ease, opacity 0.15s ease;
    }}

    .nav-btn:hover {{
      background: rgba(255, 255, 255, 0.14);
    }}

    .nav-btn:disabled {{
      opacity: 0.22;
      cursor: default;
    }}

    .nav-prev {{ left: 14px; }}
    .nav-next {{ right: 14px; }}

    .thumbs {{
      display: flex;
      gap: 8px;
      padding: 8px 16px 4px;
      overflow-x: auto;
      justify-content: safe center;
      scrollbar-width: none;
    }}

    .thumbs::-webkit-scrollbar {{
      display: none;
    }}

    .thumbs.hidden {{
      display: none;
    }}

    .thumb {{
      flex: 0 0 auto;
      width: 56px;
      height: 56px;
      border-radius: 8px;
      overflow: hidden;
      border: 2px solid transparent;
      background: var(--surface);
      padding: 0;
      cursor: pointer;
      opacity: 0.55;
      transition: opacity 0.15s ease, border-color 0.15s ease, transform 0.15s ease;
    }}

    .thumb.active {{
      opacity: 1;
      border-color: var(--accent);
      transform: translateY(-1px);
    }}

    .thumb img {{
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
    }}

    .bottombar {{
      display: flex;
      align-items: center;
      justify-content: center;
      flex-wrap: wrap;
      gap: 8px;
      padding: 10px 16px max(14px, env(safe-area-inset-bottom));
      border-top: 1px solid var(--border);
      background: rgba(11, 11, 12, 0.94);
    }}

    .pill-btn {{
      appearance: none;
      border: 1px solid var(--border-strong);
      background: transparent;
      color: var(--text);
      border-radius: 999px;
      padding: 9px 16px;
      font-size: 13px;
      font-weight: 500;
      cursor: pointer;
      text-decoration: none;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      transition: background 0.15s ease, border-color 0.15s ease;
    }}

    .pill-btn:hover {{
      background: rgba(255, 255, 255, 0.08);
      border-color: rgba(255, 255, 255, 0.45);
    }}

    .pill-btn:disabled {{
      opacity: 0.3;
      cursor: default;
    }}

    .pill-btn.primary {{
      background: var(--text);
      color: #0b0b0c;
      border-color: var(--text);
    }}

    .lightbox {{
      position: fixed;
      inset: 0;
      z-index: 100;
      background: #000000;
      display: none;
      align-items: center;
      justify-content: center;
      padding: 12px;
      touch-action: pinch-zoom;
    }}

    .lightbox.open {{
      display: flex;
    }}

    .lightbox img {{
      max-width: 100%;
      max-height: 100%;
      object-fit: contain;
    }}

    .lightbox-close {{
      position: fixed;
      top: max(14px, env(safe-area-inset-top));
      right: 16px;
      z-index: 110;
      width: 40px;
      height: 40px;
      border-radius: 999px;
      border: 1px solid rgba(255, 255, 255, 0.3);
      background: rgba(15, 15, 18, 0.78);
      color: #fff;
      font-size: 20px;
      cursor: pointer;
    }}

    .state-box {{
      flex: 1;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      text-align: center;
      padding: 32px 20px;
      color: var(--muted);
      gap: 10px;
    }}

    .state-box h2 {{
      margin: 0;
      font-size: 18px;
      color: var(--text);
      font-weight: 600;
    }}

    .toast {{
      position: fixed;
      bottom: 84px;
      left: 50%;
      transform: translateX(-50%) translateY(12px);
      background: #f4f4f6;
      color: #0b0b0c;
      padding: 8px 16px;
      border-radius: 999px;
      font-size: 13px;
      font-weight: 500;
      opacity: 0;
      pointer-events: none;
      transition: opacity 0.2s ease, transform 0.2s ease;
      z-index: 120;
    }}

    .toast.show {{
      opacity: 1;
      transform: translateX(-50%) translateY(0);
    }}

    @media (max-width: 640px) {{
      .nav-btn {{
        width: 38px;
        height: 38px;
        font-size: 18px;
      }}
      .nav-prev {{ left: 8px; }}
      .nav-next {{ right: 8px; }}
      .stage-img {{
        max-height: calc(100dvh - 220px);
        border-radius: 8px;
      }}
      .pill-btn {{
        padding: 8px 13px;
        font-size: 12.5px;
      }}
    }}
  </style>
</head>
<body>
  <header class="topbar">
    <div class="brand-block">
      <h1 id="albumTitle" class="album-title">Загрузка альбома…</h1>
      <div id="albumMeta" class="album-meta"></div>
    </div>
    <div id="counterPill" class="counter-pill">—</div>
  </header>

  <main id="viewerMain" class="stage-wrap" style="display:none;">
    <button id="btnPrev" class="nav-btn nav-prev" aria-label="Назад">&#8592;</button>
    <img id="stageImg" class="stage-img" alt="Фотография альбома" />
    <button id="btnNext" class="nav-btn nav-next" aria-label="Вперёд">&#8594;</button>
  </main>

  <div id="stateBox" class="state-box">
    <h2>Загружаем фотографии…</h2>
    <div>Получаем альбом из Telegram</div>
  </div>

  <div id="thumbs" class="thumbs hidden" aria-label="Миниатюры"></div>

  <footer id="bottomBar" class="bottombar" style="display:none;">
    <button id="btnPrevBottom" class="pill-btn">← Назад</button>
    <button id="btnNextBottom" class="pill-btn">Вперёд →</button>
    <button id="btnFullscreen" class="pill-btn">⛶ На весь экран</button>
    <a id="btnOriginal" class="pill-btn primary" target="_blank" rel="noopener">Оригинал</a>
    <button id="btnCopy" class="pill-btn">Ссылка</button>
  </footer>

  <div id="lightbox" class="lightbox" role="dialog" aria-modal="true">
    <button id="lightboxClose" class="lightbox-close" aria-label="Закрыть">&times;</button>
    <img id="lightboxImg" alt="Полноэкранный просмотр" />
  </div>

  <div id="toast" class="toast">Ссылка скопирована</div>

  <script>
    (function () {{
      if (window.Telegram && window.Telegram.WebApp) {{
        const tg = window.Telegram.WebApp;
        let galFsUnsupported = false;
        if (typeof tg.onEvent === "function") {{
          try {{
            tg.onEvent("fullscreenChanged", () => {{
              console.info("[FrankPhoto Gallery] fullscreenChanged:", {{ isFullscreen: Boolean(tg.isFullscreen) }});
            }});
            tg.onEvent("fullscreenFailed", (ev) => {{
              const errCode = ev && ev.error ? String(ev.error) : "UNKNOWN";
              if (errCode === "UNSUPPORTED") galFsUnsupported = true;
              console.warn("[FrankPhoto Gallery] fullscreenFailed:", errCode);
            }});
          }} catch (_) {{}}
        }}
        try {{
          tg.ready();
          if (typeof tg.expand === "function") tg.expand();
          if (typeof tg.requestFullscreen === "function" && !tg.isFullscreen && !galFsUnsupported) {{
            tg.requestFullscreen();
          }} else if (typeof tg.requestFullscreen !== "function") {{
            console.warn("[FrankPhoto Gallery] requestFullscreen не поддерживается SDK; используется expand().");
          }}
        }} catch (err) {{
          console.warn("[FrankPhoto Gallery] Fullscreen init error:", err);
        }}
      }}

      const ALBUM_CODE = "{safe_code}";
      let photos = [];
      let currentIndex = 0;

      const albumTitle = document.getElementById("albumTitle");
      const albumMeta = document.getElementById("albumMeta");
      const counterPill = document.getElementById("counterPill");
      const viewerMain = document.getElementById("viewerMain");
      const stateBox = document.getElementById("stateBox");
      const stageImg = document.getElementById("stageImg");
      const thumbs = document.getElementById("thumbs");
      const bottomBar = document.getElementById("bottomBar");
      const btnPrev = document.getElementById("btnPrev");
      const btnNext = document.getElementById("btnNext");
      const btnPrevBottom = document.getElementById("btnPrevBottom");
      const btnNextBottom = document.getElementById("btnNextBottom");
      const btnFullscreen = document.getElementById("btnFullscreen");
      const btnOriginal = document.getElementById("btnOriginal");
      const btnCopy = document.getElementById("btnCopy");
      const lightbox = document.getElementById("lightbox");
      const lightboxImg = document.getElementById("lightboxImg");
      const lightboxClose = document.getElementById("lightboxClose");
      const toast = document.getElementById("toast");

      function showToast(text) {{
        toast.textContent = text;
        toast.classList.add("show");
        setTimeout(() => toast.classList.remove("show"), 1800);
      }}

      function preload(index) {{
        if (index >= 0 && index < photos.length) {{
          const img = new Image();
          img.src = photos[index].url;
        }}
      }}

      function renderCurrent() {{
        if (!photos.length) return;
        const item = photos[currentIndex];
        counterPill.textContent = `${{currentIndex + 1}} из ${{photos.length}}`;

        stageImg.classList.add("loading");
        stageImg.onload = () => stageImg.classList.remove("loading");
        stageImg.onerror = () => stageImg.classList.remove("loading");
        stageImg.src = item.url;
        lightboxImg.src = item.url;

        btnOriginal.href = item.original_url;

        const isSingle = photos.length <= 1;
        btnPrev.style.display = isSingle ? "none" : "flex";
        btnNext.style.display = isSingle ? "none" : "flex";
        btnPrevBottom.style.display = isSingle ? "none" : "inline-flex";
        btnNextBottom.style.display = isSingle ? "none" : "inline-flex";

        btnPrev.disabled = currentIndex === 0;
        btnPrevBottom.disabled = currentIndex === 0;
        btnNext.disabled = currentIndex === photos.length - 1;
        btnNextBottom.disabled = currentIndex === photos.length - 1;

        document.querySelectorAll(".thumb").forEach((el, idx) => {{
          el.classList.toggle("active", idx === currentIndex);
          if (idx === currentIndex) {{
            el.scrollIntoView({{ behavior: "smooth", inline: "center", block: "nearest" }});
          }}
        }});

        preload(currentIndex + 1);
        preload(currentIndex - 1);
      }}

      function goTo(idx) {{
        if (idx < 0 || idx >= photos.length) return;
        currentIndex = idx;
        renderCurrent();
      }}

      function openLightbox() {{
        if (!photos.length) return;
        lightbox.classList.add("open");
      }}

      function closeLightbox() {{
        lightbox.classList.remove("open");
      }}

      btnPrev.addEventListener("click", () => goTo(currentIndex - 1));
      btnNext.addEventListener("click", () => goTo(currentIndex + 1));
      btnPrevBottom.addEventListener("click", () => goTo(currentIndex - 1));
      btnNextBottom.addEventListener("click", () => goTo(currentIndex + 1));
      stageImg.addEventListener("click", openLightbox);
      btnFullscreen.addEventListener("click", openLightbox);
      lightboxClose.addEventListener("click", closeLightbox);
      lightbox.addEventListener("click", (e) => {{
        if (e.target === lightbox || e.target === lightboxImg) closeLightbox();
      }});

      btnCopy.addEventListener("click", async () => {{
        try {{
          await navigator.clipboard.writeText(window.location.href);
          showToast("Ссылка скопирована");
        }} catch (_) {{
          showToast("Скопируйте адрес из браузера");
        }}
      }});

      document.addEventListener("keydown", (e) => {{
        if (e.key === "ArrowLeft") goTo(currentIndex - 1);
        else if (e.key === "ArrowRight") goTo(currentIndex + 1);
        else if (e.key === "Escape") closeLightbox();
        else if (e.key.toLowerCase() === "f") {{
          lightbox.classList.contains("open") ? closeLightbox() : openLightbox();
        }}
      }});

      function attachSwipe(target) {{
        let startX = 0;
        let startY = 0;
        target.addEventListener("touchstart", (e) => {{
          if (e.touches.length !== 1) return;
          startX = e.touches[0].clientX;
          startY = e.touches[0].clientY;
        }}, {{ passive: true }});

        target.addEventListener("touchend", (e) => {{
          if (e.changedTouches.length !== 1) return;
          const dx = e.changedTouches[0].clientX - startX;
          const dy = e.changedTouches[0].clientY - startY;
          if (Math.abs(dx) > 42 && Math.abs(dx) > Math.abs(dy) * 1.2) {{
            if (dx < 0) goTo(currentIndex + 1);
            else goTo(currentIndex - 1);
          }}
        }}, {{ passive: true }});
      }}

      attachSwipe(viewerMain);
      attachSwipe(lightbox);

      async function loadAlbum() {{
        try {{
          const res = await fetch(`/api/album/${{encodeURIComponent(ALBUM_CODE)}}`);
          if (!res.ok) {{
            throw new Error(res.status === 404 ? "Альбом не найден или был удалён автором." : "Ошибка загрузки альбома.");
          }}
          const data = await res.json();
          photos = Array.isArray(data.photos) ? data.photos : [];
          if (!photos.length) {{
            throw new Error("В этом альбоме нет доступных фотографий.");
          }}

          albumTitle.textContent = data.caption || (photos.length > 1 ? "Альбом" : "Фотография");
          document.title = `${{albumTitle.textContent}} (${{photos.length}})`;
          const dateText = data.created_at ? data.created_at.slice(0, 10) : "";
          albumMeta.textContent = dateText ? `${{photos.length}} фото · ${{dateText}}` : `${{photos.length}} фото`;

          if (photos.length > 1) {{
            thumbs.innerHTML = "";
            photos.forEach((p, idx) => {{
              const btn = document.createElement("button");
              btn.className = "thumb";
              btn.type = "button";
              btn.setAttribute("aria-label", `Фото ${{idx + 1}}`);
              const img = document.createElement("img");
              img.src = p.url;
              img.loading = "lazy";
              img.alt = `Фото ${{idx + 1}}`;
              btn.appendChild(img);
              btn.addEventListener("click", () => goTo(idx));
              thumbs.appendChild(btn);
            }});
            thumbs.classList.remove("hidden");
          }}

          stateBox.style.display = "none";
          viewerMain.style.display = "flex";
          bottomBar.style.display = "flex";
          renderCurrent();
        }} catch (err) {{
          albumTitle.textContent = "Недоступно";
          counterPill.textContent = "—";
          stateBox.innerHTML = `<h2>Альбом не найден</h2><div>${{err.message || "Ссылка недействительна или устарела."}}</div>`;
        }}
      }}

      loadAlbum();
    }})();
  </script>
</body>
</html>
"""
