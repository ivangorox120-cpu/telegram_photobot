/* FrankPhoto Pro Studio — полноценный модульный фоторедактор (v65)
 * Категории: Изменить, Настроить (15), Фильтры (16), Эффекты (10), Текст, Стикеры, Кисти, Маски, Ретушь, Фон, Слои.
 */
(function () {
  "use strict";

  const ADJUST_SPECS = [
    { key: "brightness", label: "Яркость", min: -100, max: 100, def: 0 },
    { key: "contrast", label: "Контраст", min: -100, max: 100, def: 0 },
    { key: "exposure", label: "Экспозиция", min: -100, max: 100, def: 0 },
    { key: "saturation", label: "Насыщенность", min: -100, max: 100, def: 0 },
    { key: "temperature", label: "Температура", min: -100, max: 100, def: 0 },
    { key: "tint", label: "Оттенок", min: -100, max: 100, def: 0 },
    { key: "highlights", label: "Светлые", min: -100, max: 100, def: 0 },
    { key: "shadows", label: "Тени", min: -100, max: 100, def: 0 },
    { key: "whites", label: "Белая точка", min: -100, max: 100, def: 0 },
    { key: "blacks", label: "Чёрная точка", min: -100, max: 100, def: 0 },
    { key: "sharpness", label: "Резкость", min: 0, max: 100, def: 0 },
    { key: "clarity", label: "Чёткость", min: 0, max: 100, def: 0 },
    { key: "grain", label: "Зернистость", min: 0, max: 100, def: 0 },
    { key: "vignette", label: "Виньетка", min: 0, max: 100, def: 0 },
    { key: "fade", label: "Выцветание", min: 0, max: 100, def: 0 },
  ];

  const FILTER_PRESETS = [
    { id: "none", name: "Оригинал", adj: {} },
    { id: "cinema", name: "Кино", adj: { contrast: 18, temperature: -10, saturation: 12, shadows: -12, vignette: 24 } },
    { id: "noir", name: "Нео-нуар", adj: { saturation: -100, contrast: 38, blacks: -20, vignette: 35 } },
    { id: "vintage", name: "Винтаж 78", adj: { temperature: 24, fade: 28, saturation: -18, grain: 22, contrast: -6 } },
    { id: "kodak", name: "Кодак Голд", adj: { temperature: 20, exposure: 8, saturation: 16, highlights: -10, grain: 14 } },
    { id: "bw_film", name: "Ч/Б Плёнка", adj: { saturation: -100, contrast: 18, grain: 26, fade: 14 } },
    { id: "analog", name: "Аналог 35mm", adj: { temperature: 12, tint: 8, fade: 20, grain: 20, shadows: 10 } },
    { id: "warm_sunset", name: "Тёплый закат", adj: { temperature: 36, saturation: 20, highlights: 10, vignette: 14 } },
    { id: "cold_ice", name: "Холодный лёд", adj: { temperature: -34, tint: -8, contrast: 12, clarity: 15 } },
    { id: "pastel", name: "Пастель", adj: { brightness: 10, contrast: -14, saturation: -12, fade: 24 } },
    { id: "old_cam", name: "Старая камера", adj: { temperature: 18, contrast: -10, fade: 34, grain: 35, vignette: 42 } },
    { id: "social_pop", name: "Соцсети Яркий", adj: { contrast: 16, saturation: 28, clarity: 22, sharpness: 18 } },
    { id: "matte", name: "Матовый", adj: { contrast: -12, blacks: 18, fade: 30 } },
    { id: "cyber", name: "Киберпанк", adj: { contrast: 26, saturation: 34, tint: 28, temperature: -16 } },
    { id: "sepia", name: "Сепия", adj: { saturation: -75, temperature: 45, fade: 15, vignette: 20 } },
    { id: "crisp", name: "Чёткий HDR", adj: { clarity: 42, sharpness: 30, shadows: 18, highlights: -16, contrast: 10 } },
  ];

  const EFFECT_PRESETS = [
    { id: "none", name: "Нет" },
    { id: "blur", name: "Размытие" },
    { id: "mosaic", name: "Мозаика" },
    { id: "dispersion", name: "Дисперсия" },
    { id: "double_exp", name: "Двойная экспоз." },
    { id: "light_leak", name: "Свет. утечка" },
    { id: "flare", name: "Блик" },
    { id: "glitch", name: "Глитч" },
    { id: "chromatic", name: "Хроматика" },
    { id: "neon", name: "Неон" },
    { id: "posterize", name: "Постеризация" },
  ];

  const STICKERS = ["🔥", "✨", "❤️", "⚡", "👑", "🎬", "📸", "🎵", "💎", "🚀", "😎", "🌟", "💥", "🎯", "🦋", "🌙"];
  const SHAPES = [
    { id: "rect", name: "Прямоуг." },
    { id: "circle", name: "Круг" },
    { id: "star", name: "Звезда" },
    { id: "arrow", name: "Стрелка" },
    { id: "line", name: "Линия" },
    { id: "frame", name: "Рамка" },
  ];
  const FONTS = [
    { id: "Inter, -apple-system, sans-serif", name: "Современный" },
    { id: "Georgia, serif", name: "Классика" },
    { id: "Impact, 'Arial Black', sans-serif", name: "Постер" },
    { id: "'Courier New', monospace", name: "Печатный" },
    { id: "'Trebuchet MS', sans-serif", name: "Заголовок" },
  ];
  const BLEND_MODES = [
    { id: "source-over", name: "Обычный" },
    { id: "multiply", name: "Умножение" },
    { id: "screen", name: "Экран" },
    { id: "overlay", name: "Перекрытие" },
    { id: "darken", name: "Затемнение" },
    { id: "lighten", name: "Осветление" },
    { id: "soft-light", name: "Мягкий свет" },
  ];

  const CATEGORIES = [
    { id: "transform", ic: "✂", label: "Изменить" },
    { id: "adjust", ic: "☀", label: "Настроить" },
    { id: "filters", ic: "🎞", label: "Фильтры" },
    { id: "effects", ic: "✦", label: "Эффекты" },
    { id: "text", ic: "T", label: "Текст" },
    { id: "stickers", ic: "☺", label: "Стикеры" },
    { id: "brush", ic: "✎", label: "Кисти" },
    { id: "mask", ic: "◯", label: "Маски" },
    { id: "retouch", ic: "🩹", label: "Ретушь" },
    { id: "bg", ic: "▦", label: "Фон" },
    { id: "layers", ic: "▤", label: "Слои" },
  ];

  function clamp255(v) {
    return v < 0 ? 0 : (v > 255 ? 255 : v);
  }

  function makeDefaultState() {
    const adj = {};
    ADJUST_SPECS.forEach((s) => { adj[s.key] = s.def; });
    return {
      transform: {
        cropRatio: "free",
        cropRect: { x: 0, y: 0, w: 1, h: 1 },
        rotate90: 0,
        straighten: 0,
        flipH: false,
        flipV: false,
        perspX: 0,
        perspY: 0,
        outW: 0,
        outH: 0,
      },
      adjust: adj,
      filter: { id: "none", intensity: 100 },
      effect: { id: "none", intensity: 55 },
      mask: { type: "none", invert: false, feather: 14, rect: { x: 0.15, y: 0.15, w: 0.7, h: 0.7 } },
      bg: { mode: "none", color: "#111827", color2: "#4f46e5", blur: 18, pad: 0, threshold: 48, removed: false },
      layers: [],
      brushStrokes: [],
      retouchOps: [],
      selectedLayerId: "",
    };
  }

  function create(ctx, mount) {
    const draftKey = `fp_photo_draft_${ctx.albumCode}_${ctx.mediaIndex}`;
    const canvas = document.createElement("canvas");
    canvas.className = "fpe-canvas";
    canvas.id = "fpePhotoCanvas";
    mount.canvasWrap.appendChild(canvas);
    const c2d = canvas.getContext("2d", { willReadFrequently: true });

    let srcImg = new Image();
    srcImg.crossOrigin = "anonymous";
    let extraImgCache = new Map();
    let doubleExpImg = null;
    let bgCustomImg = null;
    let compareOriginal = false;
    let activeCat = "adjust";
    let destroyed = false;
    let renderRaf = 0;

    // View zoom & pan
    let viewScale = 1;
    let viewTx = 0;
    let viewTy = 0;

    // Brush / retouch tool settings
    const brushCfg = { type: "round", size: 16, hardness: 80, opacity: 100, color: "#ffffff" };
    const retouchCfg = { mode: "heal", size: 26, strength: 65, cloneSrc: null };

    // State & History
    let st = makeDefaultState();
    let history = [];
    let histIdx = -1;

    function cloneState(s) {
      return JSON.parse(JSON.stringify(s));
    }
    function saveDraft() {
      try {
        localStorage.setItem(draftKey, JSON.stringify({ st, ts: Date.now() }));
      } catch (_) {}
    }
    function loadDraft() {
      try {
        const raw = JSON.parse(localStorage.getItem(draftKey) || "null");
        if (raw && raw.st && raw.st.adjust && raw.st.transform) {
          st = Object.assign(makeDefaultState(), raw.st);
        }
      } catch (_) {}
    }
    function pushHistory() {
      const snap = cloneState(st);
      history = history.slice(0, histIdx + 1);
      history.push(snap);
      if (history.length > 35) history.shift();
      histIdx = history.length - 1;
      mount.updateHistoryButtons(histIdx > 0, histIdx < history.length - 1);
      saveDraft();
    }
    function undo() {
      if (histIdx <= 0) return;
      histIdx -= 1;
      st = cloneState(history[histIdx]);
      mount.updateHistoryButtons(histIdx > 0, histIdx < history.length - 1);
      renderDrawer();
      scheduleRender();
    }
    function redo() {
      if (histIdx >= history.length - 1) return;
      histIdx += 1;
      st = cloneState(history[histIdx]);
      mount.updateHistoryButtons(histIdx > 0, histIdx < history.length - 1);
      renderDrawer();
      scheduleRender();
    }
    function resetAll() {
      st = makeDefaultState();
      viewScale = 1; viewTx = 0; viewTy = 0;
      applyViewTransform();
      pushHistory();
      renderDrawer();
      scheduleRender();
      mount.showToast("Сброшено к оригиналу");
    }

    function applyViewTransform() {
      mount.canvasWrap.style.transform = `translate3d(${viewTx}px, ${viewTy}px, 0) scale(${viewScale})`;
    }

    function getEffectiveAdjust() {
      const out = { ...st.adjust };
      const fp = FILTER_PRESETS.find((f) => f.id === st.filter.id);
      if (fp && fp.adj) {
        const mult = (Number(st.filter.intensity) || 0) / 100;
        Object.keys(fp.adj).forEach((k) => {
          out[k] = (out[k] || 0) + fp.adj[k] * mult;
        });
      }
      return out;
    }

    function renderToCanvas(targetCanvas, maxSide) {
      if (!srcImg.naturalWidth || !srcImg.naturalHeight) return;
      const cr = st.transform.cropRect || { x: 0, y: 0, w: 1, h: 1 };
      const sx = Math.round(cr.x * srcImg.naturalWidth);
      const sy = Math.round(cr.y * srcImg.naturalHeight);
      const sw = Math.max(16, Math.round(cr.w * srcImg.naturalWidth));
      const sh = Math.max(16, Math.round(cr.h * srcImg.naturalHeight));

      const rot90 = ((st.transform.rotate90 % 360) + 360) % 360;
      const swapped = rot90 === 90 || rot90 === 270;
      let baseW = swapped ? sh : sw;
      let baseH = swapped ? sw : sh;

      if (st.transform.outW > 32 && st.transform.outH > 32 && !maxSide) {
        baseW = Math.min(4096, Math.round(st.transform.outW));
        baseH = Math.min(4096, Math.round(st.transform.outH));
      }

      const padFrac = Math.max(0, Math.min(0.35, (Number(st.bg.pad) || 0) / 100));
      let outW = Math.round(baseW * (1 + padFrac * 2));
      let outH = Math.round(baseH * (1 + padFrac * 2));

      if (maxSide && Math.max(outW, outH) > maxSide) {
        const sc = maxSide / Math.max(outW, outH);
        outW = Math.max(32, Math.round(outW * sc));
        outH = Math.max(32, Math.round(outH * sc));
      }

      targetCanvas.width = outW;
      targetCanvas.height = outH;
      const g = targetCanvas.getContext("2d", { willReadFrequently: true });
      g.clearRect(0, 0, outW, outH);

      if (compareOriginal && maxSide) {
        g.drawImage(srcImg, 0, 0, outW, outH);
        return;
      }

      // 1. Фон холста (цвет, градиент, размытый исходник, своё фото)
      if (st.bg.mode === "color") {
        g.fillStyle = st.bg.color || "#111827";
        g.fillRect(0, 0, outW, outH);
      } else if (st.bg.mode === "gradient") {
        const grd = g.createLinearGradient(0, 0, outW, outH);
        grd.addColorStop(0, st.bg.color || "#111827");
        grd.addColorStop(1, st.bg.color2 || "#4f46e5");
        g.fillStyle = grd;
        g.fillRect(0, 0, outW, outH);
      } else if (st.bg.mode === "blur") {
        g.save();
        g.filter = `blur(${Math.max(4, Number(st.bg.blur) || 16)}px)`;
        g.drawImage(srcImg, sx, sy, sw, sh, -16, -16, outW + 32, outH + 32);
        g.restore();
      } else if (st.bg.mode === "image" && bgCustomImg && bgCustomImg.naturalWidth) {
        g.drawImage(bgCustomImg, 0, 0, outW, outH);
      }

      // 2. Основной слой изображения (с геометрией: поворот, выравнивание, отражение, перспектива)
      const imgCanvas = document.createElement("canvas");
      imgCanvas.width = outW;
      imgCanvas.height = outH;
      const ig = imgCanvas.getContext("2d", { willReadFrequently: true });

      const drawW = outW / (1 + padFrac * 2);
      const drawH = outH / (1 + padFrac * 2);
      ig.save();
      ig.translate(outW / 2, outH / 2);
      const skewX = (Number(st.transform.perspX) || 0) * 0.006;
      const skewY = (Number(st.transform.perspY) || 0) * 0.006;
      if (skewX || skewY) ig.transform(1, skewY, skewX, 1, 0, 0);
      ig.scale(st.transform.flipH ? -1 : 1, st.transform.flipV ? -1 : 1);
      const rad = ((rot90 + (Number(st.transform.straighten) || 0)) * Math.PI) / 180;
      ig.rotate(rad);
      const dw = swapped ? drawH : drawW;
      const dh = swapped ? drawW : drawH;
      ig.drawImage(srcImg, sx, sy, sw, sh, -dw / 2, -dh / 2, dw, dh);
      ig.restore();

      // 3. Локальное удаление фона по цвету границ (если включено)
      if (st.bg.removed) {
        const idata = ig.getImageData(0, 0, outW, outH);
        const d = idata.data;
        const corners = [
          0,
          (outW - 1) * 4,
          (outH - 1) * outW * 4,
          ((outH - 1) * outW + (outW - 1)) * 4,
        ];
        let br = 0, bgc = 0, bb = 0;
        corners.forEach((ci) => { br += d[ci]; bgc += d[ci + 1]; bb += d[ci + 2]; });
        br /= 4; bgc /= 4; bb /= 4;
        const thr = Math.max(12, Number(st.bg.threshold) || 48);
        const soft = thr * 0.35;
        for (let i = 0; i < d.length; i += 4) {
          const dist = Math.hypot(d[i] - br, d[i + 1] - bgc, d[i + 2] - bb);
          if (dist < thr) d[i + 3] = 0;
          else if (dist < thr + soft) d[i + 3] = Math.round(((dist - thr) / soft) * d[i + 3]);
        }
        ig.putImageData(idata, 0, 0);
      }

      // 4. Пиксельная цветокоррекция (15 параметров + активный фильтр + маска выделения)
      const adj = getEffectiveAdjust();
      const needsPixelPass = Object.keys(adj).some((k) => Math.abs(adj[k] || 0) > 0.5)
        || (st.effect.id && st.effect.id !== "none");
      if (needsPixelPass) {
        const origData = st.mask.type !== "none" ? ig.getImageData(0, 0, outW, outH) : null;
        const idata = ig.getImageData(0, 0, outW, outH);
        const d = idata.data;
        const expMul = Math.pow(2, (adj.exposure || 0) / 100);
        const brAdd = (adj.brightness || 0) * 1.4;
        const cFac = (259 * ((adj.contrast || 0) * 1.8 + 255)) / (255 * (259 - (adj.contrast || 0) * 1.8));
        const satMul = 1 + (adj.saturation || 0) / 100;
        const temp = (adj.temperature || 0) * 0.7;
        const tint = (adj.tint || 0) * 0.5;
        const hi = (adj.highlights || 0) * 0.55;
        const shv = (adj.shadows || 0) * 0.55;
        const wh = (adj.whites || 0) * 0.5;
        const bl = (adj.blacks || 0) * 0.5;
        const fade = Math.max(0, (adj.fade || 0) * 0.65);
        const grainAmt = Math.max(0, (adj.grain || 0) * 0.6);
        const vigAmt = Math.max(0, (adj.vignette || 0) / 100);
        const cx = outW / 2, cy = outH / 2;
        const maxDist = Math.hypot(cx, cy) || 1;

        for (let y = 0; y < outH; y++) {
          for (let x = 0; x < outW; x++) {
            const idx = (y * outW + x) * 4;
            if (d[idx + 3] === 0) continue;
            let r = d[idx] * expMul + brAdd + temp;
            let gr = d[idx + 1] * expMul + brAdd - tint;
            let b = d[idx + 2] * expMul + brAdd - temp;

            // Highlights / Shadows / Whites / Blacks
            const lum = 0.299 * r + 0.587 * gr + 0.114 * b;
            if (lum > 140) {
              const w = (lum - 140) / 115;
              const delta = hi * w + wh * w * w;
              r += delta; gr += delta; b += delta;
            } else if (lum < 115) {
              const w = (115 - lum) / 115;
              const delta = shv * w + bl * w * w;
              r += delta; gr += delta; b += delta;
            }

            // Contrast
            r = cFac * (r - 128) + 128;
            gr = cFac * (gr - 128) + 128;
            b = cFac * (b - 128) + 128;

            // Saturation
            const l2 = 0.299 * r + 0.587 * gr + 0.114 * b;
            r = l2 + (r - l2) * satMul;
            gr = l2 + (gr - l2) * satMul;
            b = l2 + (b - l2) * satMul;

            // Fade
            if (fade > 0) {
              r = r * (1 - fade / 255) + fade;
              gr = gr * (1 - fade / 255) + fade;
              b = b * (1 - fade / 255) + fade;
            }

            // Vignette
            if (vigAmt > 0) {
              const distN = Math.hypot(x - cx, y - cy) / maxDist;
              const vf = 1 - vigAmt * Math.pow(Math.max(0, distN - 0.35), 2) * 1.45;
              r *= vf; gr *= vf; b *= vf;
            }

            // Grain
            if (grainAmt > 0) {
              const n = (Math.sin(x * 12.9898 + y * 78.233) * 43758.5453) % 1;
              const gn = (n - 0.5) * grainAmt * 2;
              r += gn; gr += gn; b += gn;
            }

            d[idx] = clamp255(r);
            d[idx + 1] = clamp255(gr);
            d[idx + 2] = clamp255(b);
          }
        }

        // Sharpness / Clarity (fast 3x3 unsharp kernel)
        const sharpAmt = ((adj.sharpness || 0) + (adj.clarity || 0) * 0.6) / 120;
        if (sharpAmt > 0.05) {
          const copy = new Uint8ClampedArray(d);
          for (let y = 1; y < outH - 1; y++) {
            for (let x = 1; x < outW - 1; x++) {
              const i = (y * outW + x) * 4;
              for (let c = 0; c < 3; c++) {
                const avg = (copy[i - 4 + c] + copy[i + 4 + c] + copy[i - outW * 4 + c] + copy[i + outW * 4 + c]) * 0.25;
                d[i + c] = clamp255(copy[i + c] + (copy[i + c] - avg) * sharpAmt);
              }
            }
          }
        }

        // Effects pass
        const effInt = (Number(st.effect.intensity) || 50) / 100;
        if (st.effect.id === "chromatic") {
          const shift = Math.max(2, Math.round(outW * 0.014 * effInt));
          const copy = new Uint8ClampedArray(d);
          for (let y = 0; y < outH; y++) {
            for (let x = 0; x < outW; x++) {
              const i = (y * outW + x) * 4;
              const rx = Math.min(outW - 1, x + shift);
              const bx = Math.max(0, x - shift);
              d[i] = copy[(y * outW + rx) * 4];
              d[i + 2] = copy[(y * outW + bx) * 4 + 2];
            }
          }
        } else if (st.effect.id === "posterize") {
          const levels = Math.max(2, Math.round(10 - effInt * 7));
          const step = 255 / (levels - 1);
          for (let i = 0; i < d.length; i += 4) {
            d[i] = Math.round(d[i] / step) * step;
            d[i + 1] = Math.round(d[i + 1] / step) * step;
            d[i + 2] = Math.round(d[i + 2] / step) * step;
          }
        } else if (st.effect.id === "glitch") {
          const copy = new Uint8ClampedArray(d);
          const stripes = 10;
          for (let s = 0; s < stripes; s++) {
            const y0 = Math.floor(((s * 73) % 97) / 97 * outH);
            const sh2 = Math.max(4, Math.floor(outH * 0.03 * effInt));
            const dx = Math.round(((s % 2 === 0 ? 1 : -1) * outW * 0.05 * effInt));
            for (let y = y0; y < Math.min(outH, y0 + sh2); y++) {
              for (let x = 0; x < outW; x++) {
                const sx2 = (x + dx + outW) % outW;
                const di = (y * outW + x) * 4;
                const si = (y * outW + sx2) * 4;
                d[di] = copy[si];
                d[di + 1] = copy[di + 1];
                d[di + 2] = copy[si + 2];
              }
            }
          }
        } else if (st.effect.id === "neon") {
          const copy = new Uint8ClampedArray(d);
          for (let y = 1; y < outH - 1; y++) {
            for (let x = 1; x < outW - 1; x++) {
              const i = (y * outW + x) * 4;
              const gx = Math.abs(copy[i + 4] - copy[i - 4]);
              const gy = Math.abs(copy[i + outW * 4] - copy[i - outW * 4]);
              const edge = Math.min(255, (gx + gy) * (1.5 + effInt * 2));
              d[i] = clamp255(copy[i] * (1 - effInt * 0.6) + edge * 0.9);
              d[i + 1] = clamp255(copy[i + 1] * (1 - effInt * 0.6) + edge * 0.35);
              d[i + 2] = clamp255(copy[i + 2] * (1 - effInt * 0.6) + edge);
            }
          }
        } else if (st.effect.id === "dispersion") {
          const copy = new Uint8ClampedArray(d);
          for (let y = 0; y < outH; y++) {
            for (let x = Math.floor(outW * 0.55); x < outW; x++) {
              const t = (x - outW * 0.55) / (outW * 0.45);
              const scatter = Math.round(t * t * outW * 0.14 * effInt);
              const jx = Math.max(0, x - scatter);
              const jy = Math.max(0, Math.min(outH - 1, y + Math.round((Math.sin(x * 9 + y * 5) * scatter * 0.35))));
              const di = (y * outW + x) * 4;
              const si = (jy * outW + jx) * 4;
              d[di] = copy[si]; d[di + 1] = copy[si + 1]; d[di + 2] = copy[si + 2];
            }
          }
        }

        // Apply Mask (rect / circle + invert)
        if (origData && st.mask.type !== "none") {
          const mr = st.mask.rect;
          const mx0 = mr.x * outW, my0 = mr.y * outH, mw = mr.w * outW, mh = mr.h * outH;
          const mcx = mx0 + mw / 2, mcy = my0 + mh / 2, rx = mw / 2 || 1, ry = mh / 2 || 1;
          for (let y = 0; y < outH; y++) {
            for (let x = 0; x < outW; x++) {
              let inside = false;
              if (st.mask.type === "rect") {
                inside = x >= mx0 && x <= mx0 + mw && y >= my0 && y <= my0 + mh;
              } else if (st.mask.type === "circle") {
                const dxn = (x - mcx) / rx, dyn = (y - mcy) / ry;
                inside = (dxn * dxn + dyn * dyn) <= 1;
              }
              if (st.mask.invert) inside = !inside;
              if (!inside) {
                const i = (y * outW + x) * 4;
                d[i] = origData.data[i];
                d[i + 1] = origData.data[i + 1];
                d[i + 2] = origData.data[i + 2];
              }
            }
          }
        }
        ig.putImageData(idata, 0, 0);

        // Canvas-level effects (blur, mosaic, light_leak, flare, double_exp)
        if (st.effect.id === "blur") {
          const tmp = document.createElement("canvas");
          tmp.width = outW; tmp.height = outH;
          const tg = tmp.getContext("2d");
          tg.filter = `blur(${Math.max(1, Math.round(effInt * 14))}px)`;
          tg.drawImage(imgCanvas, 0, 0);
          ig.clearRect(0, 0, outW, outH);
          ig.drawImage(tmp, 0, 0);
        } else if (st.effect.id === "mosaic") {
          const blk = Math.max(4, Math.round(effInt * Math.max(outW, outH) * 0.04));
          const sw2 = Math.max(2, Math.round(outW / blk));
          const sh2 = Math.max(2, Math.round(outH / blk));
          const tmp = document.createElement("canvas");
          tmp.width = sw2; tmp.height = sh2;
          tmp.getContext("2d").drawImage(imgCanvas, 0, 0, sw2, sh2);
          ig.imageSmoothingEnabled = false;
          ig.drawImage(tmp, 0, 0, sw2, sh2, 0, 0, outW, outH);
          ig.imageSmoothingEnabled = true;
        } else if (st.effect.id === "light_leak") {
          const grd = ig.createRadialGradient(outW * 0.15, outH * 0.2, 10, outW * 0.15, outH * 0.2, outW * 0.8);
          grd.addColorStop(0, `rgba(255, 145, 70, ${(0.55 * effInt).toFixed(2)})`);
          grd.addColorStop(0.5, `rgba(255, 65, 130, ${(0.25 * effInt).toFixed(2)})`);
          grd.addColorStop(1, "rgba(0,0,0,0)");
          ig.save(); ig.globalCompositeOperation = "screen"; ig.fillStyle = grd; ig.fillRect(0, 0, outW, outH); ig.restore();
        } else if (st.effect.id === "flare") {
          const grd = ig.createRadialGradient(outW * 0.78, outH * 0.22, 4, outW * 0.78, outH * 0.22, outW * 0.55);
          grd.addColorStop(0, `rgba(255,255,245,${(0.9 * effInt).toFixed(2)})`);
          grd.addColorStop(0.25, `rgba(180,225,255,${(0.45 * effInt).toFixed(2)})`);
          grd.addColorStop(1, "rgba(0,0,0,0)");
          ig.save(); ig.globalCompositeOperation = "screen"; ig.fillStyle = grd; ig.fillRect(0, 0, outW, outH); ig.restore();
        } else if (st.effect.id === "double_exp" && doubleExpImg && doubleExpImg.naturalWidth) {
          ig.save();
          ig.globalCompositeOperation = "screen";
          ig.globalAlpha = Math.max(0.15, effInt * 0.85);
          ig.drawImage(doubleExpImg, 0, 0, outW, outH);
          ig.restore();
        }
      }

      // 5. Ретушь-операции (локальные: clone, heal, blur, sharpen, dodge, burn)
      (st.retouchOps || []).forEach((op) => {
        const rx = op.x * outW;
        const ry = op.y * outH;
        const rad = Math.max(6, op.size * (outW / 500));
        const str = (op.strength || 60) / 100;
        ig.save();
        ig.beginPath();
        ig.arc(rx, ry, rad, 0, Math.PI * 2);
        ig.clip();
        if (op.mode === "dodge") {
          ig.globalCompositeOperation = "screen";
          ig.fillStyle = `rgba(255,255,255,${(0.28 * str).toFixed(2)})`;
          ig.fillRect(rx - rad, ry - rad, rad * 2, rad * 2);
        } else if (op.mode === "burn") {
          ig.globalCompositeOperation = "multiply";
          ig.fillStyle = `rgba(40,40,40,${(0.32 * str).toFixed(2)})`;
          ig.fillRect(rx - rad, ry - rad, rad * 2, rad * 2);
        } else if (op.mode === "blur") {
          ig.filter = `blur(${Math.max(2, Math.round(rad * 0.3 * str))}px)`;
          ig.drawImage(imgCanvas, rx - rad, ry - rad, rad * 2, rad * 2, rx - rad, ry - rad, rad * 2, rad * 2);
        } else if (op.mode === "clone" || op.mode === "heal") {
          const sxp = (op.sx !== undefined ? op.sx : Math.max(0.05, op.x - 0.06)) * outW;
          const syp = (op.sy !== undefined ? op.sy : Math.max(0.05, op.y - 0.06)) * outH;
          ig.globalAlpha = op.mode === "heal" ? 0.72 * str : str;
          ig.drawImage(imgCanvas, sxp - rad, syp - rad, rad * 2, rad * 2, rx - rad, ry - rad, rad * 2, rad * 2);
        } else if (op.mode === "sharpen") {
          ig.filter = `contrast(${100 + Math.round(35 * str)}%)`;
          ig.drawImage(imgCanvas, rx - rad, ry - rad, rad * 2, rad * 2, rx - rad, ry - rad, rad * 2, rad * 2);
        }
        ig.restore();
      });

      g.drawImage(imgCanvas, 0, 0);

      // 6. Слой рисования (кисти / ластик)
      if (st.brushStrokes && st.brushStrokes.length) {
        const bCan = document.createElement("canvas");
        bCan.width = outW; bCan.height = outH;
        const bg2 = bCan.getContext("2d");
        st.brushStrokes.forEach((stroke) => {
          if (!stroke.points || stroke.points.length < 2) return;
          bg2.save();
          bg2.lineCap = "round";
          bg2.lineJoin = "round";
          bg2.lineWidth = Math.max(2, stroke.size * (outW / 500));
          bg2.globalAlpha = (stroke.opacity || 100) / 100;
          if (stroke.type === "eraser") {
            bg2.globalCompositeOperation = "destination-out";
            bg2.strokeStyle = "#000";
          } else {
            bg2.strokeStyle = stroke.color || "#ffffff";
            if (stroke.type === "neon") {
              bg2.shadowColor = stroke.color || "#38bdf8";
              bg2.shadowBlur = bg2.lineWidth * 1.4;
            } else if (stroke.type === "soft") {
              bg2.shadowColor = stroke.color || "#ffffff";
              bg2.shadowBlur = bg2.lineWidth * 0.9;
            } else if (stroke.type === "marker") {
              bg2.globalAlpha *= 0.45;
            }
          }
          bg2.beginPath();
          stroke.points.forEach((pt, pi) => {
            const px = pt.x * outW, py = pt.y * outH;
            if (pi === 0) bg2.moveTo(px, py);
            else bg2.lineTo(px, py);
          });
          bg2.stroke();
          bg2.restore();
        });
        g.drawImage(bCan, 0, 0);
      }

      // 7. Слои (текст, стикеры, фигуры, пользовательские изображения)
      (st.layers || []).forEach((layer) => {
        if (layer.visible === false) return;
        g.save();
        g.globalAlpha = Math.max(0, Math.min(1, (layer.opacity ?? 100) / 100));
        g.globalCompositeOperation = layer.blend || "source-over";
        const lx = (layer.x ?? 0.5) * outW;
        const ly = (layer.y ?? 0.5) * outH;
        g.translate(lx, ly);
        g.rotate(((layer.rotation || 0) * Math.PI) / 180);
        const sc = layer.scale || 1;
        g.scale(sc, sc);

        if (layer.kind === "text") {
          const fSize = Math.max(14, (layer.fontSize || 38) * (outW / 500));
          g.font = `${layer.bold ? "700" : "500"} ${fSize}px ${layer.font || FONTS[0].id}`;
          g.textAlign = layer.align || "center";
          g.textBaseline = "middle";
          const lines = String(layer.text || "Текст").split("\n");
          const lh = fSize * (layer.lineHeight || 1.2);
          if (layer.shadow) {
            g.shadowColor = "rgba(0,0,0,0.65)";
            g.shadowBlur = fSize * 0.25;
            g.shadowOffsetY = fSize * 0.08;
          }
          let fill = layer.color || "#ffffff";
          if (layer.gradient) {
            const tg = g.createLinearGradient(-fSize * 3, 0, fSize * 3, 0);
            tg.addColorStop(0, layer.color || "#38bdf8");
            tg.addColorStop(1, layer.color2 || "#ec4899");
            fill = tg;
          }
          lines.forEach((lineTxt, li) => {
            const yy = (li - (lines.length - 1) / 2) * lh;
            if (layer.bgPill) {
              const tw = g.measureText(lineTxt).width + fSize * 0.7;
              g.save();
              g.fillStyle = "rgba(0,0,0,0.68)";
              g.fillRect(-tw / 2, yy - fSize * 0.65, tw, fSize * 1.3);
              g.restore();
            }
            if (layer.strokeWidth > 0) {
              g.lineWidth = layer.strokeWidth * (outW / 500);
              g.strokeStyle = layer.strokeColor || "#000000";
              g.strokeText(lineTxt, 0, yy);
            }
            g.fillStyle = fill;
            g.fillText(lineTxt, 0, yy);
          });
        } else if (layer.kind === "sticker") {
          const sSize = Math.max(24, (layer.size || 64) * (outW / 500));
          g.font = `${sSize}px "Apple Color Emoji","Segoe UI Emoji","Noto Color Emoji",sans-serif`;
          g.textAlign = "center";
          g.textBaseline = "middle";
          g.fillText(layer.emoji || "✨", 0, 0);
        } else if (layer.kind === "shape") {
          const sz = Math.max(24, (layer.size || 110) * (outW / 500));
          g.fillStyle = layer.color || "#38bdf8";
          g.strokeStyle = layer.color || "#38bdf8";
          g.lineWidth = Math.max(3, sz * 0.08);
          if (layer.shape === "rect") {
            g.fillRect(-sz / 2, -sz * 0.35, sz, sz * 0.7);
          } else if (layer.shape === "circle") {
            g.beginPath(); g.arc(0, 0, sz / 2, 0, Math.PI * 2); g.fill();
          } else if (layer.shape === "frame") {
            g.strokeRect(-sz / 2, -sz * 0.38, sz, sz * 0.76);
          } else if (layer.shape === "line") {
            g.beginPath(); g.moveTo(-sz * 0.6, 0); g.lineTo(sz * 0.6, 0); g.stroke();
          } else if (layer.shape === "arrow") {
            g.beginPath(); g.moveTo(-sz * 0.55, 0); g.lineTo(sz * 0.45, 0); g.stroke();
            g.beginPath(); g.moveTo(sz * 0.55, 0); g.lineTo(sz * 0.25, -sz * 0.22); g.lineTo(sz * 0.25, sz * 0.22); g.closePath(); g.fill();
          } else if (layer.shape === "star") {
            g.beginPath();
            for (let k = 0; k < 10; k++) {
              const r = k % 2 === 0 ? sz * 0.5 : sz * 0.22;
              const a = (k * Math.PI) / 5 - Math.PI / 2;
              if (k === 0) g.moveTo(Math.cos(a) * r, Math.sin(a) * r);
              else g.lineTo(Math.cos(a) * r, Math.sin(a) * r);
            }
            g.closePath(); g.fill();
          }
        } else if (layer.kind === "image" && layer.src) {
          const im = extraImgCache.get(layer.src);
          if (im && im.naturalWidth) {
            const w = Math.max(40, (layer.size || 180) * (outW / 500));
            const h = w * (im.naturalHeight / im.naturalWidth);
            g.drawImage(im, -w / 2, -h / 2, w, h);
          }
        }

        // Выделение активного слоя в предпросмотре
        if (maxSide && layer.id === st.selectedLayerId && !layer.locked) {
          g.strokeStyle = "rgba(56, 189, 248, 0.9)";
          g.lineWidth = 2;
          g.setLineDash([6, 4]);
          g.strokeRect(-70, -34, 140, 68);
        }
        g.restore();
      });
    }

    function scheduleRender() {
      if (destroyed || renderRaf) return;
      renderRaf = requestAnimationFrame(() => {
        renderRaf = 0;
        renderToCanvas(canvas, 920);
      });
    }

    // Интерактивные жесты на холсте: рисование, ретушь, перетаскивание выбранного слоя, pinch-zoom
    let pointerMode = "";
    let activeStroke = null;
    let dragStart = null;
    let pinchStartDist = 0;
    let pinchStartScale = 1;

    function canvasNormCoords(clientX, clientY) {
      const r = canvas.getBoundingClientRect();
      return {
        x: Math.max(0, Math.min(1, (clientX - r.left) / (r.width || 1))),
        y: Math.max(0, Math.min(1, (clientY - r.top) / (r.height || 1))),
      };
    }

    canvas.addEventListener("pointerdown", (e) => {
      const pt = canvasNormCoords(e.clientX, e.clientY);
      if (activeCat === "brush") {
        pointerMode = "brush";
        activeStroke = {
          type: brushCfg.type,
          size: brushCfg.size,
          opacity: brushCfg.opacity,
          color: brushCfg.color,
          points: [pt],
        };
        st.brushStrokes.push(activeStroke);
        scheduleRender();
        return;
      }
      if (activeCat === "retouch") {
        pointerMode = "retouch";
        st.retouchOps.push({
          mode: retouchCfg.mode,
          x: pt.x,
          y: pt.y,
          sx: retouchCfg.cloneSrc ? retouchCfg.cloneSrc.x : Math.max(0.05, pt.x - 0.06),
          sy: retouchCfg.cloneSrc ? retouchCfg.cloneSrc.y : Math.max(0.05, pt.y - 0.06),
          size: retouchCfg.size,
          strength: retouchCfg.strength,
        });
        scheduleRender();
        return;
      }
      // Перетаскивание выбранного слоя
      const sel = st.layers.find((l) => l.id === st.selectedLayerId && !l.locked && l.visible !== false);
      if (sel) {
        pointerMode = "layer";
        dragStart = { x: pt.x, y: pt.y, ox: sel.x, oy: sel.y };
        return;
      }
      if (viewScale > 1.02) {
        pointerMode = "pan";
        dragStart = { x: e.clientX, y: e.clientY, tx: viewTx, ty: viewTy };
      }
    });

    canvas.addEventListener("pointermove", (e) => {
      if (!pointerMode) return;
      const pt = canvasNormCoords(e.clientX, e.clientY);
      if (pointerMode === "brush" && activeStroke) {
        activeStroke.points.push(pt);
        scheduleRender();
      } else if (pointerMode === "retouch") {
        st.retouchOps.push({
          mode: retouchCfg.mode,
          x: pt.x,
          y: pt.y,
          sx: retouchCfg.cloneSrc ? retouchCfg.cloneSrc.x : Math.max(0.05, pt.x - 0.06),
          sy: retouchCfg.cloneSrc ? retouchCfg.cloneSrc.y : Math.max(0.05, pt.y - 0.06),
          size: retouchCfg.size,
          strength: retouchCfg.strength,
        });
        scheduleRender();
      } else if (pointerMode === "layer" && dragStart) {
        const sel = st.layers.find((l) => l.id === st.selectedLayerId);
        if (sel) {
          sel.x = Math.max(0.02, Math.min(0.98, dragStart.ox + (pt.x - dragStart.x)));
          sel.y = Math.max(0.02, Math.min(0.98, dragStart.oy + (pt.y - dragStart.y)));
          scheduleRender();
        }
      } else if (pointerMode === "pan" && dragStart) {
        viewTx = dragStart.tx + (e.clientX - dragStart.x);
        viewTy = dragStart.ty + (e.clientY - dragStart.y);
        applyViewTransform();
      }
    });

    function endPointer() {
      if (pointerMode === "brush" || pointerMode === "retouch" || pointerMode === "layer") {
        pushHistory();
      }
      pointerMode = "";
      activeStroke = null;
      dragStart = null;
    }
    canvas.addEventListener("pointerup", endPointer);
    canvas.addEventListener("pointercancel", endPointer);

    // Двухпальцевое масштабирование холста
    mount.stage.addEventListener("touchstart", (e) => {
      if (e.touches && e.touches.length === 2) {
        pinchStartDist = Math.hypot(
          e.touches[0].clientX - e.touches[1].clientX,
          e.touches[0].clientY - e.touches[1].clientY
        ) || 1;
        pinchStartScale = viewScale;
      }
    }, { passive: true });
    mount.stage.addEventListener("touchmove", (e) => {
      if (e.touches && e.touches.length === 2 && pinchStartDist > 0) {
        const d = Math.hypot(
          e.touches[0].clientX - e.touches[1].clientX,
          e.touches[0].clientY - e.touches[1].clientY
        );
        viewScale = Math.max(1, Math.min(4, pinchStartScale * (d / pinchStartDist)));
        if (viewScale <= 1.02) { viewScale = 1; viewTx = 0; viewTy = 0; }
        applyViewTransform();
      }
    }, { passive: true });

    // Помощник добавления слайдера
    function addSlider(parent, label, min, max, value, onInput, onCommit, onReset) {
      const row = document.createElement("div");
      row.className = "fpe-slider-row";
      row.innerHTML = `<label>${label}</label><input type="range" min="${min}" max="${max}" value="${Math.round(value)}" /><span class="fpe-val">${Math.round(value)}</span><button type="button" class="fpe-icon-btn" style="width:28px;height:28px;font-size:12px;" title="Сбросить">↺</button>`;
      const rng = row.querySelector("input");
      const val = row.querySelector(".fpe-val");
      rng.addEventListener("input", () => {
        const v = Number(rng.value);
        val.textContent = String(v);
        onInput(v);
        scheduleRender();
      });
      rng.addEventListener("change", () => { if (onCommit) onCommit(Number(rng.value)); });
      row.querySelector("button").addEventListener("click", () => {
        if (onReset) onReset();
        renderDrawer();
        scheduleRender();
      });
      parent.appendChild(row);
    }

    function applyCropAspect(ratio) {
      st.transform.cropRatio = ratio;
      if (ratio === "free" || !srcImg.naturalWidth) {
        st.transform.cropRect = { x: 0, y: 0, w: 1, h: 1 };
      } else {
        const [rw, rh] = ratio.split(":").map(Number);
        const target = rw / rh;
        const cur = srcImg.naturalWidth / srcImg.naturalHeight;
        if (cur > target) {
          const nw = target / cur;
          st.transform.cropRect = { x: (1 - nw) / 2, y: 0, w: nw, h: 1 };
        } else {
          const nh = cur / target;
          st.transform.cropRect = { x: 0, y: (1 - nh) / 2, w: 1, h: nh };
        }
      }
      pushHistory();
      renderDrawer();
      scheduleRender();
    }

    function renderDock() {
      mount.dock.innerHTML = "";
      CATEGORIES.forEach((cat) => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = `fpe-cat-btn ${activeCat === cat.id ? "is-active" : ""}`;
        b.dataset.cat = cat.id;
        b.innerHTML = `<span class="fpe-cat-ic">${cat.ic}</span><span>${cat.label}</span>`;
        b.addEventListener("click", () => {
          activeCat = cat.id;
          renderDock();
          renderDrawer();
        });
        mount.dock.appendChild(b);
      });
    }

    function renderDrawer() {
      const dr = mount.drawer;
      dr.classList.remove("is-hidden");
      dr.innerHTML = "";

      if (activeCat === "transform") {
        const ratios = document.createElement("div");
        ratios.className = "fpe-scroll-row";
        ["free", "1:1", "4:5", "3:4", "9:16", "16:9"].forEach((r) => {
          const b = document.createElement("button");
          b.type = "button";
          b.className = `fpe-chip ${st.transform.cropRatio === r ? "is-active" : ""}`;
          b.textContent = r === "free" ? "Свободно" : r;
          b.addEventListener("click", () => applyCropAspect(r));
          ratios.appendChild(b);
        });
        dr.appendChild(ratios);

        const acts = document.createElement("div");
        acts.className = "fpe-row";
        [
          { t: "↺ -90°", fn: () => { st.transform.rotate90 -= 90; pushHistory(); } },
          { t: "↻ +90°", fn: () => { st.transform.rotate90 += 90; pushHistory(); } },
          { t: "⇄ Отразить Г", fn: () => { st.transform.flipH = !st.transform.flipH; pushHistory(); } },
          { t: "⇅ Отразить В", fn: () => { st.transform.flipV = !st.transform.flipV; pushHistory(); } },
        ].forEach((a) => {
          const b = document.createElement("button");
          b.type = "button"; b.className = "fpe-chip"; b.textContent = a.t;
          b.addEventListener("click", () => { a.fn(); scheduleRender(); });
          acts.appendChild(b);
        });
        dr.appendChild(acts);

        addSlider(dr, "Выравнивание", -45, 45, st.transform.straighten, (v) => { st.transform.straighten = v; }, pushHistory, () => { st.transform.straighten = 0; pushHistory(); });
        addSlider(dr, "Перспектива X", -30, 30, st.transform.perspX, (v) => { st.transform.perspX = v; }, pushHistory, () => { st.transform.perspX = 0; pushHistory(); });
        addSlider(dr, "Перспектива Y", -30, 30, st.transform.perspY, (v) => { st.transform.perspY = v; }, pushHistory, () => { st.transform.perspY = 0; pushHistory(); });
        return;
      }

      if (activeCat === "adjust") {
        ADJUST_SPECS.forEach((sp) => {
          addSlider(dr, sp.label, sp.min, sp.max, st.adjust[sp.key], (v) => { st.adjust[sp.key] = v; }, pushHistory, () => { st.adjust[sp.key] = sp.def; pushHistory(); });
        });
        return;
      }

      if (activeCat === "filters") {
        const row = document.createElement("div");
        row.className = "fpe-scroll-row";
        FILTER_PRESETS.forEach((fp) => {
          const b = document.createElement("button");
          b.type = "button";
          b.className = `fpe-chip ${st.filter.id === fp.id ? "is-active" : ""}`;
          b.textContent = fp.name;
          b.addEventListener("click", () => {
            st.filter.id = fp.id;
            pushHistory();
            renderDrawer();
            scheduleRender();
          });
          row.appendChild(b);
        });
        dr.appendChild(row);
        if (st.filter.id !== "none") {
          addSlider(dr, "Интенсивность", 0, 100, st.filter.intensity, (v) => { st.filter.intensity = v; }, pushHistory, () => { st.filter.intensity = 100; pushHistory(); });
        }
        return;
      }

      if (activeCat === "effects") {
        const row = document.createElement("div");
        row.className = "fpe-scroll-row";
        EFFECT_PRESETS.forEach((ef) => {
          const b = document.createElement("button");
          b.type = "button";
          b.className = `fpe-chip ${st.effect.id === ef.id ? "is-active" : ""}`;
          b.textContent = ef.name;
          b.addEventListener("click", () => {
            st.effect.id = ef.id;
            pushHistory();
            renderDrawer();
            scheduleRender();
          });
          row.appendChild(b);
        });
        dr.appendChild(row);
        if (st.effect.id !== "none") {
          addSlider(dr, "Сила эффекта", 0, 100, st.effect.intensity, (v) => { st.effect.intensity = v; }, pushHistory, () => { st.effect.intensity = 55; pushHistory(); });
        }
        if (st.effect.id === "double_exp") {
          const fi = document.createElement("input");
          fi.type = "file"; fi.accept = "image/*"; fi.hidden = true;
          fi.addEventListener("change", () => {
            const f = fi.files && fi.files[0];
            if (!f) return;
            const im = new Image();
            im.onload = () => { doubleExpImg = im; scheduleRender(); };
            im.src = URL.createObjectURL(f);
          });
          const btn = document.createElement("button");
          btn.type = "button"; btn.className = "fpe-chip"; btn.textContent = "+ Выбрать второе фото для наложения";
          btn.addEventListener("click", () => fi.click());
          dr.appendChild(fi); dr.appendChild(btn);
        }
        return;
      }

      if (activeCat === "text") {
        const addBtn = document.createElement("button");
        addBtn.type = "button"; addBtn.className = "fpe-chip is-active"; addBtn.textContent = "+ Добавить текст";
        addBtn.addEventListener("click", () => {
          const id = "txt_" + Date.now().toString(36);
          st.layers.push({
            id, kind: "text", text: "Новый текст", x: 0.5, y: 0.5, scale: 1, rotation: 0,
            fontSize: 42, font: FONTS[0].id, color: "#ffffff", color2: "#ec4899", bold: true,
            align: "center", strokeWidth: 2, strokeColor: "#000000", shadow: true, gradient: false, bgPill: false,
            opacity: 100, blend: "source-over", visible: true, locked: false,
          });
          st.selectedLayerId = id;
          pushHistory();
          renderDrawer();
          scheduleRender();
        });
        const topRow = document.createElement("div");
        topRow.className = "fpe-row";
        topRow.appendChild(addBtn);
        dr.appendChild(topRow);

        const sel = st.layers.find((l) => l.id === st.selectedLayerId && l.kind === "text");
        if (sel) {
          const inp = document.createElement("input");
          inp.className = "fpe-input"; inp.style.flex = "1"; inp.value = sel.text; inp.placeholder = "Введите текст (кириллица поддерживается)";
          inp.addEventListener("input", () => { sel.text = inp.value; scheduleRender(); });
          inp.addEventListener("change", pushHistory);

          const col = document.createElement("input");
          col.type = "color"; col.className = "fpe-color"; col.value = sel.color || "#ffffff";
          col.addEventListener("input", () => { sel.color = col.value; scheduleRender(); });
          col.addEventListener("change", pushHistory);

          const fontSel = document.createElement("select");
          fontSel.className = "fpe-select";
          FONTS.forEach((f) => {
            const o = document.createElement("option"); o.value = f.id; o.textContent = f.name;
            if (f.id === sel.font) o.selected = true;
            fontSel.appendChild(o);
          });
          fontSel.addEventListener("change", () => { sel.font = fontSel.value; pushHistory(); scheduleRender(); });

          const r1 = document.createElement("div"); r1.className = "fpe-row";
          r1.appendChild(inp); r1.appendChild(col); r1.appendChild(fontSel);
          dr.appendChild(r1);

          const styleRow = document.createElement("div"); styleRow.className = "fpe-scroll-row";
          [
            { t: "Жирный", k: "bold" },
            { t: "Тень", k: "shadow" },
            { t: "Градиент", k: "gradient" },
            { t: "Плашка", k: "bgPill" },
          ].forEach((tg) => {
            const b = document.createElement("button");
            b.type = "button"; b.className = `fpe-chip ${sel[tg.k] ? "is-active" : ""}`; b.textContent = tg.t;
            b.addEventListener("click", () => { sel[tg.k] = !sel[tg.k]; pushHistory(); renderDrawer(); scheduleRender(); });
            styleRow.appendChild(b);
          });
          dr.appendChild(styleRow);

          addSlider(dr, "Размер", 14, 120, sel.fontSize, (v) => { sel.fontSize = v; }, pushHistory, () => { sel.fontSize = 42; pushHistory(); });
          addSlider(dr, "Обводка", 0, 12, sel.strokeWidth, (v) => { sel.strokeWidth = v; }, pushHistory, () => { sel.strokeWidth = 2; pushHistory(); });
          addSlider(dr, "Поворот", -180, 180, sel.rotation, (v) => { sel.rotation = v; }, pushHistory, () => { sel.rotation = 0; pushHistory(); });
        }
        return;
      }

      if (activeCat === "stickers") {
        const sRow = document.createElement("div"); sRow.className = "fpe-scroll-row";
        STICKERS.forEach((em) => {
          const b = document.createElement("button");
          b.type = "button"; b.className = "fpe-chip"; b.style.fontSize = "18px"; b.textContent = em;
          b.addEventListener("click", () => {
            const id = "st_" + Date.now().toString(36);
            st.layers.push({ id, kind: "sticker", emoji: em, x: 0.5, y: 0.5, size: 72, scale: 1, rotation: 0, opacity: 100, blend: "source-over", visible: true, locked: false });
            st.selectedLayerId = id;
            pushHistory(); renderDrawer(); scheduleRender();
          });
          sRow.appendChild(b);
        });
        dr.appendChild(sRow);

        const shRow = document.createElement("div"); shRow.className = "fpe-scroll-row";
        SHAPES.forEach((sh) => {
          const b = document.createElement("button");
          b.type = "button"; b.className = "fpe-chip"; b.textContent = sh.name;
          b.addEventListener("click", () => {
            const id = "sh_" + Date.now().toString(36);
            st.layers.push({ id, kind: "shape", shape: sh.id, color: "#38bdf8", x: 0.5, y: 0.5, size: 110, scale: 1, rotation: 0, opacity: 100, blend: "source-over", visible: true, locked: false });
            st.selectedLayerId = id;
            pushHistory(); renderDrawer(); scheduleRender();
          });
          shRow.appendChild(b);
        });
        const imgInp = document.createElement("input");
        imgInp.type = "file"; imgInp.accept = "image/*"; imgInp.hidden = true;
        imgInp.addEventListener("change", () => {
          const f = imgInp.files && imgInp.files[0];
          if (!f) return;
          const u = URL.createObjectURL(f);
          const im = new Image();
          im.onload = () => {
            extraImgCache.set(u, im);
            const id = "im_" + Date.now().toString(36);
            st.layers.push({ id, kind: "image", src: u, x: 0.5, y: 0.5, size: 180, scale: 1, rotation: 0, opacity: 100, blend: "source-over", visible: true, locked: false });
            st.selectedLayerId = id;
            pushHistory(); renderDrawer(); scheduleRender();
          };
          im.src = u;
        });
        const imgBtn = document.createElement("button");
        imgBtn.type = "button"; imgBtn.className = "fpe-chip is-active"; imgBtn.textContent = "+ Своё фото";
        imgBtn.addEventListener("click", () => imgInp.click());
        shRow.appendChild(imgBtn);
        dr.appendChild(imgInp);
        dr.appendChild(shRow);
        return;
      }

      if (activeCat === "brush") {
        const bRow = document.createElement("div"); bRow.className = "fpe-scroll-row";
        [
          { id: "round", t: "Обычная" },
          { id: "soft", t: "Мягкая" },
          { id: "neon", t: "Неон" },
          { id: "marker", t: "Маркер" },
          { id: "eraser", t: "Ластик" },
        ].forEach((bt) => {
          const b = document.createElement("button");
          b.type = "button"; b.className = `fpe-chip ${brushCfg.type === bt.id ? "is-active" : ""}`; b.textContent = bt.t;
          b.addEventListener("click", () => { brushCfg.type = bt.id; renderDrawer(); });
          bRow.appendChild(b);
        });
        const col = document.createElement("input");
        col.type = "color"; col.className = "fpe-color"; col.value = brushCfg.color;
        col.addEventListener("input", () => { brushCfg.color = col.value; });
        bRow.appendChild(col);
        dr.appendChild(bRow);
        addSlider(dr, "Размер кисти", 2, 72, brushCfg.size, (v) => { brushCfg.size = v; }, null, () => { brushCfg.size = 16; });
        addSlider(dr, "Прозрачность", 10, 100, brushCfg.opacity, (v) => { brushCfg.opacity = v; }, null, () => { brushCfg.opacity = 100; });
        return;
      }

      if (activeCat === "mask") {
        const mRow = document.createElement("div"); mRow.className = "fpe-scroll-row";
        [
          { id: "none", t: "Без маски" },
          { id: "rect", t: "Прямоугольник" },
          { id: "circle", t: "Круг" },
        ].forEach((mt) => {
          const b = document.createElement("button");
          b.type = "button"; b.className = `fpe-chip ${st.mask.type === mt.id ? "is-active" : ""}`; b.textContent = mt.t;
          b.addEventListener("click", () => { st.mask.type = mt.id; pushHistory(); renderDrawer(); scheduleRender(); });
          mRow.appendChild(b);
        });
        const invBtn = document.createElement("button");
        invBtn.type = "button"; invBtn.className = `fpe-chip ${st.mask.invert ? "is-active" : ""}`; invBtn.textContent = "Инверсия";
        invBtn.addEventListener("click", () => { st.mask.invert = !st.mask.invert; pushHistory(); renderDrawer(); scheduleRender(); });
        mRow.appendChild(invBtn);
        dr.appendChild(mRow);
        if (st.mask.type !== "none") {
          addSlider(dr, "Ширина", 15, 100, st.mask.rect.w * 100, (v) => { st.mask.rect.w = v / 100; st.mask.rect.x = (1 - st.mask.rect.w) / 2; }, pushHistory, () => { st.mask.rect.w = 0.7; st.mask.rect.x = 0.15; pushHistory(); });
          addSlider(dr, "Высота", 15, 100, st.mask.rect.h * 100, (v) => { st.mask.rect.h = v / 100; st.mask.rect.y = (1 - st.mask.rect.h) / 2; }, pushHistory, () => { st.mask.rect.h = 0.7; st.mask.rect.y = 0.15; pushHistory(); });
        }
        return;
      }

      if (activeCat === "retouch") {
        const rRow = document.createElement("div"); rRow.className = "fpe-scroll-row";
        [
          { id: "heal", t: "Восстановление" },
          { id: "clone", t: "Клонирование" },
          { id: "blur", t: "Лок. размытие" },
          { id: "sharpen", t: "Лок. резкость" },
          { id: "dodge", t: "Осветление" },
          { id: "burn", t: "Затемнение" },
        ].forEach((rm) => {
          const b = document.createElement("button");
          b.type = "button"; b.className = `fpe-chip ${retouchCfg.mode === rm.id ? "is-active" : ""}`; b.textContent = rm.t;
          b.addEventListener("click", () => { retouchCfg.mode = rm.id; renderDrawer(); });
          rRow.appendChild(b);
        });
        dr.appendChild(rRow);
        addSlider(dr, "Размер кисти", 8, 70, retouchCfg.size, (v) => { retouchCfg.size = v; }, null, () => { retouchCfg.size = 26; });
        addSlider(dr, "Сила", 10, 100, retouchCfg.strength, (v) => { retouchCfg.strength = v; }, null, () => { retouchCfg.strength = 65; });
        return;
      }

      if (activeCat === "bg") {
        const row = document.createElement("div"); row.className = "fpe-scroll-row";
        const rmBtn = document.createElement("button");
        rmBtn.type = "button"; rmBtn.className = `fpe-chip ${st.bg.removed ? "is-active" : ""}`; rmBtn.textContent = st.bg.removed ? "Вернуть фон" : "Удалить фон (AI / авто)";
        rmBtn.addEventListener("click", async () => {
          if (st.bg.removed) {
            st.bg.removed = false; pushHistory(); renderDrawer(); scheduleRender(); return;
          }
          // Проверяем серверный AI-модуль; если не подключён — честно применяем локальный edge-chroma
          try {
            const blob = await new Promise((res) => canvas.toBlob(res, "image/png"));
            const fd = new FormData();
            fd.append("image", blob, "frame.png");
            const headers = {};
            if (mount.initData) headers["X-Telegram-Init-Data"] = mount.initData;
            if (mount.authToken) headers["X-Telegram-Auth-Token"] = mount.authToken;
            const resp = await fetch("/api/editor/ai/remove-bg", { method: "POST", headers, body: fd });
            const data = await resp.json().catch(() => null);
            if (data && data.configured && data.image_data_url) {
              const ni = new Image();
              ni.onload = () => { srcImg = ni; st.bg.removed = false; pushHistory(); renderDrawer(); scheduleRender(); };
              ni.src = data.image_data_url;
              return;
            }
            if (data && data.message) mount.showToast(data.message);
          } catch (_) {}
          st.bg.removed = true;
          pushHistory(); renderDrawer(); scheduleRender();
        });
        row.appendChild(rmBtn);

        [
          { id: "none", t: "Без фона" },
          { id: "color", t: "Цвет" },
          { id: "gradient", t: "Градиент" },
          { id: "blur", t: "Размытие фона" },
        ].forEach((bm) => {
          const b = document.createElement("button");
          b.type = "button"; b.className = `fpe-chip ${st.bg.mode === bm.id ? "is-active" : ""}`; b.textContent = bm.t;
          b.addEventListener("click", () => { st.bg.mode = bm.id; pushHistory(); renderDrawer(); scheduleRender(); });
          row.appendChild(b);
        });
        dr.appendChild(row);
        if (st.bg.removed) {
          addSlider(dr, "Порог фона", 12, 140, st.bg.threshold, (v) => { st.bg.threshold = v; }, pushHistory, () => { st.bg.threshold = 48; pushHistory(); });
        }
        addSlider(dr, "Поля холста %", 0, 30, st.bg.pad, (v) => { st.bg.pad = v; }, pushHistory, () => { st.bg.pad = 0; pushHistory(); });
        return;
      }

      if (activeCat === "layers") {
        if (!st.layers.length) {
          dr.innerHTML = `<div style="font-size:12.5px;color:#94a3b8;padding:6px 2px;">Добавьте текст, стикер, фигуру или фото — они появятся в списке слоёв.</div>`;
          return;
        }
        st.layers.slice().reverse().forEach((layer, revIdx) => {
          const realIdx = st.layers.length - 1 - revIdx;
          const item = document.createElement("div");
          item.className = `fpe-layer-item ${layer.id === st.selectedLayerId ? "is-selected" : ""}`;
          const label = layer.kind === "text" ? `Текст: ${(layer.text || "").slice(0, 16)}`
            : (layer.kind === "sticker" ? `Стикер ${layer.emoji}` : (layer.kind === "shape" ? `Фигура: ${layer.shape}` : "Изображение"));
          item.innerHTML = `<span style="cursor:pointer;flex:1;">${label}</span>`;
          item.querySelector("span").addEventListener("click", () => { st.selectedLayerId = layer.id; renderDrawer(); scheduleRender(); });

          const ctrls = document.createElement("div");
          ctrls.style.display = "flex"; ctrls.style.gap = "4px";
          [
            { t: layer.visible === false ? "○" : "●", title: "Видимость", fn: () => { layer.visible = layer.visible === false; } },
            { t: layer.locked ? "🔒" : "🔓", title: "Блокировка", fn: () => { layer.locked = !layer.locked; } },
            { t: "↑", title: "Выше", fn: () => { if (realIdx < st.layers.length - 1) { [st.layers[realIdx], st.layers[realIdx + 1]] = [st.layers[realIdx + 1], st.layers[realIdx]]; } } },
            { t: "⧉", title: "Дублировать", fn: () => { const cp = cloneState(layer); cp.id = "cp_" + Date.now().toString(36); cp.x = Math.min(0.9, (cp.x || 0.5) + 0.05); st.layers.push(cp); st.selectedLayerId = cp.id; } },
            { t: "✕", title: "Удалить", fn: () => { st.layers.splice(realIdx, 1); if (st.selectedLayerId === layer.id) st.selectedLayerId = ""; } },
          ].forEach((ac) => {
            const b = document.createElement("button");
            b.type = "button"; b.className = "fpe-icon-btn"; b.style.width = "28px"; b.style.height = "28px"; b.style.fontSize = "12px";
            b.textContent = ac.t; b.title = ac.title;
            b.addEventListener("click", () => { ac.fn(); pushHistory(); renderDrawer(); scheduleRender(); });
            ctrls.appendChild(b);
          });
          item.appendChild(ctrls);
          dr.appendChild(item);
        });

        const sel = st.layers.find((l) => l.id === st.selectedLayerId);
        if (sel) {
          addSlider(dr, "Прозрачность", 5, 100, sel.opacity ?? 100, (v) => { sel.opacity = v; }, pushHistory, () => { sel.opacity = 100; pushHistory(); });
          const bSel = document.createElement("select"); bSel.className = "fpe-select";
          BLEND_MODES.forEach((bm) => {
            const o = document.createElement("option"); o.value = bm.id; o.textContent = `Наложение: ${bm.name}`;
            if (bm.id === sel.blend) o.selected = true;
            bSel.appendChild(o);
          });
          bSel.addEventListener("change", () => { sel.blend = bSel.value; pushHistory(); scheduleRender(); });
          dr.appendChild(bSel);
        }
      }
    }

    loadDraft();
    renderDock();
    renderDrawer();

    srcImg.onload = () => {
      pushHistory();
      scheduleRender();
    };
    srcImg.onerror = () => {
      mount.showToast("Не удалось загрузить исходное изображение");
    };
    srcImg.src = ctx.mediaUrl;

    return {
      undo,
      redo,
      resetAll,
      setCompareOriginal(on) {
        compareOriginal = Boolean(on);
        scheduleRender();
      },
      clearDraft() {
        try { localStorage.removeItem(draftKey); } catch (_) {}
      },
      async exportMedia(onProgress) {
        if (onProgress) onProgress("Экспорт в высоком качестве…");
        const outCanvas = document.createElement("canvas");
        compareOriginal = false;
        renderToCanvas(outCanvas, 0);
        const blob = await new Promise((resolve) => outCanvas.toBlob(resolve, "image/png", 0.96));
        return {
          blob,
          filename: `edited_${ctx.albumCode}_${ctx.mediaIndex}.png`,
          width: outCanvas.width,
          height: outCanvas.height,
        };
      },
      destroy() {
        destroyed = true;
        if (renderRaf) cancelAnimationFrame(renderRaf);
        extraImgCache.forEach((_, u) => { try { URL.revokeObjectURL(u); } catch (_) {} });
        extraImgCache.clear();
        canvas.width = 1; canvas.height = 1;
      },
    };
  }

  window.FrankPhotoPhotoEditor = { create };
})();
