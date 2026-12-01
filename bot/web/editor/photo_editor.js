/* FrankPhoto Studio Pro v72 — многослойный неразрушающий фоторедактор */
(function () {
  "use strict";

  const FONTS = [
    { id: "sans-serif", name: "Стандарт" },
    { id: "Georgia, serif", name: "Классика" },
    { id: "'Courier New', monospace", name: "Моно" },
    { id: "Impact, 'Arial Black', sans-serif", name: "Плакат" },
    { id: "'Trebuchet MS', sans-serif", name: "Модерн" },
    { id: "'Comic Sans MS', cursive", name: "Рукописный" },
  ];

  const STICKERS = ["🔥", "✨", "❤️", "⚡", "🎬", "📸", "👑", "💎", "🚀", "🌙", "🌈", "🎯", "💥", "🎵", "🦋", "⭐"];
  const SHAPES = [
    { id: "rect", name: "Прямоугольник" },
    { id: "circle", name: "Круг" },
    { id: "star", name: "Звезда" },
    { id: "heart", name: "Сердце" },
    { id: "arrow", name: "Стрелка" },
  ];

  const MASKS = [
    { id: "none", name: "Нет" },
    { id: "circle", name: "Круг" },
    { id: "rounded", name: "Скругление" },
    { id: "oval", name: "Овал" },
    { id: "heart", name: "Сердце" },
    { id: "star", name: "Звезда" },
  ];

  const BLEND_MODES = [
    { id: "source-over", name: "Обычный" },
    { id: "screen", name: "Экран" },
    { id: "multiply", name: "Умножение" },
    { id: "overlay", name: "Перекрытие" },
    { id: "soft-light", name: "Мягкий свет" },
  ];

  const CATEGORIES = [
    { id: "crop", icon: "crop", label: "Кадр" },
    { id: "color", icon: "sliders", label: "Цвет" },
    { id: "filters", icon: "palette", label: "Фильтры" },
    { id: "effects", icon: "sparkles", label: "Эффекты" },
    { id: "retouch", icon: "wand", label: "Ретушь" },
    { id: "text", icon: "type", label: "Текст" },
    { id: "stickers", icon: "smile", label: "Стикеры" },
    { id: "draw", icon: "brush", label: "Рисовать" },
    { id: "select", icon: "select", label: "Выделение" },
    { id: "mask", icon: "mask", label: "Маски" },
    { id: "overlay", icon: "image-plus", label: "Наложить" },
    { id: "layers", icon: "layers", label: "Слои" },
  ];

  function uid(prefix) {
    return `${prefix}_${Math.random().toString(36).slice(2, 8)}_${Date.now().toString(36)}`;
  }

  function clamp255(v) {
    return v < 0 ? 0 : (v > 255 ? 255 : v);
  }

  function makeDefaultState() {
    const core = window.FrankPhotoStudioCore;
    return {
      crop: { x: 0, y: 0, w: 1, h: 1, aspect: "orig" },
      resizeScale: 100,
      rotate90: 0,
      tilt: 0,
      flipH: false,
      flipV: false,
      color: core ? core.defaultColorState() : {
        brightness: 0, contrast: 0, saturation: 0, temperature: 0, tint: 0,
        exposure: 0, highlights: 0, shadows: 0, sharpness: 0, vignette: 0,
      },
      filterId: "none",
      filterIntensity: 100,
      effectId: "none",
      effectStrength: 55,
      mask: { shape: "none", invert: false, feather: 0 },
      bgRemoved: { enabled: false, mode: "none", threshold: 42, feather: 12, dataUrl: "", fillColor: "transparent" },
      retouchStrokes: [], // { mode, size, strength, points:[{x,y}] }
      selection: null, // { type:'rect'|'ellipse'|'lasso', x,y,w,h, points:[], invert:false }
      selectionOps: [], // { type:'blur'|'erase'|'brighten', selection:{...}, strength }
      layers: [], // { id, type:'text'|'sticker'|'shape'|'draw'|'overlay_image', name, visible, locked, opacity, x, y, scale, rotate, blendMode, ... }
      selectedLayerId: null,
    };
  }

  function create(ctx, mount) {
    const core = window.FrankPhotoStudioCore;
    let state = makeDefaultState();
    let history = [JSON.stringify(state)];
    let historyIdx = 0;
    let activeCat = null;
    let compareOriginal = false;
    let fitMode = "contain";
    let viewTransform = { zoom: 1, panX: 0, panY: 0 };
    let projectSettings = mount.getProjectSettings ? mount.getProjectSettings() : { aspect: "orig", bgColor: "#000000" };
    let sourceImg = null;
    let bgRemovedImg = null;
    let overlayImgCache = new Map();
    let renderScheduled = false;
    let destroyed = false;

    /* Текущие настройки кистей / ретуши / выделения */
    const brushCfg = { tool: "brush", color: "#38bdf8", size: 12, opacity: 1 };
    const retouchCfg = { mode: "smooth", size: 28, strength: 55 };
    const selectCfg = { tool: "rect" };

    /* Сцена */
    const frame = document.createElement("div");
    frame.className = "fpe-viewport-frame";
    const canvas = document.createElement("canvas");
    canvas.className = "fpe-canvas";
    frame.appendChild(canvas);
    mount.canvasWrap.innerHTML = "";
    mount.canvasWrap.appendChild(frame);
    mount.timelineMount.innerHTML = "";

    const hiddenOverlayInput = document.createElement("input");
    hiddenOverlayInput.type = "file";
    hiddenOverlayInput.accept = "image/*";
    hiddenOverlayInput.style.display = "none";
    mount.overlay.appendChild(hiddenOverlayInput);

    function cloneState(s) {
      return JSON.parse(JSON.stringify(s));
    }

    function pushHistory(label) {
      const snap = JSON.stringify(state);
      if (snap === history[historyIdx]) return;
      history = history.slice(0, historyIdx + 1);
      history.push(snap);
      if (history.length > 40) history.shift();
      historyIdx = history.length - 1;
      mount.updateHistoryButtons(historyIdx > 0, historyIdx < history.length - 1);
      if (mount.setDirty) mount.setDirty(true, label || "Изменено");
      scheduleAutosave();
    }

    let autosaveTimer = null;
    function scheduleAutosave() {
      clearTimeout(autosaveTimer);
      autosaveTimer = setTimeout(() => {
        if (!destroyed && mount.saveProjectNow) mount.saveProjectNow();
      }, 1500);
    }

    function undo() {
      if (historyIdx <= 0) return;
      historyIdx -= 1;
      state = JSON.parse(history[historyIdx]);
      syncCachedImages();
      mount.updateHistoryButtons(historyIdx > 0, historyIdx < history.length - 1);
      if (mount.setDirty) mount.setDirty(historyIdx > 0, "Отменено");
      renderDrawer();
      scheduleRender();
    }

    function redo() {
      if (historyIdx >= history.length - 1) return;
      historyIdx += 1;
      state = JSON.parse(history[historyIdx]);
      syncCachedImages();
      mount.updateHistoryButtons(historyIdx > 0, historyIdx < history.length - 1);
      if (mount.setDirty) mount.setDirty(true, "Повторено");
      renderDrawer();
      scheduleRender();
    }

    function resetAll() {
      state = makeDefaultState();
      bgRemovedImg = null;
      pushHistory("Сброс правок");
      renderDrawer();
      scheduleRender();
    }

    function syncCachedImages() {
      if (state.bgRemoved && state.bgRemoved.dataUrl) {
        const im = new Image();
        im.onload = () => { bgRemovedImg = im; scheduleRender(); };
        im.src = state.bgRemoved.dataUrl;
      } else {
        bgRemovedImg = null;
      }
      (state.layers || []).forEach((l) => {
        if (l.type === "overlay_image" && l.src && !overlayImgCache.has(l.id)) {
          const im = new Image();
          im.onload = () => { overlayImgCache.set(l.id, im); scheduleRender(); };
          im.src = l.src;
        }
      });
    }

    function applyFrameTransform() {
      frame.style.transform = `translate(${viewTransform.panX}px, ${viewTransform.panY}px) scale(${viewTransform.zoom})`;
      canvas.style.width = fitMode === "cover" ? "100%" : "auto";
      canvas.style.height = fitMode === "cover" ? "100%" : "auto";
      canvas.style.objectFit = fitMode === "cover" ? "cover" : "contain";
    }

    function computeOutputDims(maxSide, aspectOverride) {
      if (!sourceImg) return { w: 600, h: 600 };
      const rotSwap = Math.abs(state.rotate90) % 180 === 90;
      const baseW = rotSwap ? sourceImg.naturalHeight : sourceImg.naturalWidth;
      const baseH = rotSwap ? sourceImg.naturalWidth : sourceImg.naturalHeight;
      let cw = Math.max(16, Math.round(baseW * (state.crop.w || 1)));
      let ch = Math.max(16, Math.round(baseH * (state.crop.h || 1)));

      const asp = aspectOverride || projectSettings.aspect || "orig";
      if (asp && asp !== "orig" && asp.includes(":")) {
        const [aw, ah] = asp.split(":").map(Number);
        if (aw > 0 && ah > 0) {
          const target = aw / ah;
          if (cw / ch > target) cw = Math.round(ch * target);
          else ch = Math.round(cw / target);
        }
      }
      if (!maxSide && state.resizeScale && state.resizeScale !== 100) {
        const rs = Math.max(10, Math.min(200, Number(state.resizeScale))) / 100;
        cw = Math.max(16, Math.round(cw * rs));
        ch = Math.max(16, Math.round(ch * rs));
      }
      if (maxSide && Math.max(cw, ch) > maxSide) {
        const k = maxSide / Math.max(cw, ch);
        cw = Math.max(16, Math.round(cw * k));
        ch = Math.max(16, Math.round(ch * k));
      }
      return { w: cw, h: ch };
    }

    function drawMaskPath(g, shape, w, h) {
      g.beginPath();
      if (shape === "circle") {
        const r = Math.min(w, h) * 0.46;
        g.arc(w / 2, h / 2, r, 0, Math.PI * 2);
      } else if (shape === "oval") {
        g.ellipse(w / 2, h / 2, w * 0.46, h * 0.42, 0, 0, Math.PI * 2);
      } else if (shape === "rounded") {
        const r = Math.min(w, h) * 0.14;
        const pad = Math.min(w, h) * 0.04;
        g.roundRect(pad, pad, w - pad * 2, h - pad * 2, r);
      } else if (shape === "heart") {
        const cx = w / 2, cy = h * 0.52, s = Math.min(w, h) * 0.42;
        g.moveTo(cx, cy + s * 0.85);
        g.bezierCurveTo(cx - s * 1.25, cy + s * 0.1, cx - s * 0.9, cy - s * 0.9, cx, cy - s * 0.28);
        g.bezierCurveTo(cx + s * 0.9, cy - s * 0.9, cx + s * 1.25, cy + s * 0.1, cx, cy + s * 0.85);
      } else if (shape === "star") {
        const cx = w / 2, cy = h / 2, ro = Math.min(w, h) * 0.46, ri = ro * 0.44;
        for (let i = 0; i < 10; i += 1) {
          const ang = -Math.PI / 2 + (i * Math.PI) / 5;
          const rad = i % 2 === 0 ? ro : ri;
          const px = cx + Math.cos(ang) * rad;
          const py = cy + Math.sin(ang) * rad;
          if (i === 0) g.moveTo(px, py); else g.lineTo(px, py);
        }
        g.closePath();
      }
    }

    function drawSelectionPath(g, sel, w, h) {
      if (!sel) return;
      g.beginPath();
      if (sel.type === "rect") {
        g.rect(sel.x * w, sel.y * h, sel.w * w, sel.h * h);
      } else if (sel.type === "ellipse") {
        g.ellipse((sel.x + sel.w / 2) * w, (sel.y + sel.h / 2) * h, Math.abs(sel.w * w) / 2, Math.abs(sel.h * h) / 2, 0, 0, Math.PI * 2);
      } else if (sel.type === "lasso" && sel.points && sel.points.length > 2) {
        g.moveTo(sel.points[0].x * w, sel.points[0].y * h);
        for (let i = 1; i < sel.points.length; i += 1) {
          g.lineTo(sel.points[i].x * w, sel.points[i].y * h);
        }
        g.closePath();
      }
    }

    function applyLocalChromaRemoveBg(g, w, h, threshold, feather) {
      const imgData = g.getImageData(0, 0, w, h);
      const d = imgData.data;
      const samples = [
        [0, 0], [w - 1, 0], [0, h - 1], [w - 1, h - 1],
        [Math.floor(w / 2), 0], [Math.floor(w / 2), h - 1],
      ];
      let sr = 0, sg = 0, sb = 0;
      samples.forEach(([sx, sy]) => {
        const idx = (sy * w + sx) * 4;
        sr += d[idx]; sg += d[idx + 1]; sb += d[idx + 2];
      });
      sr /= samples.length; sg /= samples.length; sb /= samples.length;
      const thr = Math.max(8, threshold * 2.1);
      const fth = Math.max(4, feather * 1.8);
      for (let i = 0; i < d.length; i += 4) {
        const dist = Math.hypot(d[i] - sr, d[i + 1] - sg, d[i + 2] - sb);
        if (dist < thr) {
          d[i + 3] = 0;
        } else if (dist < thr + fth) {
          d[i + 3] = Math.round(((dist - thr) / fth) * d[i + 3]);
        }
      }
      g.putImageData(imgData, 0, 0);
    }

    function applyEffectsToCanvas(g, w, h, effId, strength) {
      if (!effId || effId === "none") return;
      const st = Math.max(0, Math.min(100, Number(strength || 50))) / 100;
      if (st <= 0) return;

      if (effId === "cinema_bars") {
        const barH = Math.round(h * 0.13 * st);
        g.fillStyle = "#000";
        g.fillRect(0, 0, w, barH);
        g.fillRect(0, h - barH, w, barH);
      } else if (effId === "light_leak") {
        const grad = g.createRadialGradient(w * 0.12, h * 0.18, 0, w * 0.12, h * 0.18, Math.max(w, h) * 0.72);
        grad.addColorStop(0, `rgba(255, 168, 76, ${(0.55 * st).toFixed(2)})`);
        grad.addColorStop(0.5, `rgba(255, 76, 138, ${(0.25 * st).toFixed(2)})`);
        grad.addColorStop(1, "rgba(0,0,0,0)");
        g.save();
        g.globalCompositeOperation = "screen";
        g.fillStyle = grad;
        g.fillRect(0, 0, w, h);
        g.restore();
      } else if (effId === "glitch") {
        const snap = g.getImageData(0, 0, w, h);
        const out = g.createImageData(w, h);
        const shift = Math.max(2, Math.round(w * 0.018 * st));
        const sd = snap.data, od = out.data;
        for (let y = 0; y < h; y += 1) {
          const sliceOff = (y % 23 < 4) ? Math.round((Math.sin(y * 0.7) * shift * 1.4)) : 0;
          for (let x = 0; x < w; x += 1) {
            const idx = (y * w + x) * 4;
            const rx = Math.max(0, Math.min(w - 1, x + shift + sliceOff));
            const bx = Math.max(0, Math.min(w - 1, x - shift + sliceOff));
            od[idx] = sd[(y * w + rx) * 4];
            od[idx + 1] = sd[(y * w + Math.max(0, Math.min(w - 1, x + sliceOff))) * 4 + 1];
            od[idx + 2] = sd[(y * w + bx) * 4 + 2];
            od[idx + 3] = sd[idx + 3];
          }
        }
        g.putImageData(out, 0, 0);
      } else if (effId === "noise" || effId === "grain") {
        const imgData = g.getImageData(0, 0, w, h);
        const d = imgData.data;
        const amp = (effId === "noise" ? 58 : 34) * st;
        for (let i = 0; i < d.length; i += 4) {
          const n = (Math.random() - 0.5) * amp;
          if (effId === "grain") {
            d[i] = clamp255(d[i] + n);
            d[i + 1] = clamp255(d[i + 1] + n);
            d[i + 2] = clamp255(d[i + 2] + n);
          } else {
            d[i] = clamp255(d[i] + (Math.random() - 0.5) * amp);
            d[i + 1] = clamp255(d[i + 1] + (Math.random() - 0.5) * amp);
            d[i + 2] = clamp255(d[i + 2] + (Math.random() - 0.5) * amp);
          }
        }
        g.putImageData(imgData, 0, 0);
      } else if (effId === "distort") {
        const tmp = document.createElement("canvas");
        tmp.width = w; tmp.height = h;
        tmp.getContext("2d").drawImage(g.canvas, 0, 0);
        g.clearRect(0, 0, w, h);
        const amp = Math.max(2, w * 0.02 * st);
        for (let y = 0; y < h; y += 2) {
          const dx = Math.sin((y / h) * Math.PI * 6) * amp;
          g.drawImage(tmp, 0, y, w, 2, dx, y, w, 2);
        }
      }
    }

    function drawLayer(g, layer, w, h, isExport) {
      if (!layer || layer.visible === false) return;
      g.save();
      g.globalAlpha = Math.max(0, Math.min(1, Number(layer.opacity ?? 1)));
      g.globalCompositeOperation = layer.blendMode || "source-over";

      if (layer.type === "draw") {
        (layer.strokes || []).forEach((s) => {
          if (!s.points || s.points.length < 2) return;
          g.save();
          if (s.tool === "eraser") {
            g.globalCompositeOperation = "destination-out";
          }
          g.strokeStyle = s.color || "#38bdf8";
          g.lineWidth = Math.max(1, (s.size || 10) * (w / 600));
          g.lineCap = "round";
          g.lineJoin = "round";
          g.globalAlpha *= (s.tool === "marker" ? 0.55 : (s.opacity ?? 1));
          if (s.tool === "neon") {
            g.shadowColor = s.color || "#38bdf8";
            g.shadowBlur = Math.max(6, g.lineWidth * 1.8);
          }
          g.beginPath();
          g.moveTo(s.points[0].x * w, s.points[0].y * h);
          for (let i = 1; i < s.points.length; i += 1) {
            g.lineTo(s.points[i].x * w, s.points[i].y * h);
          }
          g.stroke();
          g.restore();
        });
        g.restore();
        return;
      }

      const cx = (layer.x ?? 0.5) * w;
      const cy = (layer.y ?? 0.5) * h;
      g.translate(cx, cy);
      g.rotate(((layer.rotate || 0) * Math.PI) / 180);
      const sc = layer.scale || 1;
      g.scale(sc, sc);

      if (layer.type === "text") {
        g.restore();
        if (core && core.drawRichTextOnCanvas) {
          core.drawRichTextOnCanvas(g, layer, w, h);
        }
        if (!isExport && layer.id === state.selectedLayerId && !compareOriginal) {
          g.save();
          g.translate((layer.x ?? 0.5) * w, (layer.y ?? 0.5) * h);
          g.rotate(((layer.rotate || 0) * Math.PI) / 180);
          g.strokeStyle = layer.locked ? "#f59e0b" : "#38bdf8";
          g.lineWidth = Math.max(1.5, w / 300);
          g.setLineDash([5, 4]);
          g.strokeRect(-64, -30, 128, 60);
          g.restore();
        }
        return;
      } else if (layer.type === "sticker") {
        const fs = Math.max(24, Math.round((layer.size || 64) * (w / 600)));
        g.font = `${fs}px sans-serif`;
        g.textAlign = "center";
        g.textBaseline = "middle";
        g.fillText(layer.emoji || "✨", 0, 0);
      } else if (layer.type === "shape") {
        const sz = Math.max(24, (layer.size || 96) * (w / 600));
        g.fillStyle = layer.color || "#6366f1";
        g.strokeStyle = layer.strokeColor || "#ffffff";
        g.lineWidth = (layer.strokeWidth || 0) * (w / 600);
        g.beginPath();
        if (layer.shape === "circle") g.arc(0, 0, sz / 2, 0, Math.PI * 2);
        else if (layer.shape === "rect") g.roundRect(-sz / 2, -sz * 0.35, sz, sz * 0.7, sz * 0.1);
        else if (layer.shape === "star") {
          for (let i = 0; i < 10; i += 1) {
            const ang = -Math.PI / 2 + (i * Math.PI) / 5;
            const rad = i % 2 === 0 ? sz / 2 : sz * 0.22;
            const px = Math.cos(ang) * rad, py = Math.sin(ang) * rad;
            if (i === 0) g.moveTo(px, py); else g.lineTo(px, py);
          }
          g.closePath();
        } else if (layer.shape === "heart") {
          const r = sz * 0.45;
          g.moveTo(0, r * 0.85);
          g.bezierCurveTo(-r * 1.25, r * 0.1, -r * 0.9, -r * 0.9, 0, -r * 0.28);
          g.bezierCurveTo(r * 0.9, -r * 0.9, r * 1.25, r * 0.1, 0, r * 0.85);
        } else if (layer.shape === "arrow") {
          g.moveTo(-sz * 0.5, -sz * 0.16);
          g.lineTo(sz * 0.1, -sz * 0.16);
          g.lineTo(sz * 0.1, -sz * 0.38);
          g.lineTo(sz * 0.5, 0);
          g.lineTo(sz * 0.1, sz * 0.38);
          g.lineTo(sz * 0.1, sz * 0.16);
          g.lineTo(-sz * 0.5, sz * 0.16);
          g.closePath();
        }
        g.fill();
        if ((layer.strokeWidth || 0) > 0) g.stroke();
      } else if (layer.type === "overlay_image") {
        const im = overlayImgCache.get(layer.id);
        if (im && im.naturalWidth) {
          const ow = w * 0.42;
          const oh = ow * (im.naturalHeight / im.naturalWidth);
          g.drawImage(im, -ow / 2, -oh / 2, ow, oh);
        }
      }

      if (!isExport && layer.id === state.selectedLayerId && !compareOriginal) {
        const bw = 96, bh = 56;
        g.strokeStyle = layer.locked ? "#f59e0b" : "#38bdf8";
        g.lineWidth = Math.max(1.5, w / 300);
        g.setLineDash([5, 4]);
        g.strokeRect(-bw / 2, -bh / 2, bw, bh);
        g.setLineDash([]);
        g.fillStyle = layer.locked ? "#f59e0b" : "#38bdf8";
        [[-bw / 2, -bh / 2], [bw / 2, -bh / 2], [-bw / 2, bh / 2], [bw / 2, bh / 2]].forEach(([hx, hy]) => {
          g.beginPath();
          g.arc(hx, hy, Math.max(3.5, w / 140), 0, Math.PI * 2);
          g.fill();
        });
      }
      g.restore();
    }

    function renderToCanvas(targetCanvas, maxSide, aspectOverride, isExport) {
      if (!sourceImg) return;
      const { w, h } = computeOutputDims(maxSide, aspectOverride);
      targetCanvas.width = w;
      targetCanvas.height = h;
      const g = targetCanvas.getContext("2d");
      g.clearRect(0, 0, w, h);

      if (projectSettings.bgColor && projectSettings.bgColor !== "transparent" && (!state.bgRemoved.enabled || state.bgRemoved.fillColor !== "transparent")) {
        g.fillStyle = state.bgRemoved.enabled && state.bgRemoved.fillColor ? state.bgRemoved.fillColor : projectSettings.bgColor;
        g.fillRect(0, 0, w, h);
      }

      const activeBaseImg = (!compareOriginal && state.bgRemoved.enabled && bgRemovedImg) ? bgRemovedImg : sourceImg;

      /* Рисуем базовое фото с учётом кадрирования, поворота, наклона и отражения */
      const baseCanvas = document.createElement("canvas");
      baseCanvas.width = w;
      baseCanvas.height = h;
      const bg = baseCanvas.getContext("2d");

      const effColor = compareOriginal
        ? core.defaultColorState()
        : core.computeEffectiveColor(state.color, state.filterId, state.filterIntensity);

      if (!compareOriginal) {
        bg.filter = core.buildCssFilterFromColor(effColor, state.effectId, state.effectStrength);
      }

      bg.save();
      bg.translate(w / 2, h / 2);
      if (!compareOriginal) {
        const totalDeg = (state.rotate90 || 0) + (state.tilt || 0);
        bg.rotate((totalDeg * Math.PI) / 180);
        bg.scale(state.flipH ? -1 : 1, state.flipV ? -1 : 1);
      }
      const rotSwap = !compareOriginal && (Math.abs(state.rotate90) % 180 === 90);
      const drawW = rotSwap ? h : w;
      const drawH = rotSwap ? w : h;
      const sx = compareOriginal ? 0 : (state.crop.x || 0) * activeBaseImg.naturalWidth;
      const sy = compareOriginal ? 0 : (state.crop.y || 0) * activeBaseImg.naturalHeight;
      const sw = compareOriginal ? activeBaseImg.naturalWidth : (state.crop.w || 1) * activeBaseImg.naturalWidth;
      const sh = compareOriginal ? activeBaseImg.naturalHeight : (state.crop.h || 1) * activeBaseImg.naturalHeight;
      bg.drawImage(activeBaseImg, sx, sy, sw, sh, -drawW / 2, -drawH / 2, drawW, drawH);
      bg.restore();
      bg.filter = "none";

      if (!compareOriginal) {
        if (state.bgRemoved.enabled && state.bgRemoved.mode === "local_chroma" && !bgRemovedImg) {
          applyLocalChromaRemoveBg(bg, w, h, state.bgRemoved.threshold, state.bgRemoved.feather);
        }

        /* Ретушь кистью */
        (state.retouchStrokes || []).forEach((st) => {
          if (!st.points || !st.points.length) return;
          const r = Math.max(4, (st.size || 24) * (w / 600));
          const alpha = Math.max(0.05, Math.min(0.65, (st.strength || 50) / 140));
          bg.save();
          if (st.mode === "lighten") {
            bg.globalCompositeOperation = "screen";
            bg.fillStyle = `rgba(255,255,255,${alpha.toFixed(2)})`;
          } else if (st.mode === "darken") {
            bg.globalCompositeOperation = "multiply";
            bg.fillStyle = `rgba(0,0,0,${alpha.toFixed(2)})`;
          } else if (st.mode === "blur" || st.mode === "smooth") {
            bg.filter = `blur(${Math.max(2, r * 0.22).toFixed(1)}px)`;
          } else if (st.mode === "sharpen") {
            bg.filter = `contrast(1.22)`;
          }
          st.points.forEach((pt) => {
            const px = pt.x * w, py = pt.y * h;
            if (st.mode === "lighten" || st.mode === "darken") {
              bg.beginPath();
              bg.arc(px, py, r, 0, Math.PI * 2);
              bg.fill();
            } else {
              bg.save();
              bg.beginPath();
              bg.arc(px, py, r, 0, Math.PI * 2);
              bg.clip();
              bg.drawImage(baseCanvas, 0, 0);
              bg.restore();
            }
          });
          bg.restore();
        });

        /* Операции внутри выделенной области */
        (state.selectionOps || []).forEach((op) => {
          bg.save();
          drawSelectionPath(bg, op.selection, w, h);
          bg.clip();
          if (op.type === "blur") {
            bg.filter = `blur(${Math.max(3, (op.strength || 60) * 0.14)}px)`;
            bg.drawImage(baseCanvas, 0, 0);
          } else if (op.type === "erase") {
            bg.clearRect(0, 0, w, h);
          } else if (op.type === "brighten") {
            bg.filter = `brightness(1.28) contrast(1.1)`;
            bg.drawImage(baseCanvas, 0, 0);
          }
          bg.restore();
        });

        /* Эффекты + виньетка (единый движок с видеоредактором) */
        if (core && core.applyCanvasEffectOverlay) {
          core.applyCanvasEffectOverlay(bg, w, h, state.effectId, state.effectStrength, effColor.vignette || 0);
        }

        /* Маска формы */
        if (state.mask && state.mask.shape && state.mask.shape !== "none") {
          const maskC = document.createElement("canvas");
          maskC.width = w; maskC.height = h;
          const mg = maskC.getContext("2d");
          if (state.mask.feather > 0) mg.filter = `blur(${Math.round(state.mask.feather * 0.4)}px)`;
          mg.fillStyle = "#fff";
          drawMaskPath(mg, state.mask.shape, w, h);
          mg.fill();
          bg.save();
          bg.globalCompositeOperation = state.mask.invert ? "destination-out" : "destination-in";
          bg.drawImage(maskC, 0, 0);
          bg.restore();
        }
      }

      g.drawImage(baseCanvas, 0, 0);

      /* Слои (неразрушающие, рисуются поверх базового изображения) */
      if (!compareOriginal) {
        (state.layers || []).forEach((layer) => drawLayer(g, layer, w, h, isExport));

        /* Визуальная рамка активного выделения (только в превью) */
        if (!isExport && state.selection) {
          g.save();
          drawSelectionPath(g, state.selection, w, h);
          g.strokeStyle = "#38bdf8";
          g.lineWidth = Math.max(2, w / 260);
          g.setLineDash([7, 5]);
          g.stroke();
          g.fillStyle = "rgba(56, 189, 248, 0.14)";
          g.fill();
          g.restore();
        }
      }
    }

    function scheduleRender() {
      if (renderScheduled || destroyed) return;
      renderScheduled = true;
      requestAnimationFrame(() => {
        renderScheduled = false;
        if (!destroyed) renderToCanvas(canvas, 600, null, false);
      });
    }

    /* Интерактивное управление на холсте: перетаскивание слоёв, рисование, ретушь, выделение */
    let activePtrId = null;
    let ptrMode = null; // 'layer' | 'draw' | 'retouch' | 'select'
    let dragStart = null;
    let activeStroke = null;
    let activeDrawLayer = null;

    function normPoint(clientX, clientY) {
      const r = canvas.getBoundingClientRect();
      return {
        x: Math.max(0, Math.min(1, (clientX - r.left) / (r.width || 1))),
        y: Math.max(0, Math.min(1, (clientY - r.top) / (r.height || 1))),
      };
    }

    function ensureDrawLayer() {
      let dl = state.layers.find((l) => l.id === state.selectedLayerId && l.type === "draw" && !l.locked);
      if (!dl) dl = state.layers.find((l) => l.type === "draw" && !l.locked);
      if (!dl) {
        dl = {
          id: uid("draw"),
          type: "draw",
          name: "Рисунок",
          visible: true,
          locked: false,
          opacity: 1,
          blendMode: "source-over",
          strokes: [],
        };
        state.layers.push(dl);
        state.selectedLayerId = dl.id;
      }
      return dl;
    }

    canvas.addEventListener("pointerdown", (e) => {
      if (activePtrId !== null || e.isPrimary === false) return;
      activePtrId = e.pointerId;
      try { canvas.setPointerCapture(e.pointerId); } catch (_) {}
      const pt = normPoint(e.clientX, e.clientY);

      if (activeCat === "draw") {
        ptrMode = "draw";
        activeDrawLayer = ensureDrawLayer();
        activeStroke = {
          tool: brushCfg.tool,
          color: brushCfg.color,
          size: brushCfg.size,
          opacity: brushCfg.opacity,
          points: [pt],
        };
        activeDrawLayer.strokes.push(activeStroke);
        scheduleRender();
        return;
      }

      if (activeCat === "retouch") {
        ptrMode = "retouch";
        activeStroke = {
          mode: retouchCfg.mode,
          size: retouchCfg.size,
          strength: retouchCfg.strength,
          points: [pt],
        };
        state.retouchStrokes.push(activeStroke);
        scheduleRender();
        return;
      }

      if (activeCat === "select") {
        ptrMode = "select";
        if (selectCfg.tool === "lasso") {
          state.selection = { type: "lasso", points: [pt], invert: false };
        } else {
          state.selection = { type: selectCfg.tool, x: pt.x, y: pt.y, w: 0.01, h: 0.01, invert: false };
          dragStart = pt;
        }
        scheduleRender();
        return;
      }

      /* Поиск и перетаскивание незаблокированного слоя */
      for (let i = state.layers.length - 1; i >= 0; i -= 1) {
        const l = state.layers[i];
        if (l.visible === false || l.type === "draw") continue;
        const dist = Math.hypot((l.x ?? 0.5) - pt.x, (l.y ?? 0.5) - pt.y);
        if (dist < 0.16) {
          state.selectedLayerId = l.id;
          if (!l.locked) {
            ptrMode = "layer";
            dragStart = { pt, lx: l.x ?? 0.5, ly: l.y ?? 0.5 };
          } else {
            mount.showToast("Слой заблокирован");
          }
          renderDrawer();
          scheduleRender();
          return;
        }
      }
    });

    canvas.addEventListener("pointermove", (e) => {
      if (e.pointerId !== activePtrId || !ptrMode) return;
      const pt = normPoint(e.clientX, e.clientY);
      if (ptrMode === "draw" && activeStroke) {
        activeStroke.points.push(pt);
        scheduleRender();
      } else if (ptrMode === "retouch" && activeStroke) {
        activeStroke.points.push(pt);
        scheduleRender();
      } else if (ptrMode === "select" && state.selection) {
        if (state.selection.type === "lasso") {
          state.selection.points.push(pt);
        } else if (dragStart) {
          state.selection.x = Math.min(dragStart.x, pt.x);
          state.selection.y = Math.min(dragStart.y, pt.y);
          state.selection.w = Math.max(0.02, Math.abs(pt.x - dragStart.x));
          state.selection.h = Math.max(0.02, Math.abs(pt.y - dragStart.y));
        }
        scheduleRender();
      } else if (ptrMode === "layer" && dragStart) {
        const l = state.layers.find((x) => x.id === state.selectedLayerId);
        if (l && !l.locked) {
          l.x = Math.max(0, Math.min(1, dragStart.lx + (pt.x - dragStart.pt.x)));
          l.y = Math.max(0, Math.min(1, dragStart.ly + (pt.y - dragStart.pt.y)));
          scheduleRender();
        }
      }
    });

    function endPtr(e) {
      if (e.pointerId !== activePtrId) return;
      if (ptrMode) {
        pushHistory(ptrMode === "draw" ? "Рисование" : (ptrMode === "retouch" ? "Ретушь" : "Слой"));
      }
      activePtrId = null;
      ptrMode = null;
      dragStart = null;
      activeStroke = null;
      activeDrawLayer = null;
    }
    canvas.addEventListener("pointerup", endPtr);
    canvas.addEventListener("pointercancel", endPtr);

    /* Вспомогательные UI-конструкторы */
    function addSlider(parent, label, min, max, value, onInput, onCommit, onReset, step) {
      const row = document.createElement("div");
      row.className = "fpe-slider-row";
      const lbl = document.createElement("label");
      lbl.textContent = label;
      const inp = document.createElement("input");
      inp.type = "range";
      inp.min = String(min);
      inp.max = String(max);
      inp.step = String(step || 1);
      inp.value = String(value);
      const val = document.createElement("span");
      val.className = "fpe-slider-val";
      val.textContent = String(Math.round(Number(value) * 100) / 100);
      const rst = document.createElement("button");
      rst.type = "button";
      rst.className = "fpe-mini-reset";
      rst.textContent = "↺";
      rst.title = "Сбросить";

      inp.addEventListener("input", () => {
        const v = Number(inp.value);
        val.textContent = String(Math.round(v * 100) / 100);
        onInput(v);
      });
      inp.addEventListener("change", () => { if (onCommit) onCommit(Number(inp.value)); });
      rst.addEventListener("click", () => {
        if (onReset) onReset();
      });

      row.append(lbl, inp, val, rst);
      parent.appendChild(row);
    }

    function applyCropAspect(ratio) {
      state.crop.aspect = ratio;
      if (!sourceImg || ratio === "orig") {
        state.crop = { x: 0, y: 0, w: 1, h: 1, aspect: "orig" };
      } else {
        const [aw, ah] = ratio.split(":").map(Number);
        const imgR = sourceImg.naturalWidth / (sourceImg.naturalHeight || 1);
        const targetR = aw / ah;
        if (imgR > targetR) {
          const nw = targetR / imgR;
          state.crop = { x: (1 - nw) / 2, y: 0, w: nw, h: 1, aspect: ratio };
        } else {
          const nh = imgR / targetR;
          state.crop = { x: 0, y: (1 - nh) / 2, w: 1, h: nh, aspect: ratio };
        }
      }
      pushHistory("Кадрирование");
      scheduleRender();
    }

    async function runRemoveBackground() {
      if (!sourceImg) return;
      mount.showToast("Удаляем фон…");
      try {
        const tmp = document.createElement("canvas");
        renderToCanvas(tmp, 960, null, true);
        const blob = await new Promise((res) => tmp.toBlob(res, "image/png"));
        const fd = new FormData();
        fd.append("image", blob, "photo.png");
        const headers = {};
        if (mount.initData) headers["X-Telegram-Init-Data"] = mount.initData;
        if (mount.authToken) headers["X-Telegram-Auth-Token"] = mount.authToken;
        const resp = await fetch("/api/editor/ai/remove-bg", { method: "POST", headers, body: fd });
        const data = await resp.json().catch(() => null);
        if (data && data.ok && data.configured && data.image_data_url) {
          state.bgRemoved = { enabled: true, mode: data.mode || "ai", threshold: 42, feather: 12, dataUrl: data.image_data_url, fillColor: "transparent" };
          syncCachedImages();
          pushHistory("Удаление фона (AI)");
          mount.showToast("Фон удалён (AI)");
        } else {
          state.bgRemoved = { enabled: true, mode: "local_chroma", threshold: 42, feather: 12, dataUrl: "", fillColor: "transparent" };
          bgRemovedImg = null;
          pushHistory("Удаление фона");
          mount.showToast("Применён локальный алгоритм удаления фона");
        }
      } catch (_) {
        state.bgRemoved = { enabled: true, mode: "local_chroma", threshold: 42, feather: 12, dataUrl: "", fillColor: "transparent" };
        bgRemovedImg = null;
        pushHistory("Удаление фона");
        mount.showToast("Применён локальный алгоритм удаления фона");
      }
      renderDrawer();
      scheduleRender();
    }

    hiddenOverlayInput.addEventListener("change", () => {
      const f = hiddenOverlayInput.files && hiddenOverlayInput.files[0];
      hiddenOverlayInput.value = "";
      if (!f) return;
      const reader = new FileReader();
      reader.onload = () => {
        const src = String(reader.result || "");
        const layer = {
          id: uid("ovl"),
          type: "overlay_image",
          name: f.name.slice(0, 20) || "Изображение",
          visible: true,
          locked: false,
          opacity: 1,
          blendMode: "source-over",
          x: 0.5,
          y: 0.5,
          scale: 1,
          rotate: 0,
          src,
        };
        const im = new Image();
        im.onload = () => {
          overlayImgCache.set(layer.id, im);
          state.layers.push(layer);
          state.selectedLayerId = layer.id;
          pushHistory("Наложение фото");
          renderDrawer();
          scheduleRender();
        };
        im.src = src;
      };
      reader.readAsDataURL(f);
    });

    function renderDock() {
      mount.dock.innerHTML = "";
      CATEGORIES.forEach((cat) => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = `fpe-tool-tab ${activeCat === cat.id ? "is-active" : ""}`;
        b.innerHTML = `<span class="fpe-ico">${core.icon(cat.icon, 19)}</span><span>${cat.label}</span>`;
        b.addEventListener("click", () => {
          activeCat = activeCat === cat.id ? null : cat.id;
          renderDock();
          renderDrawer();
        });
        mount.dock.appendChild(b);
      });
    }

    function renderDrawer() {
      const dr = mount.drawer;
      dr.innerHTML = "";
      if (!activeCat) {
        dr.classList.add("is-hidden");
        return;
      }
      dr.classList.remove("is-hidden");
      const catMeta = CATEGORIES.find((c) => c.id === activeCat);
      const head = document.createElement("div");
      head.className = "fpe-drawer-head";
      head.innerHTML = `<div class="fpe-drawer-title">${catMeta ? catMeta.label : "Инструмент"}</div>`;
      const doneBtn = document.createElement("button");
      doneBtn.type = "button";
      doneBtn.className = "fpe-drawer-close";
      doneBtn.textContent = "Готово";
      doneBtn.addEventListener("click", () => {
        activeCat = null;
        renderDock();
        renderDrawer();
      });
      head.appendChild(doneBtn);
      dr.appendChild(head);

      if (activeCat === "crop") {
        const row1 = document.createElement("div");
        row1.className = "fpe-row";
        ["orig", "1:1", "4:5", "3:4", "9:16", "16:9", "3:2"].forEach((r) => {
          const b = document.createElement("button");
          b.type = "button";
          b.className = `fpe-chip ${state.crop.aspect === r ? "is-active" : ""}`;
          b.textContent = r === "orig" ? "Оригинал" : r;
          b.addEventListener("click", () => { applyCropAspect(r); renderDrawer(); });
          row1.appendChild(b);
        });
        dr.appendChild(row1);

        const row2 = document.createElement("div");
        row2.className = "fpe-row";
        [
          { l: "↺ -90°", fn: () => { state.rotate90 = (state.rotate90 - 90) % 360; pushHistory("Поворот"); scheduleRender(); } },
          { l: "↻ +90°", fn: () => { state.rotate90 = (state.rotate90 + 90) % 360; pushHistory("Поворот"); scheduleRender(); } },
          { l: "⇄ Отразить Х", fn: () => { state.flipH = !state.flipH; pushHistory("Отражение"); scheduleRender(); } },
          { l: "⇅ Отразить Y", fn: () => { state.flipV = !state.flipV; pushHistory("Отражение"); scheduleRender(); } },
        ].forEach((act) => {
          const b = document.createElement("button");
          b.type = "button";
          b.className = "fpe-chip";
          b.textContent = act.l;
          b.addEventListener("click", act.fn);
          row2.appendChild(b);
        });
        dr.appendChild(row2);

        addSlider(dr, "Наклон (°)", -45, 45, state.tilt, (v) => { state.tilt = v; scheduleRender(); }, () => pushHistory("Наклон"), () => { state.tilt = 0; pushHistory("Сброс наклона"); renderDrawer(); scheduleRender(); });
        addSlider(dr, "Размер (%)", 25, 200, state.resizeScale || 100, (v) => { state.resizeScale = v; }, () => pushHistory("Изменение размера"), () => { state.resizeScale = 100; pushHistory("Сброс размера"); renderDrawer(); });
      } else if (activeCat === "color") {
        const rstAll = document.createElement("button");
        rstAll.type = "button";
        rstAll.className = "fpe-chip is-danger";
        rstAll.style.marginBottom = "8px";
        rstAll.textContent = "Сбросить цветокоррекцию";
        rstAll.addEventListener("click", () => {
          state.color = core.defaultColorState();
          pushHistory("Сброс цвета");
          renderDrawer();
          scheduleRender();
        });
        dr.appendChild(rstAll);

        core.COLOR_CONTROLS.forEach((ctrl) => {
          addSlider(
            dr, ctrl.label, ctrl.min, ctrl.max, state.color[ctrl.key] || 0,
            (v) => { state.color[ctrl.key] = v; scheduleRender(); },
            () => pushHistory(ctrl.label),
            () => { state.color[ctrl.key] = 0; pushHistory(`Сброс: ${ctrl.label}`); renderDrawer(); scheduleRender(); }
          );
        });
      } else if (activeCat === "filters") {
        const row = document.createElement("div");
        row.className = "fpe-row";
        core.FILTERS.forEach((flt) => {
          const b = document.createElement("button");
          b.type = "button";
          b.className = `fpe-chip ${state.filterId === flt.id ? "is-active" : ""}`;
          b.textContent = flt.name;
          b.addEventListener("click", () => {
            state.filterId = flt.id;
            pushHistory(`Фильтр: ${flt.name}`);
            renderDrawer();
            scheduleRender();
          });
          row.appendChild(b);
        });
        dr.appendChild(row);
        if (state.filterId !== "none") {
          addSlider(dr, "Интенсивность", 0, 100, state.filterIntensity, (v) => { state.filterIntensity = v; scheduleRender(); }, () => pushHistory("Интенсивность фильтра"), () => { state.filterIntensity = 100; pushHistory("Сброс интенсивности"); renderDrawer(); scheduleRender(); });
        }
      } else if (activeCat === "effects") {
        const row = document.createElement("div");
        row.className = "fpe-row";
        core.EFFECTS.forEach((ef) => {
          const b = document.createElement("button");
          b.type = "button";
          b.className = `fpe-chip ${state.effectId === ef.id ? "is-active" : ""}`;
          b.textContent = ef.name;
          b.title = ef.cat;
          b.addEventListener("click", () => {
            state.effectId = ef.id;
            pushHistory(`Эффект: ${ef.name}`);
            renderDrawer();
            scheduleRender();
          });
          row.appendChild(b);
        });
        dr.appendChild(row);
        if (state.effectId !== "none") {
          addSlider(dr, "Сила эффекта", 0, 100, state.effectStrength, (v) => { state.effectStrength = v; scheduleRender(); }, () => pushHistory("Сила эффекта"), () => { state.effectStrength = 55; pushHistory("Сброс эффекта"); renderDrawer(); scheduleRender(); });
        }
      } else if (activeCat === "retouch") {
        const row = document.createElement("div");
        row.className = "fpe-row";
        [
          { id: "smooth", l: "Сглаживание" },
          { id: "lighten", l: "Осветлить" },
          { id: "darken", l: "Затемнить" },
          { id: "blur", l: "Размыть" },
          { id: "sharpen", l: "Резкость" },
        ].forEach((m) => {
          const b = document.createElement("button");
          b.type = "button";
          b.className = `fpe-chip ${retouchCfg.mode === m.id ? "is-active" : ""}`;
          b.textContent = m.l;
          b.addEventListener("click", () => { retouchCfg.mode = m.id; renderDrawer(); });
          row.appendChild(b);
        });
        dr.appendChild(row);
        addSlider(dr, "Размер кисти", 8, 80, retouchCfg.size, (v) => { retouchCfg.size = v; }, null, () => { retouchCfg.size = 28; renderDrawer(); });
        addSlider(dr, "Сила ретуши", 10, 100, retouchCfg.strength, (v) => { retouchCfg.strength = v; }, null, () => { retouchCfg.strength = 55; renderDrawer(); });

        const bgRow = document.createElement("div");
        bgRow.className = "fpe-row-wrap";
        const rmBgBtn = document.createElement("button");
        rmBgBtn.type = "button";
        rmBgBtn.className = "fpe-chip is-accent";
        rmBgBtn.textContent = state.bgRemoved.enabled ? "Повторить удаление фона" : "Удалить фон";
        rmBgBtn.addEventListener("click", runRemoveBackground);
        bgRow.appendChild(rmBgBtn);
        if (state.bgRemoved.enabled) {
          const restoreBg = document.createElement("button");
          restoreBg.type = "button";
          restoreBg.className = "fpe-chip is-danger";
          restoreBg.textContent = "Вернуть фон";
          restoreBg.addEventListener("click", () => {
            state.bgRemoved.enabled = false;
            bgRemovedImg = null;
            pushHistory("Возврат фона");
            renderDrawer();
            scheduleRender();
          });
          bgRow.appendChild(restoreBg);
        }
        dr.appendChild(bgRow);
        if (state.bgRemoved.enabled && state.bgRemoved.mode === "local_chroma") {
          addSlider(dr, "Порог фона", 8, 100, state.bgRemoved.threshold, (v) => { state.bgRemoved.threshold = v; scheduleRender(); }, () => pushHistory("Порог фона"), () => { state.bgRemoved.threshold = 42; renderDrawer(); scheduleRender(); });
          addSlider(dr, "Смягчение края", 0, 40, state.bgRemoved.feather, (v) => { state.bgRemoved.feather = v; scheduleRender(); }, () => pushHistory("Смягчение края"), () => { state.bgRemoved.feather = 12; renderDrawer(); scheduleRender(); });
        }
      } else if (activeCat === "text") {
        const sel = state.layers.find((l) => l.id === state.selectedLayerId && l.type === "text");
        const addRow = document.createElement("div");
        addRow.className = "fpe-row-wrap";
        const inp = document.createElement("input");
        inp.className = "fpe-input";
        inp.placeholder = "Введите текст…";
        inp.value = sel ? sel.text : "";
        const addBtn = document.createElement("button");
        addBtn.type = "button";
        addBtn.className = "fpe-chip is-accent";
        addBtn.textContent = sel ? "+ Новый слой" : "+ Добавить текст";
        addBtn.addEventListener("click", () => {
          const layer = Object.assign(core.createDefaultTextProps({ text: inp.value || "Новый текст", fontSize: 36 }), {
            id: uid("txt"),
            type: "text",
            name: (inp.value || "Текст").slice(0, 18),
            blendMode: "source-over",
            x: 0.5,
            y: 0.5,
            scale: 1,
          });
          state.layers.push(layer);
          state.selectedLayerId = layer.id;
          pushHistory("Добавлен текст");
          renderDrawer();
          scheduleRender();
        });
        inp.addEventListener("input", () => {
          if (sel && !sel.locked) {
            sel.text = inp.value;
            sel.name = (inp.value || "Текст").slice(0, 18);
            scheduleRender();
          }
        });
        inp.addEventListener("change", () => { if (sel) pushHistory("Изменение текста"); });
        addRow.append(inp, addBtn);
        dr.appendChild(addRow);

        if (sel) {
          const fontRow = document.createElement("div");
          fontRow.className = "fpe-row";
          FONTS.forEach((f) => {
            const b = document.createElement("button");
            b.type = "button";
            b.className = `fpe-chip ${sel.font === f.id ? "is-active" : ""}`;
            b.textContent = f.name;
            b.addEventListener("click", () => { sel.font = f.id; pushHistory("Шрифт"); renderDrawer(); scheduleRender(); });
            fontRow.appendChild(b);
          });
          dr.appendChild(fontRow);

          const styleRow = document.createElement("div");
          styleRow.className = "fpe-row-wrap";
          const colIn = document.createElement("input");
          colIn.type = "color";
          colIn.className = "fpe-input";
          colIn.style.maxWidth = "56px";
          colIn.value = sel.color || "#ffffff";
          colIn.addEventListener("input", () => { sel.color = colIn.value; scheduleRender(); });
          colIn.addEventListener("change", () => pushHistory("Цвет текста"));

          const strIn = document.createElement("input");
          strIn.type = "color";
          strIn.className = "fpe-input";
          strIn.style.maxWidth = "56px";
          strIn.value = sel.strokeColor || "#000000";
          strIn.addEventListener("input", () => { sel.strokeColor = strIn.value; scheduleRender(); });

          const shBtn = document.createElement("button");
          shBtn.type = "button";
          shBtn.className = `fpe-chip ${sel.shadow ? "is-active" : ""}`;
          shBtn.textContent = "Тень";
          shBtn.addEventListener("click", () => { sel.shadow = !sel.shadow; pushHistory("Тень текста"); renderDrawer(); scheduleRender(); });

          ["left", "center", "right"].forEach((al) => {
            const ab = document.createElement("button");
            ab.type = "button";
            ab.className = `fpe-chip ${sel.align === al ? "is-active" : ""}`;
            ab.textContent = al === "left" ? "⫷" : (al === "center" ? "≡" : "⫸");
            ab.addEventListener("click", () => { sel.align = al; pushHistory("Выравнивание"); renderDrawer(); scheduleRender(); });
            styleRow.appendChild(ab);
          });
          styleRow.prepend(colIn, strIn, shBtn);
          dr.appendChild(styleRow);

          addSlider(dr, "Размер", 14, 110, sel.fontSize, (v) => { sel.fontSize = v; scheduleRender(); }, () => pushHistory("Размер текста"), () => { sel.fontSize = 38; renderDrawer(); scheduleRender(); });
          addSlider(dr, "Обводка", 0, 12, sel.strokeWidth, (v) => { sel.strokeWidth = v; scheduleRender(); }, () => pushHistory("Обводка"), () => { sel.strokeWidth = 0; renderDrawer(); scheduleRender(); });
          addSlider(dr, "Поворот (°)", -180, 180, sel.rotate, (v) => { sel.rotate = v; scheduleRender(); }, () => pushHistory("Поворот текста"), () => { sel.rotate = 0; renderDrawer(); scheduleRender(); });
          addSlider(dr, "Прозрачность", 10, 100, Math.round((sel.opacity ?? 1) * 100), (v) => { sel.opacity = v / 100; scheduleRender(); }, () => pushHistory("Прозрачность"), () => { sel.opacity = 1; renderDrawer(); scheduleRender(); });
          addSlider(dr, "Свечение", 0, 30, sel.glowBlur || 0, (v) => { sel.glowBlur = v; scheduleRender(); }, () => pushHistory("Свечение"), () => { sel.glowBlur = 0; renderDrawer(); scheduleRender(); });
          addSlider(dr, "Межбуквенный", 0, 14, sel.letterSpacing || 0, (v) => { sel.letterSpacing = v; scheduleRender(); }, () => pushHistory("Интервал"), () => { sel.letterSpacing = 0; renderDrawer(); scheduleRender(); });
          addSlider(dr, "Кривая (дуга)", -100, 100, sel.curve || 0, (v) => { sel.curve = v; scheduleRender(); }, () => pushHistory("Кривая текста"), () => { sel.curve = 0; renderDrawer(); scheduleRender(); });
          const tplRow = document.createElement("div"); tplRow.className = "fpe-row";
          (core.TEXT_TEMPLATES || []).forEach((tpl) => {
            const tb = document.createElement("button"); tb.type = "button"; tb.className = "fpe-chip"; tb.textContent = tpl.name;
            tb.addEventListener("click", () => { Object.assign(sel, tpl.patch); pushHistory(`Шаблон: ${tpl.name}`); renderDrawer(); scheduleRender(); });
            tplRow.appendChild(tb);
          });
          dr.appendChild(tplRow);
          const bubRow = document.createElement("div"); bubRow.className = "fpe-row";
          (core.TEXT_BUBBLES || []).forEach((bub) => {
            const bb = document.createElement("button"); bb.type = "button"; bb.className = `fpe-chip ${sel.bubble === bub.id ? "is-active" : ""}`; bb.textContent = bub.name;
            bb.addEventListener("click", () => { sel.bubble = bub.id; if (bub.id !== "none" && !sel.bgOpacity) sel.bgOpacity = 0.88; pushHistory(`Пузырёк: ${bub.name}`); renderDrawer(); scheduleRender(); });
            bubRow.appendChild(bb);
          });
          dr.appendChild(bubRow);
        }
      } else if (activeCat === "stickers") {
        const sRow = document.createElement("div");
        sRow.className = "fpe-row";
        STICKERS.forEach((em) => {
          const b = document.createElement("button");
          b.type = "button";
          b.className = "fpe-chip";
          b.style.fontSize = "18px";
          b.textContent = em;
          b.addEventListener("click", () => {
            const l = { id: uid("stk"), type: "sticker", name: `Стикер ${em}`, emoji: em, size: 72, visible: true, locked: false, opacity: 1, blendMode: "source-over", x: 0.5, y: 0.5, scale: 1, rotate: 0 };
            state.layers.push(l);
            state.selectedLayerId = l.id;
            pushHistory("Стикер");
            renderDrawer();
            scheduleRender();
          });
          sRow.appendChild(b);
        });
        dr.appendChild(sRow);

        const shRow = document.createElement("div");
        shRow.className = "fpe-row";
        SHAPES.forEach((sh) => {
          const b = document.createElement("button");
          b.type = "button";
          b.className = "fpe-chip";
          b.textContent = `+ ${sh.name}`;
          b.addEventListener("click", () => {
            const l = { id: uid("shp"), type: "shape", name: sh.name, shape: sh.id, size: 100, color: "#6366f1", strokeColor: "#ffffff", strokeWidth: 2, visible: true, locked: false, opacity: 0.9, blendMode: "source-over", x: 0.5, y: 0.5, scale: 1, rotate: 0 };
            state.layers.push(l);
            state.selectedLayerId = l.id;
            pushHistory(`Фигура: ${sh.name}`);
            renderDrawer();
            scheduleRender();
          });
          shRow.appendChild(b);
        });
        dr.appendChild(shRow);

        const sel = state.layers.find((l) => l.id === state.selectedLayerId && (l.type === "sticker" || l.type === "shape"));
        if (sel) {
          addSlider(dr, "Масштаб (%)", 30, 300, Math.round((sel.scale || 1) * 100), (v) => { sel.scale = v / 100; scheduleRender(); }, () => pushHistory("Масштаб"), () => { sel.scale = 1; renderDrawer(); scheduleRender(); });
          addSlider(dr, "Поворот (°)", -180, 180, sel.rotate || 0, (v) => { sel.rotate = v; scheduleRender(); }, () => pushHistory("Поворот"), () => { sel.rotate = 0; renderDrawer(); scheduleRender(); });
        }
      } else if (activeCat === "draw") {
        const row = document.createElement("div");
        row.className = "fpe-row-wrap";
        [
          { id: "brush", l: "Кисть" },
          { id: "marker", l: "Маркер" },
          { id: "neon", l: "Неон" },
          { id: "eraser", l: "Ластик" },
        ].forEach((t) => {
          const b = document.createElement("button");
          b.type = "button";
          b.className = `fpe-chip ${brushCfg.tool === t.id ? "is-active" : ""}`;
          b.textContent = t.l;
          b.addEventListener("click", () => { brushCfg.tool = t.id; renderDrawer(); });
          row.appendChild(b);
        });
        const colIn = document.createElement("input");
        colIn.type = "color";
        colIn.className = "fpe-input";
        colIn.style.maxWidth = "56px";
        colIn.value = brushCfg.color;
        colIn.addEventListener("input", () => { brushCfg.color = colIn.value; });
        row.appendChild(colIn);
        dr.appendChild(row);
        addSlider(dr, "Толщина", 2, 64, brushCfg.size, (v) => { brushCfg.size = v; }, null, () => { brushCfg.size = 12; renderDrawer(); });
        addSlider(dr, "Прозрачность", 10, 100, Math.round(brushCfg.opacity * 100), (v) => { brushCfg.opacity = v / 100; }, null, () => { brushCfg.opacity = 1; renderDrawer(); });
      } else if (activeCat === "select") {
        const hint = document.createElement("div");
        hint.className = "fpe-hint";
        hint.textContent = "Проведите пальцем по изображению, чтобы выделить область, затем примените действие.";
        dr.appendChild(hint);

        const row = document.createElement("div");
        row.className = "fpe-row";
        [
          { id: "rect", l: "Прямоугольник" },
          { id: "ellipse", l: "Круг / Овал" },
          { id: "lasso", l: "Лассо" },
        ].forEach((t) => {
          const b = document.createElement("button");
          b.type = "button";
          b.className = `fpe-chip ${selectCfg.tool === t.id ? "is-active" : ""}`;
          b.textContent = t.l;
          b.addEventListener("click", () => { selectCfg.tool = t.id; renderDrawer(); });
          row.appendChild(b);
        });
        dr.appendChild(row);

        if (state.selection) {
          const actRow = document.createElement("div");
          actRow.className = "fpe-row-wrap";
          [
            { l: "Размыть область", fn: () => { state.selectionOps.push({ type: "blur", selection: cloneState(state.selection), strength: 65 }); pushHistory("Размытие области"); scheduleRender(); } },
            { l: "Осветлить область", fn: () => { state.selectionOps.push({ type: "brighten", selection: cloneState(state.selection) }); pushHistory("Осветление области"); scheduleRender(); } },
            { l: "Стереть область", fn: () => { state.selectionOps.push({ type: "erase", selection: cloneState(state.selection) }); pushHistory("Стирание области"); scheduleRender(); } },
            { l: "Обрезать по выделению", fn: () => {
              if (state.selection.type !== "lasso") {
                state.crop = { x: state.selection.x, y: state.selection.y, w: state.selection.w, h: state.selection.h, aspect: "custom" };
                state.selection = null;
                pushHistory("Обрезка по выделению");
                renderDrawer();
                scheduleRender();
              } else {
                mount.showToast("Для обрезки используйте прямоугольное выделение");
              }
            } },
            { l: "Снять выделение", danger: true, fn: () => { state.selection = null; renderDrawer(); scheduleRender(); } },
          ].forEach((a) => {
            const b = document.createElement("button");
            b.type = "button";
            b.className = `fpe-chip ${a.danger ? "is-danger" : ""}`;
            b.textContent = a.l;
            b.addEventListener("click", a.fn);
            actRow.appendChild(b);
          });
          dr.appendChild(actRow);
        }
      } else if (activeCat === "mask") {
        const row = document.createElement("div");
        row.className = "fpe-row";
        MASKS.forEach((m) => {
          const b = document.createElement("button");
          b.type = "button";
          b.className = `fpe-chip ${state.mask.shape === m.id ? "is-active" : ""}`;
          b.textContent = m.name;
          b.addEventListener("click", () => { state.mask.shape = m.id; pushHistory(`Маска: ${m.name}`); renderDrawer(); scheduleRender(); });
          row.appendChild(b);
        });
        dr.appendChild(row);
        if (state.mask.shape !== "none") {
          const invBtn = document.createElement("button");
          invBtn.type = "button";
          invBtn.className = `fpe-chip ${state.mask.invert ? "is-active" : ""}`;
          invBtn.style.marginBottom = "8px";
          invBtn.textContent = "Инвертировать маску";
          invBtn.addEventListener("click", () => { state.mask.invert = !state.mask.invert; pushHistory("Инверсия маски"); renderDrawer(); scheduleRender(); });
          dr.appendChild(invBtn);
          addSlider(dr, "Мягкость края", 0, 50, state.mask.feather, (v) => { state.mask.feather = v; scheduleRender(); }, () => pushHistory("Мягкость маски"), () => { state.mask.feather = 0; renderDrawer(); scheduleRender(); });
        }
      } else if (activeCat === "overlay") {
        const addBtn = document.createElement("button");
        addBtn.type = "button";
        addBtn.className = "fpe-chip is-accent";
        addBtn.style.marginBottom = "8px";
        addBtn.textContent = "+ Выбрать фото для наложения";
        addBtn.addEventListener("click", () => hiddenOverlayInput.click());
        dr.appendChild(addBtn);

        const sel = state.layers.find((l) => l.id === state.selectedLayerId && l.type === "overlay_image");
        if (sel) {
          const bRow = document.createElement("div");
          bRow.className = "fpe-row";
          BLEND_MODES.forEach((bm) => {
            const b = document.createElement("button");
            b.type = "button";
            b.className = `fpe-chip ${sel.blendMode === bm.id ? "is-active" : ""}`;
            b.textContent = bm.name;
            b.addEventListener("click", () => { sel.blendMode = bm.id; pushHistory("Режим наложения"); renderDrawer(); scheduleRender(); });
            bRow.appendChild(b);
          });
          dr.appendChild(bRow);
          addSlider(dr, "Прозрачность", 5, 100, Math.round((sel.opacity ?? 1) * 100), (v) => { sel.opacity = v / 100; scheduleRender(); }, () => pushHistory("Прозрачность слоя"), () => { sel.opacity = 1; renderDrawer(); scheduleRender(); });
          addSlider(dr, "Масштаб (%)", 20, 300, Math.round((sel.scale || 1) * 100), (v) => { sel.scale = v / 100; scheduleRender(); }, () => pushHistory("Масштаб слоя"), () => { sel.scale = 1; renderDrawer(); scheduleRender(); });
          addSlider(dr, "Поворот (°)", -180, 180, sel.rotate || 0, (v) => { sel.rotate = v; scheduleRender(); }, () => pushHistory("Поворот слоя"), () => { sel.rotate = 0; renderDrawer(); scheduleRender(); });
        } else {
          const h = document.createElement("div");
          h.className = "fpe-hint";
          h.textContent = "Добавьте фото-слой, чтобы настроить его прозрачность, масштаб и режим наложения.";
          dr.appendChild(h);
        }
      } else if (activeCat === "layers") {
        if (!state.layers.length) {
          const h = document.createElement("div");
          h.className = "fpe-hint";
          h.textContent = "Пока нет дополнительных слоёв. Добавьте текст, стикер, рисунок или наложение.";
          dr.appendChild(h);
        } else {
          const list = document.createElement("div");
          list.className = "fpe-card-list";
          for (let i = state.layers.length - 1; i >= 0; i -= 1) {
            const l = state.layers[i];
            const item = document.createElement("div");
            item.className = `fpe-layer-item ${l.id === state.selectedLayerId ? "is-active" : ""}`;
            item.innerHTML = `<div class="fpe-layer-name">${l.locked ? "🔒 " : ""}${l.name || l.type}</div>`;
            item.addEventListener("click", () => { state.selectedLayerId = l.id; renderDrawer(); scheduleRender(); });

            const acts = document.createElement("div");
            acts.className = "fpe-layer-actions";
            const mkBtn = (icName, title, fn) => {
              const b = document.createElement("button");
              b.type = "button"; b.innerHTML = core.icon(icName, 14); b.title = title;
              b.addEventListener("click", (ev) => { ev.stopPropagation(); fn(); });
              return b;
            };
            acts.append(
              mkBtn(l.visible === false ? "eye-off" : "eye", "Скрыть/показать", () => { l.visible = l.visible === false; pushHistory("Видимость слоя"); renderDrawer(); scheduleRender(); }),
              mkBtn(l.locked ? "lock" : "unlock", "Блокировка", () => { l.locked = !l.locked; pushHistory("Блокировка слоя"); renderDrawer(); scheduleRender(); }),
              mkBtn("chevron-up", "Выше", () => {
                if (i < state.layers.length - 1) {
                  [state.layers[i], state.layers[i + 1]] = [state.layers[i + 1], state.layers[i]];
                  pushHistory("Порядок слоёв"); renderDrawer(); scheduleRender();
                }
              }),
              mkBtn("chevron-down", "Ниже", () => {
                if (i > 0) {
                  [state.layers[i], state.layers[i - 1]] = [state.layers[i - 1], state.layers[i]];
                  pushHistory("Порядок слоёв"); renderDrawer(); scheduleRender();
                }
              }),
              mkBtn("copy", "Дублировать", () => {
                const copy = cloneState(l);
                copy.id = uid(l.type);
                copy.name = `${l.name || l.type} (копия)`;
                if (typeof copy.x === "number") copy.x = Math.min(0.92, copy.x + 0.04);
                if (typeof copy.y === "number") copy.y = Math.min(0.92, copy.y + 0.04);
                if (copy.type === "overlay_image" && overlayImgCache.has(l.id)) {
                  overlayImgCache.set(copy.id, overlayImgCache.get(l.id));
                }
                state.layers.push(copy);
                state.selectedLayerId = copy.id;
                pushHistory("Дублирование слоя"); renderDrawer(); scheduleRender();
              }),
              mkBtn("trash", "Удалить", () => {
                if (l.locked) { mount.showToast("Сначала разблокируйте слой"); return; }
                state.layers.splice(i, 1);
                if (state.selectedLayerId === l.id) state.selectedLayerId = null;
                pushHistory("Удаление слоя"); renderDrawer(); scheduleRender();
              })
            );
            item.appendChild(acts);
            list.appendChild(item);
          }
          if (state.layers.length >= 2) {
            const mergeBtn = document.createElement("button");
            mergeBtn.type = "button";
            mergeBtn.className = "fpe-chip";
            mergeBtn.style.marginBottom = "8px";
            mergeBtn.innerHTML = `${core.icon("merge", 14)}<span>Объединить видимые слои</span>`;
            mergeBtn.addEventListener("click", () => {
              const { w, h } = computeOutputDims(1024, null);
              const mc = document.createElement("canvas");
              mc.width = w; mc.height = h;
              const mg = mc.getContext("2d");
              state.layers.forEach((lr) => drawLayer(mg, lr, w, h, true));
              const mergedSrc = mc.toDataURL("image/png");
              const mergedLayer = {
                id: uid("ovl"),
                type: "overlay_image",
                name: "Объединённый слой",
                visible: true,
                locked: false,
                opacity: 1,
                blendMode: "source-over",
                x: 0.5,
                y: 0.5,
                scale: 1 / 0.42,
                rotate: 0,
                src: mergedSrc,
              };
              const im = new Image();
              im.onload = () => {
                overlayImgCache.set(mergedLayer.id, im);
                state.layers = state.layers.filter((lr) => lr.visible === false);
                state.layers.push(mergedLayer);
                state.selectedLayerId = mergedLayer.id;
                pushHistory("Объединение слоёв");
                renderDrawer();
                scheduleRender();
              };
              im.src = mergedSrc;
            });
            dr.appendChild(mergeBtn);
          }
          dr.appendChild(list);

          const sel = state.layers.find((l) => l.id === state.selectedLayerId);
          if (sel && !sel.locked) {
            const box = document.createElement("div");
            box.style.marginTop = "10px";
            addSlider(box, "Прозрачность", 5, 100, Math.round((sel.opacity ?? 1) * 100), (v) => { sel.opacity = v / 100; scheduleRender(); }, () => pushHistory("Прозрачность слоя"), () => { sel.opacity = 1; renderDrawer(); scheduleRender(); });
            if (sel.type !== "draw") {
              addSlider(box, "Масштаб (%)", 20, 300, Math.round((sel.scale || 1) * 100), (v) => { sel.scale = v / 100; scheduleRender(); }, () => pushHistory("Масштаб слоя"), () => { sel.scale = 1; renderDrawer(); scheduleRender(); });
              addSlider(box, "Поворот (°)", -180, 180, sel.rotate || 0, (v) => { sel.rotate = v; scheduleRender(); }, () => pushHistory("Поворот слоя"), () => { sel.rotate = 0; renderDrawer(); scheduleRender(); });
            }
            dr.appendChild(box);
          }
        }
      }
    }

    /* Загрузка исходного фото */
    const img = new Image();
    img.crossOrigin = "anonymous";
    img.onload = () => {
      sourceImg = img;
      renderDock();
      renderDrawer();
      scheduleRender();
    };
    img.onerror = () => mount.showToast("Не удалось загрузить изображение");
    img.src = ctx.mediaUrl;

    return {
      undo,
      redo,
      resetAll,
      setCompareOriginal(on) {
        compareOriginal = Boolean(on);
        scheduleRender();
      },
      setFitMode(mode) {
        fitMode = mode === "cover" ? "cover" : "contain";
        applyFrameTransform();
      },
      setViewTransform(zoom, panX, panY) {
        viewTransform = { zoom, panX, panY };
        applyFrameTransform();
      },
      applyProjectSettings(settings) {
        projectSettings = Object.assign({}, projectSettings, settings || {});
        scheduleRender();
      },
      serializeProject() {
        return cloneState(state);
      },
      restoreProject(data) {
        if (!data) return;
        state = Object.assign(makeDefaultState(), cloneState(data));
        history = [JSON.stringify(state)];
        historyIdx = 0;
        mount.updateHistoryButtons(false, false);
        syncCachedImages();
        renderDrawer();
        scheduleRender();
      },
      async exportMedia(onProgress, cfg, signal) {
        const exp = cfg || {};
        if (onProgress) onProgress("Рендеринг изображения…", 25);
        await new Promise((r) => setTimeout(r, 20));
        if (signal && signal.aborted) throw new Error("Отменено");

        const out = document.createElement("canvas");
        const maxSide = exp.resolution === "1080" ? 1080 : (exp.resolution === "2048" ? 2048 : 0);
        const prevCmp = compareOriginal;
        compareOriginal = false;
        renderToCanvas(out, maxSide, exp.aspect || projectSettings.aspect, true);
        compareOriginal = prevCmp;

        if (onProgress) onProgress("Кодирование файла…", 75);
        if (signal && signal.aborted) throw new Error("Отменено");

        const fmt = exp.format === "jpeg" ? "image/jpeg" : (exp.format === "webp" ? "image/webp" : "image/png");
        const q = exp.quality === "low" ? 0.68 : (exp.quality === "medium" ? 0.84 : 0.94);
        const ext = fmt === "image/jpeg" ? "jpg" : (fmt === "image/webp" ? "webp" : "png");

        const blob = await new Promise((resolve) => out.toBlob(resolve, fmt, q));
        if (onProgress) onProgress("Готово", 100);
        return {
          blob,
          filename: `edited_${Date.now()}.${ext}`,
          width: out.width,
          height: out.height,
        };
      },
      destroy() {
        destroyed = true;
        clearTimeout(autosaveTimer);
        if (hiddenOverlayInput.parentNode) hiddenOverlayInput.parentNode.removeChild(hiddenOverlayInput);
      },
    };
  }

  window.FrankPhotoPhotoEditor = { create };
})();
