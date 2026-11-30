/* FrankPhoto Pro Studio — полноценный модульный видеоредактор уровня CapCut (v65)
 * Монтажная шкала с клипами, обрезка, разделение (Split), удаление, перестановка, скорость,
 * переходы, громкость + музыка, текст/субтитры, стикеры, фильтры/цвет, эффекты, аспект и экспорт.
 */
(function () {
  "use strict";

  const VID_FILTERS = [
    { id: "none", name: "Оригинал", css: "" },
    { id: "cinema", name: "Кино", css: "contrast(1.18) saturate(1.14) sepia(0.08)" },
    { id: "vintage", name: "Винтаж", css: "sepia(0.35) contrast(0.95) brightness(1.04)" },
    { id: "bw", name: "Ч/Б", css: "grayscale(1) contrast(1.22)" },
    { id: "warm", name: "Тёплый", css: "sepia(0.22) saturate(1.25)" },
    { id: "cold", name: "Холодный", css: "hue-rotate(190deg) saturate(0.85) contrast(1.08)" },
    { id: "neon", name: "Неон", css: "contrast(1.3) saturate(1.55)" },
  ];

  const TRANSITIONS = [
    { id: "none", name: "Нет" },
    { id: "fade", name: "Затемнение" },
    { id: "dissolve", name: "Растворение" },
    { id: "slide", name: "Сдвиг" },
    { id: "zoom", name: "Масштаб" },
  ];

  const ASPECTS = [
    { id: "orig", name: "Оригинал" },
    { id: "9:16", name: "9:16" },
    { id: "16:9", name: "16:9" },
    { id: "1:1", name: "1:1" },
    { id: "4:5", name: "4:5" },
  ];

  const VID_CATS = [
    { id: "edit", ic: "✂", label: "Монтаж" },
    { id: "speed", ic: "⚡", label: "Скорость" },
    { id: "audio", ic: "♪", label: "Аудио" },
    { id: "text", ic: "T", label: "Текст" },
    { id: "stickers", ic: "☺", label: "Стикеры" },
    { id: "color", ic: "🎞", label: "Цвет" },
    { id: "effects", ic: "✦", label: "Эффекты" },
    { id: "aspect", ic: "▭", label: "Формат" },
  ];

  function fmtSec(s) {
    const t = Math.max(0, Number(s) || 0);
    const m = Math.floor(t / 60);
    const r = (t % 60).toFixed(1).padStart(4, "0");
    return `${m}:${r}`;
  }

  function create(ctx, mount) {
    const draftKey = `fp_video_draft_${ctx.albumCode}_${ctx.mediaIndex}`;
    const canvas = document.createElement("canvas");
    canvas.className = "fpe-canvas";
    canvas.id = "fpeVideoCanvas";
    mount.canvasWrap.appendChild(canvas);
    const g = canvas.getContext("2d");

    const video = document.createElement("video");
    video.crossOrigin = "anonymous";
    video.playsInline = true;
    video.setAttribute("playsinline", "");
    video.preload = "auto";
    video.src = ctx.mediaUrl;

    let musicAudio = null;
    let musicUrl = "";
    let destroyed = false;
    let playing = false;
    let playRaf = 0;
    let activeCat = "edit";

    let st = {
      clips: [{ id: "c1", start: 0, end: 10, speed: 1, transition: "none" }],
      selectedClipId: "c1",
      volume: 100,
      musicVolume: 70,
      musicName: "",
      filterId: "none",
      brightness: 0,
      contrast: 0,
      saturation: 0,
      effect: "none",
      aspect: "orig",
      overlays: [], // { id, kind: 'text'|'sticker', text, color, size, x, y, tStart, tEnd }
    };

    let history = [];
    let histIdx = -1;
    let currentTimelineSec = 0;
    let srcDuration = 10;

    function clone(o) { return JSON.parse(JSON.stringify(o)); }
    function pushHistory() {
      history = history.slice(0, histIdx + 1);
      history.push(clone(st));
      if (history.length > 30) history.shift();
      histIdx = history.length - 1;
      mount.updateHistoryButtons(histIdx > 0, histIdx < history.length - 1);
      try { localStorage.setItem(draftKey, JSON.stringify({ st, ts: Date.now() })); } catch (_) {}
    }
    function undo() {
      if (histIdx <= 0) return;
      histIdx -= 1;
      st = clone(history[histIdx]);
      mount.updateHistoryButtons(histIdx > 0, histIdx < history.length - 1);
      renderTimeline(); renderDrawer(); drawPreviewFrame();
    }
    function redo() {
      if (histIdx >= history.length - 1) return;
      histIdx += 1;
      st = clone(history[histIdx]);
      mount.updateHistoryButtons(histIdx > 0, histIdx < history.length - 1);
      renderTimeline(); renderDrawer(); drawPreviewFrame();
    }
    function resetAll() {
      st.clips = [{ id: "c1", start: 0, end: srcDuration, speed: 1, transition: "none" }];
      st.selectedClipId = "c1";
      st.volume = 100; st.filterId = "none"; st.brightness = 0; st.contrast = 0; st.saturation = 0;
      st.effect = "none"; st.aspect = "orig"; st.overlays = [];
      currentTimelineSec = 0;
      pushHistory(); renderTimeline(); renderDrawer(); drawPreviewFrame();
      mount.showToast("Сброшено к оригиналу");
    }

    function totalTimelineDuration() {
      return st.clips.reduce((acc, c) => acc + Math.max(0.1, (c.end - c.start) / (c.speed || 1)), 0);
    }

    function locateTimelineTime(tlSec) {
      let acc = 0;
      for (let i = 0; i < st.clips.length; i++) {
        const c = st.clips[i];
        const dur = Math.max(0.1, (c.end - c.start) / (c.speed || 1));
        if (tlSec <= acc + dur || i === st.clips.length - 1) {
          const localTl = Math.max(0, Math.min(dur, tlSec - acc));
          return { clip: c, clipIndex: i, localTl, clipDur: dur, srcTime: c.start + localTl * (c.speed || 1) };
        }
        acc += dur;
      }
      return null;
    }

    function computeCanvasSize(maxSide) {
      const vw = video.videoWidth || 720;
      const vh = video.videoHeight || 1280;
      let w = vw, h = vh;
      if (st.aspect !== "orig") {
        const [aw, ah] = st.aspect.split(":").map(Number);
        const target = aw / ah;
        if (w / h > target) w = Math.round(h * target);
        else h = Math.round(w / target);
      }
      if (maxSide && Math.max(w, h) > maxSide) {
        const sc = maxSide / Math.max(w, h);
        w = Math.max(64, Math.round(w * sc));
        h = Math.max(64, Math.round(h * sc));
      }
      return { w: w - (w % 2), h: h - (h % 2) };
    }

    function buildCssFilter() {
      const parts = [];
      const fp = VID_FILTERS.find((f) => f.id === st.filterId);
      if (fp && fp.css) parts.push(fp.css);
      if (st.brightness) parts.push(`brightness(${(1 + st.brightness / 100).toFixed(2)})`);
      if (st.contrast) parts.push(`contrast(${(1 + st.contrast / 100).toFixed(2)})`);
      if (st.saturation) parts.push(`saturate(${(1 + st.saturation / 100).toFixed(2)})`);
      return parts.join(" ") || "none";
    }

    function drawFrameTo(targetCtx, w, h, tlSec, loc) {
      targetCtx.save();
      targetCtx.fillStyle = "#000";
      targetCtx.fillRect(0, 0, w, h);

      // Переход в начале клипа (0.35s)
      const tr = loc && loc.clip ? loc.clip.transition : "none";
      const trProgress = loc && loc.localTl < 0.35 ? (loc.localTl / 0.35) : 1;
      if (tr === "fade" || tr === "dissolve") {
        targetCtx.globalAlpha = Math.max(0.05, trProgress);
      } else if (tr === "slide" && trProgress < 1) {
        targetCtx.translate((1 - trProgress) * w * 0.25, 0);
      } else if (tr === "zoom" && trProgress < 1) {
        const sc = 0.86 + 0.14 * trProgress;
        targetCtx.translate(w / 2, h / 2); targetCtx.scale(sc, sc); targetCtx.translate(-w / 2, -h / 2);
      }

      targetCtx.filter = buildCssFilter();
      if (video.readyState >= 2 && video.videoWidth > 0) {
        const vw = video.videoWidth, vh = video.videoHeight;
        const sc = Math.max(w / vw, h / vh);
        const dw = vw * sc, dh = vh * sc;
        targetCtx.drawImage(video, (w - dw) / 2, (h - dh) / 2, dw, dh);
      }
      targetCtx.filter = "none";

      // Эффекты видео
      if (st.effect === "vignette") {
        const grd = targetCtx.createRadialGradient(w / 2, h / 2, w * 0.25, w / 2, h / 2, Math.max(w, h) * 0.7);
        grd.addColorStop(0, "rgba(0,0,0,0)");
        grd.addColorStop(1, "rgba(0,0,0,0.68)");
        targetCtx.fillStyle = grd;
        targetCtx.fillRect(0, 0, w, h);
      } else if (st.effect === "glitch") {
        targetCtx.fillStyle = "rgba(56,189,248,0.14)";
        targetCtx.fillRect(0, ((tlSec * 140) % h), w, 12);
        targetCtx.fillStyle = "rgba(244,63,94,0.14)";
        targetCtx.fillRect(0, ((tlSec * 210 + 90) % h), w, 8);
      }

      // Оверлеи (текст/субтитры и стикеры по таймингу)
      (st.overlays || []).forEach((ov) => {
        if (tlSec < ov.tStart || tlSec > ov.tEnd) return;
        const ox = (ov.x ?? 0.5) * w;
        const oy = (ov.y ?? 0.78) * h;
        const fSz = Math.max(18, (ov.size || 36) * (w / 480));
        targetCtx.save();
        targetCtx.textAlign = "center";
        targetCtx.textBaseline = "middle";
        if (ov.kind === "text") {
          targetCtx.font = `700 ${fSz}px Inter, -apple-system, sans-serif`;
          const tw = targetCtx.measureText(ov.text).width + fSz * 0.7;
          targetCtx.fillStyle = "rgba(0,0,0,0.62)";
          targetCtx.fillRect(ox - tw / 2, oy - fSz * 0.65, tw, fSz * 1.3);
          targetCtx.fillStyle = ov.color || "#ffffff";
          targetCtx.fillText(ov.text, ox, oy);
        } else {
          targetCtx.font = `${fSz * 1.3}px "Apple Color Emoji","Segoe UI Emoji","Noto Color Emoji",sans-serif`;
          targetCtx.fillText(ov.text || "🔥", ox, oy);
        }
        targetCtx.restore();
      });

      targetCtx.restore();
    }

    function drawPreviewFrame() {
      const sz = computeCanvasSize(720);
      if (canvas.width !== sz.w || canvas.height !== sz.h) {
        canvas.width = sz.w; canvas.height = sz.h;
      }
      const loc = locateTimelineTime(currentTimelineSec);
      drawFrameTo(g, sz.w, sz.h, currentTimelineSec, loc);
    }

    function stopPlayback() {
      playing = false;
      if (playRaf) { cancelAnimationFrame(playRaf); playRaf = 0; }
      try { video.pause(); } catch (_) {}
      if (musicAudio) { try { musicAudio.pause(); } catch (_) {} }
      const pb = mount.timelineMount.querySelector("#fpeVidPlayBtn");
      if (pb) pb.textContent = "▶";
    }

    function startPlayback() {
      const total = totalTimelineDuration();
      if (currentTimelineSec >= total - 0.05) currentTimelineSec = 0;
      const loc = locateTimelineTime(currentTimelineSec);
      if (!loc) return;
      playing = true;
      const pb = mount.timelineMount.querySelector("#fpeVidPlayBtn");
      if (pb) pb.textContent = "❚❚";
      video.volume = Math.min(1, Math.max(0, st.volume / 100));
      video.playbackRate = loc.clip.speed || 1;
      try { video.currentTime = loc.srcTime; } catch (_) {}
      video.play().catch(() => {});
      if (musicAudio) {
        musicAudio.volume = Math.min(1, Math.max(0, st.musicVolume / 100));
        try { musicAudio.currentTime = currentTimelineSec % (musicAudio.duration || 60); } catch (_) {}
        musicAudio.play().catch(() => {});
      }
      let lastTs = performance.now();
      const tick = (now) => {
        if (!playing || destroyed) return;
        const dt = Math.min(0.1, (now - lastTs) / 1000);
        lastTs = now;
        currentTimelineSec += dt;
        const tot = totalTimelineDuration();
        if (currentTimelineSec >= tot) {
          currentTimelineSec = 0;
          stopPlayback();
          drawPreviewFrame();
          renderTimeline();
          return;
        }
        const curLoc = locateTimelineTime(currentTimelineSec);
        if (curLoc) {
          if (Math.abs((video.currentTime || 0) - curLoc.srcTime) > 0.35) {
            try { video.currentTime = curLoc.srcTime; } catch (_) {}
          }
          if (Math.abs((video.playbackRate || 1) - (curLoc.clip.speed || 1)) > 0.05) {
            video.playbackRate = curLoc.clip.speed || 1;
          }
        }
        drawPreviewFrame();
        const tm = mount.timelineMount.querySelector("#fpeVidTimeLabel");
        if (tm) tm.textContent = `${fmtSec(currentTimelineSec)} / ${fmtSec(tot)}`;
        const rng = mount.timelineMount.querySelector("#fpeVidPlayhead");
        if (rng) rng.value = String(Math.round((currentTimelineSec / Math.max(0.1, tot)) * 1000));
        playRaf = requestAnimationFrame(tick);
      };
      playRaf = requestAnimationFrame(tick);
    }

    function renderTimeline() {
      const tot = totalTimelineDuration();
      const tl = mount.timelineMount;
      tl.innerHTML = `
        <div class="fpe-timeline">
          <div class="fpe-tl-controls">
            <button id="fpeVidPlayBtn" class="fpe-icon-btn" type="button" style="width:32px;height:32px;">${playing ? "❚❚" : "▶"}</button>
            <input id="fpeVidPlayhead" type="range" min="0" max="1000" value="${Math.round((currentTimelineSec / Math.max(0.1, tot)) * 1000)}" style="flex:1;accent-color:#fff;" />
            <span id="fpeVidTimeLabel" style="font-variant-numeric:tabular-nums;">${fmtSec(currentTimelineSec)} / ${fmtSec(tot)}</span>
          </div>
          <div class="fpe-tl-tracks">
            <div class="fpe-tl-track" id="fpeVidClipTrack"></div>
            ${st.musicName ? `<div class="fpe-tl-track"><div class="fpe-tl-clip is-audio">♪ ${st.musicName.slice(0, 24)}</div></div>` : ""}
            ${st.overlays.length ? `<div class="fpe-tl-track" id="fpeVidOverlayTrack"></div>` : ""}
          </div>
        </div>
      `;
      tl.querySelector("#fpeVidPlayBtn").addEventListener("click", () => {
        if (playing) stopPlayback();
        else startPlayback();
      });
      tl.querySelector("#fpeVidPlayhead").addEventListener("input", (e) => {
        stopPlayback();
        currentTimelineSec = (Number(e.target.value) / 1000) * tot;
        const loc = locateTimelineTime(currentTimelineSec);
        if (loc) {
          try { video.currentTime = loc.srcTime; } catch (_) {}
        }
        const lbl = tl.querySelector("#fpeVidTimeLabel");
        if (lbl) lbl.textContent = `${fmtSec(currentTimelineSec)} / ${fmtSec(tot)}`;
        drawPreviewFrame();
      });
      const vTrack = tl.querySelector("#fpeVidClipTrack");
      st.clips.forEach((c, idx) => {
        const el = document.createElement("button");
        el.type = "button";
        el.className = `fpe-tl-clip ${c.id === st.selectedClipId ? "is-selected" : ""}`;
        el.textContent = `Клип ${idx + 1} (${fmtSec((c.end - c.start) / (c.speed || 1))})`;
        el.addEventListener("click", () => {
          st.selectedClipId = c.id;
          renderTimeline();
          renderDrawer();
        });
        vTrack.appendChild(el);
      });
      const oTrack = tl.querySelector("#fpeVidOverlayTrack");
      if (oTrack) {
        st.overlays.forEach((ov) => {
          const el = document.createElement("span");
          el.className = "fpe-tl-clip is-overlay";
          el.textContent = `${ov.kind === "text" ? "T " : ""}${String(ov.text || "").slice(0, 12)}`;
          oTrack.appendChild(el);
        });
      }
    }

    function renderDock() {
      mount.dock.innerHTML = "";
      VID_CATS.forEach((cat) => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = `fpe-cat-btn ${activeCat === cat.id ? "is-active" : ""}`;
        b.dataset.cat = cat.id;
        b.innerHTML = `<span class="fpe-cat-ic">${cat.ic}</span><span>${cat.label}</span>`;
        b.addEventListener("click", () => { activeCat = cat.id; renderDock(); renderDrawer(); });
        mount.dock.appendChild(b);
      });
    }

    function renderDrawer() {
      const dr = mount.drawer;
      dr.classList.remove("is-hidden");
      dr.innerHTML = "";
      const selClip = st.clips.find((c) => c.id === st.selectedClipId) || st.clips[0];
      const selIdx = st.clips.indexOf(selClip);

      if (activeCat === "edit" && selClip) {
        const row = document.createElement("div"); row.className = "fpe-scroll-row";
        const splitBtn = document.createElement("button");
        splitBtn.type = "button"; splitBtn.className = "fpe-chip is-active"; splitBtn.textContent = "✂ Разделить";
        splitBtn.addEventListener("click", () => {
          const loc = locateTimelineTime(currentTimelineSec);
          const target = (loc && loc.clip) || selClip;
          const mid = loc && loc.clip === target && loc.srcTime > target.start + 0.25 && loc.srcTime < target.end - 0.25
            ? loc.srcTime
            : (target.start + target.end) / 2;
          if (target.end - target.start < 0.6) { mount.showToast("Фрагмент слишком короткий для разделения"); return; }
          const idx = st.clips.indexOf(target);
          const c2 = { id: "c_" + Date.now().toString(36), start: mid, end: target.end, speed: target.speed, transition: target.transition };
          target.end = mid;
          st.clips.splice(idx + 1, 0, c2);
          st.selectedClipId = c2.id;
          pushHistory(); renderTimeline(); renderDrawer();
        });
        row.appendChild(splitBtn);

        const delBtn = document.createElement("button");
        delBtn.type = "button"; delBtn.className = "fpe-chip"; delBtn.textContent = "✕ Удалить клип";
        delBtn.addEventListener("click", () => {
          if (st.clips.length <= 1) { mount.showToast("Нельзя удалить последний фрагмент"); return; }
          st.clips.splice(selIdx, 1);
          st.selectedClipId = st.clips[0].id;
          currentTimelineSec = 0;
          pushHistory(); renderTimeline(); renderDrawer(); drawPreviewFrame();
        });
        row.appendChild(delBtn);

        const moveL = document.createElement("button");
        moveL.type = "button"; moveL.className = "fpe-chip"; moveL.textContent = "← Влево";
        moveL.addEventListener("click", () => {
          if (selIdx > 0) { [st.clips[selIdx - 1], st.clips[selIdx]] = [st.clips[selIdx], st.clips[selIdx - 1]]; pushHistory(); renderTimeline(); }
        });
        const moveR = document.createElement("button");
        moveR.type = "button"; moveR.className = "fpe-chip"; moveR.textContent = "Вправо →";
        moveR.addEventListener("click", () => {
          if (selIdx < st.clips.length - 1) { [st.clips[selIdx + 1], st.clips[selIdx]] = [st.clips[selIdx], st.clips[selIdx + 1]]; pushHistory(); renderTimeline(); }
        });
        row.appendChild(moveL); row.appendChild(moveR);
        dr.appendChild(row);

        // Обрезка начала и конца
        const addTrim = (lbl, val, onChg) => {
          const r = document.createElement("div"); r.className = "fpe-slider-row";
          r.innerHTML = `<label>${lbl}</label><input type="range" min="0" max="${Math.round(srcDuration * 10)}" value="${Math.round(val * 10)}" /><span class="fpe-val">${val.toFixed(1)}s</span><span></span>`;
          const inp = r.querySelector("input"); const vEl = r.querySelector(".fpe-val");
          inp.addEventListener("input", () => { const s = Number(inp.value) / 10; vEl.textContent = `${s.toFixed(1)}s`; onChg(s); renderTimeline(); drawPreviewFrame(); });
          inp.addEventListener("change", pushHistory);
          dr.appendChild(r);
        };
        addTrim("Начало клипа", selClip.start, (s) => { selClip.start = Math.min(s, selClip.end - 0.3); });
        addTrim("Конец клипа", selClip.end, (s) => { selClip.end = Math.max(s, selClip.start + 0.3); });

        // Переход
        const trRow = document.createElement("div"); trRow.className = "fpe-scroll-row";
        TRANSITIONS.forEach((tr) => {
          const b = document.createElement("button");
          b.type = "button"; b.className = `fpe-chip ${selClip.transition === tr.id ? "is-active" : ""}`; b.textContent = `Переход: ${tr.name}`;
          b.addEventListener("click", () => { selClip.transition = tr.id; pushHistory(); renderDrawer(); });
          trRow.appendChild(b);
        });
        dr.appendChild(trRow);
        return;
      }

      if (activeCat === "speed" && selClip) {
        const row = document.createElement("div"); row.className = "fpe-scroll-row";
        [0.25, 0.5, 0.75, 1, 1.25, 1.5, 2, 3, 4].forEach((sp) => {
          const b = document.createElement("button");
          b.type = "button"; b.className = `fpe-chip ${Math.abs((selClip.speed || 1) - sp) < 0.01 ? "is-active" : ""}`; b.textContent = `${sp}x`;
          b.addEventListener("click", () => { selClip.speed = sp; pushHistory(); renderTimeline(); renderDrawer(); });
          row.appendChild(b);
        });
        dr.appendChild(row);
        return;
      }

      if (activeCat === "audio") {
        const volRow = document.createElement("div"); volRow.className = "fpe-slider-row";
        volRow.innerHTML = `<label>Громкость видео</label><input type="range" min="0" max="200" value="${st.volume}" /><span class="fpe-val">${st.volume}%</span><span></span>`;
        volRow.querySelector("input").addEventListener("input", (e) => {
          st.volume = Number(e.target.value);
          volRow.querySelector(".fpe-val").textContent = `${st.volume}%`;
          video.volume = Math.min(1, st.volume / 100);
        });
        dr.appendChild(volRow);

        const fi = document.createElement("input"); fi.type = "file"; fi.accept = "audio/*"; fi.hidden = true;
        fi.addEventListener("change", () => {
          const f = fi.files && fi.files[0];
          if (!f) return;
          if (musicUrl) URL.revokeObjectURL(musicUrl);
          musicUrl = URL.createObjectURL(f);
          musicAudio = new Audio(musicUrl);
          st.musicName = f.name;
          pushHistory(); renderTimeline(); renderDrawer();
          mount.showToast(`Музыка добавлена: ${f.name}`);
        });
        const btn = document.createElement("button");
        btn.type = "button"; btn.className = "fpe-chip is-active"; btn.textContent = st.musicName ? `♪ Заменить: ${st.musicName.slice(0, 20)}` : "+ Добавить музыку / звук";
        btn.addEventListener("click", () => fi.click());
        dr.appendChild(fi); dr.appendChild(btn);
        return;
      }

      if (activeCat === "text") {
        const r = document.createElement("div"); r.className = "fpe-row";
        const inp = document.createElement("input"); inp.className = "fpe-input"; inp.style.flex = "1"; inp.placeholder = "Текст титра или субтитра…";
        const addBtn = document.createElement("button"); addBtn.type = "button"; addBtn.className = "fpe-chip is-active"; addBtn.textContent = "+ Добавить";
        addBtn.addEventListener("click", () => {
          const txt = inp.value.trim() || "Титр";
          const tot = totalTimelineDuration();
          st.overlays.push({ id: "ov_" + Date.now().toString(36), kind: "text", text: txt, color: "#ffffff", size: 36, x: 0.5, y: 0.78, tStart: 0, tEnd: tot });
          inp.value = "";
          pushHistory(); renderTimeline(); drawPreviewFrame();
        });
        r.appendChild(inp); r.appendChild(addBtn); dr.appendChild(r);
        return;
      }

      if (activeCat === "stickers") {
        const r = document.createElement("div"); r.className = "fpe-scroll-row";
        ["🔥", "✨", "❤️", "⚡", "👑", "🎬", "😎", "🚀"].forEach((em) => {
          const b = document.createElement("button"); b.type = "button"; b.className = "fpe-chip"; b.style.fontSize = "18px"; b.textContent = em;
          b.addEventListener("click", () => {
            const tot = totalTimelineDuration();
            st.overlays.push({ id: "os_" + Date.now().toString(36), kind: "sticker", text: em, size: 48, x: 0.5, y: 0.35, tStart: 0, tEnd: tot });
            pushHistory(); renderTimeline(); drawPreviewFrame();
          });
          r.appendChild(b);
        });
        dr.appendChild(r);
        return;
      }

      if (activeCat === "color") {
        const row = document.createElement("div"); row.className = "fpe-scroll-row";
        VID_FILTERS.forEach((f) => {
          const b = document.createElement("button");
          b.type = "button"; b.className = `fpe-chip ${st.filterId === f.id ? "is-active" : ""}`; b.textContent = f.name;
          b.addEventListener("click", () => { st.filterId = f.id; pushHistory(); renderDrawer(); drawPreviewFrame(); });
          row.appendChild(b);
        });
        dr.appendChild(row);
        [
          { k: "brightness", l: "Яркость" },
          { k: "contrast", l: "Контраст" },
          { k: "saturation", l: "Насыщенность" },
        ].forEach((c) => {
          const r = document.createElement("div"); r.className = "fpe-slider-row";
          r.innerHTML = `<label>${c.l}</label><input type="range" min="-50" max="50" value="${st[c.k]}" /><span class="fpe-val">${st[c.k]}</span><span></span>`;
          r.querySelector("input").addEventListener("input", (e) => {
            st[c.k] = Number(e.target.value);
            r.querySelector(".fpe-val").textContent = String(st[c.k]);
            drawPreviewFrame();
          });
          r.querySelector("input").addEventListener("change", pushHistory);
          dr.appendChild(r);
        });
        return;
      }

      if (activeCat === "effects") {
        const row = document.createElement("div"); row.className = "fpe-scroll-row";
        [
          { id: "none", t: "Нет" },
          { id: "vignette", t: "Виньетка" },
          { id: "glitch", t: "Глитч" },
        ].forEach((ef) => {
          const b = document.createElement("button");
          b.type = "button"; b.className = `fpe-chip ${st.effect === ef.id ? "is-active" : ""}`; b.textContent = ef.t;
          b.addEventListener("click", () => { st.effect = ef.id; pushHistory(); renderDrawer(); drawPreviewFrame(); });
          row.appendChild(b);
        });
        dr.appendChild(row);
        return;
      }

      if (activeCat === "aspect") {
        const row = document.createElement("div"); row.className = "fpe-scroll-row";
        ASPECTS.forEach((a) => {
          const b = document.createElement("button");
          b.type = "button"; b.className = `fpe-chip ${st.aspect === a.id ? "is-active" : ""}`; b.textContent = a.name;
          b.addEventListener("click", () => { st.aspect = a.id; pushHistory(); renderDrawer(); drawPreviewFrame(); });
          row.appendChild(b);
        });
        dr.appendChild(row);
      }
    }

    video.addEventListener("loadedmetadata", () => {
      srcDuration = Math.max(0.5, Number(video.duration) || 10);
      st.clips = [{ id: "c1", start: 0, end: srcDuration, speed: 1, transition: "none" }];
      st.selectedClipId = "c1";
      pushHistory();
      renderTimeline();
      renderDrawer();
      drawPreviewFrame();
    });
    video.addEventListener("seeked", drawPreviewFrame);

    renderDock();
    renderTimeline();
    renderDrawer();

    return {
      undo,
      redo,
      resetAll,
      clearDraft() { try { localStorage.removeItem(draftKey); } catch (_) {} },
      async exportMedia(onProgress) {
        stopPlayback();
        const sz = computeCanvasSize(1080);
        const expCan = document.createElement("canvas");
        expCan.width = sz.w; expCan.height = sz.h;
        const eg = expCan.getContext("2d");

        if (typeof expCan.captureStream !== "function" || typeof MediaRecorder === "undefined") {
          throw new Error("Ваш браузер не поддерживает экспорт видео (MediaRecorder).");
        }

        const total = totalTimelineDuration();
        const stream = expCan.captureStream(30);
        const mime = MediaRecorder.isTypeSupported("video/webm;codecs=vp9")
          ? "video/webm;codecs=vp9"
          : (MediaRecorder.isTypeSupported("video/webm") ? "video/webm" : "video/mp4");
        const rec = new MediaRecorder(stream, { mimeType: mime, videoBitsPerSecond: 4500000 });
        const chunks = [];
        rec.ondataavailable = (ev) => { if (ev.data && ev.data.size) chunks.push(ev.data); };

        const donePromise = new Promise((resolve, reject) => {
          rec.onerror = () => reject(new Error("Ошибка кодирования видео"));
          rec.onstop = () => resolve(new Blob(chunks, { type: mime }));
        });

        let thumbBlob = null;
        rec.start(250);
        const startedAt = performance.now();
        let tlPos = 0;

        for (let ci = 0; ci < st.clips.length; ci++) {
          const clip = st.clips[ci];
          const clipDur = Math.max(0.1, (clip.end - clip.start) / (clip.speed || 1));
          video.playbackRate = clip.speed || 1;
          video.muted = true;
          try { video.currentTime = clip.start; } catch (_) {}
          await video.play().catch(() => {});
          const clipStartWall = performance.now();
          while ((performance.now() - clipStartWall) / 1000 < clipDur) {
            const localTl = (performance.now() - clipStartWall) / 1000;
            const curTl = tlPos + localTl;
            drawFrameTo(eg, sz.w, sz.h, curTl, { clip, clipIndex: ci, localTl, clipDur });
            if (!thumbBlob && curTl >= Math.min(0.2, total * 0.2)) {
              thumbBlob = await new Promise((res) => expCan.toBlob(res, "image/jpeg", 0.85));
            }
            if (onProgress) onProgress(`Рендеринг видео: ${Math.min(99, Math.round((curTl / total) * 100))}%`);
            await new Promise((r) => requestAnimationFrame(r));
          }
          tlPos += clipDur;
          if ((performance.now() - startedAt) > 180000) break;
        }

        try { video.pause(); } catch (_) {}
        rec.stop();
        const outBlob = await donePromise;
        return {
          blob: outBlob,
          thumbBlob,
          filename: `edited_${ctx.albumCode}_${ctx.mediaIndex}.${mime.includes("mp4") ? "mp4" : "webm"}`,
          width: sz.w,
          height: sz.h,
          durationSec: Math.round(total * 10) / 10,
        };
      },
      destroy() {
        destroyed = true;
        stopPlayback();
        try { video.removeAttribute("src"); video.load(); } catch (_) {}
        if (musicUrl) { try { URL.revokeObjectURL(musicUrl); } catch (_) {} }
        canvas.width = 1; canvas.height = 1;
      },
    };
  }

  window.FrankPhotoVideoEditor = { create };
})();
