/* FrankPhoto Studio Pro v72 — многодорожечный видеоредактор уровня CapCut */
(function () {
  "use strict";

  const TRANSITIONS = [
    { id: "none", name: "Нет" },
    { id: "dissolve", name: "Растворение" },
    { id: "fade_black", name: "Затемнение" },
    { id: "fade_white", name: "Осветление" },
    { id: "slide_left", name: "Сдвиг" },
    { id: "blur", name: "Размытие" },
    { id: "zoom", name: "Масштаб" },
  ];

  const SPEED_CURVES = [
    { id: "linear", name: "Обычная", pts: [1, 1, 1, 1, 1] },
    { id: "montage", name: "Монтаж", pts: [1.8, 0.6, 1.5, 0.7, 1.6] },
    { id: "hero", name: "Герой", pts: [2.0, 1.5, 0.4, 1.5, 2.0] },
    { id: "bullet", name: "Пуля", pts: [2.2, 0.35, 0.35, 1.8, 2.0] },
    { id: "ramp_up", name: "Разгон", pts: [0.5, 0.8, 1.2, 1.8, 2.5] },
    { id: "ramp_down", name: "Замедление", pts: [2.2, 1.6, 1.1, 0.6, 0.4] },
  ];

  const ANIM_IN = [
    { id: "none", name: "Нет" },
    { id: "fade", name: "Проявление" },
    { id: "zoom_in", name: "Приближение" },
    { id: "slide_up", name: "Выезд снизу" },
    { id: "slide_left", name: "Выезд слева" },
  ];

  const ANIM_OUT = [
    { id: "none", name: "Нет" },
    { id: "fade", name: "Исчезновение" },
    { id: "zoom_out", name: "Отдаление" },
    { id: "slide_down", name: "Уход вниз" },
  ];

  const FONTS = [
    { id: "sans-serif", name: "Стандарт" },
    { id: "Georgia, serif", name: "Классика" },
    { id: "Impact, 'Arial Black', sans-serif", name: "Плакат" },
    { id: "'Courier New', monospace", name: "Моно" },
  ];

  const STICKERS = ["🔥", "✨", "❤️", "⚡", "🎬", "🎵", "👑", "🚀", "💥", "⭐", "🎯", "🦋"];

  const CATEGORIES = [
    { id: "edit", icon: "✂", label: "Монтаж" },
    { id: "speed", icon: "⚡", label: "Скорость" },
    { id: "anim", icon: "◆", label: "Анимация" },
    { id: "audio", icon: "🎵", label: "Аудио" },
    { id: "text", icon: "T", label: "Текст" },
    { id: "subs", icon: "CC", label: "Субтитры" },
    { id: "stickers", icon: "★", label: "Стикеры" },
    { id: "effects", icon: "✨", label: "Эффекты" },
    { id: "filters", icon: "🎨", label: "Фильтры" },
    { id: "color", icon: "☀", label: "Цвет" },
    { id: "transitions", icon: "⇄", label: "Переходы" },
    { id: "crop", icon: "▭", label: "Кадр" },
    { id: "layers", icon: "☰", label: "Слои" },
  ];

  function uid(p) {
    return `${p}_${Math.random().toString(36).slice(2, 8)}_${Date.now().toString(36)}`;
  }

  function fmtTimecode(sec) {
    const s = Math.max(0, Number(sec) || 0);
    const m = Math.floor(s / 60);
    const rem = Math.floor(s % 60);
    const cs = Math.floor((s - Math.floor(s)) * 100);
    return `${String(m).padStart(2, "0")}:${String(rem).padStart(2, "0")}.${String(cs).padStart(2, "0")}`;
  }

  function evalCurveAt(pts, u) {
    if (!pts || pts.length < 2) return 1;
    const t = Math.max(0, Math.min(1, u)) * (pts.length - 1);
    const i = Math.min(pts.length - 2, Math.floor(t));
    const f = t - i;
    return pts[i] * (1 - f) + pts[i + 1] * f;
  }

  function avgCurveSpeed(pts) {
    if (!pts || !pts.length) return 1;
    let sum = 0;
    for (let i = 0; i < pts.length; i += 1) sum += pts[i];
    return Math.max(0.25, sum / pts.length);
  }

  function smoothstep(t) {
    const x = Math.max(0, Math.min(1, t));
    return x * x * (3 - 2 * x);
  }

  function parseSrtOrVtt(raw) {
    const cues = [];
    const blocks = String(raw || "").replace(/\r/g, "").split(/\n\n+/);
    const toSec = (ts) => {
      const m = ts.trim().match(/(?:(\d+):)?(\d{1,2}):(\d{1,2})[.,](\d{1,3})/);
      if (!m) return 0;
      const hh = Number(m[1] || 0), mm = Number(m[2] || 0), ss = Number(m[3] || 0);
      const ms = Number(String(m[4] || "0").padEnd(3, "0"));
      return hh * 3600 + mm * 60 + ss + ms / 1000;
    };
    blocks.forEach((b) => {
      const lines = b.split("\n").map((x) => x.trim()).filter(Boolean);
      const idx = lines.findIndex((l) => l.includes("-->"));
      if (idx < 0) return;
      const parts = lines[idx].split("-->");
      const start = toSec(parts[0]);
      const end = toSec(parts[1]);
      const text = lines.slice(idx + 1).join(" ").trim();
      if (text && end > start) cues.push({ id: uid("sub"), start, end, text });
    });
    return cues;
  }

  function create(ctx, mount) {
    const core = window.FrankPhotoStudioCore;
    let destroyed = false;
    let activeCat = null;
    let compareOriginal = false;
    let fitMode = "contain";
    let viewTransform = { zoom: 1, panX: 0, panY: 0 };
    let projectSettings = mount.getProjectSettings ? mount.getProjectSettings() : { aspect: "orig", fps: 30, bgColor: "#000000" };

    /* Основное состояние проекта */
    function makeInitialState(dur) {
      const d = Math.max(0.5, Number(dur) || 5);
      return {
        clips: [{
          id: uid("clip"),
          kind: "video", // video | freeze | image
          label: "Клип 1",
          srcUrl: ctx.mediaUrl,
          start: 0,
          end: d,
          srcDur: d,
          speed: 1,
          speedCurveId: "linear",
          speedCurve: [1, 1, 1, 1, 1],
          volume: 1,
          muted: false,
          transition: "none",
          transitionDur: 0.5,
          animIn: "none",
          animOut: "none",
          rotate90: 0,
          flipH: false,
          keyframes: [], // { t (0..1), x, y, scale, rotate, opacity }
        }],
        selectedClipId: null,
        clipboardClip: null,
        pips: [], // { id, kind:'image'|'video', name, srcUrl, start, end, x, y, scale, opacity, visible, locked }
        texts: [], // { id, text, start, end, x, y, font, fontSize, color, strokeColor, strokeWidth, shadow, align, rotate, opacity, anim, visible, locked }
        stickers: [], // { id, emoji, start, end, x, y, size, rotate, opacity, visible, locked }
        subtitles: [], // { id, text, start, end }
        audioTracks: [], // { id, kind:'music'|'voice'|'sfx'|'extracted', name, srcUrl, offset, trimStart, trimEnd, srcDur, volume, fadeIn, fadeOut, pan, muted, peaks:[] }
        selectedItem: null, // { type:'pip'|'text'|'sticker'|'sub'|'audio', id }
        trackMuted: { video: false, pip: false, text: false, sticker: false, sub: false, audio: false },
        color: core ? core.defaultColorState() : { brightness: 0, contrast: 0, saturation: 0, temperature: 0, tint: 0, exposure: 0, highlights: 0, shadows: 0, sharpness: 0, vignette: 0 },
        filterId: "none",
        filterIntensity: 100,
        effectId: "none",
        effectStrength: 55,
        aspect: "orig",
        zoomPxPerSec: 54,
        magneticSnap: true,
      };
    }

    let state = makeInitialState(5);
    state.selectedClipId = state.clips[0].id;
    let history = [JSON.stringify(state)];
    let historyIdx = 0;

    let playing = false;
    let currentTl = 0;
    let rafId = 0;
    let lastFrameTs = 0;
    let activeSrcUrl = ctx.mediaUrl;
    let voiceRecorder = null;
    let voiceChunks = [];
    let voiceTimerId = 0;
    let voiceStartMs = 0;
    let audioRuntime = new Map(); // id -> { el, ctx, src, gain, panner }
    const thumbCache = new Map(); // key -> dataUrl
    let thumbQueueBusy = false;
    const blobUrlsToRevoke = [];

    /* DOM-структура сцены */
    const frame = document.createElement("div");
    frame.className = "fpe-viewport-frame";
    const videoBox = document.createElement("div");
    videoBox.className = "fpe-video-box";
    const vid = document.createElement("video");
    vid.id = "fpeVideoNative";
    vid.className = "fpe-video-native";
    vid.playsInline = true;
    vid.preload = "metadata";
    vid.crossOrigin = "anonymous";
    vid.src = ctx.mediaUrl;

    const freezeImg = document.createElement("img");
    freezeImg.className = "fpe-video-freeze-img";
    freezeImg.alt = "";

    const fxLayer = document.createElement("div");
    fxLayer.className = "fpe-video-fx-layer";

    const transVeil = document.createElement("div");
    transVeil.className = "fpe-video-transition-veil";

    const ovlLayer = document.createElement("div");
    ovlLayer.className = "fpe-video-overlay-layer";

    videoBox.append(vid, freezeImg, fxLayer, transVeil, ovlLayer);
    frame.appendChild(videoBox);
    mount.canvasWrap.innerHTML = "";
    mount.canvasWrap.appendChild(frame);

    /* Скрытые input'ы для добавления музыки, замены клипа и PIP */
    const hiddenFileInput = document.createElement("input");
    hiddenFileInput.type = "file";
    hiddenFileInput.style.display = "none";
    mount.overlay.appendChild(hiddenFileInput);
    let pendingFilePurpose = null;

    hiddenFileInput.addEventListener("change", async () => {
      const f = hiddenFileInput.files && hiddenFileInput.files[0];
      hiddenFileInput.value = "";
      if (!f || !pendingFilePurpose) return;
      const url = URL.createObjectURL(f);
      blobUrlsToRevoke.push(url);
      const purpose = pendingFilePurpose;
      pendingFilePurpose = null;

      if (purpose === "music") {
        const dur = await probeMediaDuration(url, "audio");
        const peaks = core ? await core.extractWaveformPeaks(f, 48) : [];
        const tr = {
          id: uid("aud"),
          kind: "music",
          name: f.name.slice(0, 22),
          srcUrl: url,
          offset: currentTl,
          trimStart: 0,
          trimEnd: Math.max(0.5, dur),
          srcDur: Math.max(0.5, dur),
          volume: 0.75,
          fadeIn: 0.3,
          fadeOut: 0.5,
          pan: 0,
          muted: false,
          peaks,
        };
        state.audioTracks.push(tr);
        state.selectedItem = { type: "audio", id: tr.id };
        pushHistory("Добавлена музыка");
        renderTimeline();
        renderDrawer();
      } else if (purpose === "replace_clip") {
        const c = getSelectedClip();
        if (!c) return;
        const isImg = f.type.startsWith("image/");
        if (isImg) {
          c.kind = "image";
          c.srcUrl = url;
          c.start = 0;
          c.end = 3;
          c.srcDur = 3;
          c.label = f.name.slice(0, 16);
        } else {
          const dur = await probeMediaDuration(url, "video");
          c.kind = "video";
          c.srcUrl = url;
          c.start = 0;
          c.end = Math.max(0.5, dur);
          c.srcDur = Math.max(0.5, dur);
          c.label = f.name.slice(0, 16);
        }
        pushHistory("Замена клипа");
        seekTimeline(currentTl);
        renderTimeline();
        renderDrawer();
      } else if (purpose === "add_pip") {
        const isImg = f.type.startsWith("image/");
        const dur = isImg ? 3 : await probeMediaDuration(url, "video");
        const pip = {
          id: uid("pip"),
          kind: isImg ? "image" : "video",
          name: f.name.slice(0, 18),
          srcUrl: url,
          start: currentTl,
          end: Math.min(totalDuration(), currentTl + Math.min(4, dur)),
          x: 0.74,
          y: 0.24,
          scale: 0.34,
          opacity: 1,
          visible: true,
          locked: false,
        };
        state.pips.push(pip);
        state.selectedItem = { type: "pip", id: pip.id };
        pushHistory("Наложение (PIP)");
        renderTimeline();
        renderOverlays();
        renderDrawer();
      }
    });

    function probeMediaDuration(url, kind) {
      return new Promise((resolve) => {
        const el = document.createElement(kind === "audio" ? "audio" : "video");
        el.preload = "metadata";
        const done = (v) => { el.src = ""; resolve(Number.isFinite(v) && v > 0 ? v : 3); };
        el.onloadedmetadata = () => done(el.duration);
        el.onerror = () => done(3);
        el.src = url;
      });
    }

    function clone(o) { return JSON.parse(JSON.stringify(o)); }

    let autosaveTimer = null;
    function pushHistory(label) {
      const snap = JSON.stringify(state);
      if (snap === history[historyIdx]) return;
      history = history.slice(0, historyIdx + 1);
      history.push(snap);
      if (history.length > 40) history.shift();
      historyIdx = history.length - 1;
      mount.updateHistoryButtons(historyIdx > 0, historyIdx < history.length - 1);
      if (mount.setDirty) mount.setDirty(true, label || "Изменено");
      clearTimeout(autosaveTimer);
      autosaveTimer = setTimeout(() => {
        if (!destroyed && mount.saveProjectNow) mount.saveProjectNow();
      }, 1500);
    }

    function undo() {
      if (historyIdx <= 0) return;
      stopPlayback();
      historyIdx -= 1;
      state = JSON.parse(history[historyIdx]);
      mount.updateHistoryButtons(historyIdx > 0, historyIdx < history.length - 1);
      if (mount.setDirty) mount.setDirty(historyIdx > 0, "Отменено");
      seekTimeline(Math.min(currentTl, totalDuration()));
      renderTimeline();
      renderDrawer();
    }

    function redo() {
      if (historyIdx >= history.length - 1) return;
      stopPlayback();
      historyIdx += 1;
      state = JSON.parse(history[historyIdx]);
      mount.updateHistoryButtons(historyIdx > 0, historyIdx < history.length - 1);
      if (mount.setDirty) mount.setDirty(true, "Повторено");
      seekTimeline(Math.min(currentTl, totalDuration()));
      renderTimeline();
      renderDrawer();
    }

    function resetAll() {
      stopPlayback();
      const d = Number.isFinite(vid.duration) && vid.duration > 0 ? vid.duration : 5;
      state = makeInitialState(d);
      state.selectedClipId = state.clips[0].id;
      currentTl = 0;
      pushHistory("Сброс проекта");
      seekTimeline(0);
      renderTimeline();
      renderDrawer();
    }

    function clipEffectiveSpeed(clip) {
      const base = Math.max(0.25, Number(clip.speed) || 1);
      if (clip.speedCurveId && clip.speedCurveId !== "linear" && clip.speedCurve) {
        return Math.max(0.25, base * avgCurveSpeed(clip.speedCurve));
      }
      return base;
    }

    function clipDuration(clip) {
      if (clip.kind === "freeze" || clip.kind === "image") {
        return Math.max(0.2, (clip.end - clip.start));
      }
      return Math.max(0.15, (clip.end - clip.start) / clipEffectiveSpeed(clip));
    }

    function totalDuration() {
      let sum = 0;
      state.clips.forEach((c) => { sum += clipDuration(c); });
      return Math.max(0.2, sum);
    }

    function getSelectedClip() {
      return state.clips.find((c) => c.id === state.selectedClipId) || state.clips[0] || null;
    }

    function locateAt(tlSec) {
      let acc = 0;
      for (let i = 0; i < state.clips.length; i += 1) {
        const c = state.clips[i];
        const dur = clipDuration(c);
        if (tlSec <= acc + dur || i === state.clips.length - 1) {
          const localTl = Math.max(0, Math.min(dur, tlSec - acc));
          const u = dur > 0 ? localTl / dur : 0;
          const instantSpeed = Math.max(0.25, Math.min(4, (c.speed || 1) * evalCurveAt(c.speedCurve, u)));
          const srcTime = c.kind === "video"
            ? Math.min(c.end, c.start + localTl * clipEffectiveSpeed(c))
            : c.start;
          return { clip: c, index: i, clipStartTl: acc, localTl, dur, u, instantSpeed, srcTime };
        }
        acc += dur;
      }
      return null;
    }

    /* Интерполяция ключевых кадров (keyframes) + анимаций входа/выхода */
    function evalClipTransform(clip, localTl, dur) {
      let x = 0, y = 0, scale = 1, rotate = clip.rotate90 || 0, opacity = 1;
      const u = dur > 0 ? localTl / dur : 0;

      if (clip.keyframes && clip.keyframes.length) {
        const kfs = clip.keyframes.slice().sort((a, b) => a.t - b.t);
        if (u <= kfs[0].t) {
          x = kfs[0].x; y = kfs[0].y; scale = kfs[0].scale; rotate += kfs[0].rotate; opacity = kfs[0].opacity;
        } else if (u >= kfs[kfs.length - 1].t) {
          const last = kfs[kfs.length - 1];
          x = last.x; y = last.y; scale = last.scale; rotate += last.rotate; opacity = last.opacity;
        } else {
          for (let i = 0; i < kfs.length - 1; i += 1) {
            const a = kfs[i], b = kfs[i + 1];
            if (u >= a.t && u <= b.t) {
              const f = smoothstep((u - a.t) / Math.max(0.0001, b.t - a.t));
              x = a.x + (b.x - a.x) * f;
              y = a.y + (b.y - a.y) * f;
              scale = a.scale + (b.scale - a.scale) * f;
              rotate += a.rotate + (b.rotate - a.rotate) * f;
              opacity = a.opacity + (b.opacity - a.opacity) * f;
              break;
            }
          }
        }
      }

      const animWin = Math.min(0.6, dur * 0.35);
      if (clip.animIn && clip.animIn !== "none" && localTl < animWin) {
        const p = smoothstep(localTl / Math.max(0.05, animWin));
        if (clip.animIn === "fade") opacity *= p;
        else if (clip.animIn === "zoom_in") scale *= (0.72 + 0.28 * p);
        else if (clip.animIn === "slide_up") y += (1 - p) * 28;
        else if (clip.animIn === "slide_left") x += (1 - p) * 28;
      }
      if (clip.animOut && clip.animOut !== "none" && localTl > dur - animWin) {
        const p = smoothstep((dur - localTl) / Math.max(0.05, animWin));
        if (clip.animOut === "fade") opacity *= p;
        else if (clip.animOut === "zoom_out") scale *= (0.75 + 0.25 * p);
        else if (clip.animOut === "slide_down") y += (1 - p) * 28;
      }
      return { x, y, scale, rotate, opacity };
    }

    function resizeVideoBox() {
      const stW = mount.stage.clientWidth - 20;
      const stH = mount.stage.clientHeight - 20;
      if (stW <= 0 || stH <= 0) return;
      const asp = state.aspect || projectSettings.aspect || "orig";
      let ratio = (vid.videoWidth && vid.videoHeight) ? (vid.videoWidth / vid.videoHeight) : (9 / 16);
      if (asp && asp !== "orig" && asp.includes(":")) {
        const [aw, ah] = asp.split(":").map(Number);
        if (aw > 0 && ah > 0) ratio = aw / ah;
      }
      let w = stW, h = stW / ratio;
      if (h > stH) { h = stH; w = stH * ratio; }
      videoBox.style.width = `${Math.max(120, Math.round(w))}px`;
      videoBox.style.height = `${Math.max(120, Math.round(h))}px`;
      videoBox.style.background = projectSettings.bgColor || "#000000";
      videoBox.classList.toggle("is-fill", fitMode === "cover");
      frame.style.transform = `translate(${viewTransform.panX}px, ${viewTransform.panY}px) scale(${viewTransform.zoom})`;
    }

    function applyVisualsAt(tlSec) {
      const loc = locateAt(tlSec);
      if (!loc) return;
      const { clip, localTl, dur } = loc;

      /* Фильтр и цветокоррекция */
      if (compareOriginal) {
        vid.style.filter = "none";
        freezeImg.style.filter = "none";
        fxLayer.innerHTML = "";
        fxLayer.style.background = "none";
      } else {
        const eff = core.computeEffectiveColor(state.color, state.filterId, state.filterIntensity);
        let cssFilter = core.buildCssFilterFromColor(eff, state.effectId, state.effectStrength);

        /* Переход на границе клипа */
        const tr = clip.transition || "none";
        const trDur = Math.min(dur * 0.45, Number(clip.transitionDur) || 0.5);
        transVeil.style.opacity = "0";
        transVeil.style.background = "transparent";
        let trTx = 0, trScale = 1, trOp = 1;
        if (tr !== "none" && localTl < trDur && loc.index > 0) {
          const p = smoothstep(localTl / Math.max(0.05, trDur));
          if (tr === "dissolve") trOp = p;
          else if (tr === "fade_black") { transVeil.style.background = "#000"; transVeil.style.opacity = String(1 - p); }
          else if (tr === "fade_white") { transVeil.style.background = "#fff"; transVeil.style.opacity = String(1 - p); }
          else if (tr === "slide_left") trTx = (1 - p) * 100;
          else if (tr === "blur") cssFilter += ` blur(${((1 - p) * 10).toFixed(1)}px)`;
          else if (tr === "zoom") trScale = 1 + (1 - p) * 0.35;
        }

        const tf = evalClipTransform(clip, localTl, dur);
        const flipX = clip.flipH ? -1 : 1;
        const tStr = `translate(${(tf.x + trTx).toFixed(1)}%, ${tf.y.toFixed(1)}%) scale(${(tf.scale * trScale * flipX).toFixed(3)}, ${(tf.scale * trScale).toFixed(3)}) rotate(${tf.rotate.toFixed(1)}deg)`;
        const finalOp = Math.max(0, Math.min(1, tf.opacity * trOp));

        vid.style.filter = cssFilter;
        vid.style.transform = tStr;
        vid.style.opacity = state.trackMuted.video ? "0" : String(finalOp);
        freezeImg.style.filter = cssFilter;
        freezeImg.style.transform = tStr;
        freezeImg.style.opacity = state.trackMuted.video ? "0" : String(finalOp);

        /* Виньетка и визуальные оверлеи эффектов */
        const vig = Math.max(0, Math.min(100, eff.vignette || 0)) / 100;
        const st = Math.max(0, Math.min(100, state.effectStrength || 55)) / 100;
        const layers = [];
        if (vig > 0.02) layers.push(`radial-gradient(circle, transparent 42%, rgba(0,0,0,${(vig * 0.85).toFixed(2)}) 100%)`);
        if (state.effectId === "light_leak" && st > 0) layers.push(`radial-gradient(circle at 14% 18%, rgba(255,168,76,${(0.55 * st).toFixed(2)}), rgba(255,76,138,${(0.22 * st).toFixed(2)}) 45%, transparent 72%)`);
        if (state.effectId === "glitch" && st > 0) layers.push(`repeating-linear-gradient(0deg, rgba(255,0,90,${(0.14 * st).toFixed(2)}) 0px, transparent 3px, rgba(0,220,255,${(0.14 * st).toFixed(2)}) 6px)`);
        if ((state.effectId === "noise" || state.effectId === "grain") && st > 0) layers.push(`repeating-radial-gradient(circle at 20% 30%, rgba(255,255,255,${(0.08 * st).toFixed(2)}) 0 1px, transparent 1px 3px)`);
        fxLayer.style.background = layers.join(", ") || "none";
        if (state.effectId === "cinema_bars" && st > 0) {
          const bh = Math.round(12 * st);
          fxLayer.style.boxShadow = `inset 0 ${bh}px 0 #000, inset 0 -${bh}px 0 #000`;
        } else {
          fxLayer.style.boxShadow = "none";
        }
      }

      /* Переключение видео vs замороженный кадр/фото */
      if (clip.kind === "freeze" || clip.kind === "image") {
        freezeImg.src = clip.srcUrl;
        freezeImg.style.display = "block";
        vid.style.visibility = "hidden";
      } else {
        freezeImg.style.display = "none";
        vid.style.visibility = "visible";
        if (activeSrcUrl !== clip.srcUrl) {
          activeSrcUrl = clip.srcUrl;
          vid.src = clip.srcUrl;
        }
        vid.muted = Boolean(clip.muted || state.trackMuted.video);
        vid.volume = Math.max(0, Math.min(1, Number(clip.volume ?? 1)));
      }
    }

    /* Отрисовка оверлеев (PIP, текст, стикеры, субтитры) с перетаскиванием пальцем */
    function renderOverlays() {
      ovlLayer.innerHTML = "";
      if (compareOriginal) return;
      const t = currentTl;

      /* PIP слои */
      if (!state.trackMuted.pip) {
        state.pips.forEach((p) => {
          if (p.visible === false || t < p.start || t > p.end) return;
          const el = document.createElement("div");
          el.className = `fpe-stage-pip ${state.selectedItem && state.selectedItem.id === p.id ? "is-selected" : ""}`;
          el.style.left = `${(p.x * 100).toFixed(1)}%`;
          el.style.top = `${(p.y * 100).toFixed(1)}%`;
          el.style.width = `${Math.round((p.scale || 0.34) * 100)}%`;
          el.style.opacity = String(p.opacity ?? 1);
          el.innerHTML = p.kind === "video"
            ? `<video src="${p.srcUrl}" muted playsinline></video>`
            : `<img src="${p.srcUrl}" alt="" />`;
          bindDraggableOverlay(el, p, "pip");
          ovlLayer.appendChild(el);
        });
      }

      /* Текст */
      if (!state.trackMuted.text) {
        state.texts.forEach((tx) => {
          if (tx.visible === false || t < tx.start || t > tx.end) return;
          const el = document.createElement("div");
          el.className = `fpe-stage-item ${state.selectedItem && state.selectedItem.id === tx.id ? "is-selected" : ""}`;
          el.style.left = `${(tx.x * 100).toFixed(1)}%`;
          el.style.top = `${(tx.y * 100).toFixed(1)}%`;
          el.style.fontFamily = tx.font || "sans-serif";
          el.style.fontSize = `${Math.max(12, Math.round((tx.fontSize || 26) * 0.72))}px`;
          el.style.fontWeight = "800";
          el.style.color = tx.color || "#ffffff";
          el.style.textAlign = tx.align || "center";
          el.style.opacity = String(tx.opacity ?? 1);
          el.style.transform = `translate(-50%, -50%) rotate(${tx.rotate || 0}deg)`;
          if ((tx.strokeWidth || 0) > 0) {
            el.style.webkitTextStroke = `${tx.strokeWidth}px ${tx.strokeColor || "#000"}`;
          }
          if (tx.shadow) el.style.textShadow = "0 2px 8px rgba(0,0,0,0.85)";
          el.textContent = tx.text || "";
          bindDraggableOverlay(el, tx, "text");
          ovlLayer.appendChild(el);
        });
      }

      /* Стикеры */
      if (!state.trackMuted.sticker) {
        state.stickers.forEach((st) => {
          if (st.visible === false || t < st.start || t > st.end) return;
          const el = document.createElement("div");
          el.className = `fpe-stage-item ${state.selectedItem && state.selectedItem.id === st.id ? "is-selected" : ""}`;
          el.style.left = `${(st.x * 100).toFixed(1)}%`;
          el.style.top = `${(st.y * 100).toFixed(1)}%`;
          el.style.fontSize = `${Math.max(20, Math.round((st.size || 48) * 0.85))}px`;
          el.style.opacity = String(st.opacity ?? 1);
          el.style.transform = `translate(-50%, -50%) rotate(${st.rotate || 0}deg)`;
          el.textContent = st.emoji || "✨";
          bindDraggableOverlay(el, st, "sticker");
          ovlLayer.appendChild(el);
        });
      }

      /* Субтитры: строго t >= s.start && t < s.end (никакого раннего появления) */
      if (!state.trackMuted.sub) {
        const activeSub = state.subtitles.find((s) => t >= s.start && t < s.end);
        if (activeSub) {
          const sb = document.createElement("div");
          sb.className = "fpe-subtitle-stage-box";
          sb.textContent = activeSub.text;
          ovlLayer.appendChild(sb);
        }
      }
    }

    function bindDraggableOverlay(el, item, type) {
      let ptrId = null;
      let startX = 0, startY = 0, origX = 0, origY = 0;
      el.addEventListener("pointerdown", (e) => {
        e.stopPropagation();
        state.selectedItem = { type, id: item.id };
        if (item.locked) { mount.showToast("Слой заблокирован"); return; }
        ptrId = e.pointerId;
        try { el.setPointerCapture(ptrId); } catch (_) {}
        startX = e.clientX; startY = e.clientY;
        origX = item.x; origY = item.y;
      });
      el.addEventListener("pointermove", (e) => {
        if (e.pointerId !== ptrId) return;
        const r = ovlLayer.getBoundingClientRect();
        item.x = Math.max(0.05, Math.min(0.95, origX + (e.clientX - startX) / (r.width || 1)));
        item.y = Math.max(0.05, Math.min(0.95, origY + (e.clientY - startY) / (r.height || 1)));
        el.style.left = `${(item.x * 100).toFixed(1)}%`;
        el.style.top = `${(item.y * 100).toFixed(1)}%`;
      });
      const finish = (e) => {
        if (e.pointerId !== ptrId) return;
        ptrId = null;
        pushHistory("Позиция слоя");
        renderDrawer();
      };
      el.addEventListener("pointerup", finish);
      el.addEventListener("pointercancel", finish);
    }

    /* Синхронизация Web Audio для аудиодорожек (громкость, fade-in/out, панорама L/R) */
    function ensureAudioNode(tr) {
      let rt = audioRuntime.get(tr.id);
      if (rt && rt.srcUrl === tr.srcUrl) return rt;
      if (rt) {
        try { rt.el.pause(); rt.ctx && rt.ctx.close(); } catch (_) {}
      }
      const el = document.createElement("audio");
      el.src = tr.srcUrl;
      el.preload = "auto";
      el.crossOrigin = "anonymous";
      rt = { el, srcUrl: tr.srcUrl, ctx: null, gain: null, panner: null };
      try {
        const AC = window.AudioContext || window.webkitAudioContext;
        if (AC) {
          const ac = new AC();
          const src = ac.createMediaElementSource(el);
          const gain = ac.createGain();
          const panner = ac.createStereoPanner ? ac.createStereoPanner() : null;
          if (panner) { src.connect(gain); gain.connect(panner); panner.connect(ac.destination); }
          else { src.connect(gain); gain.connect(ac.destination); }
          rt.ctx = ac; rt.gain = gain; rt.panner = panner;
        }
      } catch (_) {}
      audioRuntime.set(tr.id, rt);
      return rt;
    }

    function syncAudioTracks(tlSec, isPlayingNow) {
      state.audioTracks.forEach((tr) => {
        const rt = ensureAudioNode(tr);
        const dur = Math.max(0.1, tr.trimEnd - tr.trimStart);
        const inRange = !tr.muted && !state.trackMuted.audio && tlSec >= tr.offset && tlSec < tr.offset + dur;
        if (!inRange || !isPlayingNow) {
          if (!rt.el.paused) rt.el.pause();
          return;
        }
        const local = tlSec - tr.offset;
        const targetTime = tr.trimStart + local;
        if (Math.abs(rt.el.currentTime - targetTime) > 0.22) {
          try { rt.el.currentTime = targetTime; } catch (_) {}
        }
        let vol = Math.max(0, Math.min(1, Number(tr.volume ?? 0.8)));
        if (tr.fadeIn > 0 && local < tr.fadeIn) vol *= (local / tr.fadeIn);
        if (tr.fadeOut > 0 && local > dur - tr.fadeOut) vol *= Math.max(0, (dur - local) / tr.fadeOut);
        if (rt.ctx && rt.ctx.state === "suspended") rt.ctx.resume().catch(() => {});
        if (rt.gain) rt.gain.gain.value = vol;
        else rt.el.volume = vol;
        if (rt.panner) rt.panner.pan.value = Math.max(-1, Math.min(1, Number(tr.pan) || 0));
        if (rt.el.paused) rt.el.play().catch(() => {});
      });
    }

    function stopPlayback() {
      playing = false;
      cancelAnimationFrame(rafId);
      try { vid.pause(); } catch (_) {}
      syncAudioTracks(currentTl, false);
      updatePlayUI();
    }

    function seekTimeline(tlSec) {
      const tot = totalDuration();
      currentTl = Math.max(0, Math.min(tot, Number(tlSec) || 0));
      const loc = locateAt(currentTl);
      if (loc && loc.clip.kind === "video") {
        if (activeSrcUrl !== loc.clip.srcUrl) {
          activeSrcUrl = loc.clip.srcUrl;
          vid.src = loc.clip.srcUrl;
        }
        if (Math.abs(vid.currentTime - loc.srcTime) > 0.04) {
          try { vid.currentTime = loc.srcTime; } catch (_) {}
        }
      }
      applyVisualsAt(currentTl);
      renderOverlays();
      updatePlayheadDOM();
    }

    function startPlayback() {
      if (playing) { stopPlayback(); return; }
      const tot = totalDuration();
      if (currentTl >= tot - 0.05) currentTl = 0;
      playing = true;
      lastFrameTs = performance.now();
      updatePlayUI();

      const loc = locateAt(currentTl);
      if (loc && loc.clip.kind === "video") {
        try {
          vid.currentTime = loc.srcTime;
          vid.playbackRate = loc.instantSpeed;
          vid.play().catch(() => {});
        } catch (_) {}
      }

      const tick = (now) => {
        if (!playing || destroyed) return;
        const dt = Math.min(0.1, Math.max(0.001, (now - lastFrameTs) / 1000));
        lastFrameTs = now;
        currentTl += dt;
        const total = totalDuration();
        if (currentTl >= total) {
          currentTl = total;
          stopPlayback();
          applyVisualsAt(currentTl);
          renderOverlays();
          updatePlayheadDOM();
          return;
        }
        const cur = locateAt(currentTl);
        if (cur) {
          if (cur.clip.kind === "video") {
            if (activeSrcUrl !== cur.clip.srcUrl) {
              activeSrcUrl = cur.clip.srcUrl;
              vid.src = cur.clip.srcUrl;
            }
            if (Math.abs(vid.playbackRate - cur.instantSpeed) > 0.05) {
              try { vid.playbackRate = cur.instantSpeed; } catch (_) {}
            }
            if (Math.abs(vid.currentTime - cur.srcTime) > 0.25) {
              try { vid.currentTime = cur.srcTime; } catch (_) {}
            }
            if (vid.paused) vid.play().catch(() => {});
          } else {
            if (!vid.paused) vid.pause();
          }
        }
        applyVisualsAt(currentTl);
        renderOverlays();
        syncAudioTracks(currentTl, true);
        updatePlayheadDOM(true);
        rafId = requestAnimationFrame(tick);
      };
      rafId = requestAnimationFrame(tick);
    }

    /* Таймлайн DOM и ленивые миниатюры */
    let tlPlayBtn = null;
    let tlTimeEl = null;
    let tlPlayheadEl = null;
    let tlScrollEl = null;

    function updatePlayUI() {
      if (tlPlayBtn) tlPlayBtn.textContent = playing ? "⏸" : "▶";
    }

    function updatePlayheadDOM(autoScroll) {
      if (tlTimeEl) tlTimeEl.innerHTML = `${fmtTimecode(currentTl)} <span>/ ${fmtTimecode(totalDuration())}</span>`;
      if (tlPlayheadEl) {
        const px = Math.round(currentTl * state.zoomPxPerSec);
        tlPlayheadEl.style.left = `${px}px`;
        if (autoScroll && tlScrollEl) {
          const vw = tlScrollEl.clientWidth;
          if (px > tlScrollEl.scrollLeft + vw - 36 || px < tlScrollEl.scrollLeft + 12) {
            tlScrollEl.scrollLeft = Math.max(0, px - vw * 0.35);
          }
        }
      }
    }

    async function lazyGenerateClipThumb(clip, containerEl) {
      if (!clip || clip.kind !== "video") return;
      const key = `${clip.srcUrl}|${clip.start.toFixed(1)}`;
      if (thumbCache.has(key)) {
        containerEl.innerHTML = `<img src="${thumbCache.get(key)}" alt="" />`;
        return;
      }
      if (thumbQueueBusy) return;
      thumbQueueBusy = true;
      try {
        const tv = document.createElement("video");
        tv.muted = true; tv.playsInline = true; tv.crossOrigin = "anonymous"; tv.preload = "auto";
        tv.src = clip.srcUrl;
        await new Promise((res) => {
          const tm = setTimeout(res, 1200);
          tv.onloadeddata = () => { clearTimeout(tm); res(); };
          tv.onerror = () => { clearTimeout(tm); res(); };
        });
        try { tv.currentTime = Math.min(clip.srcDur - 0.05, clip.start + 0.1); } catch (_) {}
        await new Promise((res) => {
          const tm = setTimeout(res, 600);
          tv.onseeked = () => { clearTimeout(tm); res(); };
        });
        if (tv.videoWidth > 0) {
          const c = document.createElement("canvas");
          c.width = 96; c.height = 54;
          c.getContext("2d").drawImage(tv, 0, 0, 96, 54);
          const url = c.toDataURL("image/jpeg", 0.55);
          thumbCache.set(key, url);
          if (containerEl.isConnected) containerEl.innerHTML = `<img src="${url}" alt="" />`;
        }
        tv.src = "";
      } catch (_) {
      } finally {
        thumbQueueBusy = false;
      }
    }

    function snapTime(val, excludeId) {
      if (!state.magneticSnap) return Math.max(0, val);
      const targets = [0, currentTl];
      let acc = 0;
      state.clips.forEach((c) => {
        targets.push(acc);
        acc += clipDuration(c);
        targets.push(acc);
      });
      const thresh = 10 / state.zoomPxPerSec;
      for (let i = 0; i < targets.length; i += 1) {
        if (Math.abs(val - targets[i]) < thresh) return Math.max(0, targets[i]);
      }
      return Math.max(0, val);
    }

    function drawWaveformCanvas(cv, peaks) {
      const w = cv.width = 120;
      const h = cv.height = 30;
      const g = cv.getContext("2d");
      g.clearRect(0, 0, w, h);
      g.fillStyle = "rgba(110, 231, 183, 0.85)";
      const arr = peaks && peaks.length ? peaks : [0.3, 0.6, 0.4, 0.8, 0.5, 0.7, 0.35, 0.65];
      const bw = Math.max(2, w / arr.length);
      arr.forEach((p, i) => {
        const bh = Math.max(3, p * h * 0.85);
        g.fillRect(i * bw, (h - bh) / 2, Math.max(1, bw - 1), bh);
      });
    }

    function renderTimeline() {
      const prevScroll = tlScrollEl ? tlScrollEl.scrollLeft : 0;
      const tot = totalDuration();
      const pxPerSec = state.zoomPxPerSec;
      const canvasW = Math.max(340, Math.ceil((tot + 2) * pxPerSec));

      mount.timelineMount.innerHTML = `
        <div class="fpe-timeline-wrap">
          <div class="fpe-tl-transport">
            <div class="fpe-tl-transport-group">
              <button id="fpeTlPlay" class="fpe-play-btn" type="button" title="Воспроизвести/пауза">${playing ? "⏸" : "▶"}</button>
              <div id="fpeTlTime" class="fpe-timecode">${fmtTimecode(currentTl)} <span>/ ${fmtTimecode(tot)}</span></div>
            </div>
            <div class="fpe-tl-transport-group">
              <button id="fpeTlQuickSplit" class="fpe-icon-btn" type="button" title="Разделить в точке курсора">✂</button>
              <button id="fpeTlSnapBtn" class="fpe-icon-btn ${state.magneticSnap ? "is-active" : ""}" type="button" title="Магнитное примагничивание">🧲</button>
              <button id="fpeTlZoomOut" class="fpe-icon-btn" type="button" title="Отдалить таймлайн">−</button>
              <button id="fpeTlZoomIn" class="fpe-icon-btn" type="button" title="Приблизить таймлайн">+</button>
            </div>
          </div>
          <div class="fpe-tl-body">
            <div class="fpe-tl-labels" id="fpeTlLabels"></div>
            <div class="fpe-tl-scroll" id="fpeTlScroll">
              <div class="fpe-tl-canvas-inner" id="fpeTlInner" style="width:${canvasW}px;">
                <div class="fpe-tl-ruler" id="fpeTlRuler"></div>
                <div class="fpe-tl-playhead" id="fpeTlPlayhead" style="left:${Math.round(currentTl * pxPerSec)}px;"></div>
                <div id="fpeTlTracks"></div>
              </div>
            </div>
          </div>
        </div>
      `;

      tlPlayBtn = mount.timelineMount.querySelector("#fpeTlPlay");
      tlTimeEl = mount.timelineMount.querySelector("#fpeTlTime");
      tlPlayheadEl = mount.timelineMount.querySelector("#fpeTlPlayhead");
      tlScrollEl = mount.timelineMount.querySelector("#fpeTlScroll");
      const labelsEl = mount.timelineMount.querySelector("#fpeTlLabels");
      const rulerEl = mount.timelineMount.querySelector("#fpeTlRuler");
      const tracksEl = mount.timelineMount.querySelector("#fpeTlTracks");

      tlPlayBtn.addEventListener("click", startPlayback);
      mount.timelineMount.querySelector("#fpeTlQuickSplit").addEventListener("click", splitAtPlayhead);
      mount.timelineMount.querySelector("#fpeTlSnapBtn").addEventListener("click", () => {
        state.magneticSnap = !state.magneticSnap;
        renderTimeline();
      });
      mount.timelineMount.querySelector("#fpeTlZoomOut").addEventListener("click", () => {
        state.zoomPxPerSec = Math.max(24, Math.round(state.zoomPxPerSec * 0.78));
        renderTimeline();
      });
      mount.timelineMount.querySelector("#fpeTlZoomIn").addEventListener("click", () => {
        state.zoomPxPerSec = Math.min(160, Math.round(state.zoomPxPerSec * 1.28));
        renderTimeline();
      });

      /* Линейка времени и перетаскивание плейхеда */
      const stepSec = pxPerSec >= 80 ? 1 : (pxPerSec >= 40 ? 2 : 5);
      for (let s = 0; s <= Math.ceil(tot) + 1; s += stepSec) {
        const tk = document.createElement("div");
        tk.className = "fpe-tl-tick";
        tk.style.left = `${Math.round(s * pxPerSec)}px`;
        tk.textContent = `${s}s`;
        rulerEl.appendChild(tk);
      }

      let scrubbing = false;
      const seekFromEvent = (e) => {
        const rect = rulerEl.getBoundingClientRect();
        const x = Math.max(0, e.clientX - rect.left);
        seekTimeline(x / pxPerSec);
      };
      rulerEl.addEventListener("pointerdown", (e) => {
        scrubbing = true;
        stopPlayback();
        try { rulerEl.setPointerCapture(e.pointerId); } catch (_) {}
        seekFromEvent(e);
      });
      rulerEl.addEventListener("pointermove", (e) => { if (scrubbing) seekFromEvent(e); });
      rulerEl.addEventListener("pointerup", () => { scrubbing = false; });
      rulerEl.addEventListener("pointercancel", () => { scrubbing = false; });

      /* Строки дорожек */
      const trackDefs = [
        { key: "video", icon: "🎬", title: "Основное видео" },
        { key: "pip", icon: "▣", title: "Наложение (PIP)" },
        { key: "text", icon: "T", title: "Текст" },
        { key: "sticker", icon: "✨", title: "Стикеры" },
        { key: "sub", icon: "CC", title: "Субтитры" },
        { key: "audio", icon: "🎵", title: "Аудио" },
      ];

      trackDefs.forEach((td) => {
        const lb = document.createElement("div");
        lb.className = `fpe-tl-label-row ${state.trackMuted[td.key] ? "is-muted" : ""}`;
        lb.textContent = td.icon;
        lb.title = `${td.title} (нажмите чтобы скрыть/отключить)`;
        lb.addEventListener("click", () => {
          state.trackMuted[td.key] = !state.trackMuted[td.key];
          pushHistory(`Дорожка: ${td.title}`);
          applyVisualsAt(currentTl);
          renderOverlays();
          renderTimeline();
        });
        labelsEl.appendChild(lb);

        const row = document.createElement("div");
        row.className = "fpe-tl-track";

        if (td.key === "video") {
          let acc = 0;
          state.clips.forEach((c, idx) => {
            const dur = clipDuration(c);
            const left = Math.round(acc * pxPerSec);
            const width = Math.max(26, Math.round(dur * pxPerSec));
            const el = document.createElement("div");
            el.className = `fpe-tl-clip ${c.id === state.selectedClipId ? "is-active" : ""}`;
            el.style.left = `${left}px`;
            el.style.width = `${width}px`;

            const thumbs = document.createElement("div");
            thumbs.className = "fpe-tl-clip-thumbs";
            if (c.kind === "freeze" || c.kind === "image") {
              thumbs.innerHTML = `<img src="${c.srcUrl}" alt="" />`;
            } else {
              lazyGenerateClipThumb(c, thumbs);
            }
            const meta = document.createElement("div");
            meta.className = "fpe-tl-clip-meta";
            meta.textContent = `${c.label || `Клип ${idx + 1}`} · ${dur.toFixed(1)}s${c.speed !== 1 ? ` · ${c.speed}×` : ""}`;

            const hL = document.createElement("div");
            hL.className = "fpe-tl-trim-handle left";
            hL.textContent = "‹";
            const hR = document.createElement("div");
            hR.className = "fpe-tl-trim-handle right";
            hR.textContent = "›";

            el.append(thumbs, meta, hL, hR);

            /* Ключевые кадры клипа на таймлайне */
            (c.keyframes || []).forEach((kf) => {
              const dot = document.createElement("div");
              dot.className = "fpe-tl-kf-dot";
              dot.style.left = `${Math.round(kf.t * 100)}%`;
              el.appendChild(dot);
            });

            el.addEventListener("click", (ev) => {
              ev.stopPropagation();
              state.selectedClipId = c.id;
              renderTimeline();
              renderDrawer();
            });

            /* Реальная обрезка начала/конца клипа за ручки */
            bindClipTrim(hL, c, "left", pxPerSec);
            bindClipTrim(hR, c, "right", pxPerSec);
            row.appendChild(el);

            /* Индикатор перехода между клипами */
            if (idx > 0) {
              const tBtn = document.createElement("button");
              tBtn.type = "button";
              tBtn.className = `fpe-tl-trans-dot ${c.transition && c.transition !== "none" ? "has-trans" : ""}`;
              tBtn.style.left = `${left}px`;
              tBtn.textContent = "⇄";
              tBtn.title = "Переход между клипами";
              tBtn.addEventListener("click", (ev) => {
                ev.stopPropagation();
                state.selectedClipId = c.id;
                activeCat = "transitions";
                renderDock();
                renderDrawer();
                renderTimeline();
              });
              row.appendChild(tBtn);
            }
            acc += dur;
          });
        } else if (td.key === "pip") {
          state.pips.forEach((p) => row.appendChild(makeRangeBlock(p, "pip", "type-pip", p.name || "PIP", pxPerSec)));
        } else if (td.key === "text") {
          state.texts.forEach((tx) => row.appendChild(makeRangeBlock(tx, "text", "type-text", tx.text || "Текст", pxPerSec)));
        } else if (td.key === "sticker") {
          state.stickers.forEach((st) => row.appendChild(makeRangeBlock(st, "sticker", "type-sticker", st.emoji || "✨", pxPerSec)));
        } else if (td.key === "sub") {
          state.subtitles.forEach((sb) => row.appendChild(makeRangeBlock(sb, "sub", "type-sub", sb.text || "Субтитр", pxPerSec)));
        } else if (td.key === "audio") {
          state.audioTracks.forEach((tr) => {
            const dur = Math.max(0.2, tr.trimEnd - tr.trimStart);
            const el = document.createElement("div");
            el.className = `fpe-tl-clip type-audio ${state.selectedItem && state.selectedItem.id === tr.id ? "is-active" : ""}`;
            el.style.left = `${Math.round(tr.offset * pxPerSec)}px`;
            el.style.width = `${Math.max(26, Math.round(dur * pxPerSec))}px`;
            const cv = document.createElement("canvas");
            cv.className = "fpe-tl-wave";
            drawWaveformCanvas(cv, tr.peaks);
            const meta = document.createElement("div");
            meta.className = "fpe-tl-clip-meta";
            meta.textContent = `${tr.muted ? "🔇 " : ""}${tr.name}`;
            el.append(cv, meta);
            el.addEventListener("click", (ev) => {
              ev.stopPropagation();
              state.selectedItem = { type: "audio", id: tr.id };
              activeCat = "audio";
              renderDock();
              renderDrawer();
              renderTimeline();
            });
            row.appendChild(el);
          });
        }
        tracksEl.appendChild(row);
      });

      tlScrollEl.scrollLeft = prevScroll;
    }

    function bindClipTrim(handle, clip, side, pxPerSec) {
      let ptrId = null, startX = 0, origStart = 0, origEnd = 0;
      handle.addEventListener("pointerdown", (e) => {
        e.stopPropagation();
        stopPlayback();
        ptrId = e.pointerId;
        startX = e.clientX;
        origStart = clip.start;
        origEnd = clip.end;
        try { handle.setPointerCapture(ptrId); } catch (_) {}
      });
      handle.addEventListener("pointermove", (e) => {
        if (e.pointerId !== ptrId) return;
        const dSec = ((e.clientX - startX) / pxPerSec) * clipEffectiveSpeed(clip);
        if (side === "left") {
          clip.start = Math.max(0, Math.min(origEnd - 0.25, origStart + dSec));
        } else {
          const maxEnd = clip.kind === "video" ? clip.srcDur : 30;
          clip.end = Math.max(origStart + 0.25, Math.min(maxEnd, origEnd + dSec));
        }
        applyVisualsAt(currentTl);
        updatePlayheadDOM();
      });
      const finish = (e) => {
        if (e.pointerId !== ptrId) return;
        ptrId = null;
        pushHistory("Обрезка клипа");
        renderTimeline();
        renderDrawer();
      };
      handle.addEventListener("pointerup", finish);
      handle.addEventListener("pointercancel", finish);
    }

    function makeRangeBlock(item, type, cls, label, pxPerSec) {
      const el = document.createElement("div");
      const isSel = state.selectedItem && state.selectedItem.id === item.id;
      el.className = `fpe-tl-clip ${cls} ${isSel ? "is-active" : ""}`;
      el.style.left = `${Math.round(item.start * pxPerSec)}px`;
      el.style.width = `${Math.max(24, Math.round((item.end - item.start) * pxPerSec))}px`;
      el.innerHTML = `<div class="fpe-tl-clip-meta">${label}</div>`;
      el.addEventListener("click", (ev) => {
        ev.stopPropagation();
        state.selectedItem = { type, id: item.id };
        activeCat = type === "sub" ? "subs" : (type === "pip" ? "crop" : (type === "sticker" ? "stickers" : "text"));
        renderDock();
        renderDrawer();
        renderTimeline();
      });
      return el;
    }

    /* Основные операции монтажа */
    function splitAtPlayhead() {
      stopPlayback();
      const loc = locateAt(currentTl);
      if (!loc) return;
      const { clip, index, localTl, dur, srcTime } = loc;
      if (localTl < 0.15 || dur - localTl < 0.15) {
        mount.showToast("Сдвиньте курсор внутрь клипа для разделения");
        return;
      }
      const left = clone(clip);
      const right = clone(clip);
      right.id = uid("clip");
      right.label = `${clip.label || "Клип"} (2)`;
      right.transition = "none";
      if (clip.kind === "video") {
        left.end = srcTime;
        right.start = srcTime;
      } else {
        left.end = left.start + localTl;
        right.start = 0;
        right.end = dur - localTl;
      }
      state.clips.splice(index, 1, left, right);
      state.selectedClipId = right.id;
      pushHistory("Разделение клипа");
      renderTimeline();
      renderDrawer();
    }

    function freezeFrameAtPlayhead() {
      stopPlayback();
      const loc = locateAt(currentTl);
      if (!loc || !vid.videoWidth) {
        mount.showToast("Дождитесь загрузки кадра видео");
        return;
      }
      const c = document.createElement("canvas");
      c.width = Math.min(1280, vid.videoWidth);
      c.height = Math.round(c.width * (vid.videoHeight / vid.videoWidth));
      c.getContext("2d").drawImage(vid, 0, 0, c.width, c.height);
      const dataUrl = c.toDataURL("image/jpeg", 0.9);
      const freezeClip = {
        id: uid("frz"),
        kind: "freeze",
        label: "Стоп-кадр",
        srcUrl: dataUrl,
        start: 0,
        end: 2.0,
        srcDur: 2.0,
        speed: 1,
        speedCurveId: "linear",
        speedCurve: [1, 1, 1, 1, 1],
        volume: 0,
        muted: true,
        transition: "none",
        transitionDur: 0.4,
        animIn: "none",
        animOut: "none",
        rotate90: loc.clip.rotate90 || 0,
        flipH: loc.clip.flipH || false,
        keyframes: [],
      };
      state.clips.splice(loc.index + 1, 0, freezeClip);
      state.selectedClipId = freezeClip.id;
      pushHistory("Заморозка кадра");
      renderTimeline();
      renderDrawer();
      mount.showToast("Добавлен стоп-кадр (2 сек)");
    }

    async function extractAudioFromSelectedClip() {
      const c = getSelectedClip();
      if (!c || c.kind !== "video") {
        mount.showToast("Выберите видеоклип для извлечения аудио");
        return;
      }
      const peaks = core ? await core.extractWaveformPeaks(c.srcUrl, 48) : [];
      const tr = {
        id: uid("ext"),
        kind: "extracted",
        name: `Аудио: ${c.label || "Видео"}`,
        srcUrl: c.srcUrl,
        offset: 0,
        trimStart: c.start,
        trimEnd: c.end,
        srcDur: c.srcDur,
        volume: c.volume ?? 1,
        fadeIn: 0,
        fadeOut: 0,
        pan: 0,
        muted: false,
        peaks,
      };
      c.muted = true;
      state.audioTracks.push(tr);
      state.selectedItem = { type: "audio", id: tr.id };
      pushHistory("Извлечение аудио");
      renderTimeline();
      renderDrawer();
      mount.showToast("Аудио перенесено на отдельную дорожку");
    }

    async function toggleVoiceRecording() {
      if (voiceRecorder && voiceRecorder.state === "recording") {
        voiceRecorder.stop();
        return;
      }
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        mount.showToast("Запись с микрофона недоступна в этом браузере");
        return;
      }
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        voiceChunks = [];
        voiceRecorder = new MediaRecorder(stream);
        voiceStartMs = Date.now();
        voiceRecorder.ondataavailable = (ev) => { if (ev.data && ev.data.size) voiceChunks.push(ev.data); };
        voiceRecorder.onstop = async () => {
          clearInterval(voiceTimerId);
          stream.getTracks().forEach((t) => t.stop());
          const blob = new Blob(voiceChunks, { type: voiceRecorder.mimeType || "audio/webm" });
          const url = URL.createObjectURL(blob);
          blobUrlsToRevoke.push(url);
          const dur = Math.max(0.4, (Date.now() - voiceStartMs) / 1000);
          const peaks = core ? await core.extractWaveformPeaks(blob, 48) : [];
          const tr = {
            id: uid("voc"),
            kind: "voice",
            name: `Голос ${new Date().toLocaleTimeString("ru-RU", { minute: "2-digit", second: "2-digit" })}`,
            srcUrl: url,
            offset: currentTl,
            trimStart: 0,
            trimEnd: dur,
            srcDur: dur,
            volume: 1,
            fadeIn: 0.1,
            fadeOut: 0.1,
            pan: 0,
            muted: false,
            peaks,
          };
          state.audioTracks.push(tr);
          state.selectedItem = { type: "audio", id: tr.id };
          voiceRecorder = null;
          pushHistory("Запись голоса");
          renderTimeline();
          renderDrawer();
          mount.showToast("Голосовая дорожка добавлена");
        };
        voiceRecorder.start();
        renderDrawer();
        voiceTimerId = setInterval(() => { if (!destroyed && activeCat === "audio") renderDrawer(); }, 500);
      } catch (_) {
        mount.showToast("Нет доступа к микрофону");
      }
    }

    /* Вспомогательный слайдер */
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
      inp.addEventListener("input", () => {
        const v = Number(inp.value);
        val.textContent = String(Math.round(v * 100) / 100);
        onInput(v);
      });
      inp.addEventListener("change", () => { if (onCommit) onCommit(Number(inp.value)); });
      rst.addEventListener("click", () => { if (onReset) onReset(); });
      row.append(lbl, inp, val, rst);
      parent.appendChild(row);
    }

    function renderDock() {
      mount.dock.innerHTML = "";
      CATEGORIES.forEach((cat) => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = `fpe-tool-tab ${activeCat === cat.id ? "is-active" : ""}`;
        b.innerHTML = `<span class="fpe-ico">${cat.icon}</span><span>${cat.label}</span>`;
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
      const meta = CATEGORIES.find((c) => c.id === activeCat);
      const head = document.createElement("div");
      head.className = "fpe-drawer-head";
      head.innerHTML = `<div class="fpe-drawer-title">${meta ? meta.label : "Инструмент"}</div>`;
      const done = document.createElement("button");
      done.type = "button";
      done.className = "fpe-drawer-close";
      done.textContent = "Готово";
      done.addEventListener("click", () => { activeCat = null; renderDock(); renderDrawer(); });
      head.appendChild(done);
      dr.appendChild(head);

      const selClip = getSelectedClip();
      const selIdx = state.clips.indexOf(selClip);

      if (activeCat === "edit" && selClip) {
        const row = document.createElement("div");
        row.className = "fpe-row-wrap";
        const mk = (l, fn, cls) => {
          const b = document.createElement("button");
          b.type = "button"; b.className = `fpe-chip ${cls || ""}`; b.textContent = l;
          b.addEventListener("click", fn);
          row.appendChild(b);
        };
        mk("✂ Разделить", splitAtPlayhead, "is-accent");
        mk("⧉ Дублировать", () => {
          const cp = clone(selClip); cp.id = uid("clip"); cp.label = `${selClip.label} (копия)`;
          state.clips.splice(selIdx + 1, 0, cp);
          state.selectedClipId = cp.id;
          pushHistory("Дублирование клипа"); renderTimeline(); renderDrawer();
        });
        mk("📋 Копировать", () => { state.clipboardClip = clone(selClip); mount.showToast("Клип скопирован"); renderDrawer(); });
        if (state.clipboardClip) {
          mk("📥 Вставить", () => {
            const cp = clone(state.clipboardClip); cp.id = uid("clip");
            state.clips.splice(selIdx + 1, 0, cp);
            state.selectedClipId = cp.id;
            pushHistory("Вставка клипа"); renderTimeline(); renderDrawer();
          });
        }
        mk("← Влево", () => {
          if (selIdx > 0) {
            [state.clips[selIdx - 1], state.clips[selIdx]] = [state.clips[selIdx], state.clips[selIdx - 1]];
            pushHistory("Порядок клипов"); renderTimeline(); renderDrawer();
          }
        });
        mk("→ Вправо", () => {
          if (selIdx < state.clips.length - 1) {
            [state.clips[selIdx + 1], state.clips[selIdx]] = [state.clips[selIdx], state.clips[selIdx + 1]];
            pushHistory("Порядок клипов"); renderTimeline(); renderDrawer();
          }
        });
        mk("🔗 Объединить со след.", () => {
          const next = state.clips[selIdx + 1];
          if (!next) { mount.showToast("Нет следующего клипа для объединения"); return; }
          if (next.srcUrl === selClip.srcUrl && selClip.kind === "video" && next.kind === "video") {
            selClip.start = Math.min(selClip.start, next.start);
            selClip.end = Math.max(selClip.end, next.end);
            state.clips.splice(selIdx + 1, 1);
            pushHistory("Объединение клипов"); renderTimeline(); renderDrawer();
          } else {
            mount.showToast("Объединение доступно для смежных сегментов одного видео");
          }
        });
        mk("❄ Стоп-кадр", freezeFrameAtPlayhead);
        mk("🎵 Извлечь аудио", extractAudioFromSelectedClip);
        mk("🔄 Заменить клип", () => { pendingFilePurpose = "replace_clip"; hiddenFileInput.accept = "video/*,image/*"; hiddenFileInput.click(); });
        mk(selClip.muted ? "🔇 Звук выкл" : "🔊 Звук вкл", () => {
          selClip.muted = !selClip.muted;
          pushHistory("Звук клипа"); applyVisualsAt(currentTl); renderDrawer();
        }, selClip.muted ? "is-active" : "");
        mk("🗑 Удалить", () => {
          if (state.clips.length <= 1) { mount.showToast("Нельзя удалить последний клип"); return; }
          state.clips.splice(selIdx, 1);
          state.selectedClipId = state.clips[Math.max(0, selIdx - 1)].id;
          pushHistory("Удаление клипа"); seekTimeline(0); renderTimeline(); renderDrawer();
        }, "is-danger");
        dr.appendChild(row);

        addSlider(dr, "Начало (сек)", 0, Math.max(0.2, selClip.end - 0.2), selClip.start, (v) => { selClip.start = v; applyVisualsAt(currentTl); renderTimeline(); }, () => pushHistory("Обрезка начала"), () => { selClip.start = 0; pushHistory("Сброс начала"); renderTimeline(); renderDrawer(); }, 0.1);
        addSlider(dr, "Конец (сек)", Math.min(selClip.srcDur, selClip.start + 0.2), selClip.kind === "video" ? selClip.srcDur : 30, selClip.end, (v) => { selClip.end = v; applyVisualsAt(currentTl); renderTimeline(); }, () => pushHistory("Обрезка конца"), () => { selClip.end = selClip.srcDur; pushHistory("Сброс конца"); renderTimeline(); renderDrawer(); }, 0.1);
        addSlider(dr, "Громкость (%)", 0, 100, Math.round((selClip.volume ?? 1) * 100), (v) => { selClip.volume = v / 100; applyVisualsAt(currentTl); }, () => pushHistory("Громкость клипа"), () => { selClip.volume = 1; applyVisualsAt(currentTl); renderDrawer(); });
      } else if (activeCat === "speed" && selClip) {
        const pRow = document.createElement("div");
        pRow.className = "fpe-row";
        [0.25, 0.5, 0.75, 1, 1.5, 2, 3, 4].forEach((sp) => {
          const b = document.createElement("button");
          b.type = "button";
          b.className = `fpe-chip ${Math.abs((selClip.speed || 1) - sp) < 0.02 ? "is-active" : ""}`;
          b.textContent = `${sp}×`;
          b.addEventListener("click", () => { selClip.speed = sp; pushHistory(`Скорость ${sp}×`); renderTimeline(); renderDrawer(); });
          pRow.appendChild(b);
        });
        dr.appendChild(pRow);
        addSlider(dr, "Плавная скорость", 0.25, 4, selClip.speed || 1, (v) => { selClip.speed = v; renderTimeline(); }, () => pushHistory("Скорость"), () => { selClip.speed = 1; renderTimeline(); renderDrawer(); }, 0.05);

        const cTitle = document.createElement("div");
        cTitle.className = "fpe-hint";
        cTitle.textContent = "Кривая скорости (пресеты и 5 опорных точек):";
        dr.appendChild(cTitle);

        const cRow = document.createElement("div");
        cRow.className = "fpe-row";
        SPEED_CURVES.forEach((sc) => {
          const b = document.createElement("button");
          b.type = "button";
          b.className = `fpe-chip ${selClip.speedCurveId === sc.id ? "is-active" : ""}`;
          b.textContent = sc.name;
          b.addEventListener("click", () => {
            selClip.speedCurveId = sc.id;
            selClip.speedCurve = sc.pts.slice();
            pushHistory(`Кривая: ${sc.name}`);
            renderTimeline();
            renderDrawer();
          });
          cRow.appendChild(b);
        });
        dr.appendChild(cRow);

        /* SVG-визуализация кривой скорости */
        const pts = selClip.speedCurve || [1, 1, 1, 1, 1];
        const svgNS = "http://www.w3.org/2000/svg";
        const svg = document.createElementNS(svgNS, "svg");
        svg.setAttribute("viewBox", "0 0 300 100");
        svg.classList.add("fpe-curve-svg");
        const coords = pts.map((v, i) => [20 + i * 65, Math.max(10, Math.min(90, 95 - (v / 3) * 85))]);
        const path = document.createElementNS(svgNS, "polyline");
        path.setAttribute("fill", "none");
        path.setAttribute("stroke", "#38bdf8");
        path.setAttribute("stroke-width", "3");
        path.setAttribute("points", coords.map((p) => p.join(",")).join(" "));
        svg.appendChild(path);
        coords.forEach(([cx, cy], idx) => {
          const circ = document.createElementNS(svgNS, "circle");
          circ.setAttribute("cx", String(cx));
          circ.setAttribute("cy", String(cy));
          circ.setAttribute("r", "7");
          circ.setAttribute("fill", "#6366f1");
          circ.setAttribute("stroke", "#fff");
          circ.setAttribute("stroke-width", "2");
          svg.appendChild(circ);
        });
        dr.appendChild(svg);

        pts.forEach((val, idx) => {
          addSlider(dr, `Точка ${idx + 1} (×)`, 0.25, 3, val, (v) => {
            selClip.speedCurveId = "custom";
            selClip.speedCurve[idx] = v;
            renderTimeline();
          }, () => { pushHistory("Кривая скорости"); renderDrawer(); }, () => { selClip.speedCurve[idx] = 1; renderTimeline(); renderDrawer(); }, 0.05);
        });
      } else if (activeCat === "anim" && selClip) {
        const inRow = document.createElement("div");
        inRow.className = "fpe-row";
        ANIM_IN.forEach((a) => {
          const b = document.createElement("button");
          b.type = "button";
          b.className = `fpe-chip ${selClip.animIn === a.id ? "is-active" : ""}`;
          b.textContent = `Вход: ${a.name}`;
          b.addEventListener("click", () => { selClip.animIn = a.id; pushHistory("Анимация входа"); applyVisualsAt(currentTl); renderDrawer(); });
          inRow.appendChild(b);
        });
        dr.appendChild(inRow);

        const outRow = document.createElement("div");
        outRow.className = "fpe-row";
        ANIM_OUT.forEach((a) => {
          const b = document.createElement("button");
          b.type = "button";
          b.className = `fpe-chip ${selClip.animOut === a.id ? "is-active" : ""}`;
          b.textContent = `Выход: ${a.name}`;
          b.addEventListener("click", () => { selClip.animOut = a.id; pushHistory("Анимация выхода"); applyVisualsAt(currentTl); renderDrawer(); });
          outRow.appendChild(b);
        });
        dr.appendChild(outRow);

        /* Ключевые кадры */
        const loc = locateAt(currentTl);
        const curU = (loc && loc.clip.id === selClip.id) ? Number(loc.u.toFixed(3)) : 0;
        const kfList = selClip.keyframes || [];
        const existingKf = kfList.find((k) => Math.abs(k.t - curU) < 0.04);

        const kfRow = document.createElement("div");
        kfRow.className = "fpe-row-wrap";
        const addKfBtn = document.createElement("button");
        addKfBtn.type = "button";
        addKfBtn.className = "fpe-chip is-accent";
        addKfBtn.textContent = existingKf ? "◆ Обновить ключевой кадр" : "◆ Добавить ключевой кадр";
        addKfBtn.addEventListener("click", () => {
          if (!selClip.keyframes) selClip.keyframes = [];
          if (!existingKf) {
            const tf = evalClipTransform(selClip, loc ? loc.localTl : 0, loc ? loc.dur : 1);
            selClip.keyframes.push({ t: curU, x: tf.x, y: tf.y, scale: tf.scale, rotate: 0, opacity: tf.opacity });
          }
          pushHistory("Ключевой кадр");
          renderTimeline();
          renderDrawer();
        });
        kfRow.appendChild(addKfBtn);
        if (existingKf) {
          const delKf = document.createElement("button");
          delKf.type = "button";
          delKf.className = "fpe-chip is-danger";
          delKf.textContent = "Удалить ключ";
          delKf.addEventListener("click", () => {
            selClip.keyframes = selClip.keyframes.filter((k) => k !== existingKf);
            pushHistory("Удалён ключевой кадр");
            applyVisualsAt(currentTl);
            renderTimeline();
            renderDrawer();
          });
          kfRow.appendChild(delKf);
        }
        dr.appendChild(kfRow);

        const editKf = existingKf || kfList[kfList.length - 1];
        if (editKf) {
          addSlider(dr, "Сдвиг X (%)", -50, 50, editKf.x, (v) => { editKf.x = v; applyVisualsAt(currentTl); }, () => pushHistory("Ключевой кадр X"), () => { editKf.x = 0; applyVisualsAt(currentTl); renderDrawer(); });
          addSlider(dr, "Сдвиг Y (%)", -50, 50, editKf.y, (v) => { editKf.y = v; applyVisualsAt(currentTl); }, () => pushHistory("Ключевой кадр Y"), () => { editKf.y = 0; applyVisualsAt(currentTl); renderDrawer(); });
          addSlider(dr, "Масштаб (%)", 50, 250, Math.round(editKf.scale * 100), (v) => { editKf.scale = v / 100; applyVisualsAt(currentTl); }, () => pushHistory("Ключевой кадр масштаб"), () => { editKf.scale = 1; applyVisualsAt(currentTl); renderDrawer(); });
          addSlider(dr, "Поворот (°)", -180, 180, editKf.rotate, (v) => { editKf.rotate = v; applyVisualsAt(currentTl); }, () => pushHistory("Ключевой кадр поворот"), () => { editKf.rotate = 0; applyVisualsAt(currentTl); renderDrawer(); });
          addSlider(dr, "Прозрачность", 0, 100, Math.round(editKf.opacity * 100), (v) => { editKf.opacity = v / 100; applyVisualsAt(currentTl); }, () => pushHistory("Ключевой кадр прозрачность"), () => { editKf.opacity = 1; applyVisualsAt(currentTl); renderDrawer(); });
        } else {
          const h = document.createElement("div");
          h.className = "fpe-hint";
          h.textContent = "Переместите курсор на нужный момент и нажмите «Добавить ключевой кадр» для плавной анимации движения, масштаба или поворота.";
          dr.appendChild(h);
        }
      } else if (activeCat === "transitions" && selClip) {
        const hint = document.createElement("div");
        hint.className = "fpe-hint";
        hint.textContent = selIdx === 0
          ? "Разделите видео на 2 клипа и выберите второй клип, чтобы добавить переход на стыке."
          : `Переход перед «${selClip.label}»:`;
        dr.appendChild(hint);

        const row = document.createElement("div");
        row.className = "fpe-row";
        TRANSITIONS.forEach((tr) => {
          const b = document.createElement("button");
          b.type = "button";
          b.className = `fpe-chip ${selClip.transition === tr.id ? "is-active" : ""}`;
          b.textContent = tr.name;
          b.addEventListener("click", () => {
            selClip.transition = tr.id;
            pushHistory(`Переход: ${tr.name}`);
            applyVisualsAt(currentTl);
            renderTimeline();
            renderDrawer();
          });
          row.appendChild(b);
        });
        dr.appendChild(row);
        if (selClip.transition !== "none") {
          addSlider(dr, "Длительность (с)", 0.2, 1.5, selClip.transitionDur || 0.5, (v) => { selClip.transitionDur = v; }, () => pushHistory("Длительность перехода"), () => { selClip.transitionDur = 0.5; renderDrawer(); }, 0.1);
        }
      } else if (activeCat === "audio") {
        const topRow = document.createElement("div");
        topRow.className = "fpe-row-wrap";
        const addMus = document.createElement("button");
        addMus.type = "button"; addMus.className = "fpe-chip is-accent"; addMus.textContent = "+ Музыка (файл)";
        addMus.addEventListener("click", () => { pendingFilePurpose = "music"; hiddenFileInput.accept = "audio/*"; hiddenFileInput.click(); });

        const recBtn = document.createElement("button");
        recBtn.type = "button";
        const isRec = voiceRecorder && voiceRecorder.state === "recording";
        recBtn.className = `fpe-chip ${isRec ? "is-danger" : ""}`;
        recBtn.textContent = isRec ? `⏹ Стоп (${Math.floor((Date.now() - voiceStartMs) / 1000)}с)` : "🎙 Записать голос";
        recBtn.addEventListener("click", toggleVoiceRecording);

        const extBtn = document.createElement("button");
        extBtn.type = "button"; extBtn.className = "fpe-chip"; extBtn.textContent = "Извлечь из видео";
        extBtn.addEventListener("click", extractAudioFromSelectedClip);
        topRow.append(addMus, recBtn, extBtn);
        dr.appendChild(topRow);

        /* Звуковые эффекты (SFX) */
        const sfxRow = document.createElement("div");
        sfxRow.className = "fpe-row";
        (core ? core.BUILTIN_SFX : []).forEach((sfx) => {
          const b = document.createElement("button");
          b.type = "button"; b.className = "fpe-chip"; b.textContent = `🔊 ${sfx.name}`;
          b.addEventListener("click", async () => {
            const gen = core.synthesizeSfxBlob(sfx.id);
            const url = URL.createObjectURL(gen.blob);
            blobUrlsToRevoke.push(url);
            const peaks = await core.extractWaveformPeaks(gen.blob, 36);
            const tr = {
              id: uid("sfx"),
              kind: "sfx",
              name: `SFX: ${gen.name}`,
              srcUrl: url,
              offset: currentTl,
              trimStart: 0,
              trimEnd: gen.duration,
              srcDur: gen.duration,
              volume: 0.9,
              fadeIn: 0,
              fadeOut: 0.05,
              pan: 0,
              muted: false,
              peaks,
            };
            state.audioTracks.push(tr);
            state.selectedItem = { type: "audio", id: tr.id };
            pushHistory(`SFX: ${gen.name}`);
            renderTimeline();
            renderDrawer();
          });
          sfxRow.appendChild(b);
        });
        dr.appendChild(sfxRow);

        /* Настройки выбранной аудиодорожки */
        const selAud = state.audioTracks.find((a) => state.selectedItem && state.selectedItem.id === a.id) || state.audioTracks[0];
        if (selAud) {
          const aHead = document.createElement("div");
          aHead.className = "fpe-row-wrap";
          const mBtn = document.createElement("button");
          mBtn.type = "button"; mBtn.className = `fpe-chip ${selAud.muted ? "is-active" : ""}`;
          mBtn.textContent = selAud.muted ? "🔇 Вкл. звук" : "🔊 Заглушить";
          mBtn.addEventListener("click", () => { selAud.muted = !selAud.muted; pushHistory("Mute аудио"); renderTimeline(); renderDrawer(); });
          const dBtn = document.createElement("button");
          dBtn.type = "button"; dBtn.className = "fpe-chip is-danger"; dBtn.textContent = "Удалить дорожку";
          dBtn.addEventListener("click", () => {
            state.audioTracks = state.audioTracks.filter((x) => x.id !== selAud.id);
            state.selectedItem = null;
            pushHistory("Удаление аудио"); renderTimeline(); renderDrawer();
          });
          aHead.append(mBtn, dBtn);
          dr.appendChild(aHead);

          addSlider(dr, "Громкость (%)", 0, 100, Math.round(selAud.volume * 100), (v) => { selAud.volume = v / 100; }, () => pushHistory("Громкость аудио"), () => { selAud.volume = 0.8; renderDrawer(); });
          addSlider(dr, "Позиция (сек)", 0, Math.max(1, totalDuration()), selAud.offset, (v) => { selAud.offset = snapTime(v, selAud.id); renderTimeline(); }, () => pushHistory("Сдвиг аудио"), () => { selAud.offset = 0; renderTimeline(); renderDrawer(); }, 0.1);
          addSlider(dr, "Обрезка начало", 0, Math.max(0.1, selAud.trimEnd - 0.1), selAud.trimStart, (v) => { selAud.trimStart = v; renderTimeline(); }, () => pushHistory("Обрезка аудио"), () => { selAud.trimStart = 0; renderTimeline(); renderDrawer(); }, 0.1);
          addSlider(dr, "Обрезка конец", Math.min(selAud.srcDur, selAud.trimStart + 0.1), selAud.srcDur, selAud.trimEnd, (v) => { selAud.trimEnd = v; renderTimeline(); }, () => pushHistory("Обрезка аудио"), () => { selAud.trimEnd = selAud.srcDur; renderTimeline(); renderDrawer(); }, 0.1);
          addSlider(dr, "Плавный вход (с)", 0, 3, selAud.fadeIn || 0, (v) => { selAud.fadeIn = v; }, () => pushHistory("Fade-in"), () => { selAud.fadeIn = 0; renderDrawer(); }, 0.1);
          addSlider(dr, "Затухание (с)", 0, 3, selAud.fadeOut || 0, (v) => { selAud.fadeOut = v; }, () => pushHistory("Fade-out"), () => { selAud.fadeOut = 0; renderDrawer(); }, 0.1);
          addSlider(dr, "Баланс (L / R)", -1, 1, selAud.pan || 0, (v) => { selAud.pan = v; }, () => pushHistory("Баланс"), () => { selAud.pan = 0; renderDrawer(); }, 0.1);
        }
      } else if (activeCat === "text") {
        const selTx = state.texts.find((t) => state.selectedItem && state.selectedItem.id === t.id);
        const row = document.createElement("div");
        row.className = "fpe-row-wrap";
        const inp = document.createElement("input");
        inp.className = "fpe-input"; inp.placeholder = "Текст на видео…";
        inp.value = selTx ? selTx.text : "";
        const addBtn = document.createElement("button");
        addBtn.type = "button"; addBtn.className = "fpe-chip is-accent";
        addBtn.textContent = "+ Добавить текст";
        addBtn.addEventListener("click", () => {
          const tx = {
            id: uid("tx"),
            text: inp.value || "Заголовок",
            start: currentTl,
            end: Math.min(totalDuration(), currentTl + 2.5),
            x: 0.5, y: 0.5,
            font: FONTS[0].id, fontSize: 32,
            color: "#ffffff", strokeColor: "#000000", strokeWidth: 2,
            shadow: true, align: "center", rotate: 0, opacity: 1,
            visible: true, locked: false,
          };
          state.texts.push(tx);
          state.selectedItem = { type: "text", id: tx.id };
          pushHistory("Добавлен текст");
          renderTimeline(); renderOverlays(); renderDrawer();
        });
        inp.addEventListener("input", () => { if (selTx) { selTx.text = inp.value; renderOverlays(); renderTimeline(); } });
        inp.addEventListener("change", () => { if (selTx) pushHistory("Редактирование текста"); });
        row.append(inp, addBtn);
        dr.appendChild(row);

        if (selTx) {
          const fRow = document.createElement("div");
          fRow.className = "fpe-row";
          FONTS.forEach((f) => {
            const b = document.createElement("button");
            b.type = "button"; b.className = `fpe-chip ${selTx.font === f.id ? "is-active" : ""}`; b.textContent = f.name;
            b.addEventListener("click", () => { selTx.font = f.id; pushHistory("Шрифт"); renderOverlays(); renderDrawer(); });
            fRow.appendChild(b);
          });
          const colIn = document.createElement("input");
          colIn.type = "color"; colIn.className = "fpe-input"; colIn.style.maxWidth = "52px"; colIn.value = selTx.color;
          colIn.addEventListener("input", () => { selTx.color = colIn.value; renderOverlays(); });
          const delBtn = document.createElement("button");
          delBtn.type = "button"; delBtn.className = "fpe-chip is-danger"; delBtn.textContent = "Удалить";
          delBtn.addEventListener("click", () => {
            state.texts = state.texts.filter((x) => x.id !== selTx.id);
            state.selectedItem = null;
            pushHistory("Удаление текста"); renderTimeline(); renderOverlays(); renderDrawer();
          });
          fRow.append(colIn, delBtn);
          dr.appendChild(fRow);

          addSlider(dr, "Размер", 14, 72, selTx.fontSize, (v) => { selTx.fontSize = v; renderOverlays(); }, () => pushHistory("Размер текста"), () => { selTx.fontSize = 32; renderOverlays(); renderDrawer(); });
          addSlider(dr, "Поворот (°)", -180, 180, selTx.rotate || 0, (v) => { selTx.rotate = v; renderOverlays(); }, () => pushHistory("Поворот текста"), () => { selTx.rotate = 0; renderOverlays(); renderDrawer(); });
          addSlider(dr, "Прозрачность", 10, 100, Math.round((selTx.opacity ?? 1) * 100), (v) => { selTx.opacity = v / 100; renderOverlays(); }, () => pushHistory("Прозрачность"), () => { selTx.opacity = 1; renderOverlays(); renderDrawer(); });
          addSlider(dr, "Начало (сек)", 0, Math.max(0.1, selTx.end - 0.1), selTx.start, (v) => { selTx.start = v; renderTimeline(); renderOverlays(); }, () => pushHistory("Тайминг текста"), () => { selTx.start = 0; renderTimeline(); renderDrawer(); }, 0.1);
          addSlider(dr, "Конец (сек)", Math.min(totalDuration(), selTx.start + 0.2), totalDuration(), selTx.end, (v) => { selTx.end = v; renderTimeline(); renderOverlays(); }, () => pushHistory("Тайминг текста"), () => { selTx.end = totalDuration(); renderTimeline(); renderDrawer(); }, 0.1);
        }
      } else if (activeCat === "subs") {
        const addRow = document.createElement("div");
        addRow.className = "fpe-row-wrap";
        const inp = document.createElement("input");
        inp.className = "fpe-input"; inp.placeholder = "Текст субтитра в текущей точке…";
        const addBtn = document.createElement("button");
        addBtn.type = "button"; addBtn.className = "fpe-chip is-accent"; addBtn.textContent = "+ Субтитр";
        addBtn.addEventListener("click", () => {
          const sb = {
            id: uid("sub"),
            text: inp.value.trim() || "Новый субтитр",
            start: Number(currentTl.toFixed(2)),
            end: Number(Math.min(totalDuration(), currentTl + 2.0).toFixed(2)),
          };
          state.subtitles.push(sb);
          state.subtitles.sort((a, b) => a.start - b.start);
          state.selectedItem = { type: "sub", id: sb.id };
          pushHistory("Добавлен субтитр");
          renderTimeline(); renderOverlays(); renderDrawer();
        });
        const impBtn = document.createElement("button");
        impBtn.type = "button"; impBtn.className = "fpe-chip"; impBtn.textContent = "Импорт SRT";
        impBtn.addEventListener("click", () => {
          const raw = window.prompt("Вставьте текст субтитров в формате SRT или VTT:");
          if (!raw) return;
          const parsed = parseSrtOrVtt(raw);
          if (!parsed.length) { mount.showToast("Не удалось распознать тайминги SRT/VTT"); return; }
          state.subtitles = parsed;
          pushHistory("Импорт субтитров");
          renderTimeline(); renderOverlays(); renderDrawer();
        });
        addRow.append(inp, addBtn, impBtn);
        dr.appendChild(addRow);

        const selSub = state.subtitles.find((s) => state.selectedItem && state.selectedItem.id === s.id) || state.subtitles[0];
        if (selSub) {
          const edRow = document.createElement("div");
          edRow.className = "fpe-row-wrap";
          const edInp = document.createElement("input");
          edInp.className = "fpe-input"; edInp.value = selSub.text;
          edInp.addEventListener("input", () => { selSub.text = edInp.value; renderOverlays(); renderTimeline(); });
          edInp.addEventListener("change", () => pushHistory("Правка субтитра"));
          const delSub = document.createElement("button");
          delSub.type = "button"; delSub.className = "fpe-chip is-danger"; delSub.textContent = "Удалить";
          delSub.addEventListener("click", () => {
            state.subtitles = state.subtitles.filter((x) => x.id !== selSub.id);
            state.selectedItem = null;
            pushHistory("Удаление субтитра"); renderTimeline(); renderOverlays(); renderDrawer();
          });
          edRow.append(edInp, delSub);
          dr.appendChild(edRow);
          addSlider(dr, "Начало (сек)", 0, Math.max(0.05, selSub.end - 0.05), selSub.start, (v) => { selSub.start = v; renderTimeline(); renderOverlays(); }, () => pushHistory("Тайминг субтитра"), () => { selSub.start = 0; renderTimeline(); renderDrawer(); }, 0.05);
          addSlider(dr, "Конец (сек)", Math.min(totalDuration(), selSub.start + 0.05), totalDuration(), selSub.end, (v) => { selSub.end = v; renderTimeline(); renderOverlays(); }, () => pushHistory("Тайминг субтитра"), () => { selSub.end = Math.min(totalDuration(), selSub.start + 2); renderTimeline(); renderDrawer(); }, 0.05);
        }
      } else if (activeCat === "stickers") {
        const row = document.createElement("div");
        row.className = "fpe-row";
        STICKERS.forEach((em) => {
          const b = document.createElement("button");
          b.type = "button"; b.className = "fpe-chip"; b.style.fontSize = "18px"; b.textContent = em;
          b.addEventListener("click", () => {
            const st = { id: uid("stk"), emoji: em, start: currentTl, end: Math.min(totalDuration(), currentTl + 2.5), x: 0.5, y: 0.5, size: 54, rotate: 0, opacity: 1, visible: true, locked: false };
            state.stickers.push(st);
            state.selectedItem = { type: "sticker", id: st.id };
            pushHistory("Стикер");
            renderTimeline(); renderOverlays(); renderDrawer();
          });
          row.appendChild(b);
        });
        dr.appendChild(row);
        const selSt = state.stickers.find((s) => state.selectedItem && state.selectedItem.id === s.id);
        if (selSt) {
          addSlider(dr, "Размер", 24, 120, selSt.size, (v) => { selSt.size = v; renderOverlays(); }, () => pushHistory("Размер стикера"), () => { selSt.size = 54; renderOverlays(); renderDrawer(); });
          addSlider(dr, "Поворот (°)", -180, 180, selSt.rotate || 0, (v) => { selSt.rotate = v; renderOverlays(); }, () => pushHistory("Поворот стикера"), () => { selSt.rotate = 0; renderOverlays(); renderDrawer(); });
          const delSt = document.createElement("button");
          delSt.type = "button"; delSt.className = "fpe-chip is-danger"; delSt.textContent = "Удалить стикер";
          delSt.addEventListener("click", () => {
            state.stickers = state.stickers.filter((x) => x.id !== selSt.id);
            state.selectedItem = null;
            pushHistory("Удаление стикера"); renderTimeline(); renderOverlays(); renderDrawer();
          });
          dr.appendChild(delSt);
        }
      } else if (activeCat === "effects") {
        const row = document.createElement("div");
        row.className = "fpe-row";
        core.EFFECTS.forEach((ef) => {
          const b = document.createElement("button");
          b.type = "button"; b.className = `fpe-chip ${state.effectId === ef.id ? "is-active" : ""}`; b.textContent = ef.name;
          b.addEventListener("click", () => { state.effectId = ef.id; pushHistory(`Эффект: ${ef.name}`); applyVisualsAt(currentTl); renderDrawer(); });
          row.appendChild(b);
        });
        dr.appendChild(row);
        if (state.effectId !== "none") {
          addSlider(dr, "Сила эффекта", 0, 100, state.effectStrength, (v) => { state.effectStrength = v; applyVisualsAt(currentTl); }, () => pushHistory("Сила эффекта"), () => { state.effectStrength = 55; applyVisualsAt(currentTl); renderDrawer(); });
        }
      } else if (activeCat === "filters") {
        const row = document.createElement("div");
        row.className = "fpe-row";
        core.FILTERS.forEach((flt) => {
          const b = document.createElement("button");
          b.type = "button"; b.className = `fpe-chip ${state.filterId === flt.id ? "is-active" : ""}`; b.textContent = flt.name;
          b.addEventListener("click", () => { state.filterId = flt.id; pushHistory(`Фильтр: ${flt.name}`); applyVisualsAt(currentTl); renderDrawer(); });
          row.appendChild(b);
        });
        dr.appendChild(row);
        if (state.filterId !== "none") {
          addSlider(dr, "Интенсивность", 0, 100, state.filterIntensity, (v) => { state.filterIntensity = v; applyVisualsAt(currentTl); }, () => pushHistory("Интенсивность фильтра"), () => { state.filterIntensity = 100; applyVisualsAt(currentTl); renderDrawer(); });
        }
      } else if (activeCat === "color") {
        const rst = document.createElement("button");
        rst.type = "button"; rst.className = "fpe-chip is-danger"; rst.style.marginBottom = "8px"; rst.textContent = "Сбросить цветокоррекцию";
        rst.addEventListener("click", () => { state.color = core.defaultColorState(); pushHistory("Сброс цвета"); applyVisualsAt(currentTl); renderDrawer(); });
        dr.appendChild(rst);
        core.COLOR_CONTROLS.forEach((ctrl) => {
          addSlider(dr, ctrl.label, ctrl.min, ctrl.max, state.color[ctrl.key] || 0, (v) => { state.color[ctrl.key] = v; applyVisualsAt(currentTl); }, () => pushHistory(ctrl.label), () => { state.color[ctrl.key] = 0; applyVisualsAt(currentTl); renderDrawer(); });
        });
      } else if (activeCat === "crop" && selClip) {
        const aRow = document.createElement("div");
        aRow.className = "fpe-row";
        ["orig", "9:16", "16:9", "1:1", "4:5", "4:3"].forEach((a) => {
          const b = document.createElement("button");
          b.type = "button"; b.className = `fpe-chip ${state.aspect === a ? "is-active" : ""}`; b.textContent = a === "orig" ? "Оригинал" : a;
          b.addEventListener("click", () => { state.aspect = a; pushHistory(`Кадр ${a}`); resizeVideoBox(); renderDrawer(); });
          aRow.appendChild(b);
        });
        dr.appendChild(aRow);
        const tRow = document.createElement("div");
        tRow.className = "fpe-row-wrap";
        const rBtn = document.createElement("button");
        rBtn.type = "button"; rBtn.className = "fpe-chip"; rBtn.textContent = "↻ Поворот 90°";
        rBtn.addEventListener("click", () => { selClip.rotate90 = ((selClip.rotate90 || 0) + 90) % 360; pushHistory("Поворот"); applyVisualsAt(currentTl); });
        const fBtn = document.createElement("button");
        fBtn.type = "button"; fBtn.className = "fpe-chip"; fBtn.textContent = "⇄ Отразить";
        fBtn.addEventListener("click", () => { selClip.flipH = !selClip.flipH; pushHistory("Отражение"); applyVisualsAt(currentTl); });
        const pipBtn = document.createElement("button");
        pipBtn.type = "button"; pipBtn.className = "fpe-chip is-accent"; pipBtn.textContent = "+ Наложить фото/видео (PIP)";
        pipBtn.addEventListener("click", () => { pendingFilePurpose = "add_pip"; hiddenFileInput.accept = "image/*,video/*"; hiddenFileInput.click(); });
        tRow.append(rBtn, fBtn, pipBtn);
        dr.appendChild(tRow);
      } else if (activeCat === "layers") {
        const list = document.createElement("div");
        list.className = "fpe-card-list";
        const addGroup = (arr, type, labelFn) => {
          arr.forEach((item, idx) => {
            const row = document.createElement("div");
            row.className = `fpe-layer-item ${state.selectedItem && state.selectedItem.id === item.id ? "is-active" : ""}`;
            row.innerHTML = `<div class="fpe-layer-name">${item.locked ? "🔒 " : ""}${labelFn(item)}</div>`;
            const acts = document.createElement("div");
            acts.className = "fpe-layer-actions";
            const mk = (t, fn) => { const b = document.createElement("button"); b.type = "button"; b.textContent = t; b.addEventListener("click", (e) => { e.stopPropagation(); fn(); }); return b; };
            if ("visible" in item) acts.appendChild(mk(item.visible === false ? "○" : "👁", () => { item.visible = item.visible === false; pushHistory("Видимость"); renderOverlays(); renderDrawer(); }));
            if ("locked" in item) acts.appendChild(mk(item.locked ? "🔒" : "🔓", () => { item.locked = !item.locked; pushHistory("Блокировка"); renderDrawer(); }));
            acts.appendChild(mk("🗑", () => {
              if (item.locked) { mount.showToast("Слой заблокирован"); return; }
              arr.splice(idx, 1);
              pushHistory("Удаление слоя"); renderTimeline(); renderOverlays(); renderDrawer();
            }));
            row.appendChild(acts);
            row.addEventListener("click", () => { state.selectedItem = { type, id: item.id }; renderDrawer(); renderOverlays(); });
            list.appendChild(row);
          });
        };
        addGroup(state.pips, "pip", (p) => `▣ ${p.name}`);
        addGroup(state.texts, "text", (t) => `T ${t.text}`);
        addGroup(state.stickers, "sticker", (s) => `${s.emoji} Стикер`);
        addGroup(state.subtitles, "sub", (s) => `CC ${s.text}`);
        addGroup(state.audioTracks, "audio", (a) => `🎵 ${a.name}`);
        if (!list.children.length) {
          dr.innerHTML += `<div class="fpe-hint">Дополнительных слоёв пока нет. Добавьте текст, стикер, субтитры, PIP или аудио.</div>`;
        } else {
          dr.appendChild(list);
        }
      }
    }

    /* Загрузка метаданных видео */
    vid.addEventListener("loadedmetadata", () => {
      const d = Number.isFinite(vid.duration) && vid.duration > 0 ? vid.duration : 5;
      if (state.clips.length === 1 && state.clips[0].srcUrl === ctx.mediaUrl && state.clips[0].end === 5 && d !== 5) {
        state.clips[0].end = d;
        state.clips[0].srcDur = d;
        history = [JSON.stringify(state)];
        historyIdx = 0;
      }
      resizeVideoBox();
      applyVisualsAt(currentTl);
      renderTimeline();
    });

    const onResize = () => resizeVideoBox();
    window.addEventListener("resize", onResize);

    renderDock();
    renderDrawer();
    renderTimeline();
    resizeVideoBox();

    /* Экспорт с реальным прогрессом и поддержкой отмены */
    async function exportMedia(onProgress, cfg, signal) {
      stopPlayback();
      const exp = cfg || {};
      const tot = totalDuration();
      const fps = Number(exp.fps) || Number(projectSettings.fps) || 30;
      const asp = exp.aspect || state.aspect || projectSettings.aspect || "orig";
      const targetH = exp.resolution === "1080p" ? 1080 : (exp.resolution === "480p" ? 480 : 720);
      let ratio = (vid.videoWidth && vid.videoHeight) ? (vid.videoWidth / vid.videoHeight) : (9 / 16);
      if (asp && asp !== "orig" && asp.includes(":")) {
        const [aw, ah] = asp.split(":").map(Number);
        if (aw > 0 && ah > 0) ratio = aw / ah;
      }
      const outH = targetH;
      const outW = Math.max(240, Math.round(outH * ratio) & ~1);

      const canvas = document.createElement("canvas");
      canvas.width = outW;
      canvas.height = outH;
      const g = canvas.getContext("2d");

      const mimeCandidates = exp.format === "mp4"
        ? ["video/mp4", "video/webm;codecs=vp9", "video/webm;codecs=vp8", "video/webm"]
        : ["video/webm;codecs=vp9", "video/webm;codecs=vp8", "video/webm"];
      const mime = (typeof MediaRecorder !== "undefined" && MediaRecorder.isTypeSupported)
        ? (mimeCandidates.find((m) => MediaRecorder.isTypeSupported(m)) || "video/webm")
        : "video/webm";
      const bps = exp.quality === "low" ? 1400000 : (exp.quality === "medium" ? 2800000 : 5200000);

      /* Предзагрузка картинок для freeze/image клипов и PIP */
      const imgMap = new Map();
      const urlsToLoad = new Set();
      state.clips.forEach((c) => { if (c.kind !== "video") urlsToLoad.add(c.srcUrl); });
      state.pips.forEach((p) => { if (p.kind === "image") urlsToLoad.add(p.srcUrl); });
      await Promise.all(Array.from(urlsToLoad).map((u) => new Promise((res) => {
        const im = new Image();
        im.crossOrigin = "anonymous";
        im.onload = () => { imgMap.set(u, im); res(); };
        im.onerror = () => res();
        im.src = u;
      })));

      const stream = canvas.captureStream(fps);
      const chunks = [];
      const rec = new MediaRecorder(stream, { mimeType: mime, videoBitsPerSecond: bps });
      rec.ondataavailable = (ev) => { if (ev.data && ev.data.size) chunks.push(ev.data); };
      const recDone = new Promise((resolve) => { rec.onstop = () => resolve(new Blob(chunks, { type: mime })); });
      rec.start(200);

      const effColor = core.computeEffectiveColor(state.color, state.filterId, state.filterIntensity);
      const baseCssFilter = core.buildCssFilterFromColor(effColor, state.effectId, state.effectStrength);

      let t = 0;
      const dt = 1 / Math.min(30, fps);
      let thumbBlob = null;

      while (t <= tot) {
        if (signal && signal.aborted) {
          try { rec.stop(); } catch (_) {}
          throw new Error("Экспорт отменён");
        }
        const loc = locateAt(t);
        g.fillStyle = projectSettings.bgColor || "#000000";
        g.fillRect(0, 0, outW, outH);

        if (loc && !state.trackMuted.video) {
          const { clip, localTl, dur, srcTime } = loc;
          let drawSrc = null;
          if (clip.kind === "video") {
            if (activeSrcUrl !== clip.srcUrl) { activeSrcUrl = clip.srcUrl; vid.src = clip.srcUrl; }
            try { vid.currentTime = srcTime; } catch (_) {}
            await new Promise((r) => setTimeout(r, 12));
            if (vid.videoWidth > 0) drawSrc = vid;
          } else {
            drawSrc = imgMap.get(clip.srcUrl) || null;
          }

          if (drawSrc) {
            const tf = evalClipTransform(clip, localTl, dur);
            const tr = clip.transition || "none";
            const trDur = Math.min(dur * 0.45, Number(clip.transitionDur) || 0.5);
            let trTx = 0, trScale = 1, trOp = 1, veilCol = "", veilOp = 0;
            if (tr !== "none" && localTl < trDur && loc.index > 0) {
              const p = smoothstep(localTl / Math.max(0.05, trDur));
              if (tr === "dissolve") trOp = p;
              else if (tr === "fade_black") { veilCol = "#000"; veilOp = 1 - p; }
              else if (tr === "fade_white") { veilCol = "#fff"; veilOp = 1 - p; }
              else if (tr === "slide_left") trTx = (1 - p) * outW;
              else if (tr === "zoom") trScale = 1 + (1 - p) * 0.35;
            }

            g.save();
            g.filter = baseCssFilter;
            g.globalAlpha = Math.max(0, Math.min(1, tf.opacity * trOp));
            g.translate(outW / 2 + (tf.x / 100) * outW + trTx, outH / 2 + (tf.y / 100) * outH);
            g.rotate((tf.rotate * Math.PI) / 180);
            g.scale(tf.scale * trScale * (clip.flipH ? -1 : 1), tf.scale * trScale);

            const sw = drawSrc.videoWidth || drawSrc.naturalWidth || outW;
            const sh = drawSrc.videoHeight || drawSrc.naturalHeight || outH;
            const scFit = fitMode === "cover" ? Math.max(outW / sw, outH / sh) : Math.min(outW / sw, outH / sh);
            g.drawImage(drawSrc, -(sw * scFit) / 2, -(sh * scFit) / 2, sw * scFit, sh * scFit);
            g.restore();

            if (veilOp > 0.01) {
              g.fillStyle = veilCol;
              g.globalAlpha = veilOp;
              g.fillRect(0, 0, outW, outH);
              g.globalAlpha = 1;
            }
          }
        }

        /* PIP, текст, стикеры, субтитры в кадре экспорта */
        if (!state.trackMuted.pip) {
          state.pips.forEach((p) => {
            if (p.visible === false || t < p.start || t > p.end) return;
            const im = imgMap.get(p.srcUrl);
            if (!im) return;
            const pw = outW * (p.scale || 0.34);
            const ph = pw * (im.naturalHeight / (im.naturalWidth || 1));
            g.save();
            g.globalAlpha = p.opacity ?? 1;
            g.drawImage(im, p.x * outW - pw / 2, p.y * outH - ph / 2, pw, ph);
            g.restore();
          });
        }
        if (!state.trackMuted.text) {
          state.texts.forEach((tx) => {
            if (tx.visible === false || t < tx.start || t > tx.end) return;
            g.save();
            g.globalAlpha = tx.opacity ?? 1;
            g.translate(tx.x * outW, tx.y * outH);
            g.rotate(((tx.rotate || 0) * Math.PI) / 180);
            const fs = Math.round((tx.fontSize || 32) * (outW / 420));
            g.font = `800 ${fs}px ${tx.font || "sans-serif"}`;
            g.textAlign = tx.align || "center";
            g.textBaseline = "middle";
            if ((tx.strokeWidth || 0) > 0) {
              g.lineWidth = tx.strokeWidth * (outW / 420);
              g.strokeStyle = tx.strokeColor || "#000";
              g.strokeText(tx.text || "", 0, 0);
            }
            g.fillStyle = tx.color || "#fff";
            g.fillText(tx.text || "", 0, 0);
            g.restore();
          });
        }
        if (!state.trackMuted.sticker) {
          state.stickers.forEach((st) => {
            if (st.visible === false || t < st.start || t > st.end) return;
            g.save();
            g.globalAlpha = st.opacity ?? 1;
            g.translate(st.x * outW, st.y * outH);
            g.rotate(((st.rotate || 0) * Math.PI) / 180);
            g.font = `${Math.round((st.size || 54) * (outW / 420))}px sans-serif`;
            g.textAlign = "center"; g.textBaseline = "middle";
            g.fillText(st.emoji || "✨", 0, 0);
            g.restore();
          });
        }
        if (!state.trackMuted.sub) {
          const activeSub = state.subtitles.find((s) => t >= s.start && t < s.end);
          if (activeSub) {
            const fs = Math.max(18, Math.round(outW * 0.048));
            g.save();
            g.font = `700 ${fs}px sans-serif`;
            g.textAlign = "center"; g.textBaseline = "middle";
            const tw = Math.min(outW * 0.88, g.measureText(activeSub.text).width + 24);
            g.fillStyle = "rgba(8,10,16,0.78)";
            g.beginPath();
            g.roundRect(outW / 2 - tw / 2, outH * 0.86 - fs, tw, fs * 1.9, 10);
            g.fill();
            g.fillStyle = "#fff";
            g.fillText(activeSub.text, outW / 2, outH * 0.86);
            g.restore();
          }
        }

        if (!thumbBlob) {
          thumbBlob = await new Promise((res) => canvas.toBlob(res, "image/jpeg", 0.82));
        }
        const pct = Math.min(96, Math.round((t / Math.max(0.1, tot)) * 95));
        if (onProgress) onProgress(`Рендеринг видео… ${pct}%`, pct);
        t += dt;
      }

      rec.stop();
      const blob = await recDone;
      const ext = mime.includes("mp4") ? "mp4" : "webm";
      return {
        blob,
        thumbBlob,
        filename: `edited_${Date.now()}.${ext}`,
        width: outW,
        height: outH,
        durationSec: Math.round(tot),
      };
    }

    return {
      undo,
      redo,
      resetAll,
      setCompareOriginal(on) {
        compareOriginal = Boolean(on);
        applyVisualsAt(currentTl);
        renderOverlays();
      },
      setFitMode(mode) {
        fitMode = mode === "cover" ? "cover" : "contain";
        resizeVideoBox();
      },
      setViewTransform(zoom, panX, panY) {
        viewTransform = { zoom, panX, panY };
        resizeVideoBox();
      },
      applyProjectSettings(settings) {
        projectSettings = Object.assign({}, projectSettings, settings || {});
        if (settings && settings.aspect) state.aspect = settings.aspect;
        resizeVideoBox();
      },
      serializeProject() {
        return clone(state);
      },
      restoreProject(data) {
        if (!data || !Array.isArray(data.clips) || !data.clips.length) return;
        stopPlayback();
        state = Object.assign(makeInitialState(5), clone(data));
        /* Если в восстановленном проекте был временный blob URL, заменяем на текущий mediaUrl */
        state.clips.forEach((c) => {
          if (c.kind === "video" && (!c.srcUrl || c.srcUrl.startsWith("blob:"))) c.srcUrl = ctx.mediaUrl;
        });
        state.selectedClipId = state.clips[0].id;
        history = [JSON.stringify(state)];
        historyIdx = 0;
        mount.updateHistoryButtons(false, false);
        seekTimeline(0);
        renderTimeline();
        renderDrawer();
      },
      exportMedia,
      destroy() {
        destroyed = true;
        stopPlayback();
        clearTimeout(autosaveTimer);
        clearInterval(voiceTimerId);
        window.removeEventListener("resize", onResize);
        audioRuntime.forEach((rt) => {
          try { rt.el.pause(); rt.el.src = ""; rt.ctx && rt.ctx.close(); } catch (_) {}
        });
        audioRuntime.clear();
        blobUrlsToRevoke.forEach((u) => { try { URL.revokeObjectURL(u); } catch (_) {} });
        if (hiddenFileInput.parentNode) hiddenFileInput.parentNode.removeChild(hiddenFileInput);
      },
    };
  }

  window.FrankPhotoVideoEditor = { create };
})();
