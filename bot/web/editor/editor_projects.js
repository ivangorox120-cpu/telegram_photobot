/* FrankPhoto Studio Pro v72 — хранилище проектов (IndexedDB), общие фильтры/эффекты и Web Audio SFX */
(function () {
  "use strict";

  const DB_NAME = "FrankPhotoStudioDB_v72";
  const STORE_NAME = "projects";
  const LS_PREFIX = "fp_studio_proj_v72:";
  const memoryStore = new Map();

  function openDb() {
    return new Promise((resolve, reject) => {
      if (typeof indexedDB === "undefined") {
        resolve(null);
        return;
      }
      try {
        const req = indexedDB.open(DB_NAME, 1);
        req.onupgradeneeded = () => {
          const db = req.result;
          if (!db.objectStoreNames.contains(STORE_NAME)) {
            db.createObjectStore(STORE_NAME, { keyPath: "id" });
          }
        };
        req.onsuccess = () => resolve(req.result);
        req.onerror = () => resolve(null);
      } catch (_) {
        resolve(null);
      }
    });
  }

  async function saveProject(record) {
    if (!record || !record.id) return false;
    const payload = {
      id: String(record.id),
      title: String(record.title || "Без названия"),
      mediaType: record.mediaType === "video" ? "video" : "photo",
      updatedAt: Date.now(),
      data: record.data || {},
    };
    memoryStore.set(payload.id, payload);
    const db = await openDb();
    if (db) {
      try {
        await new Promise((resolve, reject) => {
          const tx = db.transaction(STORE_NAME, "readwrite");
          tx.objectStore(STORE_NAME).put(payload);
          tx.oncomplete = () => resolve(true);
          tx.onerror = () => reject(tx.error);
        });
        db.close();
        return true;
      } catch (_) {
        try { db.close(); } catch (__) {}
      }
    }
    try {
      localStorage.setItem(LS_PREFIX + payload.id, JSON.stringify(payload));
    } catch (_) {}
    return true;
  }

  async function loadProject(id) {
    if (!id) return null;
    const key = String(id);
    const db = await openDb();
    if (db) {
      try {
        const res = await new Promise((resolve) => {
          const tx = db.transaction(STORE_NAME, "readonly");
          const req = tx.objectStore(STORE_NAME).get(key);
          req.onsuccess = () => resolve(req.result || null);
          req.onerror = () => resolve(null);
        });
        db.close();
        if (res) return res;
      } catch (_) {
        try { db.close(); } catch (__) {}
      }
    }
    try {
      const raw = localStorage.getItem(LS_PREFIX + key);
      if (raw) return JSON.parse(raw);
    } catch (_) {}
    return memoryStore.get(key) || null;
  }

  async function deleteProject(id) {
    if (!id) return;
    const key = String(id);
    const db = await openDb();
    if (db) {
      try {
        await new Promise((resolve) => {
          const tx = db.transaction(STORE_NAME, "readwrite");
          tx.objectStore(STORE_NAME).delete(key);
          tx.oncomplete = () => resolve(true);
          tx.onerror = () => resolve(false);
        });
        db.close();
      } catch (_) {
        try { db.close(); } catch (__) {}
      }
    }
    memoryStore.delete(key);
    try { localStorage.removeItem(LS_PREFIX + key); } catch (_) {}
  }

  async function listProjects(mediaType) {
    const items = [];
    const db = await openDb();
    if (db) {
      try {
        const all = await new Promise((resolve) => {
          const tx = db.transaction(STORE_NAME, "readonly");
          const req = tx.objectStore(STORE_NAME).getAll();
          req.onsuccess = () => resolve(req.result || []);
          req.onerror = () => resolve([]);
        });
        db.close();
        all.forEach((p) => {
          if (!mediaType || p.mediaType === mediaType) items.push(p);
        });
      } catch (_) {
        try { db.close(); } catch (__) {}
      }
    } else {
      try {
        for (let i = 0; i < localStorage.length; i += 1) {
          const k = localStorage.key(i);
          if (!k || !k.startsWith(LS_PREFIX)) continue;
          const p = JSON.parse(localStorage.getItem(k) || "null");
          if (p && (!mediaType || p.mediaType === mediaType)) items.push(p);
        }
      } catch (_) {}
    }
    items.sort((a, b) => (b.updatedAt || 0) - (a.updatedAt || 0));
    return items;
  }

  /* 10 параметров цветокоррекции (единый стандарт для фото и видео) */
  const COLOR_CONTROLS = [
    { key: "brightness", label: "Яркость", min: -100, max: 100 },
    { key: "contrast", label: "Контраст", min: -100, max: 100 },
    { key: "saturation", label: "Насыщенность", min: -100, max: 100 },
    { key: "temperature", label: "Температура", min: -100, max: 100 },
    { key: "tint", label: "Оттенок", min: -100, max: 100 },
    { key: "exposure", label: "Экспозиция", min: -100, max: 100 },
    { key: "highlights", label: "Светлые участки", min: -100, max: 100 },
    { key: "shadows", label: "Тени", min: -100, max: 100 },
    { key: "sharpness", label: "Резкость", min: 0, max: 100 },
    { key: "vignette", label: "Виньетка", min: 0, max: 100 },
  ];

  function defaultColorState() {
    const o = {};
    COLOR_CONTROLS.forEach((c) => { o[c.key] = 0; });
    return o;
  }

  /* 16 фильтров с реальными коэффициентами */
  const FILTERS = [
    { id: "none", name: "Оригинал", adj: {} },
    { id: "vivid", name: "Сочный", adj: { contrast: 18, saturation: 28, brightness: 5 } },
    { id: "cinema", name: "Кино", adj: { contrast: 24, saturation: -14, temperature: -10, vignette: 24 } },
    { id: "warm", name: "Тёплый", adj: { temperature: 32, saturation: 14, brightness: 5 } },
    { id: "cool", name: "Холодный", adj: { temperature: -30, contrast: 10, tint: 8 } },
    { id: "bw", name: "Ч/Б", adj: { saturation: -100, contrast: 22 } },
    { id: "noir", name: "Нуар", adj: { saturation: -100, contrast: 48, brightness: -10, vignette: 40 } },
    { id: "vintage", name: "Винтаж", adj: { temperature: 24, contrast: -12, saturation: -24, vignette: 28 } },
    { id: "retro", name: "Ретро 90-е", adj: { temperature: 18, tint: 18, contrast: 14, saturation: -12 } },
    { id: "cyber", name: "Кибер", adj: { contrast: 28, saturation: 36, tint: -26, temperature: -16 } },
    { id: "pastel", name: "Пастель", adj: { brightness: 12, contrast: -16, saturation: -18, highlights: 14 } },
    { id: "fade", name: "Плёнка", adj: { contrast: -18, shadows: 22, saturation: -16 } },
    { id: "drama", name: "Драма", adj: { contrast: 38, shadows: -20, saturation: -18, vignette: 32 } },
    { id: "sunset", name: "Закат", adj: { temperature: 42, tint: 16, saturation: 22 } },
    { id: "forest", name: "Лес", adj: { temperature: -10, tint: -22, saturation: 16, contrast: 14 } },
    { id: "hdr", name: "Чёткий HDR", adj: { contrast: 26, sharpness: 40, saturation: 18 } },
  ];

  /* 10 категорий эффектов */
  const EFFECTS = [
    { id: "none", name: "Без эффекта", cat: "Базовые" },
    { id: "cinema_bars", name: "Кинорамка", cat: "Кинематографические" },
    { id: "vintage_film", name: "Винтаж 35мм", cat: "Винтажные" },
    { id: "blur", name: "Размытие", cat: "Размытие" },
    { id: "light_leak", name: "Световой блик", cat: "Световые эффекты" },
    { id: "glitch", name: "Глитч RGB", cat: "Глитч" },
    { id: "noise", name: "Цифровой шум", cat: "Шум" },
    { id: "grain", name: "Кинозерно", cat: "Зернистость" },
    { id: "duotone", name: "Цветовой дуотон", cat: "Цветовые эффекты" },
    { id: "distort", name: "Искажение волна", cat: "Искажения" },
    { id: "motion", name: "Эффект движения", cat: "Эффекты движения" },
  ];

  function computeEffectiveColor(color, filterId, filterIntensity) {
    const eff = Object.assign(defaultColorState(), color || {});
    const flt = FILTERS.find((f) => f.id === filterId);
    if (flt && flt.adj) {
      const k = Math.max(0, Math.min(100, Number(filterIntensity ?? 100))) / 100;
      Object.keys(flt.adj).forEach((key) => {
        eff[key] = (eff[key] || 0) + flt.adj[key] * k;
      });
    }
    return eff;
  }

  function buildCssFilterFromColor(eff, effectId, effectStrength) {
    const parts = [];
    const br = Math.max(0.15, 1 + ((eff.brightness || 0) + (eff.exposure || 0) * 0.65 + (eff.shadows || 0) * 0.2 - (eff.highlights || 0) * 0.15) / 100);
    const ct = Math.max(0.2, 1 + ((eff.contrast || 0) + (eff.sharpness || 0) * 0.15) / 100);
    const sat = Math.max(0, 1 + (eff.saturation || 0) / 100);
    const hue = (eff.tint || 0) * 0.9 + (eff.temperature || 0) * 0.12;
    parts.push(`brightness(${br.toFixed(3)})`);
    parts.push(`contrast(${ct.toFixed(3)})`);
    parts.push(`saturate(${sat.toFixed(3)})`);
    if (Math.abs(hue) > 0.5) parts.push(`hue-rotate(${hue.toFixed(1)}deg)`);
    if ((eff.temperature || 0) > 8) parts.push(`sepia(${Math.min(0.45, (eff.temperature / 100) * 0.35).toFixed(3)})`);

    const st = Math.max(0, Math.min(100, Number(effectStrength ?? 55))) / 100;
    if (effectId === "blur" && st > 0) parts.push(`blur(${(st * 12).toFixed(2)}px)`);
    if (effectId === "vintage_film" && st > 0) parts.push(`sepia(${(0.35 * st).toFixed(2)}) contrast(${(1 - 0.12 * st).toFixed(2)})`);
    if (effectId === "duotone" && st > 0) parts.push(`hue-rotate(${(165 * st).toFixed(0)}deg) saturate(${(1 + 1.2 * st).toFixed(2)})`);
    if (effectId === "motion" && st > 0) parts.push(`blur(${(st * 3.5).toFixed(2)}px) contrast(${(1 + 0.15 * st).toFixed(2)})`);
    return parts.join(" ");
  }

  /* Синтез реальных звуковых эффектов (SFX) в WAV Blob без внешних файлов */
  const BUILTIN_SFX = [
    { id: "whoosh", name: "Свист (Whoosh)", dur: 0.65 },
    { id: "pop", name: "Поп (Pop)", dur: 0.22 },
    { id: "bass_drop", name: "Бас-дроп", dur: 1.1 },
    { id: "chime", name: "Колокольчик", dur: 0.85 },
    { id: "glitch", name: "Глитч-импульс", dur: 0.45 },
    { id: "riser", name: "Разгон (Riser)", dur: 1.3 },
  ];

  function audioBufferToWavBlob(buffer) {
    const numCh = buffer.numberOfChannels;
    const sampleRate = buffer.sampleRate;
    const len = buffer.length;
    const bytesPerSample = 2;
    const blockAlign = numCh * bytesPerSample;
    const dataSize = len * blockAlign;
    const ab = new ArrayBuffer(44 + dataSize);
    const dv = new DataView(ab);
    const writeStr = (off, s) => { for (let i = 0; i < s.length; i += 1) dv.setUint8(off + i, s.charCodeAt(i)); };
    writeStr(0, "RIFF");
    dv.setUint32(4, 36 + dataSize, true);
    writeStr(8, "WAVE");
    writeStr(12, "fmt ");
    dv.setUint32(16, 16, true);
    dv.setUint16(20, 1, true);
    dv.setUint16(22, numCh, true);
    dv.setUint32(24, sampleRate, true);
    dv.setUint32(28, sampleRate * blockAlign, true);
    dv.setUint16(32, blockAlign, true);
    dv.setUint16(34, 16, true);
    writeStr(36, "data");
    dv.setUint32(40, dataSize, true);
    let offset = 44;
    for (let i = 0; i < len; i += 1) {
      for (let ch = 0; ch < numCh; ch += 1) {
        const sample = Math.max(-1, Math.min(1, buffer.getChannelData(ch)[i]));
        dv.setInt16(offset, sample < 0 ? sample * 0x8000 : sample * 0x7fff, true);
        offset += 2;
      }
    }
    return new Blob([ab], { type: "audio/wav" });
  }

  function synthesizeSfxBlob(sfxId) {
    const def = BUILTIN_SFX.find((x) => x.id === sfxId) || BUILTIN_SFX[0];
    const sr = 22050;
    const len = Math.floor(sr * def.dur);
    const data = new Float32Array(len);
    for (let i = 0; i < len; i += 1) {
      const t = i / sr;
      const p = i / len;
      let v = 0;
      if (def.id === "whoosh") {
        const env = Math.sin(Math.PI * p);
        v = (Math.random() * 2 - 1) * env * 0.55 + Math.sin(2 * Math.PI * (140 + 420 * p) * t) * env * 0.25;
      } else if (def.id === "pop") {
        const env = Math.exp(-t * 28);
        v = Math.sin(2 * Math.PI * (520 - 380 * p) * t) * env * 0.85;
      } else if (def.id === "bass_drop") {
        const env = Math.exp(-t * 2.6);
        v = Math.sin(2 * Math.PI * (120 * Math.pow(0.28, p)) * t) * env * 0.9;
      } else if (def.id === "chime") {
        const env = Math.exp(-t * 4.2);
        v = (Math.sin(2 * Math.PI * 880 * t) * 0.5 + Math.sin(2 * Math.PI * 1320 * t) * 0.35) * env;
      } else if (def.id === "glitch") {
        const step = Math.floor(p * 14);
        const freq = 180 + ((step * 271) % 900);
        v = ((Math.sin(2 * Math.PI * freq * t) > 0 ? 1 : -1) * 0.4 + (Math.random() * 2 - 1) * 0.3) * (1 - p);
      } else if (def.id === "riser") {
        const env = Math.pow(p, 1.5);
        v = Math.sin(2 * Math.PI * (120 + 1100 * p * p) * t) * env * 0.65;
      }
      data[i] = Math.max(-1, Math.min(1, v));
    }
    const fakeBuf = {
      numberOfChannels: 1,
      sampleRate: sr,
      length: len,
      getChannelData: () => data,
    };
    return { blob: audioBufferToWavBlob(fakeBuf), duration: def.dur, name: def.name };
  }

  /* Извлечение пиков осциллограммы для отображения на таймлайне */
  async function extractWaveformPeaks(blobOrUrl, buckets) {
    const count = Math.max(16, Math.min(120, buckets || 48));
    try {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return new Array(count).fill(0.45);
      const ab = typeof blobOrUrl === "string"
        ? await (await fetch(blobOrUrl)).arrayBuffer()
        : await blobOrUrl.arrayBuffer();
      const ac = new AC();
      const decoded = await ac.decodeAudioData(ab.slice(0));
      const ch = decoded.getChannelData(0);
      const step = Math.max(1, Math.floor(ch.length / count));
      const peaks = [];
      for (let i = 0; i < count; i += 1) {
        let max = 0;
        const start = i * step;
        const end = Math.min(ch.length, start + step);
        for (let j = start; j < end; j += Math.max(1, Math.floor(step / 32))) {
          const a = Math.abs(ch[j]);
          if (a > max) max = a;
        }
        peaks.push(Math.max(0.08, Math.min(1, max)));
      }
      try { ac.close(); } catch (_) {}
      return peaks;
    } catch (_) {
      return new Array(count).fill(0.4);
    }
  }

  window.FrankPhotoStudioCore = {
    saveProject,
    loadProject,
    deleteProject,
    listProjects,
    COLOR_CONTROLS,
    defaultColorState,
    FILTERS,
    EFFECTS,
    computeEffectiveColor,
    buildCssFilterFromColor,
    BUILTIN_SFX,
    synthesizeSfxBlob,
    extractWaveformPeaks,
  };
})();
