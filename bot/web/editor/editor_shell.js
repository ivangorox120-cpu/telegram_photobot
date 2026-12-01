/* FrankPhoto Studio Pro v72 — единая оболочка фото- и видеоредактора */
(function () {
  "use strict";

  let overlayEl = null;
  let activeInstance = null;
  let activeCtx = null;
  let exportAbortCtrl = null;
  let isDirty = false;
  let projectTitle = "Новый проект";
  let projectId = "";
  let projectSettings = {
    aspect: "orig",
    resolution: "orig",
    fps: 30,
    bgColor: "#000000",
  };
  let viewState = {
    fitMode: "contain", // contain | cover
    zoom: 1,
    panX: 0,
    panY: 0,
  };
  let visibilityHandler = null;

  function ensureOverlay() {
    if (overlayEl) return overlayEl;
    const el = document.createElement("div");
    el.id = "fpProEditorOverlay";
    el.className = "fpe-overlay";
    el.setAttribute("role", "dialog");
    el.setAttribute("aria-modal", "true");
    el.setAttribute("aria-label", "Редактор медиа");
    const ic = (n, s) => (window.FrankPhotoStudioCore ? window.FrankPhotoStudioCore.icon(n, s) : "");
    el.innerHTML = `
      <div class="fpe-topbar">
        <div class="fpe-topbar-left">
          <button id="fpeExitBtn" class="fpe-icon-btn" type="button" title="Назад" aria-label="Назад">${ic("arrow-left", 18)}</button>
          <button id="fpeUndoBtn" class="fpe-icon-btn" type="button" title="Отменить" aria-label="Отменить" disabled>${ic("undo", 17)}</button>
          <button id="fpeRedoBtn" class="fpe-icon-btn" type="button" title="Повторить" aria-label="Повторить" disabled>${ic("redo", 17)}</button>
        </div>
        <div class="fpe-topbar-center">
          <button id="fpeProjectTitleBtn" class="fpe-project-title-btn" type="button" title="Название и проекты">Проект</button>
          <div id="fpeProjectMeta" class="fpe-project-meta">Автосохранение</div>
        </div>
        <div class="fpe-topbar-right">
          <button id="fpeSettingsBtn" class="fpe-icon-btn" type="button" title="Настройки проекта" aria-label="Настройки проекта">${ic("settings", 17)}</button>
          <button id="fpePreviewToggleBtn" class="fpe-icon-btn" type="button" title="Предварительный просмотр" aria-label="Предпросмотр">${ic("eye", 17)}</button>
          <button id="fpeSaveBtn" class="fpe-export-btn" type="button">${ic("download", 15)}<span>Экспорт</span></button>
        </div>
      </div>

      <div id="fpeStage" class="fpe-stage">
        <button id="fpePreviewExitBtn" class="fpe-preview-exit-btn" type="button">${ic("x", 16)}<span>Выйти из просмотра</span></button>
        <div class="fpe-stage-controls">
          <div class="fpe-stage-pill-group">
            <button id="fpeFitToggleBtn" class="fpe-stage-pill" type="button" title="Вписать или заполнить кадр">Вписать</button>
            <button id="fpeZoomResetBtn" class="fpe-stage-pill" type="button" title="Сбросить масштаб">100%</button>
          </div>
          <div class="fpe-stage-pill-group">
            <button id="fpeCompareBtn" class="fpe-stage-pill" type="button" title="Удерживайте для сравнения с оригиналом">Оригинал</button>
          </div>
        </div>
        <div id="fpeCanvasWrap" class="fpe-canvas-wrap"></div>
      </div>

      <div id="fpeTimelineMount"></div>
      <div id="fpeDrawer" class="fpe-drawer is-hidden"></div>
      <div id="fpeDock" class="fpe-dock"></div>

      <div id="fpeModalBackdrop" class="fpe-modal-backdrop" role="dialog" aria-modal="true">
        <div id="fpeModalSheet" class="fpe-modal-sheet"></div>
      </div>
    `;
    document.body.appendChild(el);
    overlayEl = el;

    el.querySelector("#fpeExitBtn").addEventListener("click", requestExit);
    el.querySelector("#fpeUndoBtn").addEventListener("click", () => {
      if (activeInstance && typeof activeInstance.undo === "function") activeInstance.undo();
    });
    el.querySelector("#fpeRedoBtn").addEventListener("click", () => {
      if (activeInstance && typeof activeInstance.redo === "function") activeInstance.redo();
    });
    el.querySelector("#fpeProjectTitleBtn").addEventListener("click", openProjectsModal);
    el.querySelector("#fpeSettingsBtn").addEventListener("click", openProjectSettingsModal);
    el.querySelector("#fpePreviewToggleBtn").addEventListener("click", () => setCleanPreview(true));
    el.querySelector("#fpePreviewExitBtn").addEventListener("click", () => setCleanPreview(false));
    el.querySelector("#fpeSaveBtn").addEventListener("click", openExportModal);

    el.querySelector("#fpeFitToggleBtn").addEventListener("click", () => {
      viewState.fitMode = viewState.fitMode === "contain" ? "cover" : "contain";
      updateViewportUI();
      if (activeInstance && typeof activeInstance.setFitMode === "function") {
        activeInstance.setFitMode(viewState.fitMode);
      }
    });
    el.querySelector("#fpeZoomResetBtn").addEventListener("click", () => {
      viewState.zoom = 1;
      viewState.panX = 0;
      viewState.panY = 0;
      updateViewportUI();
      if (activeInstance && typeof activeInstance.setViewTransform === "function") {
        activeInstance.setViewTransform(viewState.zoom, viewState.panX, viewState.panY);
      }
    });

    const cmpBtn = el.querySelector("#fpeCompareBtn");
    const setCmp = (on) => {
      cmpBtn.classList.toggle("is-active", Boolean(on));
      if (activeInstance && typeof activeInstance.setCompareOriginal === "function") {
        activeInstance.setCompareOriginal(Boolean(on));
      }
    };
    cmpBtn.addEventListener("pointerdown", () => setCmp(true));
    cmpBtn.addEventListener("pointerup", () => setCmp(false));
    cmpBtn.addEventListener("pointerleave", () => setCmp(false));
    cmpBtn.addEventListener("pointercancel", () => setCmp(false));

    /* Жесты двумя пальцами (pinch-zoom + pan) в центральной области */
    bindStageGestures(el.querySelector("#fpeStage"));

    const backdrop = el.querySelector("#fpeModalBackdrop");
    backdrop.addEventListener("click", (ev) => {
      if (ev.target === backdrop && !exportAbortCtrl) closeModal();
    });

    return el;
  }

  function bindStageGestures(stageEl) {
    if (!stageEl) return;
    const pointers = new Map();
    let startDist = 0;
    let startZoom = 1;
    let startCenter = null;
    let startPan = { x: 0, y: 0 };

    stageEl.addEventListener("pointerdown", (e) => {
      if (e.target.closest(".fpe-stage-controls, .fpe-preview-exit-btn, .fpe-stage-item, .fpe-stage-pip")) return;
      pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
      if (pointers.size === 2) {
        const pts = Array.from(pointers.values());
        startDist = Math.hypot(pts[1].x - pts[0].x, pts[1].y - pts[0].y) || 1;
        startZoom = viewState.zoom;
        startCenter = { x: (pts[0].x + pts[1].x) / 2, y: (pts[0].y + pts[1].y) / 2 };
        startPan = { x: viewState.panX, y: viewState.panY };
      }
    });

    stageEl.addEventListener("pointermove", (e) => {
      if (!pointers.has(e.pointerId)) return;
      pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
      if (pointers.size === 2 && startCenter) {
        const pts = Array.from(pointers.values());
        const dist = Math.hypot(pts[1].x - pts[0].x, pts[1].y - pts[0].y) || 1;
        const center = { x: (pts[0].x + pts[1].x) / 2, y: (pts[0].y + pts[1].y) / 2 };
        viewState.zoom = Math.max(1, Math.min(4, startZoom * (dist / startDist)));
        viewState.panX = startPan.x + (center.x - startCenter.x);
        viewState.panY = startPan.y + (center.y - startCenter.y);
        updateViewportUI();
        if (activeInstance && typeof activeInstance.setViewTransform === "function") {
          activeInstance.setViewTransform(viewState.zoom, viewState.panX, viewState.panY);
        }
      }
    });

    const endPtr = (e) => {
      pointers.delete(e.pointerId);
      if (pointers.size < 2) startCenter = null;
    };
    stageEl.addEventListener("pointerup", endPtr);
    stageEl.addEventListener("pointercancel", endPtr);
  }

  function updateViewportUI() {
    if (!overlayEl) return;
    const fitBtn = overlayEl.querySelector("#fpeFitToggleBtn");
    const zoomBtn = overlayEl.querySelector("#fpeZoomResetBtn");
    if (fitBtn) {
      fitBtn.textContent = viewState.fitMode === "cover" ? "Заполнить" : "Вписать";
      fitBtn.classList.toggle("is-active", viewState.fitMode === "cover");
    }
    if (zoomBtn) {
      zoomBtn.textContent = `${Math.round(viewState.zoom * 100)}%`;
      zoomBtn.classList.toggle("is-active", viewState.zoom > 1.02);
    }
  }

  function updateTopbarInfo(metaText) {
    if (!overlayEl) return;
    const titleBtn = overlayEl.querySelector("#fpeProjectTitleBtn");
    const metaEl = overlayEl.querySelector("#fpeProjectMeta");
    if (titleBtn) titleBtn.textContent = projectTitle + (isDirty ? " •" : "");
    if (metaEl && typeof metaText === "string") metaEl.textContent = metaText;
  }

  function setDirty(dirty, metaText) {
    isDirty = Boolean(dirty);
    updateTopbarInfo(metaText);
  }

  function setCleanPreview(on) {
    if (!overlayEl) return;
    overlayEl.classList.toggle("is-preview-clean", Boolean(on));
  }

  function openModal(html) {
    if (!overlayEl) return null;
    const bd = overlayEl.querySelector("#fpeModalBackdrop");
    const sheet = overlayEl.querySelector("#fpeModalSheet");
    sheet.innerHTML = html;
    bd.classList.add("is-open");
    return sheet;
  }

  function closeModal() {
    if (!overlayEl) return;
    const bd = overlayEl.querySelector("#fpeModalBackdrop");
    const sheet = overlayEl.querySelector("#fpeModalSheet");
    bd.classList.remove("is-open");
    sheet.innerHTML = "";
  }

  function updateHistoryButtons(canUndo, canRedo) {
    if (!overlayEl) return;
    const u = overlayEl.querySelector("#fpeUndoBtn");
    const r = overlayEl.querySelector("#fpeRedoBtn");
    if (u) u.disabled = !canUndo;
    if (r) r.disabled = !canRedo;
  }

  async function saveCurrentProjectToStore(silent) {
    const core = window.FrankPhotoStudioCore;
    if (!core || !activeInstance || typeof activeInstance.serializeProject !== "function") return false;
    const data = activeInstance.serializeProject();
    const ok = await core.saveProject({
      id: projectId,
      title: projectTitle,
      mediaType: activeCtx ? activeCtx.mediaType : "photo",
      data: {
        settings: projectSettings,
        editor: data,
      },
    });
    if (ok) {
      setDirty(false, "Проект сохранён");
      if (!silent && activeCtx && activeCtx.showToast) {
        activeCtx.showToast("Проект сохранён");
      }
    }
    return ok;
  }

  function requestExit() {
    if (!isDirty) {
      closeEditor();
      return;
    }
    const sheet = openModal(`
      <div class="fpe-modal-title">Несохранённые изменения</div>
      <div class="fpe-modal-sub">Вы изменили проект «${escapeHtml(projectTitle)}». Что сделать перед выходом?</div>
      <div class="fpe-modal-actions">
        <button id="fpeExitSaveProj" class="fpe-btn-primary" type="button">Сохранить проект и выйти</button>
        <button id="fpeExitContinue" class="fpe-btn-secondary" type="button">Продолжить редактирование</button>
        <button id="fpeExitDiscard" class="fpe-btn-danger" type="button">Выйти без сохранения</button>
      </div>
    `);
    sheet.querySelector("#fpeExitSaveProj").addEventListener("click", async () => {
      await saveCurrentProjectToStore(false);
      closeModal();
      closeEditor();
    });
    sheet.querySelector("#fpeExitContinue").addEventListener("click", closeModal);
    sheet.querySelector("#fpeExitDiscard").addEventListener("click", () => {
      isDirty = false;
      closeModal();
      closeEditor();
    });
  }

  async function openProjectsModal() {
    const core = window.FrankPhotoStudioCore;
    const mediaType = activeCtx ? activeCtx.mediaType : "photo";
    const list = core ? await core.listProjects(mediaType) : [];
    const listHtml = list.length
      ? list.map((p) => {
          const dt = new Date(p.updatedAt || Date.now()).toLocaleString("ru-RU", {
            day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit",
          });
          return `
            <div class="fpe-layer-item ${p.id === projectId ? "is-active" : ""}">
              <div class="fpe-layer-name">${escapeHtml(p.title)} <span style="color:#939db5;font-weight:400;">(${dt})</span></div>
              <div class="fpe-layer-actions">
                <button type="button" data-load-id="${escapeHtml(p.id)}" title="Загрузить">Открыть</button>
                <button type="button" data-del-id="${escapeHtml(p.id)}" title="Удалить">✕</button>
              </div>
            </div>
          `;
        }).join("")
      : `<div class="fpe-hint">Сохранённых проектов пока нет.</div>`;

    const sheet = openModal(`
      <div class="fpe-modal-title">Проект и черновики</div>
      <div class="fpe-modal-field">
        <label class="fpe-modal-field-label">Название проекта</label>
        <input id="fpeProjTitleInput" class="fpe-input" style="width:100%;" value="${escapeHtml(projectTitle)}" maxlength="60" />
      </div>
      <div class="fpe-modal-actions is-row" style="margin-bottom:14px;">
        <button id="fpeProjSaveNow" class="fpe-btn-primary" type="button">Сохранить проект</button>
        <button id="fpeProjResetAll" class="fpe-btn-danger" type="button">Сбросить всё</button>
      </div>
      <div class="fpe-modal-field-label">Сохранённые проекты (${list.length})</div>
      <div class="fpe-card-list" style="margin-bottom:12px;">${listHtml}</div>
      <div class="fpe-modal-actions">
        <button id="fpeProjClose" class="fpe-btn-secondary" type="button">Закрыть</button>
      </div>
    `);

    const titleInput = sheet.querySelector("#fpeProjTitleInput");
    sheet.querySelector("#fpeProjSaveNow").addEventListener("click", async () => {
      projectTitle = (titleInput.value || "").trim() || "Без названия";
      updateTopbarInfo();
      await saveCurrentProjectToStore(false);
      closeModal();
    });
    sheet.querySelector("#fpeProjResetAll").addEventListener("click", () => {
      if (activeInstance && typeof activeInstance.resetAll === "function") {
        activeInstance.resetAll();
      }
      closeModal();
    });
    sheet.querySelector("#fpeProjClose").addEventListener("click", () => {
      const next = (titleInput.value || "").trim();
      if (next) {
        projectTitle = next;
        updateTopbarInfo();
      }
      closeModal();
    });
    sheet.querySelectorAll("[data-load-id]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const id = btn.getAttribute("data-load-id");
        const rec = core ? await core.loadProject(id) : null;
        if (rec && rec.data && activeInstance && typeof activeInstance.restoreProject === "function") {
          projectId = rec.id;
          projectTitle = rec.title || projectTitle;
          if (rec.data.settings) {
            projectSettings = Object.assign({}, projectSettings, rec.data.settings);
            if (typeof activeInstance.applyProjectSettings === "function") {
              activeInstance.applyProjectSettings(projectSettings);
            }
          }
          activeInstance.restoreProject(rec.data.editor);
          setDirty(false, "Проект восстановлен");
          if (activeCtx && activeCtx.showToast) activeCtx.showToast("Проект загружен");
        }
        closeModal();
      });
    });
    sheet.querySelectorAll("[data-del-id]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const id = btn.getAttribute("data-del-id");
        if (core) await core.deleteProject(id);
        openProjectsModal();
      });
    });
  }

  function openProjectSettingsModal() {
    const isVideo = activeCtx && activeCtx.mediaType === "video";
    const aspects = [
      { id: "orig", label: "Оригинал" },
      { id: "9:16", label: "9:16" },
      { id: "16:9", label: "16:9" },
      { id: "1:1", label: "1:1" },
      { id: "4:5", label: "4:5" },
      { id: "4:3", label: "4:3" },
    ];
    const sheet = openModal(`
      <div class="fpe-modal-title">Настройки проекта</div>
      <div class="fpe-modal-sub">Параметры холста и базового рендера. Оригинальный файл остаётся нетронутым до экспорта.</div>
      <div class="fpe-modal-field">
        <label class="fpe-modal-field-label">Соотношение сторон</label>
        <div class="fpe-row-wrap" id="fpeSetAspectRow">
          ${aspects.map((a) => `<button type="button" class="fpe-chip ${projectSettings.aspect === a.id ? "is-active" : ""}" data-aspect="${a.id}">${a.label}</button>`).join("")}
        </div>
      </div>
      ${isVideo ? `
        <div class="fpe-modal-field">
          <label class="fpe-modal-field-label">Частота кадров (FPS)</label>
          <div class="fpe-row-wrap" id="fpeSetFpsRow">
            ${[24, 30, 60].map((f) => `<button type="button" class="fpe-chip ${Number(projectSettings.fps) === f ? "is-active" : ""}" data-fps="${f}">${f} fps</button>`).join("")}
          </div>
        </div>
      ` : ""}
      <div class="fpe-modal-field">
        <label class="fpe-modal-field-label">Фон холста</label>
        <div class="fpe-row-wrap">
          <input id="fpeSetBgColor" type="color" class="fpe-input" style="max-width:74px;padding:2px;" value="${escapeHtml(projectSettings.bgColor || "#000000")}" />
          <button type="button" class="fpe-chip" data-bg="#000000">Чёрный</button>
          <button type="button" class="fpe-chip" data-bg="#11141c">Тёмный</button>
          <button type="button" class="fpe-chip" data-bg="#ffffff">Белый</button>
        </div>
      </div>
      <div class="fpe-modal-actions is-row">
        <button id="fpeSetClose" class="fpe-btn-primary" type="button">Готово</button>
      </div>
    `);

    const applyNow = () => {
      setDirty(true, "Изменены настройки");
      if (activeInstance && typeof activeInstance.applyProjectSettings === "function") {
        activeInstance.applyProjectSettings(projectSettings);
      }
    };
    sheet.querySelectorAll("[data-aspect]").forEach((b) => {
      b.addEventListener("click", () => {
        projectSettings.aspect = b.getAttribute("data-aspect");
        sheet.querySelectorAll("[data-aspect]").forEach((x) => x.classList.toggle("is-active", x === b));
        applyNow();
      });
    });
    sheet.querySelectorAll("[data-fps]").forEach((b) => {
      b.addEventListener("click", () => {
        projectSettings.fps = Number(b.getAttribute("data-fps")) || 30;
        sheet.querySelectorAll("[data-fps]").forEach((x) => x.classList.toggle("is-active", x === b));
        applyNow();
      });
    });
    const bgInput = sheet.querySelector("#fpeSetBgColor");
    bgInput.addEventListener("input", () => {
      projectSettings.bgColor = bgInput.value;
      applyNow();
    });
    sheet.querySelectorAll("[data-bg]").forEach((b) => {
      b.addEventListener("click", () => {
        projectSettings.bgColor = b.getAttribute("data-bg");
        bgInput.value = projectSettings.bgColor;
        applyNow();
      });
    });
    sheet.querySelector("#fpeSetClose").addEventListener("click", closeModal);
  }

  function openExportModal() {
    if (!activeInstance || !activeCtx) return;
    const isVideo = activeCtx.mediaType === "video";
    const cfg = {
      resolution: projectSettings.resolution || (isVideo ? "720p" : "orig"),
      fps: projectSettings.fps || 30,
      quality: "high",
      format: isVideo ? "webm" : "png",
      aspect: projectSettings.aspect || "orig",
    };

    const resOpts = isVideo
      ? [{ id: "480p", l: "480p" }, { id: "720p", l: "720p HD" }, { id: "1080p", l: "1080p FullHD" }]
      : [{ id: "orig", l: "Оригинал" }, { id: "2048", l: "2048px" }, { id: "1080", l: "1080px" }];
    const fmtOpts = isVideo
      ? [{ id: "webm", l: "WebM (быстрый)" }, { id: "mp4", l: "MP4 (если поддерживается)" }]
      : [{ id: "png", l: "PNG (без потерь)" }, { id: "jpeg", l: "JPEG (компактный)" }, { id: "webp", l: "WebP" }];
    const qualOpts = [
      { id: "low", l: "Эконом" },
      { id: "medium", l: "Стандарт" },
      { id: "high", l: "Высокое" },
    ];
    const aspectOpts = [
      { id: "orig", l: "Оригинал" },
      { id: "9:16", l: "9:16" },
      { id: "16:9", l: "16:9" },
      { id: "1:1", l: "1:1" },
      { id: "4:5", l: "4:5" },
    ];

    const sheet = openModal(`
      <div class="fpe-modal-title">Экспорт ${isVideo ? "видео" : "фотографии"}</div>
      <div class="fpe-modal-sub">Выберите параметры. Результат применится к файлу в публикации.</div>

      <div id="fpeExportForm">
        <div class="fpe-modal-field">
          <label class="fpe-modal-field-label">Разрешение</label>
          <div class="fpe-row-wrap">
            ${resOpts.map((o) => `<button type="button" class="fpe-chip ${cfg.resolution === o.id ? "is-active" : ""}" data-exp-res="${o.id}">${o.l}</button>`).join("")}
          </div>
        </div>
        ${isVideo ? `
          <div class="fpe-modal-field">
            <label class="fpe-modal-field-label">Частота кадров</label>
            <div class="fpe-row-wrap">
              ${[24, 30, 60].map((f) => `<button type="button" class="fpe-chip ${Number(cfg.fps) === f ? "is-active" : ""}" data-exp-fps="${f}">${f} fps</button>`).join("")}
            </div>
          </div>
        ` : ""}
        <div class="fpe-modal-field">
          <label class="fpe-modal-field-label">Качество</label>
          <div class="fpe-row-wrap">
            ${qualOpts.map((o) => `<button type="button" class="fpe-chip ${cfg.quality === o.id ? "is-active" : ""}" data-exp-qual="${o.id}">${o.l}</button>`).join("")}
          </div>
        </div>
        <div class="fpe-modal-field">
          <label class="fpe-modal-field-label">Формат</label>
          <div class="fpe-row-wrap">
            ${fmtOpts.map((o) => `<button type="button" class="fpe-chip ${cfg.format === o.id ? "is-active" : ""}" data-exp-fmt="${o.id}">${o.l}</button>`).join("")}
          </div>
        </div>
        <div class="fpe-modal-field">
          <label class="fpe-modal-field-label">Соотношение сторон</label>
          <div class="fpe-row-wrap">
            ${aspectOpts.map((o) => `<button type="button" class="fpe-chip ${cfg.aspect === o.id ? "is-active" : ""}" data-exp-aspect="${o.id}">${o.l}</button>`).join("")}
          </div>
        </div>
        <div class="fpe-modal-actions is-row">
          <button id="fpeExpCancelForm" class="fpe-btn-secondary" type="button">Отмена</button>
          <button id="fpeExpStartBtn" class="fpe-btn-primary" type="button">Начать экспорт</button>
        </div>
      </div>

      <div id="fpeExportProgressBox" style="display:none;">
        <div id="fpeExpStatusText" style="font-size:13px;font-weight:700;">Подготовка…</div>
        <div class="fpe-progress-track"><div id="fpeExpProgressFill" class="fpe-progress-fill"></div></div>
        <div id="fpeExpPercentText" class="fpe-hint">0%</div>
        <div class="fpe-modal-actions">
          <button id="fpeExpAbortBtn" class="fpe-btn-danger" type="button">Отменить экспорт</button>
        </div>
      </div>
    `);

    const bindGroup = (attr, key, parser) => {
      sheet.querySelectorAll(`[${attr}]`).forEach((b) => {
        b.addEventListener("click", () => {
          cfg[key] = parser ? parser(b.getAttribute(attr)) : b.getAttribute(attr);
          sheet.querySelectorAll(`[${attr}]`).forEach((x) => x.classList.toggle("is-active", x === b));
        });
      });
    };
    bindGroup("data-exp-res", "resolution");
    bindGroup("data-exp-fps", "fps", Number);
    bindGroup("data-exp-qual", "quality");
    bindGroup("data-exp-fmt", "format");
    bindGroup("data-exp-aspect", "aspect");

    sheet.querySelector("#fpeExpCancelForm").addEventListener("click", closeModal);
    sheet.querySelector("#fpeExpStartBtn").addEventListener("click", () => runExport(cfg, sheet));
  }

  async function runExport(cfg, sheet) {
    if (!activeInstance || !activeCtx) return;
    const form = sheet.querySelector("#fpeExportForm");
    const box = sheet.querySelector("#fpeExportProgressBox");
    const statusEl = sheet.querySelector("#fpeExpStatusText");
    const fillEl = sheet.querySelector("#fpeExpProgressFill");
    const pctEl = sheet.querySelector("#fpeExpPercentText");
    const abortBtn = sheet.querySelector("#fpeExpAbortBtn");

    form.style.display = "none";
    box.style.display = "block";
    exportAbortCtrl = new AbortController();

    abortBtn.addEventListener("click", () => {
      if (exportAbortCtrl) exportAbortCtrl.abort();
      statusEl.textContent = "Отмена экспорта…";
      abortBtn.disabled = true;
    }, { once: true });

    const onProgress = (msg, pct) => {
      if (statusEl && msg) statusEl.textContent = msg;
      if (typeof pct === "number" && !Number.isNaN(pct)) {
        const clamped = Math.max(0, Math.min(100, Math.round(pct)));
        if (fillEl) fillEl.style.width = `${clamped}%`;
        if (pctEl) pctEl.textContent = `${clamped}%`;
      }
    };

    try {
      const result = await activeInstance.exportMedia(onProgress, cfg, exportAbortCtrl.signal);
      if (exportAbortCtrl.signal.aborted) {
        throw new Error("Экспорт отменён пользователем");
      }
      if (!result || !result.blob) {
        throw new Error("Не удалось сформировать итоговый файл");
      }
      onProgress("Готово!", 100);
      await saveCurrentProjectToStore(true);

      if (activeCtx.localMode) {
        const cbLocal = activeCtx.onLocalSaved;
        exportAbortCtrl = null;
        isDirty = false;
        closeModal();
        closeEditor();
        if (typeof cbLocal === "function") cbLocal(result);
        return;
      }

      onProgress("Загрузка в публикацию…", 95);
      const fd = new FormData();
      fd.append("file", result.blob, result.filename || (activeCtx.mediaType === "video" ? "edited.webm" : "edited.png"));
      if (result.thumbBlob) fd.append("thumb", result.thumbBlob, "thumb.jpg");
      if (result.width) fd.append("width", String(result.width));
      if (result.height) fd.append("height", String(result.height));
      if (result.durationSec) fd.append("duration_sec", String(result.durationSec));

      const url = `/api/albums/${encodeURIComponent(activeCtx.albumCode)}/media/${activeCtx.mediaIndex}/replace`;
      const headers = {};
      if (activeCtx.initData) headers["X-Telegram-Init-Data"] = activeCtx.initData;
      if (activeCtx.authToken) headers["X-Telegram-Auth-Token"] = activeCtx.authToken;

      const resp = await fetch(url, { method: "POST", headers, body: fd, signal: exportAbortCtrl.signal });
      const data = await resp.json().catch(() => null);
      if (!resp.ok || !data || !data.ok) {
        throw new Error((data && data.error) || `Ошибка сохранения (${resp.status})`);
      }
      const cb = activeCtx.onSaved;
      exportAbortCtrl = null;
      isDirty = false;
      closeModal();
      closeEditor();
      if (typeof cb === "function") cb(data.album);
    } catch (err) {
      const aborted = exportAbortCtrl && exportAbortCtrl.signal.aborted;
      exportAbortCtrl = null;
      closeModal();
      if (activeCtx && typeof activeCtx.showToast === "function") {
        activeCtx.showToast(aborted ? "Экспорт отменён" : ((err && err.message) || "Ошибка экспорта — исходный файл сохранён"));
      }
    }
  }

  function escapeHtml(s) {
    return String(s || "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  function closeEditor() {
    if (exportAbortCtrl) {
      try { exportAbortCtrl.abort(); } catch (_) {}
      exportAbortCtrl = null;
    }
    if (visibilityHandler) {
      document.removeEventListener("visibilitychange", visibilityHandler);
      window.removeEventListener("pagehide", visibilityHandler);
      visibilityHandler = null;
    }
    if (activeInstance && typeof activeInstance.destroy === "function") {
      try { activeInstance.destroy(); } catch (_) {}
    }
    activeInstance = null;
    if (overlayEl) {
      overlayEl.classList.remove("is-open", "is-preview-clean");
      closeModal();
      const cw = overlayEl.querySelector("#fpeCanvasWrap");
      const tl = overlayEl.querySelector("#fpeTimelineMount");
      const dr = overlayEl.querySelector("#fpeDrawer");
      const dk = overlayEl.querySelector("#fpeDock");
      if (cw) cw.innerHTML = "";
      if (tl) tl.innerHTML = "";
      if (dr) { dr.innerHTML = ""; dr.classList.add("is-hidden"); }
      if (dk) dk.innerHTML = "";
    }
    document.body.style.overflow = "";
    activeCtx = null;
    isDirty = false;
  }

  async function open(ctx) {
    if (!ctx || (!ctx.localMode && !ctx.albumCode)) return;
    const el = ensureOverlay();
    if (activeInstance) closeEditor();
    activeCtx = ctx;
    document.body.style.overflow = "hidden";

    const rawName = (ctx.filename || "").replace(/\.[^.]+$/, "");
    projectTitle = rawName || (ctx.mediaType === "video" ? "Видеопроект" : "Фотопроект");
    projectId = ctx.projectId || `${ctx.mediaType}:${ctx.albumCode || "local"}:${ctx.filename || ctx.mediaIndex || 0}`;
    projectSettings = {
      aspect: "orig",
      resolution: ctx.mediaType === "video" ? "720p" : "orig",
      fps: 30,
      bgColor: "#000000",
    };
    viewState = { fitMode: "contain", zoom: 1, panX: 0, panY: 0 };
    isDirty = false;
    updateViewportUI();
    updateTopbarInfo(ctx.mediaType === "video" ? "Видеоредактор" : "Фоторедактор");
    updateHistoryButtons(false, false);

    const mount = {
      overlay: el,
      stage: el.querySelector("#fpeStage"),
      canvasWrap: el.querySelector("#fpeCanvasWrap"),
      timelineMount: el.querySelector("#fpeTimelineMount"),
      drawer: el.querySelector("#fpeDrawer"),
      dock: el.querySelector("#fpeDock"),
      updateHistoryButtons,
      setDirty,
      saveProjectNow: () => saveCurrentProjectToStore(true),
      getProjectSettings: () => Object.assign({}, projectSettings),
      showToast: ctx.showToast || (() => {}),
      initData: ctx.initData || "",
      authToken: ctx.authToken || "",
    };

    requestAnimationFrame(() => el.classList.add("is-open"));

    if (ctx.mediaType === "video") {
      if (!window.FrankPhotoVideoEditor) {
        mount.showToast("Модуль видеоредактора не загружен");
        closeEditor();
        return;
      }
      activeInstance = window.FrankPhotoVideoEditor.create(ctx, mount);
    } else {
      if (!window.FrankPhotoPhotoEditor) {
        mount.showToast("Модуль фоторедактора не загружен");
        closeEditor();
        return;
      }
      activeInstance = window.FrankPhotoPhotoEditor.create(ctx, mount);
    }

    /* Автовосстановление сохранённого проекта для этого файла (если есть) */
    const core = window.FrankPhotoStudioCore;
    if (core && activeInstance && typeof activeInstance.restoreProject === "function") {
      try {
        const saved = await core.loadProject(projectId);
        if (saved && saved.data && saved.data.editor) {
          if (saved.title) projectTitle = saved.title;
          if (saved.data.settings) {
            projectSettings = Object.assign({}, projectSettings, saved.data.settings);
            if (typeof activeInstance.applyProjectSettings === "function") {
              activeInstance.applyProjectSettings(projectSettings);
            }
          }
          activeInstance.restoreProject(saved.data.editor);
          updateTopbarInfo("Восстановлен черновик");
        }
      } catch (_) {}
    }

    /* Автосохранение при сворачивании приложения на смартфоне */
    visibilityHandler = () => {
      if (document.visibilityState === "hidden" && isDirty) {
        saveCurrentProjectToStore(true);
      }
    };
    document.addEventListener("visibilitychange", visibilityHandler);
    window.addEventListener("pagehide", visibilityHandler);
  }

  window.FrankPhotoEditor = {
    open,
    close: closeEditor,
    isOpen: () => Boolean(overlayEl && overlayEl.classList.contains("is-open")),
    saveProject: () => saveCurrentProjectToStore(true),
  };
})();
