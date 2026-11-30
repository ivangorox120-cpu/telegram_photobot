/* FrankPhoto Pro Studio — единая оболочка редактора (v65) */
(function () {
  "use strict";

  let overlayEl = null;
  let activeInstance = null;
  let activeCtx = null;

  function ensureOverlay() {
    if (overlayEl) return overlayEl;
    const el = document.createElement("div");
    el.id = "fpProEditorOverlay";
    el.className = "fpe-overlay";
    el.setAttribute("role", "dialog");
    el.setAttribute("aria-modal", "true");
    el.setAttribute("aria-label", "Редактор медиа");
    el.innerHTML = `
      <div class="fpe-topbar">
        <div class="fpe-topbar-group">
          <button id="fpeExitBtn" class="fpe-icon-btn" type="button" title="Выйти" aria-label="Выйти">✕</button>
          <button id="fpeUndoBtn" class="fpe-icon-btn" type="button" title="Отменить" aria-label="Отменить" disabled>↶</button>
          <button id="fpeRedoBtn" class="fpe-icon-btn" type="button" title="Повторить" aria-label="Повторить" disabled>↷</button>
          <button id="fpeResetBtn" class="fpe-icon-btn" type="button" title="Вернуть оригинал" aria-label="Вернуть оригинал">↺</button>
        </div>
        <div class="fpe-topbar-group">
          <button id="fpeSaveBtn" class="fpe-save-btn" type="button">Сохранить</button>
        </div>
      </div>
      <div id="fpeStage" class="fpe-stage">
        <div id="fpeStageBadge" class="fpe-stage-badge">Редактор</div>
        <button id="fpeCompareBtn" class="fpe-compare-btn" type="button">Оригинал</button>
        <div id="fpeCanvasWrap" class="fpe-canvas-wrap"></div>
        <div id="fpeProgressOverlay" class="fpe-progress-bar">
          <div id="fpeProgressText">Сохранение…</div>
        </div>
      </div>
      <div id="fpeTimelineMount"></div>
      <div id="fpeDrawer" class="fpe-drawer is-hidden"></div>
      <div id="fpeDock" class="fpe-dock"></div>
    `;
    document.body.appendChild(el);
    overlayEl = el;

    el.querySelector("#fpeExitBtn").addEventListener("click", closeEditor);
    el.querySelector("#fpeUndoBtn").addEventListener("click", () => {
      if (activeInstance && typeof activeInstance.undo === "function") activeInstance.undo();
    });
    el.querySelector("#fpeRedoBtn").addEventListener("click", () => {
      if (activeInstance && typeof activeInstance.redo === "function") activeInstance.redo();
    });
    el.querySelector("#fpeResetBtn").addEventListener("click", () => {
      if (activeInstance && typeof activeInstance.resetAll === "function") activeInstance.resetAll();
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

    el.querySelector("#fpeSaveBtn").addEventListener("click", handleSave);
    return el;
  }

  function setProgress(open, text) {
    if (!overlayEl) return;
    const p = overlayEl.querySelector("#fpeProgressOverlay");
    const t = overlayEl.querySelector("#fpeProgressText");
    if (t && text) t.textContent = text;
    if (p) p.classList.toggle("is-open", Boolean(open));
  }

  function updateHistoryButtons(canUndo, canRedo) {
    if (!overlayEl) return;
    const u = overlayEl.querySelector("#fpeUndoBtn");
    const r = overlayEl.querySelector("#fpeRedoBtn");
    if (u) u.disabled = !canUndo;
    if (r) r.disabled = !canRedo;
  }

  async function handleSave() {
    if (!activeInstance || !activeCtx) return;
    const saveBtn = overlayEl.querySelector("#fpeSaveBtn");
    saveBtn.disabled = true;
    setProgress(true, activeCtx.mediaType === "video" ? "Рендеринг видео…" : "Сохранение изображения…");
    try {
      const result = await activeInstance.exportMedia((msg) => setProgress(true, msg));
      if (!result || !result.blob) throw new Error("Не удалось экспортировать медиафайл.");

      if (activeCtx.localMode) {
        if (typeof activeInstance.clearDraft === "function") activeInstance.clearDraft();
        const cbLocal = activeCtx.onLocalSaved;
        closeEditor();
        if (typeof cbLocal === "function") cbLocal(result);
        return;
      }

      setProgress(true, "Обновление публикации…");

      const fd = new FormData();
      fd.append("file", result.blob, result.filename || (activeCtx.mediaType === "video" ? "edited.webm" : "edited.png"));
      if (result.thumbBlob) {
        fd.append("thumb", result.thumbBlob, "thumb.jpg");
      }
      if (result.width) fd.append("width", String(result.width));
      if (result.height) fd.append("height", String(result.height));
      if (result.durationSec) fd.append("duration_sec", String(result.durationSec));

      const url = `/api/albums/${encodeURIComponent(activeCtx.albumCode)}/media/${activeCtx.mediaIndex}/replace`;
      const headers = {};
      if (activeCtx.initData) headers["X-Telegram-Init-Data"] = activeCtx.initData;
      if (activeCtx.authToken) headers["X-Telegram-Auth-Token"] = activeCtx.authToken;

      const resp = await fetch(url, { method: "POST", headers, body: fd });
      const data = await resp.json().catch(() => null);
      if (!resp.ok || !data || !data.ok) {
        throw new Error((data && data.error) || `Ошибка сохранения (${resp.status})`);
      }

      if (typeof activeInstance.clearDraft === "function") activeInstance.clearDraft();
      const cb = activeCtx.onSaved;
      closeEditor();
      if (typeof cb === "function") cb(data.album);
    } catch (err) {
      setProgress(false);
      if (activeCtx && typeof activeCtx.showToast === "function") {
        activeCtx.showToast((err && err.message) || "Ошибка сохранения — исходный файл не изменён");
      }
    } finally {
      if (saveBtn) saveBtn.disabled = false;
    }
  }

  function closeEditor() {
    if (activeInstance && typeof activeInstance.destroy === "function") {
      try { activeInstance.destroy(); } catch (_) {}
    }
    activeInstance = null;
    if (overlayEl) {
      overlayEl.classList.remove("is-open");
      setProgress(false);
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
  }

  function open(ctx) {
    if (!ctx || (!ctx.localMode && !ctx.albumCode)) return;
    const el = ensureOverlay();
    if (activeInstance) closeEditor();
    activeCtx = ctx;
    document.body.style.overflow = "hidden";
    el.querySelector("#fpeStageBadge").textContent = ctx.mediaType === "video" ? "Видеоредактор" : "Фоторедактор";
    el.querySelector("#fpeCompareBtn").style.display = ctx.mediaType === "video" ? "none" : "inline-flex";
    updateHistoryButtons(false, false);

    const mount = {
      overlay: el,
      stage: el.querySelector("#fpeStage"),
      canvasWrap: el.querySelector("#fpeCanvasWrap"),
      timelineMount: el.querySelector("#fpeTimelineMount"),
      drawer: el.querySelector("#fpeDrawer"),
      dock: el.querySelector("#fpeDock"),
      updateHistoryButtons,
      setProgress,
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
  }

  window.FrankPhotoEditor = {
    open,
    close: closeEditor,
    isOpen: () => Boolean(overlayEl && overlayEl.classList.contains("is-open")),
  };
})();
