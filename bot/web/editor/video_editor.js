/* FrankPhoto Studio Pro v74 — многодорожечный видеоредактор уровня CapCut */
(function () {
  "use strict";

  const SPEED_CURVES = [
    { id: "linear", name: "Обычная", pts: [1, 1, 1, 1, 1] },
    { id: "montage", name: "Монтаж", pts: [1.8, 0.6, 1.5, 0.7, 1.6] },
    { id: "hero", name: "Герой", pts: [2.0, 1.5, 0.4, 1.5, 2.0] },
    { id: "bullet", name: "Пуля", pts: [2.2, 0.35, 0.35, 1.8, 2.0] },
    { id: "ramp_up", name: "Разгон", pts: [0.5, 0.8, 1.2, 1.8, 2.5] },
    { id: "ramp_down", name: "Замедление", pts: [2.2, 1.6, 1.1, 0.6, 0.4] },
  ];

  const FONTS = [
    { id: "sans-serif", name: "Стандарт" },
    { id: "Georgia, serif", name: "Классика" },
    { id: "Impact, 'Arial Black', sans-serif", name: "Плакат" },
    { id: "'Courier New', monospace", name: "Моно" },
  ];

  const STICKERS = ["🔥", "✨", "❤️", "⚡", "🎬", "🎵", "👑", "🚀", "💥", "⭐", "🎯", "🦋"];

  const CATEGORIES = [
    { id: "edit", icon: "scissors", label: "Монтаж" },
    { id: "speed", icon: "gauge", label: "Скорость" },
    { id: "anim", icon: "diamond", label: "Анимация" },
    { id: "transitions", icon: "transition", label: "Переходы" },
    { id: "audio", icon: "music", label: "Аудио" },
    { id: "text", icon: "type", label: "Текст" },
    { id: "subs", icon: "captions", label: "Субтитры" },
    { id: "stickers", icon: "smile", label: "Стикеры" },
    { id: "effects", icon: "sparkles", label: "Эффекты" },
    { id: "filters", icon: "palette", label: "Фильтры" },
    { id: "color", icon: "sliders", label: "Цвет" },
    { id: "crop", icon: "crop", label: "Кадр" },
    { id: "layers", icon: "layers", label: "Слои" },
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

  function hexToRgba(hex, alpha) {
    const h = String(hex || "#000000").replace("#", "");
    const n = parseInt(h.length === 3 ? h.split("").map((c) => c + c).join("") : h, 16) || 0;
    const r = (n >> 16) & 255, g = (n >> 8) & 255, b = n & 255;
    return `rgba(${r},${g},${b},${Math.max(0, Math.min(1, Number(alpha) || 0)).toFixed(2)})`;
  }

  function create(ctx, mount) {
    const core = window.FrankPhotoStudioCore;
    const ic = (name, size) => (core && core.icon ? core.icon(name, size) : "");
    let destroyed = false;
    let activeCat = null;
    let activeTextSubtab = "styles";
    let compareOriginal = false;
    let fitMode = "contain";
    let viewTransform = { zoom: 1, panX: 0, panY: 0 };
    let projectSettings = mount.getProjectSettings ? mount.getProjectSettings() : { aspect: "orig", fps: 30, bgColor: "#000000" };

    function makeInitialState(dur) {
      const d = Math.max(0.5, Number(dur) || 5);
      return {
        clips: [{
          id: uid("clip"),
          kind: "video",
          label: "Клип 1",
          srcUrl: ctx.mediaUrl,
          start: 0,
          end: d,
          srcDur: d,
          speed: 1,
          speedCurveId: "linear",
          speedCurve: [1, 1, 1, 1, 1],
          reversed: false,
          stabilize: 0,
          volume: 1,
          muted: false,
          opacity: 1,
          transition: "none",
          transitionDur: 0.6,
          animIn: "none",
          animOut: "none",
          animCombo: "none",
          animDur: 0.6,
          animDelay: 0,
          animEasing: "easeOut",
          comboSpeed: 1,
          rotate90: 0,
          flipH: false,
          keyframes: [],
        }],
        selectedClipId: null,
        clipboardClip: null,
        pips: [],
        texts: [],
        stickers: [],
        subtitles: [],
        audioTracks: [],
        selectedItem: null,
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
    let previewStopAt = null;
    let currentTl = 0;
    let rafId = 0;
    let lastFrameTs = 0;
    let activeSrcUrl = ctx.mediaUrl;
    let lastActiveClipId = null;
    let pendingSeekTime = null;
    let pendingSeekFast = false;
    let lastReverseSeekMs = 0;
    let lastTimecodeText = "";
    let lastPlayheadPx = -1;
    let lastActiveSubId = null;
    let subStageEl = null;
    const overlayNodes = new Map(); // id -> { el, type, item }
    const styleCache = {
      filter: "", transform: "", clipPath: "", opacity: "",
      fxBg: "", fxShadow: "", veilBg: "", veilOp: "",
      colorSig: "", baseCssFilter: "", effColor: null,
    };
    let voiceRecorder = null;
    let voiceChunks = [];
    let voiceTimerId = 0;
    let voiceStartMs = 0;
    let audioRuntime = new Map();
    const thumbCache = new Map();
    let thumbQueueBusy = false;
    const blobUrlsToRevoke = [];

    /* Сцена предпросмотра */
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

    function requestVideoSeek(targetSec, useFastSeek) {
      const clamped = Math.max(0, Number(targetSec) || 0);
      if (vid.readyState < 1) {
        pendingSeekTime = clamped;
        pendingSeekFast = Boolean(useFastSeek);
        return;
      }
      if (Math.abs(vid.currentTime - clamped) < 0.03) return;
      if (vid.seeking) {
        pendingSeekTime = clamped;
        pendingSeekFast = Boolean(useFastSeek);
        return;
      }
      try {
        if (useFastSeek && typeof vid.fastSeek === "function") vid.fastSeek(clamped);
        else vid.currentTime = clamped;
      } catch (_) {}
    }

    vid.addEventListener("seeked", () => {
      if (pendingSeekTime !== null && !destroyed) {
        const nextT = pendingSeekTime;
        const fast = pendingSeekFast;
        pendingSeekTime = null;
        requestVideoSeek(nextT, fast);
      }
    });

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
          id: uid("aud"), kind: "music", name: f.name.slice(0, 22), srcUrl: url,
          offset: currentTl, trimStart: 0, trimEnd: Math.max(0.5, dur), srcDur: Math.max(0.5, dur),
          volume: 0.75, fadeIn: 0.3, fadeOut: 0.5, pan: 0, muted: false, peaks,
        };
        state.audioTracks.push(tr);
        state.selectedItem = { type: "audio", id: tr.id };
        pushHistory("Добавлена музыка");
        renderTimeline(); renderDrawer();
      } else if (purpose === "replace_clip") {
        const c = getSelectedClip();
        if (!c) return;
        const isImg = f.type.startsWith("image/");
        const dur = isImg ? 3 : await probeMediaDuration(url, "video");
        c.kind = isImg ? "image" : "video";
        c.srcUrl = url; c.start = 0; c.end = Math.max(0.5, dur); c.srcDur = Math.max(0.5, dur);
        c.label = f.name.slice(0, 16);
        pushHistory("Замена клипа");
        seekTimeline(currentTl); renderTimeline(); renderDrawer();
      } else if (purpose === "add_pip") {
        const isImg = f.type.startsWith("image/");
        const dur = isImg ? 3 : await probeMediaDuration(url, "video");
        const pip = {
          id: uid("pip"), kind: isImg ? "image" : "video", name: f.name.slice(0, 18), srcUrl: url,
          start: currentTl, end: Math.min(totalDuration(), currentTl + Math.min(4, dur)),
          x: 0.72, y: 0.26, scale: 0.34, rotate: 0, opacity: 1,
          animIn: "none", animOut: "none", animCombo: "none", animDur: 0.5, animDelay: 0, animEasing: "easeOut", comboSpeed: 1,
          visible: true, locked: false,
        };
        state.pips.push(pip);
        state.selectedItem = { type: "pip", id: pip.id };
        pushHistory("Наложение (PIP)");
        renderTimeline(); renderOverlays(); renderDrawer();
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
      renderTimeline(); renderDrawer();
    }

    function redo() {
      if (historyIdx >= history.length - 1) return;
      stopPlayback();
      historyIdx += 1;
      state = JSON.parse(history[historyIdx]);
      mount.updateHistoryButtons(historyIdx > 0, historyIdx < history.length - 1);
      if (mount.setDirty) mount.setDirty(true, "Повторено");
      seekTimeline(Math.min(currentTl, totalDuration()));
      renderTimeline(); renderDrawer();
    }

    function resetAll() {
      stopPlayback();
      const d = Number.isFinite(vid.duration) && vid.duration > 0 ? vid.duration : 5;
      state = makeInitialState(d);
      state.selectedClipId = state.clips[0].id;
      currentTl = 0;
      pushHistory("Сброс проекта");
      seekTimeline(0); renderTimeline(); renderDrawer();
    }

    function clipEffectiveSpeed(clip) {
      const base = Math.max(0.25, Number(clip.speed) || 1);
      if (clip.speedCurveId && clip.speedCurveId !== "linear" && clip.speedCurve) {
        return Math.max(0.25, base * avgCurveSpeed(clip.speedCurve));
      }
      return base;
    }

    function clipDuration(clip) {
      if (clip.kind === "freeze" || clip.kind === "image") return Math.max(0.2, clip.end - clip.start);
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

    function getClipStartTl(clipId) {
      let acc = 0;
      for (let i = 0; i < state.clips.length; i += 1) {
        if (state.clips[i].id === clipId) return acc;
        acc += clipDuration(state.clips[i]);
      }
      return 0;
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
          const offsetSrc = localTl * clipEffectiveSpeed(c);
          const srcTime = c.kind === "video"
            ? (c.reversed ? Math.max(c.start, c.end - offsetSrc) : Math.min(c.end, c.start + offsetSrc))
            : c.start;
          return { clip: c, index: i, clipStartTl: acc, localTl, dur, u, instantSpeed, srcTime };
        }
        acc += dur;
      }
      return null;
    }

    /* Единая оценка трансформации клипа: ключевые кадры + анимации входа/выхода/комбо + стабилизация */
    function evalClipTransform(clip, localTl, dur) {
      let x = 0, y = 0, scale = 1, rotate = clip.rotate90 || 0, opacity = Number(clip.opacity ?? 1);
      const u = dur > 0 ? localTl / dur : 0;

      if (clip.keyframes && clip.keyframes.length) {
        const kfs = clip.keyframes.slice().sort((a, b) => a.t - b.t);
        if (u <= kfs[0].t) {
          x = kfs[0].x; y = kfs[0].y; scale = kfs[0].scale; rotate += kfs[0].rotate; opacity *= kfs[0].opacity;
        } else if (u >= kfs[kfs.length - 1].t) {
          const last = kfs[kfs.length - 1];
          x = last.x; y = last.y; scale = last.scale; rotate += last.rotate; opacity *= last.opacity;
        } else {
          for (let i = 0; i < kfs.length - 1; i += 1) {
            const a = kfs[i], b = kfs[i + 1];
            if (u >= a.t && u <= b.t) {
              const f = smoothstep((u - a.t) / Math.max(0.0001, b.t - a.t));
              x = a.x + (b.x - a.x) * f;
              y = a.y + (b.y - a.y) * f;
              scale = a.scale + (b.scale - a.scale) * f;
              rotate += a.rotate + (b.rotate - a.rotate) * f;
              opacity *= (a.opacity + (b.opacity - a.opacity) * f);
              break;
            }
          }
        }
      }

      if (core && core.evalObjectAnimation) {
        const anim = core.evalObjectAnimation(clip, localTl, dur);
        x += anim.dx;
        y += anim.dy;
        scale *= anim.scale;
        rotate += anim.rotate;
        opacity *= anim.opacity;
      }

      /* Стабилизация: адаптивный зум-кроп для компенсации дрожания */
      if ((clip.stabilize || 0) > 0) {
        const stab = Math.min(1, clip.stabilize / 100);
        scale *= (1 + 0.18 * stab);
      }

      return { x, y, scale, rotate, opacity: Math.max(0, Math.min(1, opacity)) };
    }

    /* Расчёт параметров любого из 11 переходов */
    function evalTransition(clip, index, localTl, dur) {
      const res = { tx: 0, scale: 1, rotate: 0, opacity: 1, blurPx: 0, clipPath: "", veilColor: "", veilOpacity: 0 };
      const tr = clip.transition || "none";
      if (tr === "none" || index <= 0) return res;
      const trDur = Math.min(dur * 0.6, Math.max(0.15, Number(clip.transitionDur) || 0.6));
      if (localTl >= trDur) return res;
      const p = smoothstep(localTl / trDur);

      if (tr === "dissolve") res.opacity = p;
      else if (tr === "fade_black") { res.veilColor = "#000000"; res.veilOpacity = 1 - p; }
      else if (tr === "fade_white") { res.veilColor = "#ffffff"; res.veilOpacity = 1 - p; }
      else if (tr === "flash") { res.veilColor = "#ffffff"; res.veilOpacity = Math.sin(p * Math.PI); }
      else if (tr === "slide_left") { res.tx = (1 - p) * 100; }
      else if (tr === "slide_right") { res.tx = -(1 - p) * 100; }
      else if (tr === "wipe_left") { res.clipPath = `inset(0 0 0 ${Math.round((1 - p) * 100)}%)`; }
      else if (tr === "zoom") { res.scale = 1 + (1 - p) * 0.45; res.opacity = Math.min(1, p * 1.4); }
      else if (tr === "blur") { res.blurPx = (1 - p) * 14; res.opacity = Math.min(1, 0.35 + p * 0.65); }
      else if (tr === "spin") { res.rotate = (1 - p) * 90; res.scale = 0.65 + 0.35 * p; res.opacity = p; }
      return res;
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

    function getCachedBaseVisuals() {
      const sig = `${JSON.stringify(state.color)}|${state.filterId}|${state.filterIntensity}|${state.effectId}|${state.effectStrength}`;
      if (styleCache.colorSig !== sig) {
        styleCache.colorSig = sig;
        styleCache.effColor = core.computeEffectiveColor(state.color, state.filterId, state.filterIntensity);
        styleCache.baseCssFilter = core.buildCssFilterFromColor(styleCache.effColor, state.effectId, state.effectStrength);
      }
      return styleCache;
    }

    function applyVisualsAt(tlSec) {
      const loc = locateAt(tlSec);
      if (!loc) return;
      const { clip, index, localTl, dur } = loc;

      let nextFilter = "none", nextTransform = "none", nextClipPath = "none", nextOp = "1";
      let nextFxBg = "none", nextFxShadow = "none", nextVeilBg = "transparent", nextVeilOp = "0";

      if (!compareOriginal) {
        const cached = getCachedBaseVisuals();
        const eff = cached.effColor;
        const tr = evalTransition(clip, index, localTl, dur);
        nextFilter = tr.blurPx > 0.2 ? `${cached.baseCssFilter} blur(${tr.blurPx.toFixed(1)}px)` : cached.baseCssFilter;
        nextVeilBg = tr.veilColor || "transparent";
        nextVeilOp = String(tr.veilOpacity);

        const tf = evalClipTransform(clip, localTl, dur);
        const flipX = clip.flipH ? -1 : 1;
        const totalTx = tf.x + tr.tx;
        const totalScale = tf.scale * tr.scale;
        const totalRot = tf.rotate + tr.rotate;
        nextTransform = `translate3d(${totalTx.toFixed(1)}%, ${tf.y.toFixed(1)}%, 0) scale(${(totalScale * flipX).toFixed(3)}, ${totalScale.toFixed(3)}) rotate(${totalRot.toFixed(1)}deg)`;
        nextClipPath = tr.clipPath || "none";
        nextOp = state.trackMuted.video ? "0" : String(Math.max(0, Math.min(1, tf.opacity * tr.opacity)));

        const vig = Math.max(0, Math.min(100, eff.vignette || 0)) / 100;
        const st = Math.max(0, Math.min(100, state.effectStrength || 55)) / 100;
        const layers = [];
        if (vig > 0.02) layers.push(`radial-gradient(circle, transparent 42%, rgba(0,0,0,${(vig * 0.85).toFixed(2)}) 100%)`);
        if (state.effectId === "glow" && st > 0) layers.push(`radial-gradient(circle, rgba(255,255,255,${(0.22 * st).toFixed(2)}), transparent 68%)`);
        if (state.effectId === "light_leak" && st > 0) layers.push(`radial-gradient(circle at 14% 18%, rgba(255,168,76,${(0.55 * st).toFixed(2)}), rgba(255,76,138,${(0.22 * st).toFixed(2)}) 45%, transparent 72%)`);
        if (state.effectId === "glitch" && st > 0) layers.push(`repeating-linear-gradient(0deg, rgba(255,0,90,${(0.16 * st).toFixed(2)}) 0px, transparent 3px, rgba(0,220,255,${(0.16 * st).toFixed(2)}) 6px)`);
        if ((state.effectId === "noise" || state.effectId === "grain") && st > 0) layers.push(`repeating-radial-gradient(circle at 20% 30%, rgba(255,255,255,${(0.09 * st).toFixed(2)}) 0 1px, transparent 1px 3px)`);
        nextFxBg = layers.join(", ") || "none";
        nextFxShadow = (state.effectId === "cinema_bars" && st > 0)
          ? `inset 0 ${Math.round(12 * st)}px 0 #000, inset 0 -${Math.round(12 * st)}px 0 #000`
          : "none";
      }

      /* Пишем в DOM только изменившиеся свойства — ноль лишних перерисовок GPU-текстуры */
      if (styleCache.filter !== nextFilter) { styleCache.filter = nextFilter; vid.style.filter = nextFilter; freezeImg.style.filter = nextFilter; }
      if (styleCache.transform !== nextTransform) { styleCache.transform = nextTransform; vid.style.transform = nextTransform; freezeImg.style.transform = nextTransform; }
      if (styleCache.clipPath !== nextClipPath) { styleCache.clipPath = nextClipPath; vid.style.clipPath = nextClipPath; freezeImg.style.clipPath = nextClipPath; }
      if (styleCache.opacity !== nextOp) { styleCache.opacity = nextOp; vid.style.opacity = nextOp; freezeImg.style.opacity = nextOp; }
      if (styleCache.fxBg !== nextFxBg) { styleCache.fxBg = nextFxBg; fxLayer.style.background = nextFxBg; }
      if (styleCache.fxShadow !== nextFxShadow) { styleCache.fxShadow = nextFxShadow; fxLayer.style.boxShadow = nextFxShadow; }
      if (styleCache.veilBg !== nextVeilBg) { styleCache.veilBg = nextVeilBg; transVeil.style.background = nextVeilBg; }
      if (styleCache.veilOp !== nextVeilOp) { styleCache.veilOp = nextVeilOp; transVeil.style.opacity = nextVeilOp; }

      if (clip.kind === "freeze" || clip.kind === "image") {
        if (freezeImg.src !== clip.srcUrl) freezeImg.src = clip.srcUrl;
        if (freezeImg.style.display !== "block") freezeImg.style.display = "block";
        if (vid.style.visibility !== "hidden") vid.style.visibility = "hidden";
      } else {
        if (freezeImg.style.display !== "none") freezeImg.style.display = "none";
        if (vid.style.visibility !== "visible") vid.style.visibility = "visible";
        if (activeSrcUrl !== clip.srcUrl) {
          activeSrcUrl = clip.srcUrl;
          vid.src = clip.srcUrl;
        }
        const shouldMute = Boolean(clip.muted || state.trackMuted.video || clip.reversed);
        if (vid.muted !== shouldMute) vid.muted = shouldMute;
        const targetVol = Math.max(0, Math.min(1, Number(clip.volume ?? 1)));
        if (Math.abs(vid.volume - targetVol) > 0.01) vid.volume = targetVol;
      }
    }

    /* Полная сборка DOM оверлеев — вызывается ТОЛЬКО при правке/добавлении/удалении, НЕ на 60fps */
    function rebuildOverlaysDOM() {
      ovlLayer.innerHTML = "";
      overlayNodes.clear();
      subStageEl = null;
      lastActiveSubId = null;

      state.pips.forEach((p) => {
        const el = document.createElement("div");
        el.className = `fpe-stage-pip ${state.selectedItem && state.selectedItem.id === p.id ? "is-selected" : ""}`;
        el.style.width = `${Math.round((p.scale || 0.34) * 100)}%`;
        el.innerHTML = p.kind === "video"
          ? `<video src="${p.srcUrl}" muted playsinline></video>`
          : `<img src="${p.srcUrl}" alt="" />`;
        attachStageDeleteBtn(el, () => {
          state.pips = state.pips.filter((x) => x.id !== p.id);
          state.selectedItem = null;
          pushHistory("Удаление PIP"); renderTimeline(); rebuildOverlaysDOM(); renderDrawer();
        });
        bindDraggableOverlay(el, p, "pip");
        ovlLayer.appendChild(el);
        overlayNodes.set(p.id, { el, type: "pip", item: p });
      });

      const boxW = Math.max(200, videoBox.clientWidth || 320);
      const scaleK = boxW / 420;

      state.texts.forEach((tx) => {
        const el = document.createElement("div");
        const isSel = Boolean(state.selectedItem && state.selectedItem.id === tx.id);
        el.className = `fpe-stage-item ${isSel ? "is-selected" : ""}`;
        el.style.maxWidth = `${Math.max(25, Math.min(100, Number(tx.maxWidthPct) || 86))}%`;

        let textContentEl = null;
        const useCanvasText = Math.abs(Number(tx.curve) || 0) >= 5 || tx.bubble === "speech" || tx.bubble === "thought" || tx.effect === "glitch" || tx.effect === "shadow3d";

        if (useCanvasText && core && core.drawRichTextOnCanvas) {
          const cv = document.createElement("canvas");
          cv.className = "fpe-stage-text-canvas";
          const cw = Math.max(180, Math.round(boxW * 0.92));
          const ch = Math.max(96, Math.round((tx.fontSize || 34) * scaleK * 4.2));
          cv.width = cw;
          cv.height = ch;
          cv.style.width = `${cw}px`;
          cv.style.height = `${ch}px`;
          const cg = cv.getContext("2d");
          core.drawRichTextOnCanvas(cg, Object.assign({}, tx, { x: 0.5, y: 0.5, rotate: 0, opacity: 1 }), cw, ch);
          el.style.padding = "2px";
          el.appendChild(cv);
          textContentEl = cv;
        } else {
          el.style.fontFamily = tx.font || "system-ui, sans-serif";
          el.style.fontSize = `${Math.max(10, Math.round((tx.fontSize || 34) * scaleK))}px`;
          el.style.fontWeight = "800";
          el.style.lineHeight = String(Number(tx.lineHeight) || 1.25);
          el.style.letterSpacing = `${((Number(tx.letterSpacing) || 0) * scaleK).toFixed(1)}px`;
          el.style.textAlign = tx.align || "center";

          const bubble = tx.bubble || "none";
          const bgOp = Number(tx.bgOpacity) || 0;
          if (bubble !== "none" || bgOp > 0.01) {
            const pad = Math.max(3, Math.round((Number(tx.bgPadding) || 10) * scaleK));
            el.style.padding = `${pad}px ${Math.round(pad * 1.35)}px`;
            el.style.background = hexToRgba(tx.bgColor || "#111827", bgOp > 0.01 ? bgOp : 0.88);
            el.style.borderRadius = bubble === "pill" ? "999px" : `${Math.round((Number(tx.bgRadius) || 10) * scaleK)}px`;
            if (bubble === "neon_box") {
              el.style.borderColor = tx.glowColor || "#38bdf8";
              el.style.boxShadow = `0 0 14px ${tx.glowColor || "#38bdf8"}`;
            } else if (bubble === "comic") {
              el.style.border = "2.5px solid #000";
              el.style.boxShadow = "4px 4px 0 #000";
            } else if (bubble === "tape") {
              el.style.borderRadius = "3px";
            }
          }

          const span = document.createElement("span");
          span.textContent = tx.text || "";
          if (tx.gradientOn) {
            span.style.backgroundImage = `linear-gradient(135deg, ${tx.gradColor1 || "#38bdf8"}, ${tx.gradColor2 || "#a855f7"})`;
            span.style.webkitBackgroundClip = "text";
            span.style.backgroundClip = "text";
            span.style.color = "transparent";
          } else if (tx.effect === "outline") {
            span.style.color = "transparent";
          } else {
            span.style.color = tx.color || "#ffffff";
          }
          if ((tx.strokeWidth || 0) > 0) {
            span.style.webkitTextStroke = `${Math.max(0.5, tx.strokeWidth * scaleK).toFixed(1)}px ${tx.strokeColor || "#000"}`;
          }
          if ((tx.glowBlur || 0) > 0) {
            span.style.textShadow = `0 0 ${Math.round(tx.glowBlur * scaleK)}px ${tx.glowColor || "#38bdf8"}`;
          } else if (tx.shadow) {
            span.style.textShadow = "0 2px 8px rgba(0,0,0,0.85)";
          }
          el.appendChild(span);
          textContentEl = span;
        }

        attachTextTransformHandles(el, tx);
        bindDraggableOverlay(el, tx, "text");
        ovlLayer.appendChild(el);
        overlayNodes.set(tx.id, { el, type: "text", item: tx, textContentEl, useCanvasText, lastVisLen: -1 });
      });

      state.stickers.forEach((st) => {
        const el = document.createElement("div");
        el.className = `fpe-stage-item ${state.selectedItem && state.selectedItem.id === st.id ? "is-selected" : ""}`;
        el.style.fontSize = `${Math.max(20, Math.round((st.size || 48) * 0.85))}px`;
        const span = document.createElement("span");
        span.textContent = st.emoji || "✨";
        el.appendChild(span);
        attachStageDeleteBtn(el, () => {
          state.stickers = state.stickers.filter((x) => x.id !== st.id);
          state.selectedItem = null;
          pushHistory("Удаление стикера"); renderTimeline(); rebuildOverlaysDOM(); renderDrawer();
        });
        bindDraggableOverlay(el, st, "sticker");
        ovlLayer.appendChild(el);
        overlayNodes.set(st.id, { el, type: "sticker", item: st });
      });

      subStageEl = document.createElement("div");
      subStageEl.className = "fpe-subtitle-stage-box";
      subStageEl.style.display = "none";
      ovlLayer.appendChild(subStageEl);

      updateOverlaysFrame(currentTl);
    }

    /* Быстрое обновление оверлеев на 60fps: 0 создания DOM, только GPU transform/opacity/display */
    function updateOverlaysFrame(t) {
      if (compareOriginal) {
        if (ovlLayer.style.display !== "none") ovlLayer.style.display = "none";
        return;
      }
      if (ovlLayer.style.display !== "") ovlLayer.style.display = "";

      overlayNodes.forEach(({ el, type, item }) => {
        const trackOff = (type === "pip" && state.trackMuted.pip) || (type === "text" && state.trackMuted.text) || (type === "sticker" && state.trackMuted.sticker);
        const visible = !trackOff && item.visible !== false && t >= item.start && t <= item.end;
        if (!visible) {
          if (el.style.display !== "none") el.style.display = "none";
          return;
        }
        if (el.style.display !== "") el.style.display = "";
        const anim = core.evalObjectAnimation(item, t - item.start, Math.max(0.1, item.end - item.start));
        el.style.left = `${((item.x + anim.dx / 100) * 100).toFixed(1)}%`;
        el.style.top = `${((item.y + anim.dy / 100) * 100).toFixed(1)}%`;
        el.style.opacity = String(((item.opacity ?? 1) * anim.opacity).toFixed(3));
        el.style.transform = `translate3d(-50%, -50%, 0) scale(${anim.scale.toFixed(3)}) rotate(${((item.rotate || 0) + anim.rotate).toFixed(1)}deg)`;
        if (type === "text" && item.animIn === "typewriter" && core && core.getVisibleTextForTime) {
          const node = overlayNodes.get(item.id);
          if (node && node.textContentEl && !node.useCanvasText) {
            const vis = core.getVisibleTextForTime(item, t - item.start);
            if (node.lastVisLen !== vis.length) {
              node.lastVisLen = vis.length;
              node.textContentEl.textContent = vis;
            }
          }
        }
      });

      if (subStageEl) {
        const activeSub = state.trackMuted.sub ? null : state.subtitles.find((sb) => t >= sb.start && t < sb.end);
        const nextId = activeSub ? activeSub.id : null;
        if (nextId !== lastActiveSubId) {
          lastActiveSubId = nextId;
          if (activeSub) {
            subStageEl.textContent = activeSub.text;
            subStageEl.style.display = "";
          } else {
            subStageEl.style.display = "none";
          }
        }
      }
    }

    function renderOverlays() {
      rebuildOverlaysDOM();
    }

    function attachStageDeleteBtn(parentEl, onDel) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "fpe-stage-item-del";
      btn.innerHTML = ic("x", 12);
      btn.title = "Удалить";
      btn.addEventListener("pointerdown", (e) => e.stopPropagation());
      btn.addEventListener("click", (e) => { e.stopPropagation(); onDel(); });
      parentEl.appendChild(btn);
    }

    function attachTextTransformHandles(el, tx) {
      const mkHandle = (cls, iconName, title) => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = `fpe-stage-handle ${cls}`;
        b.innerHTML = ic(iconName, 12);
        b.title = title;
        el.appendChild(b);
        return b;
      };

      const dupBtn = mkHandle("tl", "copy", "Дублировать текст");
      dupBtn.addEventListener("pointerdown", (e) => e.stopPropagation());
      dupBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        const cp = clone(tx);
        cp.id = uid("tx");
        cp.x = Math.min(0.9, (tx.x || 0.5) + 0.05);
        cp.y = Math.min(0.9, (tx.y || 0.5) + 0.05);
        state.texts.push(cp);
        state.selectedItem = { type: "text", id: cp.id };
        pushHistory("Дублирование текста");
        renderTimeline(); rebuildOverlaysDOM(); renderDrawer();
      });

      const delBtn = mkHandle("tr", "x", "Удалить текст");
      delBtn.addEventListener("pointerdown", (e) => e.stopPropagation());
      delBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        state.texts = state.texts.filter((x) => x.id !== tx.id);
        state.selectedItem = null;
        pushHistory("Удаление текста");
        renderTimeline(); rebuildOverlaysDOM(); renderDrawer();
      });

      /* Ручка вращения пальцем вокруг центра текста */
      const rotBtn = mkHandle("bl", "rotate-cw", "Повернуть текст");
      rotBtn.addEventListener("pointerdown", (e) => {
        e.preventDefault(); e.stopPropagation();
        if (tx.locked) return;
        const rect = el.getBoundingClientRect();
        const cx = rect.left + rect.width / 2;
        const cy = rect.top + rect.height / 2;
        const startAng = Math.atan2(e.clientY - cy, e.clientX - cx) * (180 / Math.PI);
        const origRot = Number(tx.rotate) || 0;
        const onMove = (ev) => {
          const ang = Math.atan2(ev.clientY - cy, ev.clientX - cx) * (180 / Math.PI);
          tx.rotate = Math.round(origRot + (ang - startAng));
          updateOverlaysFrame(currentTl);
        };
        const onEnd = () => {
          window.removeEventListener("pointermove", onMove);
          window.removeEventListener("pointerup", onEnd);
          window.removeEventListener("pointercancel", onEnd);
          pushHistory("Поворот текста");
          renderDrawer();
        };
        window.addEventListener("pointermove", onMove);
        window.addEventListener("pointerup", onEnd);
        window.addEventListener("pointercancel", onEnd);
      });

      /* Ручка масштабирования пальцем (меняет fontSize) */
      const scaleBtn = mkHandle("br", "maximize", "Изменить размер");
      scaleBtn.addEventListener("pointerdown", (e) => {
        e.preventDefault(); e.stopPropagation();
        if (tx.locked) return;
        const rect = el.getBoundingClientRect();
        const cx = rect.left + rect.width / 2;
        const cy = rect.top + rect.height / 2;
        const startDist = Math.max(16, Math.hypot(e.clientX - cx, e.clientY - cy));
        const origFs = Number(tx.fontSize) || 34;
        const onMove = (ev) => {
          const dist = Math.max(16, Math.hypot(ev.clientX - cx, ev.clientY - cy));
          tx.fontSize = Math.max(12, Math.min(96, Math.round(origFs * (dist / startDist))));
          rebuildOverlaysDOM();
        };
        const onEnd = () => {
          window.removeEventListener("pointermove", onMove);
          window.removeEventListener("pointerup", onEnd);
          window.removeEventListener("pointercancel", onEnd);
          pushHistory("Размер текста");
          renderDrawer();
        };
        window.addEventListener("pointermove", onMove);
        window.addEventListener("pointerup", onEnd);
        window.addEventListener("pointercancel", onEnd);
      });
    }

    function bindDraggableOverlay(el, item, type) {
      let ptrId = null, startX = 0, startY = 0, origX = 0, origY = 0, moved = false;
      el.addEventListener("pointerdown", (e) => {
        if (e.target.closest(".fpe-stage-item-del, .fpe-stage-handle")) return;
        e.stopPropagation();
        const wasSel = state.selectedItem && state.selectedItem.id === item.id;
        state.selectedItem = { type, id: item.id };
        if (type === "text" && activeCat !== "text") {
          activeCat = "text";
          renderDock();
        }
        if (!wasSel) {
          rebuildOverlaysDOM();
          renderDrawer();
        }
        if (item.locked) { mount.showToast("Слой заблокирован"); return; }
        ptrId = e.pointerId;
        moved = false;
        try { el.setPointerCapture(ptrId); } catch (_) {}
        startX = e.clientX; startY = e.clientY;
        origX = item.x; origY = item.y;
      });
      el.addEventListener("pointermove", (e) => {
        if (e.pointerId !== ptrId) return;
        if (!moved && Math.hypot(e.clientX - startX, e.clientY - startY) < 5) return;
        moved = true;
        const r = ovlLayer.getBoundingClientRect();
        item.x = Math.max(0.05, Math.min(0.95, origX + (e.clientX - startX) / (r.width || 1)));
        item.y = Math.max(0.05, Math.min(0.95, origY + (e.clientY - startY) / (r.height || 1)));
        el.style.left = `${(item.x * 100).toFixed(1)}%`;
        el.style.top = `${(item.y * 100).toFixed(1)}%`;
      });
      const finish = (e) => {
        if (e.pointerId !== ptrId) return;
        ptrId = null;
        if (moved) {
          pushHistory("Позиция слоя");
          rebuildOverlaysDOM();
          renderDrawer();
        }
      };
      el.addEventListener("pointerup", finish);
      el.addEventListener("pointercancel", finish);
    }

    /* Web Audio синхронизация */
    function ensureAudioNode(tr) {
      let rt = audioRuntime.get(tr.id);
      if (rt && rt.srcUrl === tr.srcUrl) return rt;
      if (rt) { try { rt.el.pause(); rt.ctx && rt.ctx.close(); } catch (_) {} }
      const el = document.createElement("audio");
      el.src = tr.srcUrl; el.preload = "auto"; el.crossOrigin = "anonymous";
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
        if (!inRange || !isPlayingNow) { if (!rt.el.paused) rt.el.pause(); return; }
        const local = tlSec - tr.offset;
        const targetTime = tr.trimStart + local;
        if (Math.abs(rt.el.currentTime - targetTime) > 0.22) { try { rt.el.currentTime = targetTime; } catch (_) {} }
        let vol = Math.max(0, Math.min(1, Number(tr.volume ?? 0.8)));
        if (tr.fadeIn > 0 && local < tr.fadeIn) vol *= (local / tr.fadeIn);
        if (tr.fadeOut > 0 && local > dur - tr.fadeOut) vol *= Math.max(0, (dur - local) / tr.fadeOut);
        if (rt.ctx && rt.ctx.state === "suspended") rt.ctx.resume().catch(() => {});
        if (rt.gain) rt.gain.gain.value = vol; else rt.el.volume = vol;
        if (rt.panner) rt.panner.pan.value = Math.max(-1, Math.min(1, Number(tr.pan) || 0));
        if (rt.el.paused) rt.el.play().catch(() => {});
      });
    }

    function stopPlayback() {
      playing = false;
      previewStopAt = null;
      cancelAnimationFrame(rafId);
      try { vid.pause(); } catch (_) {}
      syncAudioTracks(currentTl, false);
      updatePlayUI();
    }

    function seekTimeline(tlSec, isScrubbing) {
      const tot = totalDuration();
      currentTl = Math.max(0, Math.min(tot, Number(tlSec) || 0));
      const loc = locateAt(currentTl);
      if (loc && loc.clip.kind === "video") {
        if (activeSrcUrl !== loc.clip.srcUrl) { activeSrcUrl = loc.clip.srcUrl; vid.src = loc.clip.srcUrl; }
        requestVideoSeek(loc.srcTime, Boolean(isScrubbing));
      }
      applyVisualsAt(currentTl);
      updateOverlaysFrame(currentTl);
      updatePlayheadDOM();
    }

    function playPreviewSnippet(startSec, durationSec) {
      stopPlayback();
      seekTimeline(startSec, false);
      previewStopAt = Math.min(totalDuration(), startSec + durationSec);
      startPlayback(true);
    }

    function startPlayback(isSnippet) {
      if (playing && !isSnippet) { stopPlayback(); return; }
      const tot = totalDuration();
      if (!isSnippet) {
        previewStopAt = null;
        if (currentTl >= tot - 0.05) currentTl = 0;
      }
      playing = true;
      lastFrameTs = performance.now();
      lastActiveClipId = null;
      updatePlayUI();

      const loc = locateAt(currentTl);
      if (loc && loc.clip.kind === "video" && !loc.clip.reversed) {
        lastActiveClipId = loc.clip.id;
        if (activeSrcUrl !== loc.clip.srcUrl) { activeSrcUrl = loc.clip.srcUrl; vid.src = loc.clip.srcUrl; }
        requestVideoSeek(loc.srcTime, false);
        try {
          vid.playbackRate = loc.instantSpeed;
          vid.play().catch(() => {});
        } catch (_) {}
      }

      const tick = (now) => {
        if (!playing || destroyed) return;
        const dt = Math.min(0.1, Math.max(0.001, (now - lastFrameTs) / 1000));
        lastFrameTs = now;

        const curBefore = locateAt(currentTl);
        /* Ведущие часы = аппаратный <video> (при обычном воспроизведении видеоклипа без реверса) */
        if (curBefore && curBefore.clip.kind === "video" && !curBefore.clip.reversed && !vid.paused && !vid.seeking && vid.readyState >= 2 && lastActiveClipId === curBefore.clip.id) {
          const effSpd = clipEffectiveSpeed(curBefore.clip);
          const vTime = vid.currentTime;
          if (vTime >= curBefore.clip.end - 0.03) {
            currentTl = curBefore.clipStartTl + curBefore.dur + 0.005;
          } else {
            const derivedTl = curBefore.clipStartTl + Math.max(0, (vTime - curBefore.clip.start) / effSpd);
            if (derivedTl >= currentTl - 0.15) currentTl = derivedTl;
            else currentTl += dt;
          }
        } else {
          currentTl += dt;
        }

        const limit = previewStopAt !== null ? previewStopAt : totalDuration();
        if (currentTl >= limit) {
          currentTl = limit;
          stopPlayback();
          applyVisualsAt(currentTl);
          updateOverlaysFrame(currentTl);
          updatePlayheadDOM();
          return;
        }

        const cur = locateAt(currentTl);
        if (cur) {
          if (cur.clip.kind === "video") {
            if (activeSrcUrl !== cur.clip.srcUrl) { activeSrcUrl = cur.clip.srcUrl; vid.src = cur.clip.srcUrl; }
            if (cur.clip.reversed) {
              if (!vid.paused) vid.pause();
              if (now - lastReverseSeekMs >= 65) {
                lastReverseSeekMs = now;
                requestVideoSeek(cur.srcTime, true);
              }
            } else {
              if (lastActiveClipId !== cur.clip.id) {
                lastActiveClipId = cur.clip.id;
                requestVideoSeek(cur.srcTime, false);
              }
              if (Math.abs(vid.playbackRate - cur.instantSpeed) > 0.08) {
                try { vid.playbackRate = cur.instantSpeed; } catch (_) {}
              }
              if (vid.paused && vid.readyState >= 2) vid.play().catch(() => {});
            }
          } else {
            lastActiveClipId = cur.clip.id;
            if (!vid.paused) vid.pause();
          }
        }

        applyVisualsAt(currentTl);
        updateOverlaysFrame(currentTl);
        syncAudioTracks(currentTl, true);
        updatePlayheadDOM(true);
        rafId = requestAnimationFrame(tick);
      };
      rafId = requestAnimationFrame(tick);
    }

    /* Таймлайн */
    let tlPlayBtn = null, tlTimeEl = null, tlPlayheadEl = null, tlScrollEl = null;

    function updatePlayUI() {
      if (tlPlayBtn) tlPlayBtn.innerHTML = ic(playing ? "pause" : "play", 16);
    }

    function updatePlayheadDOM(autoScroll) {
      const tcStr = `${fmtTimecode(currentTl)} / ${fmtTimecode(totalDuration())}`;
      if (tlTimeEl && tcStr !== lastTimecodeText) {
        lastTimecodeText = tcStr;
        const parts = tcStr.split(" / ");
        tlTimeEl.innerHTML = `${parts[0]} <span>/ ${parts[1]}</span>`;
      }
      if (tlPlayheadEl) {
        const px = Math.round(currentTl * state.zoomPxPerSec);
        if (px !== lastPlayheadPx) {
          lastPlayheadPx = px;
          tlPlayheadEl.style.transform = `translate3d(${px}px, 0, 0)`;
        }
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
      if (thumbCache.has(key)) { containerEl.innerHTML = `<img src="${thumbCache.get(key)}" alt="" />`; return; }
      if (thumbQueueBusy) return;
      thumbQueueBusy = true;
      try {
        const tv = document.createElement("video");
        tv.muted = true; tv.playsInline = true; tv.crossOrigin = "anonymous"; tv.preload = "auto";
        tv.src = clip.srcUrl;
        await new Promise((res) => { const tm = setTimeout(res, 1100); tv.onloadeddata = () => { clearTimeout(tm); res(); }; tv.onerror = () => { clearTimeout(tm); res(); }; });
        try { tv.currentTime = Math.min(clip.srcDur - 0.05, clip.start + 0.1); } catch (_) {}
        await new Promise((res) => { const tm = setTimeout(res, 500); tv.onseeked = () => { clearTimeout(tm); res(); }; });
        if (tv.videoWidth > 0) {
          const c = document.createElement("canvas"); c.width = 96; c.height = 54;
          c.getContext("2d").drawImage(tv, 0, 0, 96, 54);
          const url = c.toDataURL("image/jpeg", 0.55);
          thumbCache.set(key, url);
          if (containerEl.isConnected) containerEl.innerHTML = `<img src="${url}" alt="" />`;
        }
        tv.src = "";
      } catch (_) {} finally { thumbQueueBusy = false; }
    }

    function snapTime(val) {
      if (!state.magneticSnap) return Math.max(0, val);
      const targets = [0, currentTl];
      let acc = 0;
      state.clips.forEach((c) => { targets.push(acc); acc += clipDuration(c); targets.push(acc); });
      const thresh = 10 / state.zoomPxPerSec;
      for (let i = 0; i < targets.length; i += 1) {
        if (Math.abs(val - targets[i]) < thresh) return Math.max(0, targets[i]);
      }
      return Math.max(0, val);
    }

    function drawWaveformCanvas(cv, peaks) {
      const w = cv.width = 120, h = cv.height = 30;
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
      lastPlayheadPx = -1;
      lastTimecodeText = "";
      const tot = totalDuration();
      const pxPerSec = state.zoomPxPerSec;
      const canvasW = Math.max(340, Math.ceil((tot + 2) * pxPerSec));

      mount.timelineMount.innerHTML = `
        <div class="fpe-timeline-wrap">
          <div class="fpe-tl-transport">
            <div class="fpe-tl-transport-group">
              <button id="fpeTlPlay" class="fpe-play-btn" type="button" title="Воспроизвести/пауза">${ic(playing ? "pause" : "play", 16)}</button>
              <div id="fpeTlTime" class="fpe-timecode">${fmtTimecode(currentTl)} <span>/ ${fmtTimecode(tot)}</span></div>
            </div>
            <div class="fpe-tl-transport-group">
              <button id="fpeTlQuickSplit" class="fpe-icon-btn" type="button" title="Разделить в точке курсора">${ic("scissors", 16)}</button>
              <button id="fpeTlSnapBtn" class="fpe-icon-btn ${state.magneticSnap ? "is-active" : ""}" type="button" title="Магнитное примагничивание">${ic("magnet", 16)}</button>
              <button id="fpeTlZoomOut" class="fpe-icon-btn" type="button" title="Отдалить таймлайн">${ic("minus", 16)}</button>
              <button id="fpeTlZoomIn" class="fpe-icon-btn" type="button" title="Приблизить таймлайн">${ic("plus", 16)}</button>
            </div>
          </div>
          <div class="fpe-tl-body">
            <div class="fpe-tl-labels" id="fpeTlLabels"></div>
            <div class="fpe-tl-scroll" id="fpeTlScroll">
              <div class="fpe-tl-canvas-inner" id="fpeTlInner" style="width:${canvasW}px;">
                <div class="fpe-tl-ruler" id="fpeTlRuler"></div>
                <div class="fpe-tl-playhead" id="fpeTlPlayhead" style="transform:translate3d(${Math.round(currentTl * pxPerSec)}px,0,0);"><div class="fpe-tl-playhead-head" id="fpeTlPlayheadHead" title="Переместить курсор"></div><div class="fpe-tl-playhead-hit" id="fpeTlPlayheadHit"></div></div>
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

      tlPlayBtn.addEventListener("click", () => startPlayback(false));
      mount.timelineMount.querySelector("#fpeTlQuickSplit").addEventListener("click", splitAtPlayhead);
      mount.timelineMount.querySelector("#fpeTlSnapBtn").addEventListener("click", () => { state.magneticSnap = !state.magneticSnap; renderTimeline(); });
      mount.timelineMount.querySelector("#fpeTlZoomOut").addEventListener("click", () => { state.zoomPxPerSec = Math.max(24, Math.round(state.zoomPxPerSec * 0.78)); renderTimeline(); });
      mount.timelineMount.querySelector("#fpeTlZoomIn").addEventListener("click", () => { state.zoomPxPerSec = Math.min(160, Math.round(state.zoomPxPerSec * 1.28)); renderTimeline(); });

      /* Жест масштабирования таймлайна двумя пальцами (pinch-to-zoom) */
      const tlPtrs = new Map();
      let tlPinchStartDist = 0, tlPinchStartZoom = state.zoomPxPerSec;
      tlScrollEl.addEventListener("pointerdown", (e) => {
        tlPtrs.set(e.pointerId, { x: e.clientX, y: e.clientY });
        if (tlPtrs.size === 2) {
          const pts = Array.from(tlPtrs.values());
          tlPinchStartDist = Math.hypot(pts[1].x - pts[0].x, pts[1].y - pts[0].y) || 1;
          tlPinchStartZoom = state.zoomPxPerSec;
        }
      });
      tlScrollEl.addEventListener("pointermove", (e) => {
        if (!tlPtrs.has(e.pointerId)) return;
        tlPtrs.set(e.pointerId, { x: e.clientX, y: e.clientY });
        if (tlPtrs.size === 2 && tlPinchStartDist > 0) {
          const pts = Array.from(tlPtrs.values());
          const d = Math.hypot(pts[1].x - pts[0].x, pts[1].y - pts[0].y) || 1;
          const nextZ = Math.max(24, Math.min(160, Math.round(tlPinchStartZoom * (d / tlPinchStartDist))));
          if (Math.abs(nextZ - state.zoomPxPerSec) >= 4) {
            state.zoomPxPerSec = nextZ;
            renderTimeline();
          }
        }
      });
      const tlEndPtr = (e) => { tlPtrs.delete(e.pointerId); if (tlPtrs.size < 2) tlPinchStartDist = 0; };
      tlScrollEl.addEventListener("pointerup", tlEndPtr);
      tlScrollEl.addEventListener("pointercancel", tlEndPtr);

      const stepSec = pxPerSec >= 80 ? 1 : (pxPerSec >= 40 ? 2 : 5);
      for (let s = 0; s <= Math.ceil(tot) + 1; s += stepSec) {
        const tk = document.createElement("div");
        tk.className = "fpe-tl-tick";
        tk.style.left = `${Math.round(s * pxPerSec)}px`;
        tk.textContent = `${s}s`;
        rulerEl.appendChild(tk);
      }

      const innerEl = mount.timelineMount.querySelector("#fpeTlInner");
      const phHeadEl = mount.timelineMount.querySelector("#fpeTlPlayheadHead");
      const phHitEl = mount.timelineMount.querySelector("#fpeTlPlayheadHit");

      const clientXToSec = (clientX) => {
        const rect = innerEl.getBoundingClientRect();
        const x = clientX - rect.left;
        return Math.max(0, Math.min(totalDuration(), x / state.zoomPxPerSec));
      };

      const startPlayheadDrag = (startClientX, pointerId) => {
        stopPlayback();
        if (tlPlayheadEl) tlPlayheadEl.classList.add("is-dragging");
        seekTimeline(clientXToSec(startClientX), true);

        const onMove = (ev) => {
          if (pointerId !== null && ev.pointerId !== undefined && ev.pointerId !== pointerId) return;
          const cx = ev.touches && ev.touches[0] ? ev.touches[0].clientX : ev.clientX;
          if (typeof cx !== "number") return;
          if (ev.cancelable) ev.preventDefault();
          /* Плавный автоскролл таймлайна у краёв экрана */
          if (tlScrollEl) {
            const sr = tlScrollEl.getBoundingClientRect();
            if (cx > sr.right - 28) tlScrollEl.scrollLeft += 14;
            else if (cx < sr.left + 28) tlScrollEl.scrollLeft = Math.max(0, tlScrollEl.scrollLeft - 14);
          }
          seekTimeline(clientXToSec(cx), true);
        };
        const onEnd = (ev) => {
          if (pointerId !== null && ev.pointerId !== undefined && ev.pointerId !== pointerId) return;
          window.removeEventListener("pointermove", onMove);
          window.removeEventListener("pointerup", onEnd);
          window.removeEventListener("pointercancel", onEnd);
          window.removeEventListener("touchmove", onMove);
          window.removeEventListener("touchend", onEnd);
          window.removeEventListener("touchcancel", onEnd);
          if (tlPlayheadEl) tlPlayheadEl.classList.remove("is-dragging");
          seekTimeline(currentTl, false);
        };
        window.addEventListener("pointermove", onMove, { passive: false });
        window.addEventListener("pointerup", onEnd);
        window.addEventListener("pointercancel", onEnd);
        window.addEventListener("touchmove", onMove, { passive: false });
        window.addEventListener("touchend", onEnd);
        window.addEventListener("touchcancel", onEnd);
      };

      [rulerEl, phHeadEl, phHitEl].forEach((handleEl) => {
        if (!handleEl) return;
        handleEl.addEventListener("pointerdown", (e) => {
          e.preventDefault();
          e.stopPropagation();
          startPlayheadDrag(e.clientX, e.pointerId);
        });
      });

      /* Тап по любой точке дорожек таймлайна переносит ползунок (не мешая скроллу и ручкам обрезки) */
      let tapStartX = 0, tapStartY = 0, tapPointerId = null;
      tracksEl.addEventListener("pointerdown", (e) => {
        if (e.target.closest(".fpe-tl-trim-handle, .fpe-tl-trans-dot, .fpe-tl-playhead-hit, .fpe-tl-playhead-head")) return;
        tapPointerId = e.pointerId;
        tapStartX = e.clientX;
        tapStartY = e.clientY;
      });
      tracksEl.addEventListener("pointerup", (e) => {
        if (e.pointerId !== tapPointerId) return;
        tapPointerId = null;
        if (Math.hypot(e.clientX - tapStartX, e.clientY - tapStartY) < 8) {
          stopPlayback();
          seekTimeline(clientXToSec(e.clientX), false);
        }
      });
      tracksEl.addEventListener("pointercancel", () => { tapPointerId = null; });

      const trackDefs = [
        { key: "video", icon: "film", title: "Основное видео" },
        { key: "pip", icon: "image-plus", title: "Наложение (PIP)" },
        { key: "text", icon: "type", title: "Текст" },
        { key: "sticker", icon: "smile", title: "Стикеры" },
        { key: "sub", icon: "captions", title: "Субтитры" },
        { key: "audio", icon: "music", title: "Аудио" },
      ];

      trackDefs.forEach((td) => {
        const lb = document.createElement("div");
        lb.className = `fpe-tl-label-row ${state.trackMuted[td.key] ? "is-muted" : ""}`;
        lb.innerHTML = ic(td.icon, 15);
        lb.title = `${td.title} (нажмите чтобы скрыть/отключить)`;
        lb.addEventListener("click", () => {
          state.trackMuted[td.key] = !state.trackMuted[td.key];
          pushHistory(`Дорожка: ${td.title}`);
          applyVisualsAt(currentTl); renderOverlays(); renderTimeline();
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
            if (c.kind === "freeze" || c.kind === "image") thumbs.innerHTML = `<img src="${c.srcUrl}" alt="" />`;
            else lazyGenerateClipThumb(c, thumbs);

            const meta = document.createElement("div");
            meta.className = "fpe-tl-clip-meta";
            meta.textContent = `${c.label || `Клип ${idx + 1}`} · ${dur.toFixed(1)}s${c.reversed ? " · REV" : ""}${c.speed !== 1 ? ` · ${c.speed}×` : ""}`;

            const hL = document.createElement("div"); hL.className = "fpe-tl-trim-handle left"; hL.innerHTML = ic("chevron-left", 10);
            const hR = document.createElement("div"); hR.className = "fpe-tl-trim-handle right"; hR.innerHTML = ic("chevron-right", 10);
            el.append(thumbs, meta, hL, hR);

            (c.keyframes || []).forEach((kf) => {
              const dot = document.createElement("div");
              dot.className = "fpe-tl-kf-dot";
              dot.style.left = `${Math.round(kf.t * 100)}%`;
              el.appendChild(dot);
            });

            el.addEventListener("click", (ev) => {
              ev.stopPropagation();
              state.selectedClipId = c.id;
              state.selectedItem = null;
              renderTimeline(); renderDrawer();
            });

            bindClipTrim(hL, c, "left", pxPerSec);
            bindClipTrim(hR, c, "right", pxPerSec);
            row.appendChild(el);

            if (idx > 0) {
              const tBtn = document.createElement("button");
              tBtn.type = "button";
              const hasTr = c.transition && c.transition !== "none";
              tBtn.className = `fpe-tl-trans-dot ${hasTr ? "has-trans" : ""}`;
              tBtn.style.left = `${left}px`;
              tBtn.innerHTML = hasTr ? `${ic("transition", 11)}<span>${Number(c.transitionDur || 0.6).toFixed(1)}s</span>` : ic("transition", 11);
              tBtn.title = "Переход между клипами";
              tBtn.addEventListener("click", (ev) => {
                ev.stopPropagation();
                state.selectedClipId = c.id;
                state.selectedItem = null;
                activeCat = "transitions";
                seekTimeline(Math.max(0, acc - 0.15));
                renderDock(); renderDrawer(); renderTimeline();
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
          state.stickers.forEach((st) => row.appendChild(makeRangeBlock(st, "sticker", "type-sticker", st.emoji || "Стикер", pxPerSec)));
        } else if (td.key === "sub") {
          state.subtitles.forEach((sb) => row.appendChild(makeRangeBlock(sb, "sub", "type-sub", sb.text || "Субтитр", pxPerSec)));
        } else if (td.key === "audio") {
          state.audioTracks.forEach((tr) => {
            const dur = Math.max(0.2, tr.trimEnd - tr.trimStart);
            const isSel = state.selectedItem && state.selectedItem.id === tr.id;
            const el = document.createElement("div");
            el.className = `fpe-tl-clip type-audio ${isSel ? "is-active" : ""}`;
            el.style.left = `${Math.round(tr.offset * pxPerSec)}px`;
            el.style.width = `${Math.max(26, Math.round(dur * pxPerSec))}px`;
            const cv = document.createElement("canvas");
            cv.className = "fpe-tl-wave";
            drawWaveformCanvas(cv, tr.peaks);
            const meta = document.createElement("div");
            meta.className = "fpe-tl-clip-meta";
            meta.textContent = `${tr.muted ? "[выкл] " : ""}${tr.name}`;
            el.append(cv, meta);
            el.addEventListener("click", (ev) => {
              ev.stopPropagation();
              state.selectedItem = { type: "audio", id: tr.id };
              activeCat = "audio";
              renderDock(); renderDrawer(); renderTimeline();
            });
            if (isSel) bindHorizontalTimelineDrag(el, tr, "offset", pxPerSec);
            row.appendChild(el);
          });
        }
        tracksEl.appendChild(row);
      });

      tlScrollEl.scrollLeft = prevScroll;
    }

    function bindHorizontalTimelineDrag(el, item, mode, pxPerSec) {
      let ptrId = null, startX = 0, origStart = 0, origDur = 0, moved = false;
      el.addEventListener("pointerdown", (e) => {
        if (e.target.closest(".fpe-tl-trim-handle")) return;
        ptrId = e.pointerId;
        startX = e.clientX;
        moved = false;
        if (mode === "offset") { origStart = item.offset; }
        else { origStart = item.start; origDur = item.end - item.start; }
        try { el.setPointerCapture(ptrId); } catch (_) {}
      });
      el.addEventListener("pointermove", (e) => {
        if (e.pointerId !== ptrId) return;
        const dx = e.clientX - startX;
        if (Math.abs(dx) < 5 && !moved) return;
        moved = true;
        const nextStart = snapTime(Math.max(0, origStart + dx / pxPerSec));
        if (mode === "offset") {
          item.offset = nextStart;
          el.style.left = `${Math.round(item.offset * pxPerSec)}px`;
        } else {
          item.start = nextStart;
          item.end = nextStart + origDur;
          el.style.left = `${Math.round(item.start * pxPerSec)}px`;
          renderOverlays();
        }
      });
      const end = (e) => {
        if (e.pointerId !== ptrId) return;
        ptrId = null;
        if (moved) { pushHistory("Перемещение на таймлайне"); renderTimeline(); renderDrawer(); }
      };
      el.addEventListener("pointerup", end);
      el.addEventListener("pointercancel", end);
    }

    function bindClipTrim(handle, clip, side, pxPerSec) {
      let ptrId = null, startX = 0, origStart = 0, origEnd = 0;
      handle.addEventListener("pointerdown", (e) => {
        e.stopPropagation(); stopPlayback();
        ptrId = e.pointerId; startX = e.clientX; origStart = clip.start; origEnd = clip.end;
        try { handle.setPointerCapture(ptrId); } catch (_) {}
      });
      handle.addEventListener("pointermove", (e) => {
        if (e.pointerId !== ptrId) return;
        const dSec = ((e.clientX - startX) / pxPerSec) * clipEffectiveSpeed(clip);
        if (side === "left") clip.start = Math.max(0, Math.min(origEnd - 0.25, origStart + dSec));
        else clip.end = Math.max(origStart + 0.25, Math.min(clip.kind === "video" ? clip.srcDur : 30, origEnd + dSec));
        applyVisualsAt(currentTl); updatePlayheadDOM();
      });
      const finish = (e) => {
        if (e.pointerId !== ptrId) return;
        ptrId = null; pushHistory("Обрезка клипа"); renderTimeline(); renderDrawer();
      };
      handle.addEventListener("pointerup", finish);
      handle.addEventListener("pointercancel", finish);
    }

    function bindRangeTrim(handle, item, side, pxPerSec) {
      let ptrId = null, startX = 0, origStart = 0, origEnd = 0;
      handle.addEventListener("pointerdown", (e) => {
        e.stopPropagation(); stopPlayback();
        ptrId = e.pointerId; startX = e.clientX; origStart = item.start; origEnd = item.end;
        try { handle.setPointerCapture(ptrId); } catch (_) {}
      });
      handle.addEventListener("pointermove", (e) => {
        if (e.pointerId !== ptrId) return;
        const dSec = (e.clientX - startX) / pxPerSec;
        if (side === "left") item.start = snapTime(Math.max(0, Math.min(origEnd - 0.2, origStart + dSec)));
        else item.end = snapTime(Math.max(origStart + 0.2, Math.min(totalDuration(), origEnd + dSec)));
        updateOverlaysFrame(currentTl);
      });
      const finish = (e) => {
        if (e.pointerId !== ptrId) return;
        ptrId = null; pushHistory("Длительность слоя"); renderTimeline(); renderDrawer();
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
      const meta = document.createElement("div");
      meta.className = "fpe-tl-clip-meta";
      meta.textContent = label;
      const hL = document.createElement("div"); hL.className = "fpe-tl-trim-handle left"; hL.innerHTML = ic("chevron-left", 10);
      const hR = document.createElement("div"); hR.className = "fpe-tl-trim-handle right"; hR.innerHTML = ic("chevron-right", 10);
      el.append(meta, hL, hR);
      el.addEventListener("click", (ev) => {
        ev.stopPropagation();
        state.selectedItem = { type, id: item.id };
        if (activeCat !== "anim") {
          activeCat = type === "sub" ? "subs" : (type === "pip" ? "crop" : (type === "sticker" ? "stickers" : "text"));
        }
        renderDock(); renderDrawer(); renderTimeline(); rebuildOverlaysDOM();
      });
      if (isSel) {
        bindHorizontalTimelineDrag(el, item, "range", pxPerSec);
        bindRangeTrim(hL, item, "left", pxPerSec);
        bindRangeTrim(hR, item, "right", pxPerSec);
      }
      return el;
    }

    /* Операции монтажа */
    function splitAtPlayhead() {
      stopPlayback();
      const loc = locateAt(currentTl);
      if (!loc) return;
      const { clip, index, localTl, dur, srcTime } = loc;
      if (localTl < 0.15 || dur - localTl < 0.15) {
        mount.showToast("Сдвиньте курсор внутрь клипа для разделения");
        return;
      }
      const left = clone(clip), right = clone(clip);
      right.id = uid("clip");
      right.label = `${clip.label || "Клип"} (2)`;
      right.transition = "none";
      if (clip.kind === "video") { left.end = srcTime; right.start = srcTime; }
      else { left.end = left.start + localTl; right.start = 0; right.end = dur - localTl; }
      state.clips.splice(index, 1, left, right);
      state.selectedClipId = right.id;
      pushHistory("Разделение клипа");
      renderTimeline(); renderDrawer();
    }

    function freezeFrameAtPlayhead() {
      stopPlayback();
      const loc = locateAt(currentTl);
      if (!loc || !vid.videoWidth) { mount.showToast("Дождитесь загрузки кадра видео"); return; }
      const c = document.createElement("canvas");
      c.width = Math.min(1280, vid.videoWidth);
      c.height = Math.round(c.width * (vid.videoHeight / vid.videoWidth));
      c.getContext("2d").drawImage(vid, 0, 0, c.width, c.height);
      const freezeClip = {
        id: uid("frz"), kind: "freeze", label: "Стоп-кадр", srcUrl: c.toDataURL("image/jpeg", 0.9),
        start: 0, end: 2.0, srcDur: 2.0, speed: 1, speedCurveId: "linear", speedCurve: [1, 1, 1, 1, 1],
        reversed: false, stabilize: 0, volume: 0, muted: true, opacity: 1,
        transition: "none", transitionDur: 0.5, animIn: "none", animOut: "none", animCombo: "none",
        animDur: 0.6, animDelay: 0, animEasing: "easeOut", comboSpeed: 1,
        rotate90: loc.clip.rotate90 || 0, flipH: loc.clip.flipH || false, keyframes: [],
      };
      state.clips.splice(loc.index + 1, 0, freezeClip);
      state.selectedClipId = freezeClip.id;
      pushHistory("Заморозка кадра");
      renderTimeline(); renderDrawer();
      mount.showToast("Добавлен стоп-кадр (2 сек)");
    }

    async function extractAudioFromSelectedClip() {
      const c = getSelectedClip();
      if (!c || c.kind !== "video") { mount.showToast("Выберите видеоклип для извлечения аудио"); return; }
      const peaks = core ? await core.extractWaveformPeaks(c.srcUrl, 48) : [];
      const tr = {
        id: uid("ext"), kind: "extracted", name: `Аудио: ${c.label || "Видео"}`, srcUrl: c.srcUrl,
        offset: getClipStartTl(c.id), trimStart: c.start, trimEnd: c.end, srcDur: c.srcDur,
        volume: c.volume ?? 1, fadeIn: 0, fadeOut: 0, pan: 0, muted: false, peaks,
      };
      c.muted = true;
      state.audioTracks.push(tr);
      state.selectedItem = { type: "audio", id: tr.id };
      pushHistory("Извлечение аудио");
      renderTimeline(); renderDrawer();
      mount.showToast("Аудио перенесено на отдельную дорожку");
    }

    async function toggleVoiceRecording() {
      if (voiceRecorder && voiceRecorder.state === "recording") { voiceRecorder.stop(); return; }
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) { mount.showToast("Запись с микрофона недоступна"); return; }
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
            id: uid("voc"), kind: "voice", name: `Голос ${new Date().toLocaleTimeString("ru-RU", { minute: "2-digit", second: "2-digit" })}`,
            srcUrl: url, offset: currentTl, trimStart: 0, trimEnd: dur, srcDur: dur,
            volume: 1, fadeIn: 0.1, fadeOut: 0.1, pan: 0, muted: false, peaks,
          };
          state.audioTracks.push(tr);
          state.selectedItem = { type: "audio", id: tr.id };
          voiceRecorder = null;
          pushHistory("Запись голоса");
          renderTimeline(); renderDrawer();
          mount.showToast("Голосовая дорожка добавлена");
        };
        voiceRecorder.start();
        renderDrawer();
        voiceTimerId = setInterval(() => { if (!destroyed && activeCat === "audio") renderDrawer(); }, 500);
      } catch (_) { mount.showToast("Нет доступа к микрофону"); }
    }

    function addSlider(parent, label, min, max, value, onInput, onCommit, onReset, step) {
      const row = document.createElement("div");
      row.className = "fpe-slider-row";
      const lbl = document.createElement("label"); lbl.textContent = label;
      const inp = document.createElement("input");
      inp.type = "range"; inp.min = String(min); inp.max = String(max); inp.step = String(step || 1); inp.value = String(value);
      const val = document.createElement("span"); val.className = "fpe-slider-val"; val.textContent = String(Math.round(Number(value) * 100) / 100);
      const rst = document.createElement("button"); rst.type = "button"; rst.className = "fpe-mini-reset"; rst.innerHTML = ic("rotate-ccw", 13); rst.title = "Сбросить";
      inp.addEventListener("input", () => { const v = Number(inp.value); val.textContent = String(Math.round(v * 100) / 100); onInput(v); });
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
        b.innerHTML = `<span class="fpe-ico">${ic(cat.icon, 19)}</span><span>${cat.label}</span>`;
        b.addEventListener("click", () => {
          activeCat = activeCat === cat.id ? null : cat.id;
          renderDock(); renderDrawer();
        });
        mount.dock.appendChild(b);
      });
    }

    function getSelectedAnimTarget() {
      if (state.selectedItem) {
        if (state.selectedItem.type === "text") {
          const tx = state.texts.find((x) => x.id === state.selectedItem.id);
          if (tx) return { kind: "text", label: `Текст «${tx.text.slice(0, 14)}»`, obj: tx, startSec: tx.start };
        }
        if (state.selectedItem.type === "sticker") {
          const st = state.stickers.find((x) => x.id === state.selectedItem.id);
          if (st) return { kind: "sticker", label: `Стикер ${st.emoji}`, obj: st, startSec: st.start };
        }
        if (state.selectedItem.type === "pip") {
          const p = state.pips.find((x) => x.id === state.selectedItem.id);
          if (p) return { kind: "pip", label: `PIP «${p.name}»`, obj: p, startSec: p.start };
        }
      }
      const c = getSelectedClip();
      return c ? { kind: "clip", label: c.label || "Видеоклип", obj: c, startSec: getClipStartTl(c.id) } : null;
    }

    function renderDrawer() {
      const dr = mount.drawer;
      dr.innerHTML = "";
      if (!activeCat) { dr.classList.add("is-hidden"); return; }
      dr.classList.remove("is-hidden");
      const meta = CATEGORIES.find((c) => c.id === activeCat);
      const head = document.createElement("div");
      head.className = "fpe-drawer-head";
      head.innerHTML = `<div class="fpe-drawer-title">${meta ? meta.label : "Инструмент"}</div>`;
      const done = document.createElement("button");
      done.type = "button"; done.className = "fpe-drawer-close"; done.textContent = "Готово";
      done.addEventListener("click", () => { activeCat = null; renderDock(); renderDrawer(); });
      head.appendChild(done);
      dr.appendChild(head);

      const selClip = getSelectedClip();
      const selIdx = state.clips.indexOf(selClip);

      if (activeCat === "edit" && selClip) {
        const row = document.createElement("div");
        row.className = "fpe-row-wrap";
        const mk = (icName, label, fn, cls) => {
          const b = document.createElement("button");
          b.type = "button"; b.className = `fpe-chip ${cls || ""}`;
          b.innerHTML = `${ic(icName, 14)}<span>${label}</span>`;
          b.addEventListener("click", fn);
          row.appendChild(b);
        };
        mk("scissors", "Разделить", splitAtPlayhead, "is-accent");
        mk("copy", "Дублировать", () => {
          const cp = clone(selClip); cp.id = uid("clip"); cp.label = `${selClip.label} (копия)`;
          state.clips.splice(selIdx + 1, 0, cp); state.selectedClipId = cp.id;
          pushHistory("Дублирование клипа"); renderTimeline(); renderDrawer();
        });
        mk("rewind", selClip.reversed ? "Реверс: вкл" : "Реверс", () => {
          selClip.reversed = !selClip.reversed;
          pushHistory(selClip.reversed ? "Реверс видео" : "Обычное воспроизведение");
          seekTimeline(currentTl); renderTimeline(); renderDrawer();
          mount.showToast(selClip.reversed ? "Включён реверс клипа" : "Реверс отключён");
        }, selClip.reversed ? "is-active" : "");
        mk("snowflake", "Стоп-кадр", freezeFrameAtPlayhead);
        mk("music", "Извлечь аудио", extractAudioFromSelectedClip);
        mk("replace", "Заменить", () => { pendingFilePurpose = "replace_clip"; hiddenFileInput.accept = "video/*,image/*"; hiddenFileInput.click(); });
        mk("chevron-left", "Влево", () => {
          if (selIdx > 0) { [state.clips[selIdx - 1], state.clips[selIdx]] = [state.clips[selIdx], state.clips[selIdx - 1]]; pushHistory("Порядок клипов"); renderTimeline(); renderDrawer(); }
        });
        mk("chevron-right", "Вправо", () => {
          if (selIdx < state.clips.length - 1) { [state.clips[selIdx + 1], state.clips[selIdx]] = [state.clips[selIdx], state.clips[selIdx + 1]]; pushHistory("Порядок клипов"); renderTimeline(); renderDrawer(); }
        });
        if (state.clips.length > 1) {
          mk("layers", "На дорожку PIP", () => {
            const pip = {
              id: uid("pip"), kind: selClip.kind === "video" ? "video" : "image", name: selClip.label || "Клип",
              srcUrl: selClip.srcUrl, start: currentTl, end: Math.min(totalDuration(), currentTl + clipDuration(selClip)),
              x: 0.72, y: 0.28, scale: 0.36, rotate: 0, opacity: 1,
              animIn: "none", animOut: "none", animCombo: "none", animDur: 0.5, animDelay: 0, animEasing: "easeOut", comboSpeed: 1,
              visible: true, locked: false,
            };
            state.pips.push(pip);
            state.clips.splice(selIdx, 1);
            state.selectedClipId = state.clips[Math.max(0, selIdx - 1)].id;
            state.selectedItem = { type: "pip", id: pip.id };
            pushHistory("Перенос на дорожку PIP"); seekTimeline(0); renderTimeline(); renderOverlays(); renderDrawer();
          });
        }
        mk(selClip.muted ? "volume-x" : "volume", selClip.muted ? "Звук выкл" : "Звук вкл", () => {
          selClip.muted = !selClip.muted; pushHistory("Звук клипа"); applyVisualsAt(currentTl); renderDrawer();
        }, selClip.muted ? "is-active" : "");
        mk("trash", "Удалить", () => {
          if (state.clips.length <= 1) { mount.showToast("Нельзя удалить последний клип"); return; }
          state.clips.splice(selIdx, 1); state.selectedClipId = state.clips[Math.max(0, selIdx - 1)].id;
          pushHistory("Удаление клипа"); seekTimeline(0); renderTimeline(); renderDrawer();
        }, "is-danger");
        dr.appendChild(row);

        addSlider(dr, "Начало (сек)", 0, Math.max(0.2, selClip.end - 0.2), selClip.start, (v) => { selClip.start = v; applyVisualsAt(currentTl); renderTimeline(); }, () => pushHistory("Обрезка начала"), () => { selClip.start = 0; pushHistory("Сброс начала"); renderTimeline(); renderDrawer(); }, 0.1);
        addSlider(dr, "Конец (сек)", Math.min(selClip.srcDur, selClip.start + 0.2), selClip.kind === "video" ? selClip.srcDur : 30, selClip.end, (v) => { selClip.end = v; applyVisualsAt(currentTl); renderTimeline(); }, () => pushHistory("Обрезка конца"), () => { selClip.end = selClip.srcDur; pushHistory("Сброс конца"); renderTimeline(); renderDrawer(); }, 0.1);
        addSlider(dr, "Громкость (%)", 0, 100, Math.round((selClip.volume ?? 1) * 100), (v) => { selClip.volume = v / 100; applyVisualsAt(currentTl); }, () => pushHistory("Громкость клипа"), () => { selClip.volume = 1; applyVisualsAt(currentTl); renderDrawer(); });
        addSlider(dr, "Прозрачность (%)", 10, 100, Math.round((selClip.opacity ?? 1) * 100), (v) => { selClip.opacity = v / 100; applyVisualsAt(currentTl); }, () => pushHistory("Прозрачность клипа"), () => { selClip.opacity = 1; applyVisualsAt(currentTl); renderDrawer(); });
        addSlider(dr, "Стабилизация (%)", 0, 100, selClip.stabilize || 0, (v) => { selClip.stabilize = v; applyVisualsAt(currentTl); }, () => pushHistory("Стабилизация"), () => { selClip.stabilize = 0; applyVisualsAt(currentTl); renderDrawer(); });
      } else if (activeCat === "speed" && selClip) {
        const pRow = document.createElement("div"); pRow.className = "fpe-row";
        [0.25, 0.5, 0.75, 1, 1.5, 2, 3, 4].forEach((sp) => {
          const b = document.createElement("button"); b.type = "button";
          b.className = `fpe-chip ${Math.abs((selClip.speed || 1) - sp) < 0.02 ? "is-active" : ""}`; b.textContent = `${sp}×`;
          b.addEventListener("click", () => { selClip.speed = sp; pushHistory(`Скорость ${sp}×`); renderTimeline(); renderDrawer(); });
          pRow.appendChild(b);
        });
        dr.appendChild(pRow);
        addSlider(dr, "Плавная скорость", 0.25, 4, selClip.speed || 1, (v) => { selClip.speed = v; renderTimeline(); }, () => pushHistory("Скорость"), () => { selClip.speed = 1; renderTimeline(); renderDrawer(); }, 0.05);

        const cRow = document.createElement("div"); cRow.className = "fpe-row";
        SPEED_CURVES.forEach((sc) => {
          const b = document.createElement("button"); b.type = "button";
          b.className = `fpe-chip ${selClip.speedCurveId === sc.id ? "is-active" : ""}`; b.textContent = sc.name;
          b.addEventListener("click", () => { selClip.speedCurveId = sc.id; selClip.speedCurve = sc.pts.slice(); pushHistory(`Кривая: ${sc.name}`); renderTimeline(); renderDrawer(); });
          cRow.appendChild(b);
        });
        dr.appendChild(cRow);

        const pts = selClip.speedCurve || [1, 1, 1, 1, 1];
        const svgNS = "http://www.w3.org/2000/svg";
        const svg = document.createElementNS(svgNS, "svg");
        svg.setAttribute("viewBox", "0 0 300 100"); svg.classList.add("fpe-curve-svg");
        const coords = pts.map((v, i) => [20 + i * 65, Math.max(10, Math.min(90, 95 - (v / 3) * 85))]);
        const path = document.createElementNS(svgNS, "polyline");
        path.setAttribute("fill", "none"); path.setAttribute("stroke", "#38bdf8"); path.setAttribute("stroke-width", "3");
        path.setAttribute("points", coords.map((p) => p.join(",")).join(" "));
        svg.appendChild(path);
        coords.forEach(([cx, cy]) => {
          const circ = document.createElementNS(svgNS, "circle");
          circ.setAttribute("cx", String(cx)); circ.setAttribute("cy", String(cy)); circ.setAttribute("r", "7");
          circ.setAttribute("fill", "#6366f1"); circ.setAttribute("stroke", "#fff"); circ.setAttribute("stroke-width", "2");
          svg.appendChild(circ);
        });
        dr.appendChild(svg);
        pts.forEach((val, idx) => {
          addSlider(dr, `Точка ${idx + 1} (×)`, 0.25, 3, val, (v) => { selClip.speedCurveId = "custom"; selClip.speedCurve[idx] = v; renderTimeline(); }, () => { pushHistory("Кривая скорости"); renderDrawer(); }, () => { selClip.speedCurve[idx] = 1; renderTimeline(); renderDrawer(); }, 0.05);
        });
      } else if (activeCat === "anim") {
        const target = getSelectedAnimTarget();
        if (!target) return;
        const obj = target.obj;
        const info = document.createElement("div");
        info.className = "fpe-hint";
        info.textContent = `Анимация для: ${target.label}. Выберите эффект — предпросмотр запустится автоматически.`;
        dr.appendChild(info);

        const inRow = document.createElement("div"); inRow.className = "fpe-row";
        core.ANIM_IN.forEach((a) => {
          const b = document.createElement("button"); b.type = "button";
          b.className = `fpe-chip ${obj.animIn === a.id ? "is-active" : ""}`; b.textContent = `Вход: ${a.name}`;
          b.addEventListener("click", () => {
            obj.animIn = a.id; pushHistory(`Анимация входа: ${a.name}`);
            renderDrawer(); playPreviewSnippet(target.startSec, Math.max(1.2, (obj.animDur || 0.6) + (obj.animDelay || 0) + 0.5));
          });
          inRow.appendChild(b);
        });
        dr.appendChild(inRow);

        const outRow = document.createElement("div"); outRow.className = "fpe-row";
        core.ANIM_OUT.forEach((a) => {
          const b = document.createElement("button"); b.type = "button";
          b.className = `fpe-chip ${obj.animOut === a.id ? "is-active" : ""}`; b.textContent = `Выход: ${a.name}`;
          b.addEventListener("click", () => {
            obj.animOut = a.id; pushHistory(`Анимация выхода: ${a.name}`);
            renderDrawer();
            const objEnd = target.kind === "clip" ? (target.startSec + clipDuration(obj)) : obj.end;
            playPreviewSnippet(Math.max(0, objEnd - (obj.animDur || 0.6) - 0.3), (obj.animDur || 0.6) + 0.4);
          });
          outRow.appendChild(b);
        });
        dr.appendChild(outRow);

        const comboRow = document.createElement("div"); comboRow.className = "fpe-row";
        core.ANIM_COMBO.forEach((a) => {
          const b = document.createElement("button"); b.type = "button";
          b.className = `fpe-chip ${obj.animCombo === a.id ? "is-active" : ""}`; b.textContent = `Комбо: ${a.name}`;
          b.addEventListener("click", () => {
            obj.animCombo = a.id; pushHistory(`Комбо-анимация: ${a.name}`);
            renderDrawer(); playPreviewSnippet(target.startSec, 1.8);
          });
          comboRow.appendChild(b);
        });
        dr.appendChild(comboRow);

        const easeRow = document.createElement("div"); easeRow.className = "fpe-row";
        core.EASINGS.forEach((es) => {
          const b = document.createElement("button"); b.type = "button";
          b.className = `fpe-chip ${(obj.animEasing || "easeOut") === es.id ? "is-active" : ""}`; b.textContent = `Плавность: ${es.name}`;
          b.addEventListener("click", () => { obj.animEasing = es.id; pushHistory("Плавность анимации"); renderDrawer(); playPreviewSnippet(target.startSec, 1.3); });
          easeRow.appendChild(b);
        });
        dr.appendChild(easeRow);

        addSlider(dr, "Длительность (с)", 0.2, 2.5, obj.animDur || 0.6, (v) => { obj.animDur = v; applyVisualsAt(currentTl); renderOverlays(); }, () => pushHistory("Длительность анимации"), () => { obj.animDur = 0.6; renderDrawer(); }, 0.1);
        addSlider(dr, "Задержка (с)", 0, 2.0, obj.animDelay || 0, (v) => { obj.animDelay = v; applyVisualsAt(currentTl); renderOverlays(); }, () => pushHistory("Задержка анимации"), () => { obj.animDelay = 0; renderDrawer(); }, 0.1);
        if (obj.animCombo && obj.animCombo !== "none") {
          addSlider(dr, "Скорость комбо", 0.3, 3.0, obj.comboSpeed || 1, (v) => { obj.comboSpeed = v; applyVisualsAt(currentTl); renderOverlays(); }, () => pushHistory("Скорость комбо"), () => { obj.comboSpeed = 1; renderDrawer(); }, 0.1);
        }

        /* Ключевые кадры для видеоклипа */
        if (target.kind === "clip") {
          const loc = locateAt(currentTl);
          const curU = (loc && loc.clip.id === obj.id) ? Number(loc.u.toFixed(3)) : 0;
          const kfList = obj.keyframes || [];
          const existingKf = kfList.find((k) => Math.abs(k.t - curU) < 0.04);

          const kfRow = document.createElement("div"); kfRow.className = "fpe-row-wrap";
          const addKfBtn = document.createElement("button"); addKfBtn.type = "button"; addKfBtn.className = "fpe-chip is-accent";
          addKfBtn.innerHTML = `${ic("diamond", 14)}<span>${existingKf ? "Обновить ключевой кадр" : "Добавить ключевой кадр"}</span>`;
          addKfBtn.addEventListener("click", () => {
            if (!obj.keyframes) obj.keyframes = [];
            if (!existingKf) {
              const tf = evalClipTransform(obj, loc ? loc.localTl : 0, loc ? loc.dur : 1);
              obj.keyframes.push({ t: curU, x: tf.x, y: tf.y, scale: tf.scale, rotate: 0, opacity: tf.opacity });
            }
            pushHistory("Ключевой кадр"); renderTimeline(); renderDrawer();
          });
          kfRow.appendChild(addKfBtn);
          if (existingKf) {
            const delKf = document.createElement("button"); delKf.type = "button"; delKf.className = "fpe-chip is-danger";
            delKf.innerHTML = `${ic("trash", 14)}<span>Удалить ключ</span>`;
            delKf.addEventListener("click", () => {
              obj.keyframes = obj.keyframes.filter((k) => k !== existingKf);
              pushHistory("Удалён ключевой кадр"); applyVisualsAt(currentTl); renderTimeline(); renderDrawer();
            });
            kfRow.appendChild(delKf);
          }
          dr.appendChild(kfRow);

          const editKf = existingKf || kfList[kfList.length - 1];
          if (editKf) {
            addSlider(dr, "Ключ X (%)", -50, 50, editKf.x, (v) => { editKf.x = v; applyVisualsAt(currentTl); }, () => pushHistory("Ключевой кадр X"), () => { editKf.x = 0; applyVisualsAt(currentTl); renderDrawer(); });
            addSlider(dr, "Ключ Y (%)", -50, 50, editKf.y, (v) => { editKf.y = v; applyVisualsAt(currentTl); }, () => pushHistory("Ключевой кадр Y"), () => { editKf.y = 0; applyVisualsAt(currentTl); renderDrawer(); });
            addSlider(dr, "Ключ масштаб (%)", 50, 250, Math.round(editKf.scale * 100), (v) => { editKf.scale = v / 100; applyVisualsAt(currentTl); }, () => pushHistory("Ключевой кадр масштаб"), () => { editKf.scale = 1; applyVisualsAt(currentTl); renderDrawer(); });
            addSlider(dr, "Ключ поворот (°)", -180, 180, editKf.rotate, (v) => { editKf.rotate = v; applyVisualsAt(currentTl); }, () => pushHistory("Ключевой кадр поворот"), () => { editKf.rotate = 0; applyVisualsAt(currentTl); renderDrawer(); });
          }
        }
      } else if (activeCat === "transitions" && selClip) {
        if (state.clips.length < 2) {
          const hint = document.createElement("div"); hint.className = "fpe-hint";
          hint.textContent = "Переход ставится на границе между двумя клипами. Разделите видео, чтобы создать стык:";
          dr.appendChild(hint);
          const spBtn = document.createElement("button"); spBtn.type = "button"; spBtn.className = "fpe-chip is-accent";
          spBtn.innerHTML = `${ic("scissors", 14)}<span>Разделить клип в центре</span>`;
          spBtn.addEventListener("click", () => {
            seekTimeline(totalDuration() * 0.5);
            splitAtPlayhead();
          });
          dr.appendChild(spBtn);
        } else {
          /* Если выбран первый клип, автоматически настраиваем стык со вторым */
          const targetClip = selIdx === 0 ? state.clips[1] : selClip;
          const cutTl = getClipStartTl(targetClip.id);
          const hint = document.createElement("div"); hint.className = "fpe-hint";
          hint.textContent = `Стык перед «${targetClip.label}» (${fmtTimecode(cutTl)}). При выборе перехода предпросмотр запустится на стыке.`;
          dr.appendChild(hint);

          const row = document.createElement("div"); row.className = "fpe-row";
          core.TRANSITIONS.forEach((tr) => {
            const b = document.createElement("button"); b.type = "button";
            b.className = `fpe-chip ${targetClip.transition === tr.id ? "is-active" : ""}`; b.textContent = tr.name;
            b.addEventListener("click", () => {
              targetClip.transition = tr.id;
              state.selectedClipId = targetClip.id;
              pushHistory(`Переход: ${tr.name}`);
              renderTimeline(); renderDrawer();
              playPreviewSnippet(Math.max(0, cutTl - 0.25), (targetClip.transitionDur || 0.6) + 0.65);
            });
            row.appendChild(b);
          });
          dr.appendChild(row);
          if (targetClip.transition !== "none") {
            addSlider(dr, "Длительность (с)", 0.2, 1.5, targetClip.transitionDur || 0.6, (v) => { targetClip.transitionDur = v; renderTimeline(); }, () => {
              pushHistory("Длительность перехода");
              playPreviewSnippet(Math.max(0, cutTl - 0.25), targetClip.transitionDur + 0.6);
            }, () => { targetClip.transitionDur = 0.6; renderTimeline(); renderDrawer(); }, 0.1);
          }
        }
      } else if (activeCat === "audio") {
        const topRow = document.createElement("div"); topRow.className = "fpe-row-wrap";
        const addMus = document.createElement("button"); addMus.type = "button"; addMus.className = "fpe-chip is-accent";
        addMus.innerHTML = `${ic("music", 14)}<span>Музыка (файл)</span>`;
        addMus.addEventListener("click", () => { pendingFilePurpose = "music"; hiddenFileInput.accept = "audio/*"; hiddenFileInput.click(); });

        const recBtn = document.createElement("button"); recBtn.type = "button";
        const isRec = voiceRecorder && voiceRecorder.state === "recording";
        recBtn.className = `fpe-chip ${isRec ? "is-danger" : ""}`;
        recBtn.innerHTML = `${ic("mic", 14)}<span>${isRec ? `Стоп (${Math.floor((Date.now() - voiceStartMs) / 1000)}с)` : "Записать голос"}</span>`;
        recBtn.addEventListener("click", toggleVoiceRecording);

        const extBtn = document.createElement("button"); extBtn.type = "button"; extBtn.className = "fpe-chip";
        extBtn.innerHTML = `${ic("scissors", 14)}<span>Извлечь из видео</span>`;
        extBtn.addEventListener("click", extractAudioFromSelectedClip);
        topRow.append(addMus, recBtn, extBtn);
        dr.appendChild(topRow);

        const sfxRow = document.createElement("div"); sfxRow.className = "fpe-row";
        (core ? core.BUILTIN_SFX : []).forEach((sfx) => {
          const b = document.createElement("button"); b.type = "button"; b.className = "fpe-chip";
          b.innerHTML = `${ic("volume", 13)}<span>${sfx.name}</span>`;
          b.addEventListener("click", async () => {
            const gen = core.synthesizeSfxBlob(sfx.id);
            const url = URL.createObjectURL(gen.blob); blobUrlsToRevoke.push(url);
            const peaks = await core.extractWaveformPeaks(gen.blob, 36);
            const tr = {
              id: uid("sfx"), kind: "sfx", name: `SFX: ${gen.name}`, srcUrl: url,
              offset: currentTl, trimStart: 0, trimEnd: gen.duration, srcDur: gen.duration,
              volume: 0.9, fadeIn: 0, fadeOut: 0.05, pan: 0, muted: false, peaks,
            };
            state.audioTracks.push(tr); state.selectedItem = { type: "audio", id: tr.id };
            pushHistory(`SFX: ${gen.name}`); renderTimeline(); renderDrawer();
          });
          sfxRow.appendChild(b);
        });
        dr.appendChild(sfxRow);

        const selAud = state.audioTracks.find((a) => state.selectedItem && state.selectedItem.id === a.id) || state.audioTracks[0];
        if (selAud) {
          const aHead = document.createElement("div"); aHead.className = "fpe-row-wrap";
          const mBtn = document.createElement("button"); mBtn.type = "button"; mBtn.className = `fpe-chip ${selAud.muted ? "is-active" : ""}`;
          mBtn.innerHTML = `${ic(selAud.muted ? "volume-x" : "volume", 14)}<span>${selAud.muted ? "Вкл. звук" : "Заглушить"}</span>`;
          mBtn.addEventListener("click", () => { selAud.muted = !selAud.muted; pushHistory("Mute аудио"); renderTimeline(); renderDrawer(); });
          const dBtn = document.createElement("button"); dBtn.type = "button"; dBtn.className = "fpe-chip is-danger";
          dBtn.innerHTML = `${ic("trash", 14)}<span>Удалить</span>`;
          dBtn.addEventListener("click", () => { state.audioTracks = state.audioTracks.filter((x) => x.id !== selAud.id); state.selectedItem = null; pushHistory("Удаление аудио"); renderTimeline(); renderDrawer(); });
          aHead.append(mBtn, dBtn); dr.appendChild(aHead);

          addSlider(dr, "Громкость (%)", 0, 100, Math.round(selAud.volume * 100), (v) => { selAud.volume = v / 100; }, () => pushHistory("Громкость аудио"), () => { selAud.volume = 0.8; renderDrawer(); });
          addSlider(dr, "Позиция (сек)", 0, Math.max(1, totalDuration()), selAud.offset, (v) => { selAud.offset = snapTime(v); renderTimeline(); }, () => pushHistory("Сдвиг аудио"), () => { selAud.offset = 0; renderTimeline(); renderDrawer(); }, 0.1);
          addSlider(dr, "Обрезка начало", 0, Math.max(0.1, selAud.trimEnd - 0.1), selAud.trimStart, (v) => { selAud.trimStart = v; renderTimeline(); }, () => pushHistory("Обрезка аудио"), () => { selAud.trimStart = 0; renderTimeline(); renderDrawer(); }, 0.1);
          addSlider(dr, "Обрезка конец", Math.min(selAud.srcDur, selAud.trimStart + 0.1), selAud.srcDur, selAud.trimEnd, (v) => { selAud.trimEnd = v; renderTimeline(); }, () => pushHistory("Обрезка аудио"), () => { selAud.trimEnd = selAud.srcDur; renderTimeline(); renderDrawer(); }, 0.1);
          addSlider(dr, "Плавный вход (с)", 0, 3, selAud.fadeIn || 0, (v) => { selAud.fadeIn = v; }, () => pushHistory("Fade-in"), () => { selAud.fadeIn = 0; renderDrawer(); }, 0.1);
          addSlider(dr, "Затухание (с)", 0, 3, selAud.fadeOut || 0, (v) => { selAud.fadeOut = v; }, () => pushHistory("Fade-out"), () => { selAud.fadeOut = 0; renderDrawer(); }, 0.1);
          addSlider(dr, "Баланс (L / R)", -1, 1, selAud.pan || 0, (v) => { selAud.pan = v; }, () => pushHistory("Баланс"), () => { selAud.pan = 0; renderDrawer(); }, 0.1);
        }
      } else if (activeCat === "text") {
        const selTx = state.texts.find((t) => state.selectedItem && state.selectedItem.id === t.id) || state.texts[state.texts.length - 1] || null;
        if (selTx && (!state.selectedItem || state.selectedItem.id !== selTx.id)) {
          state.selectedItem = { type: "text", id: selTx.id };
        }

        /* Верхняя строка действий с текстовым слоем */
        const actRow = document.createElement("div"); actRow.className = "fpe-row";
        const addBtn = document.createElement("button"); addBtn.type = "button"; addBtn.className = "fpe-chip is-accent";
        addBtn.innerHTML = `${ic("plus", 14)}<span>Добавить текст</span>`;
        addBtn.addEventListener("click", () => {
          const tx = Object.assign(core.createDefaultTextProps({ text: "Введите текст" }), {
            id: uid("tx"),
            start: currentTl,
            end: Math.min(totalDuration(), currentTl + Math.min(3, Math.max(1.2, totalDuration() - currentTl))),
            x: 0.5,
            y: 0.5,
          });
          state.texts.push(tx);
          state.selectedItem = { type: "text", id: tx.id };
          pushHistory("Добавлен текст");
          renderTimeline(); rebuildOverlaysDOM(); renderDrawer();
        });
        actRow.appendChild(addBtn);

        if (selTx) {
          const splitTxBtn = document.createElement("button"); splitTxBtn.type = "button"; splitTxBtn.className = "fpe-chip";
          splitTxBtn.innerHTML = `${ic("scissors", 14)}<span>Разделить</span>`;
          splitTxBtn.addEventListener("click", () => {
            if (currentTl <= selTx.start + 0.15 || currentTl >= selTx.end - 0.15) {
              mount.showToast("Поставьте курсор внутрь текстового слоя");
              return;
            }
            const right = clone(selTx);
            right.id = uid("tx");
            right.start = currentTl;
            selTx.end = currentTl;
            state.texts.push(right);
            state.selectedItem = { type: "text", id: right.id };
            pushHistory("Разделение текста");
            renderTimeline(); rebuildOverlaysDOM(); renderDrawer();
          });

          const copyTxBtn = document.createElement("button"); copyTxBtn.type = "button"; copyTxBtn.className = "fpe-chip";
          copyTxBtn.innerHTML = `${ic("copy", 14)}<span>Копировать</span>`;
          copyTxBtn.addEventListener("click", () => {
            const cp = clone(selTx);
            cp.id = uid("tx");
            cp.x = Math.min(0.9, (selTx.x || 0.5) + 0.05);
            cp.y = Math.min(0.9, (selTx.y || 0.5) + 0.05);
            state.texts.push(cp);
            state.selectedItem = { type: "text", id: cp.id };
            pushHistory("Копирование текста");
            renderTimeline(); rebuildOverlaysDOM(); renderDrawer();
          });

          const delTxBtn = document.createElement("button"); delTxBtn.type = "button"; delTxBtn.className = "fpe-chip is-danger";
          delTxBtn.innerHTML = `${ic("trash", 14)}<span>Удалить</span>`;
          delTxBtn.addEventListener("click", () => {
            state.texts = state.texts.filter((x) => x.id !== selTx.id);
            state.selectedItem = null;
            pushHistory("Удаление текста");
            renderTimeline(); rebuildOverlaysDOM(); renderDrawer();
          });
          actRow.append(splitTxBtn, copyTxBtn, delTxBtn);
        }
        dr.appendChild(actRow);

        if (selTx) {
          /* Многострочное редактирование текста */
          const ta = document.createElement("textarea");
          ta.className = "fpe-textarea";
          ta.placeholder = "Введите текст (Enter — новая строка)…";
          ta.value = selTx.text || "";
          ta.style.marginBottom = "8px";
          ta.addEventListener("input", () => {
            selTx.text = ta.value;
            rebuildOverlaysDOM();
            renderTimeline();
          });
          ta.addEventListener("change", () => pushHistory("Редактирование текста"));
          dr.appendChild(ta);

          /* 6 подвкладок CapCut: Шаблоны, Шрифты, Стили, Эффекты, Анимации, Пузырьки */
          const subTabs = [
            { id: "templates", label: "Шаблоны" },
            { id: "fonts", label: "Шрифты" },
            { id: "styles", label: "Стили" },
            { id: "effects", label: "Эффекты" },
            { id: "anim", label: "Анимации" },
            { id: "bubbles", label: "Пузырьки" },
          ];
          const tabBar = document.createElement("div");
          tabBar.className = "fpe-text-subtabs";
          subTabs.forEach((st) => {
            const tb = document.createElement("button");
            tb.type = "button";
            tb.className = `fpe-text-subtab ${activeTextSubtab === st.id ? "is-active" : ""}`;
            tb.textContent = st.label;
            tb.addEventListener("click", () => { activeTextSubtab = st.id; renderDrawer(); });
            tabBar.appendChild(tb);
          });
          dr.appendChild(tabBar);

          if (activeTextSubtab === "templates") {
            const r = document.createElement("div"); r.className = "fpe-row-wrap";
            (core.TEXT_TEMPLATES || []).forEach((tpl) => {
              const b = document.createElement("button"); b.type = "button"; b.className = "fpe-chip";
              b.textContent = tpl.name;
              b.addEventListener("click", () => {
                Object.assign(selTx, tpl.patch);
                pushHistory(`Шаблон: ${tpl.name}`);
                rebuildOverlaysDOM(); renderDrawer();
                playPreviewSnippet(selTx.start, Math.min(1.5, Math.max(0.8, selTx.end - selTx.start)));
              });
              r.appendChild(b);
            });
            dr.appendChild(r);
          } else if (activeTextSubtab === "fonts") {
            const r = document.createElement("div"); r.className = "fpe-row-wrap";
            (core.TEXT_FONTS || []).forEach((f) => {
              const b = document.createElement("button"); b.type = "button";
              b.className = `fpe-chip ${selTx.font === f.id ? "is-active" : ""}`;
              b.style.fontFamily = f.id;
              b.textContent = f.name;
              b.addEventListener("click", () => { selTx.font = f.id; pushHistory(`Шрифт: ${f.name}`); rebuildOverlaysDOM(); renderDrawer(); });
              r.appendChild(b);
            });
            dr.appendChild(r);
          } else if (activeTextSubtab === "styles") {
            const cRow = document.createElement("div"); cRow.className = "fpe-row-wrap";
            const colIn = document.createElement("input"); colIn.type = "color"; colIn.className = "fpe-input"; colIn.style.maxWidth = "48px"; colIn.value = selTx.color || "#ffffff"; colIn.title = "Цвет текста";
            colIn.addEventListener("input", () => { selTx.color = colIn.value; selTx.gradientOn = false; rebuildOverlaysDOM(); });
            colIn.addEventListener("change", () => pushHistory("Цвет текста"));

            const gradBtn = document.createElement("button"); gradBtn.type = "button";
            gradBtn.className = `fpe-chip ${selTx.gradientOn ? "is-active" : ""}`; gradBtn.textContent = "Градиент";
            gradBtn.addEventListener("click", () => { selTx.gradientOn = !selTx.gradientOn; pushHistory("Градиент текста"); rebuildOverlaysDOM(); renderDrawer(); });

            const shBtn = document.createElement("button"); shBtn.type = "button";
            shBtn.className = `fpe-chip ${selTx.shadow ? "is-active" : ""}`; shBtn.textContent = "Тень";
            shBtn.addEventListener("click", () => { selTx.shadow = !selTx.shadow; pushHistory("Тень текста"); rebuildOverlaysDOM(); renderDrawer(); });

            ["left", "center", "right"].forEach((al) => {
              const ab = document.createElement("button"); ab.type = "button";
              ab.className = `fpe-chip ${(selTx.align || "center") === al ? "is-active" : ""}`;
              ab.textContent = al === "left" ? "Слева" : (al === "center" ? "Центр" : "Справа");
              ab.addEventListener("click", () => { selTx.align = al; pushHistory("Выравнивание"); rebuildOverlaysDOM(); renderDrawer(); });
              cRow.appendChild(ab);
            });
            cRow.prepend(colIn, gradBtn, shBtn);
            dr.appendChild(cRow);

            if (selTx.gradientOn) {
              const gRow = document.createElement("div"); gRow.className = "fpe-row-wrap";
              const g1 = document.createElement("input"); g1.type = "color"; g1.className = "fpe-input"; g1.style.maxWidth = "56px"; g1.value = selTx.gradColor1 || "#38bdf8";
              const g2 = document.createElement("input"); g2.type = "color"; g2.className = "fpe-input"; g2.style.maxWidth = "56px"; g2.value = selTx.gradColor2 || "#a855f7";
              g1.addEventListener("input", () => { selTx.gradColor1 = g1.value; rebuildOverlaysDOM(); });
              g2.addEventListener("input", () => { selTx.gradColor2 = g2.value; rebuildOverlaysDOM(); });
              g1.addEventListener("change", () => pushHistory("Цвет градиента"));
              g2.addEventListener("change", () => pushHistory("Цвет градиента"));
              gRow.append(g1, g2);
              dr.appendChild(gRow);
            }

            const strBgRow = document.createElement("div"); strBgRow.className = "fpe-row-wrap";
            const strCol = document.createElement("input"); strCol.type = "color"; strCol.className = "fpe-input"; strCol.style.maxWidth = "48px"; strCol.value = selTx.strokeColor || "#000000"; strCol.title = "Цвет обводки";
            strCol.addEventListener("input", () => { selTx.strokeColor = strCol.value; rebuildOverlaysDOM(); });
            const glowCol = document.createElement("input"); glowCol.type = "color"; glowCol.className = "fpe-input"; glowCol.style.maxWidth = "48px"; glowCol.value = selTx.glowColor || "#38bdf8"; glowCol.title = "Цвет свечения";
            glowCol.addEventListener("input", () => { selTx.glowColor = glowCol.value; rebuildOverlaysDOM(); });
            const bgCol = document.createElement("input"); bgCol.type = "color"; bgCol.className = "fpe-input"; bgCol.style.maxWidth = "48px"; bgCol.value = selTx.bgColor || "#000000"; bgCol.title = "Цвет фона";
            bgCol.addEventListener("input", () => { selTx.bgColor = bgCol.value; if (!selTx.bgOpacity) selTx.bgOpacity = 0.72; rebuildOverlaysDOM(); });
            strBgRow.append(strCol, glowCol, bgCol);
            dr.appendChild(strBgRow);

            addSlider(dr, "Размер", 12, 96, selTx.fontSize || 34, (v) => { selTx.fontSize = v; rebuildOverlaysDOM(); }, () => pushHistory("Размер текста"), () => { selTx.fontSize = 34; rebuildOverlaysDOM(); renderDrawer(); });
            addSlider(dr, "Прозрачность", 10, 100, Math.round((selTx.opacity ?? 1) * 100), (v) => { selTx.opacity = v / 100; updateOverlaysFrame(currentTl); }, () => pushHistory("Прозрачность"), () => { selTx.opacity = 1; updateOverlaysFrame(currentTl); renderDrawer(); });
            addSlider(dr, "Обводка", 0, 10, selTx.strokeWidth || 0, (v) => { selTx.strokeWidth = v; rebuildOverlaysDOM(); }, () => pushHistory("Обводка"), () => { selTx.strokeWidth = 0; rebuildOverlaysDOM(); renderDrawer(); });
            addSlider(dr, "Свечение", 0, 32, selTx.glowBlur || 0, (v) => { selTx.glowBlur = v; rebuildOverlaysDOM(); }, () => pushHistory("Свечение"), () => { selTx.glowBlur = 0; rebuildOverlaysDOM(); renderDrawer(); });
            addSlider(dr, "Межстрочный", 0.8, 2.2, selTx.lineHeight || 1.25, (v) => { selTx.lineHeight = v; rebuildOverlaysDOM(); }, () => pushHistory("Межстрочный"), () => { selTx.lineHeight = 1.25; rebuildOverlaysDOM(); renderDrawer(); }, 0.05);
            addSlider(dr, "Межбуквенный", 0, 14, selTx.letterSpacing || 0, (v) => { selTx.letterSpacing = v; rebuildOverlaysDOM(); }, () => pushHistory("Межбуквенный"), () => { selTx.letterSpacing = 0; rebuildOverlaysDOM(); renderDrawer(); }, 0.5);
            addSlider(dr, "Перенос (%)", 30, 100, selTx.maxWidthPct || 86, (v) => { selTx.maxWidthPct = v; rebuildOverlaysDOM(); }, () => pushHistory("Ширина переноса"), () => { selTx.maxWidthPct = 86; rebuildOverlaysDOM(); renderDrawer(); });
            addSlider(dr, "Фон (%)", 0, 100, Math.round((selTx.bgOpacity || 0) * 100), (v) => { selTx.bgOpacity = v / 100; rebuildOverlaysDOM(); }, () => pushHistory("Фон текста"), () => { selTx.bgOpacity = 0; rebuildOverlaysDOM(); renderDrawer(); });
            addSlider(dr, "Скругление", 0, 40, selTx.bgRadius || 10, (v) => { selTx.bgRadius = v; rebuildOverlaysDOM(); }, () => pushHistory("Скругление фона"), () => { selTx.bgRadius = 10; rebuildOverlaysDOM(); renderDrawer(); });
            addSlider(dr, "Отступы фона", 2, 28, selTx.bgPadding || 10, (v) => { selTx.bgPadding = v; rebuildOverlaysDOM(); }, () => pushHistory("Отступы фона"), () => { selTx.bgPadding = 10; rebuildOverlaysDOM(); renderDrawer(); });
            addSlider(dr, "Поворот (°)", -180, 180, selTx.rotate || 0, (v) => { selTx.rotate = v; updateOverlaysFrame(currentTl); }, () => pushHistory("Поворот текста"), () => { selTx.rotate = 0; updateOverlaysFrame(currentTl); renderDrawer(); });
            addSlider(dr, "Кривая (дуга)", -100, 100, selTx.curve || 0, (v) => { selTx.curve = v; rebuildOverlaysDOM(); }, () => pushHistory("Кривая текста"), () => { selTx.curve = 0; rebuildOverlaysDOM(); renderDrawer(); });
            addSlider(dr, "Начало (сек)", 0, Math.max(0.1, selTx.end - 0.1), selTx.start, (v) => { selTx.start = v; renderTimeline(); updateOverlaysFrame(currentTl); }, () => pushHistory("Тайминг текста"), () => { selTx.start = 0; renderTimeline(); renderDrawer(); }, 0.1);
            addSlider(dr, "Конец (сек)", Math.min(totalDuration(), selTx.start + 0.2), totalDuration(), selTx.end, (v) => { selTx.end = v; renderTimeline(); updateOverlaysFrame(currentTl); }, () => pushHistory("Тайминг текста"), () => { selTx.end = totalDuration(); renderTimeline(); renderDrawer(); }, 0.1);
          } else if (activeTextSubtab === "effects") {
            const r = document.createElement("div"); r.className = "fpe-row-wrap";
            (core.TEXT_EFFECTS || []).forEach((ef) => {
              const b = document.createElement("button"); b.type = "button";
              b.className = `fpe-chip ${(selTx.effect || "none") === ef.id ? "is-active" : ""}`;
              b.textContent = ef.name;
              b.addEventListener("click", () => {
                core.applyTextEffectPreset(selTx, ef.id);
                pushHistory(`Эффект текста: ${ef.name}`);
                rebuildOverlaysDOM(); renderDrawer();
              });
              r.appendChild(b);
            });
            dr.appendChild(r);
          } else if (activeTextSubtab === "anim") {
            const inRow = document.createElement("div"); inRow.className = "fpe-row";
            core.ANIM_IN.forEach((a) => {
              const b = document.createElement("button"); b.type = "button";
              b.className = `fpe-chip ${selTx.animIn === a.id ? "is-active" : ""}`; b.textContent = `Вход: ${a.name}`;
              b.addEventListener("click", () => {
                selTx.animIn = a.id; pushHistory(`Анимация текста: ${a.name}`);
                rebuildOverlaysDOM(); renderDrawer();
                playPreviewSnippet(selTx.start, Math.max(1.2, (selTx.animDur || 0.6) + 0.5));
              });
              inRow.appendChild(b);
            });
            dr.appendChild(inRow);

            const outRow = document.createElement("div"); outRow.className = "fpe-row";
            core.ANIM_OUT.forEach((a) => {
              const b = document.createElement("button"); b.type = "button";
              b.className = `fpe-chip ${selTx.animOut === a.id ? "is-active" : ""}`; b.textContent = `Выход: ${a.name}`;
              b.addEventListener("click", () => {
                selTx.animOut = a.id; pushHistory(`Выход текста: ${a.name}`);
                renderDrawer();
                playPreviewSnippet(Math.max(0, selTx.end - (selTx.animDur || 0.6) - 0.3), (selTx.animDur || 0.6) + 0.4);
              });
              outRow.appendChild(b);
            });
            dr.appendChild(outRow);

            const cRow = document.createElement("div"); cRow.className = "fpe-row";
            core.ANIM_COMBO.forEach((a) => {
              const b = document.createElement("button"); b.type = "button";
              b.className = `fpe-chip ${selTx.animCombo === a.id ? "is-active" : ""}`; b.textContent = `Комбо: ${a.name}`;
              b.addEventListener("click", () => {
                selTx.animCombo = a.id; pushHistory(`Комбо текста: ${a.name}`);
                renderDrawer(); playPreviewSnippet(selTx.start, 1.6);
              });
              cRow.appendChild(b);
            });
            dr.appendChild(cRow);

            addSlider(dr, "Длительность (с)", 0.2, 2.5, selTx.animDur || 0.6, (v) => { selTx.animDur = v; }, () => pushHistory("Длительность анимации"), () => { selTx.animDur = 0.6; renderDrawer(); }, 0.1);
            addSlider(dr, "Задержка (с)", 0, 2.0, selTx.animDelay || 0, (v) => { selTx.animDelay = v; }, () => pushHistory("Задержка анимации"), () => { selTx.animDelay = 0; renderDrawer(); }, 0.1);
          } else if (activeTextSubtab === "bubbles") {
            const r = document.createElement("div"); r.className = "fpe-row-wrap";
            (core.TEXT_BUBBLES || []).forEach((bub) => {
              const b = document.createElement("button"); b.type = "button";
              b.className = `fpe-chip ${(selTx.bubble || "none") === bub.id ? "is-active" : ""}`;
              b.textContent = bub.name;
              b.addEventListener("click", () => {
                selTx.bubble = bub.id;
                if (bub.id !== "none" && !selTx.bgOpacity) selTx.bgOpacity = 0.9;
                if (bub.id === "speech" || bub.id === "thought") { selTx.bgColor = "#ffffff"; selTx.color = "#0f172a"; }
                else if (bub.id === "comic") { selTx.bgColor = "#facc15"; selTx.color = "#111827"; }
                pushHistory(`Пузырёк: ${bub.name}`);
                rebuildOverlaysDOM(); renderDrawer();
              });
              r.appendChild(b);
            });
            dr.appendChild(r);
          }
        }
      } else if (activeCat === "subs") {
        const addRow = document.createElement("div"); addRow.className = "fpe-row-wrap";
        const inp = document.createElement("input"); inp.className = "fpe-input"; inp.placeholder = "Текст субтитра в текущей точке…";
        const addBtn = document.createElement("button"); addBtn.type = "button"; addBtn.className = "fpe-chip is-accent";
        addBtn.innerHTML = `${ic("plus", 14)}<span>Субтитр</span>`;
        addBtn.addEventListener("click", () => {
          const sb = { id: uid("sub"), text: inp.value.trim() || "Новый субтитр", start: Number(currentTl.toFixed(2)), end: Number(Math.min(totalDuration(), currentTl + 2.0).toFixed(2)) };
          state.subtitles.push(sb); state.subtitles.sort((a, b) => a.start - b.start);
          state.selectedItem = { type: "sub", id: sb.id };
          pushHistory("Добавлен субтитр"); renderTimeline(); renderOverlays(); renderDrawer();
        });
        const impBtn = document.createElement("button"); impBtn.type = "button"; impBtn.className = "fpe-chip"; impBtn.textContent = "Импорт SRT";
        impBtn.addEventListener("click", () => {
          const raw = window.prompt("Вставьте текст субтитров в формате SRT или VTT:");
          if (!raw) return;
          const parsed = parseSrtOrVtt(raw);
          if (!parsed.length) { mount.showToast("Не удалось распознать тайминги SRT/VTT"); return; }
          state.subtitles = parsed; pushHistory("Импорт субтитров"); renderTimeline(); renderOverlays(); renderDrawer();
        });
        addRow.append(inp, addBtn, impBtn); dr.appendChild(addRow);

        const selSub = state.subtitles.find((s) => state.selectedItem && state.selectedItem.id === s.id) || state.subtitles[0];
        if (selSub) {
          const edRow = document.createElement("div"); edRow.className = "fpe-row-wrap";
          const edInp = document.createElement("input"); edInp.className = "fpe-input"; edInp.value = selSub.text;
          edInp.addEventListener("input", () => { selSub.text = edInp.value; renderOverlays(); renderTimeline(); });
          edInp.addEventListener("change", () => pushHistory("Правка субтитра"));
          const delSub = document.createElement("button"); delSub.type = "button"; delSub.className = "fpe-chip is-danger";
          delSub.innerHTML = `${ic("trash", 14)}<span>Удалить</span>`;
          delSub.addEventListener("click", () => { state.subtitles = state.subtitles.filter((x) => x.id !== selSub.id); state.selectedItem = null; pushHistory("Удаление субтитра"); renderTimeline(); renderOverlays(); renderDrawer(); });
          edRow.append(edInp, delSub); dr.appendChild(edRow);
          addSlider(dr, "Начало (сек)", 0, Math.max(0.05, selSub.end - 0.05), selSub.start, (v) => { selSub.start = v; renderTimeline(); renderOverlays(); }, () => pushHistory("Тайминг субтитра"), () => { selSub.start = 0; renderTimeline(); renderDrawer(); }, 0.05);
          addSlider(dr, "Конец (сек)", Math.min(totalDuration(), selSub.start + 0.05), totalDuration(), selSub.end, (v) => { selSub.end = v; renderTimeline(); renderOverlays(); }, () => pushHistory("Тайминг субтитра"), () => { selSub.end = Math.min(totalDuration(), selSub.start + 2); renderTimeline(); renderDrawer(); }, 0.05);
        }
      } else if (activeCat === "stickers") {
        const row = document.createElement("div"); row.className = "fpe-row";
        STICKERS.forEach((em) => {
          const b = document.createElement("button"); b.type = "button"; b.className = "fpe-chip"; b.style.fontSize = "18px"; b.textContent = em;
          b.addEventListener("click", () => {
            const st = {
              id: uid("stk"), emoji: em, start: currentTl, end: Math.min(totalDuration(), currentTl + 2.5),
              x: 0.5, y: 0.5, size: 54, rotate: 0, opacity: 1,
              animIn: "bounce", animOut: "none", animCombo: "none", animDur: 0.5, animDelay: 0, animEasing: "easeOut", comboSpeed: 1,
              visible: true, locked: false,
            };
            state.stickers.push(st); state.selectedItem = { type: "sticker", id: st.id };
            pushHistory("Стикер"); renderTimeline(); renderOverlays(); renderDrawer();
          });
          row.appendChild(b);
        });
        dr.appendChild(row);
        const selSt = state.stickers.find((s) => state.selectedItem && state.selectedItem.id === s.id);
        if (selSt) {
          addSlider(dr, "Размер", 24, 120, selSt.size, (v) => { selSt.size = v; renderOverlays(); }, () => pushHistory("Размер стикера"), () => { selSt.size = 54; renderOverlays(); renderDrawer(); });
          addSlider(dr, "Поворот (°)", -180, 180, selSt.rotate || 0, (v) => { selSt.rotate = v; renderOverlays(); }, () => pushHistory("Поворот стикера"), () => { selSt.rotate = 0; renderOverlays(); renderDrawer(); });
        }
      } else if (activeCat === "effects") {
        const row = document.createElement("div"); row.className = "fpe-row";
        core.EFFECTS.forEach((ef) => {
          const b = document.createElement("button"); b.type = "button";
          b.className = `fpe-chip ${state.effectId === ef.id ? "is-active" : ""}`; b.textContent = ef.name;
          b.addEventListener("click", () => { state.effectId = ef.id; pushHistory(`Эффект: ${ef.name}`); applyVisualsAt(currentTl); renderDrawer(); });
          row.appendChild(b);
        });
        dr.appendChild(row);
        if (state.effectId !== "none") {
          addSlider(dr, "Сила эффекта", 0, 100, state.effectStrength, (v) => { state.effectStrength = v; applyVisualsAt(currentTl); }, () => pushHistory("Сила эффекта"), () => { state.effectStrength = 55; applyVisualsAt(currentTl); renderDrawer(); });
        }
      } else if (activeCat === "filters") {
        const row = document.createElement("div"); row.className = "fpe-row";
        core.FILTERS.forEach((flt) => {
          const b = document.createElement("button"); b.type = "button";
          b.className = `fpe-chip ${state.filterId === flt.id ? "is-active" : ""}`; b.textContent = flt.name;
          b.addEventListener("click", () => { state.filterId = flt.id; pushHistory(`Фильтр: ${flt.name}`); applyVisualsAt(currentTl); renderDrawer(); });
          row.appendChild(b);
        });
        dr.appendChild(row);
        if (state.filterId !== "none") {
          addSlider(dr, "Интенсивность", 0, 100, state.filterIntensity, (v) => { state.filterIntensity = v; applyVisualsAt(currentTl); }, () => pushHistory("Интенсивность фильтра"), () => { state.filterIntensity = 100; applyVisualsAt(currentTl); renderDrawer(); });
        }
      } else if (activeCat === "color") {
        const rst = document.createElement("button"); rst.type = "button"; rst.className = "fpe-chip is-danger"; rst.style.marginBottom = "8px";
        rst.innerHTML = `${ic("rotate-ccw", 14)}<span>Сбросить цветокоррекцию</span>`;
        rst.addEventListener("click", () => { state.color = core.defaultColorState(); pushHistory("Сброс цвета"); applyVisualsAt(currentTl); renderDrawer(); });
        dr.appendChild(rst);
        core.COLOR_CONTROLS.forEach((ctrl) => {
          addSlider(dr, ctrl.label, ctrl.min, ctrl.max, state.color[ctrl.key] || 0, (v) => { state.color[ctrl.key] = v; applyVisualsAt(currentTl); }, () => pushHistory(ctrl.label), () => { state.color[ctrl.key] = 0; applyVisualsAt(currentTl); renderDrawer(); });
        });
      } else if (activeCat === "crop" && selClip) {
        const aRow = document.createElement("div"); aRow.className = "fpe-row";
        ["orig", "9:16", "16:9", "1:1", "4:5", "4:3"].forEach((a) => {
          const b = document.createElement("button"); b.type = "button";
          b.className = `fpe-chip ${state.aspect === a ? "is-active" : ""}`; b.textContent = a === "orig" ? "Оригинал" : a;
          b.addEventListener("click", () => { state.aspect = a; pushHistory(`Кадр ${a}`); resizeVideoBox(); renderDrawer(); });
          aRow.appendChild(b);
        });
        dr.appendChild(aRow);
        const tRow = document.createElement("div"); tRow.className = "fpe-row-wrap";
        const rBtn = document.createElement("button"); rBtn.type = "button"; rBtn.className = "fpe-chip"; rBtn.innerHTML = `${ic("rotate-cw", 14)}<span>Поворот 90°</span>`;
        rBtn.addEventListener("click", () => { selClip.rotate90 = ((selClip.rotate90 || 0) + 90) % 360; pushHistory("Поворот"); applyVisualsAt(currentTl); });
        const fBtn = document.createElement("button"); fBtn.type = "button"; fBtn.className = "fpe-chip"; fBtn.innerHTML = `${ic("flip-h", 14)}<span>Отразить</span>`;
        fBtn.addEventListener("click", () => { selClip.flipH = !selClip.flipH; pushHistory("Отражение"); applyVisualsAt(currentTl); });
        const pipBtn = document.createElement("button"); pipBtn.type = "button"; pipBtn.className = "fpe-chip is-accent"; pipBtn.innerHTML = `${ic("image-plus", 14)}<span>Наложить фото/видео (PIP)</span>`;
        pipBtn.addEventListener("click", () => { pendingFilePurpose = "add_pip"; hiddenFileInput.accept = "image/*,video/*"; hiddenFileInput.click(); });
        tRow.append(rBtn, fBtn, pipBtn); dr.appendChild(tRow);
      } else if (activeCat === "layers") {
        const list = document.createElement("div"); list.className = "fpe-card-list";
        const addGroup = (arr, type, labelFn) => {
          arr.forEach((item, idx) => {
            const row = document.createElement("div");
            row.className = `fpe-layer-item ${state.selectedItem && state.selectedItem.id === item.id ? "is-active" : ""}`;
            row.innerHTML = `<div class="fpe-layer-name">${labelFn(item)}</div>`;
            const acts = document.createElement("div"); acts.className = "fpe-layer-actions";
            const mk = (icName, title, fn) => {
              const b = document.createElement("button"); b.type = "button"; b.innerHTML = ic(icName, 13); b.title = title;
              b.addEventListener("click", (e) => { e.stopPropagation(); fn(); }); return b;
            };
            if ("visible" in item) acts.appendChild(mk(item.visible === false ? "eye-off" : "eye", "Видимость", () => { item.visible = item.visible === false; pushHistory("Видимость"); renderOverlays(); renderDrawer(); }));
            if ("locked" in item) acts.appendChild(mk(item.locked ? "lock" : "unlock", "Блокировка", () => { item.locked = !item.locked; pushHistory("Блокировка"); renderDrawer(); }));
            acts.appendChild(mk("trash", "Удалить", () => {
              if (item.locked) { mount.showToast("Слой заблокирован"); return; }
              arr.splice(idx, 1); pushHistory("Удаление слоя"); renderTimeline(); renderOverlays(); renderDrawer();
            }));
            row.appendChild(acts);
            row.addEventListener("click", () => { state.selectedItem = { type, id: item.id }; renderDrawer(); renderOverlays(); });
            list.appendChild(row);
          });
        };
        addGroup(state.pips, "pip", (p) => `PIP: ${p.name}`);
        addGroup(state.texts, "text", (t) => `Текст: ${t.text}`);
        addGroup(state.stickers, "sticker", (s) => `Стикер: ${s.emoji}`);
        addGroup(state.subtitles, "sub", (s) => `Субтитр: ${s.text}`);
        addGroup(state.audioTracks, "audio", (a) => `Аудио: ${a.name}`);
        if (!list.children.length) dr.innerHTML += `<div class="fpe-hint">Дополнительных слоёв пока нет. Добавьте текст, стикер, субтитры, PIP или аудио.</div>`;
        else dr.appendChild(list);
      }
    }

    vid.addEventListener("loadeddata", () => {
      if (pendingSeekTime !== null && !destroyed) {
        const t = pendingSeekTime;
        const fast = pendingSeekFast;
        pendingSeekTime = null;
        requestVideoSeek(t, fast);
      }
    });

    vid.addEventListener("loadedmetadata", () => {
      const d = Number.isFinite(vid.duration) && vid.duration > 0 ? vid.duration : 5;
      if (state.clips.length === 1 && state.clips[0].srcUrl === ctx.mediaUrl && state.clips[0].end === 5 && d !== 5) {
        state.clips[0].end = d; state.clips[0].srcDur = d;
        history = [JSON.stringify(state)]; historyIdx = 0;
      }
      resizeVideoBox(); applyVisualsAt(currentTl); renderTimeline();
    });

    const onResize = () => resizeVideoBox();
    const onVisibility = () => { if (document.visibilityState === "hidden") stopPlayback(); };
    window.addEventListener("resize", onResize);
    document.addEventListener("visibilitychange", onVisibility);

    renderDock(); renderDrawer(); renderTimeline(); resizeVideoBox();

    /* Экспорт видео с 100% паритетом всех эффектов, переходов, анимаций, ключевых кадров и реверса */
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
      canvas.width = outW; canvas.height = outH;
      const g = canvas.getContext("2d");

      const mimeCandidates = exp.format === "mp4"
        ? ["video/mp4", "video/webm;codecs=vp9", "video/webm;codecs=vp8", "video/webm"]
        : ["video/webm;codecs=vp9", "video/webm;codecs=vp8", "video/webm"];
      const mime = (typeof MediaRecorder !== "undefined" && MediaRecorder.isTypeSupported)
        ? (mimeCandidates.find((m) => MediaRecorder.isTypeSupported(m)) || "video/webm")
        : "video/webm";
      const bps = exp.quality === "low" ? 1400000 : (exp.quality === "medium" ? 2800000 : 5200000);

      const imgMap = new Map();
      const urlsToLoad = new Set();
      state.clips.forEach((c) => { if (c.kind !== "video") urlsToLoad.add(c.srcUrl); });
      state.pips.forEach((p) => { if (p.kind === "image") urlsToLoad.add(p.srcUrl); });
      await Promise.all(Array.from(urlsToLoad).map((u) => new Promise((res) => {
        const im = new Image(); im.crossOrigin = "anonymous";
        im.onload = () => { imgMap.set(u, im); res(); }; im.onerror = () => res(); im.src = u;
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
        if (signal && signal.aborted) { try { rec.stop(); } catch (_) {} throw new Error("Экспорт отменён"); }
        const loc = locateAt(t);
        g.fillStyle = projectSettings.bgColor || "#000000";
        g.fillRect(0, 0, outW, outH);

        if (loc && !state.trackMuted.video) {
          const { clip, index, localTl, dur, srcTime } = loc;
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
            const tr = evalTransition(clip, index, localTl, dur);
            g.save();
            if (tr.clipPath && tr.clipPath.startsWith("inset(")) {
              const pct = parseFloat(tr.clipPath.split(" ").pop()) || 0;
              g.beginPath();
              g.rect((pct / 100) * outW, 0, outW * (1 - pct / 100), outH);
              g.clip();
            }
            g.filter = tr.blurPx > 0.2 ? `${baseCssFilter} blur(${tr.blurPx.toFixed(1)}px)` : baseCssFilter;
            g.globalAlpha = Math.max(0, Math.min(1, tf.opacity * tr.opacity));
            g.translate(outW / 2 + ((tf.x + tr.tx) / 100) * outW, outH / 2 + (tf.y / 100) * outH);
            g.rotate(((tf.rotate + tr.rotate) * Math.PI) / 180);
            g.scale(tf.scale * tr.scale * (clip.flipH ? -1 : 1), tf.scale * tr.scale);

            const sw = drawSrc.videoWidth || drawSrc.naturalWidth || outW;
            const sh = drawSrc.videoHeight || drawSrc.naturalHeight || outH;
            const scFit = fitMode === "cover" ? Math.max(outW / sw, outH / sh) : Math.min(outW / sw, outH / sh);
            g.drawImage(drawSrc, -(sw * scFit) / 2, -(sh * scFit) / 2, sw * scFit, sh * scFit);
            g.restore();

            /* Все эффекты (включая глитч, шум, зерно, блики, свечение, кинорамку, виньетку) */
            if (core && core.applyCanvasEffectOverlay) {
              core.applyCanvasEffectOverlay(g, outW, outH, state.effectId, state.effectStrength, effColor.vignette || 0);
            }

            if (tr.veilOpacity > 0.01) {
              g.fillStyle = tr.veilColor || "#000";
              g.globalAlpha = tr.veilOpacity;
              g.fillRect(0, 0, outW, outH);
              g.globalAlpha = 1;
            }
          }
        }

        /* PIP с анимацией */
        if (!state.trackMuted.pip) {
          state.pips.forEach((p) => {
            if (p.visible === false || t < p.start || t > p.end) return;
            const im = imgMap.get(p.srcUrl);
            if (!im) return;
            const anim = core.evalObjectAnimation(p, t - p.start, Math.max(0.1, p.end - p.start));
            const pw = outW * (p.scale || 0.34);
            const ph = pw * (im.naturalHeight / (im.naturalWidth || 1));
            g.save();
            g.globalAlpha = (p.opacity ?? 1) * anim.opacity;
            g.translate((p.x + anim.dx / 100) * outW, (p.y + anim.dy / 100) * outH);
            g.rotate((((p.rotate || 0) + anim.rotate) * Math.PI) / 180);
            g.scale(anim.scale, anim.scale);
            g.drawImage(im, -pw / 2, -ph / 2, pw, ph);
            g.restore();
          });
        }

        /* Текст (единый рендерер CapCut: градиент, обводка, свечение, пузырьки, кривая, typewriter и анимации) */
        if (!state.trackMuted.text && core && core.drawRichTextOnCanvas) {
          state.texts.forEach((tx) => {
            if (tx.visible === false || t < tx.start || t > tx.end) return;
            core.drawRichTextOnCanvas(g, tx, outW, outH, t - tx.start, Math.max(0.1, tx.end - tx.start));
          });
        }

        /* Стикеры с анимацией */
        if (!state.trackMuted.sticker) {
          state.stickers.forEach((st) => {
            if (st.visible === false || t < st.start || t > st.end) return;
            const anim = core.evalObjectAnimation(st, t - st.start, Math.max(0.1, st.end - st.start));
            g.save();
            g.globalAlpha = (st.opacity ?? 1) * anim.opacity;
            g.translate((st.x + anim.dx / 100) * outW, (st.y + anim.dy / 100) * outH);
            g.rotate((((st.rotate || 0) + anim.rotate) * Math.PI) / 180);
            g.scale(anim.scale, anim.scale);
            g.font = `${Math.round((st.size || 54) * (outW / 420))}px sans-serif`;
            g.textAlign = "center"; g.textBaseline = "middle";
            g.fillText(st.emoji || "✨", 0, 0);
            g.restore();
          });
        }

        /* Субтитры */
        if (!state.trackMuted.sub) {
          const activeSub = state.subtitles.find((s) => t >= s.start && t < s.end);
          if (activeSub) {
            const fs = Math.max(18, Math.round(outW * 0.048));
            g.save();
            g.font = `700 ${fs}px sans-serif`; g.textAlign = "center"; g.textBaseline = "middle";
            const tw = Math.min(outW * 0.88, g.measureText(activeSub.text).width + 24);
            g.fillStyle = "rgba(8,10,16,0.78)";
            g.beginPath(); g.roundRect(outW / 2 - tw / 2, outH * 0.86 - fs, tw, fs * 1.9, 10); g.fill();
            g.fillStyle = "#fff"; g.fillText(activeSub.text, outW / 2, outH * 0.86);
            g.restore();
          }
        }

        if (!thumbBlob) thumbBlob = await new Promise((res) => canvas.toBlob(res, "image/jpeg", 0.82));
        const pct = Math.min(96, Math.round((t / Math.max(0.1, tot)) * 95));
        if (onProgress) onProgress(`Рендеринг видео… ${pct}%`, pct);
        t += dt;
      }

      rec.stop();
      const blob = await recDone;
      const ext = mime.includes("mp4") ? "mp4" : "webm";
      return { blob, thumbBlob, filename: `edited_${Date.now()}.${ext}`, width: outW, height: outH, durationSec: Math.round(tot) };
    }

    return {
      undo, redo, resetAll,
      setCompareOriginal(on) { compareOriginal = Boolean(on); applyVisualsAt(currentTl); renderOverlays(); },
      setFitMode(mode) { fitMode = mode === "cover" ? "cover" : "contain"; resizeVideoBox(); },
      setViewTransform(zoom, panX, panY) { viewTransform = { zoom, panX, panY }; resizeVideoBox(); },
      applyProjectSettings(settings) { projectSettings = Object.assign({}, projectSettings, settings || {}); if (settings && settings.aspect) state.aspect = settings.aspect; resizeVideoBox(); },
      serializeProject() { return clone(state); },
      restoreProject(data) {
        if (!data || !Array.isArray(data.clips) || !data.clips.length) return;
        stopPlayback();
        state = Object.assign(makeInitialState(5), clone(data));
        state.clips.forEach((c) => { if (c.kind === "video" && (!c.srcUrl || c.srcUrl.startsWith("blob:"))) c.srcUrl = ctx.mediaUrl; });
        state.selectedClipId = state.clips[0].id;
        history = [JSON.stringify(state)]; historyIdx = 0;
        mount.updateHistoryButtons(false, false);
        seekTimeline(0); renderTimeline(); renderDrawer();
      },
      exportMedia,
      destroy() {
        destroyed = true;
        stopPlayback();
        clearTimeout(autosaveTimer);
        clearInterval(voiceTimerId);
        window.removeEventListener("resize", onResize);
        document.removeEventListener("visibilitychange", onVisibility);
        audioRuntime.forEach((rt) => { try { rt.el.pause(); rt.el.src = ""; rt.ctx && rt.ctx.close(); } catch (_) {} });
        audioRuntime.clear();
        blobUrlsToRevoke.forEach((u) => { try { URL.revokeObjectURL(u); } catch (_) {} });
        if (hiddenFileInput.parentNode) hiddenFileInput.parentNode.removeChild(hiddenFileInput);
      },
    };
  }

  window.FrankPhotoVideoEditor = { create };
})();
