/* FrankPhoto Studio Pro v74 — векторные SVG-иконки (Lucide), проекты (IndexedDB), анимации, фильтры, эффекты и Web Audio SFX */
(function () {
  "use strict";

  /* Векторные иконки в едином стиле Lucide (24x24, stroke 1.85, round caps/joins) */
  const ICON_PATHS = {
    "arrow-left": '<path d="M19 12H5"/><path d="m12 19-7-7 7-7"/>',
    "undo": '<path d="M3 7v6h6"/><path d="M21 17a9 9 0 0 0-9-9 9 9 0 0 0-6 2.3L3 13"/>',
    "redo": '<path d="M21 7v6h-6"/><path d="M3 17a9 9 0 0 1 9-9 9 9 0 0 1 6 2.3l3 2.7"/>',
    "settings": '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9c.26.604.852.997 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1Z"/>',
    "eye": '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/>',
    "eye-off": '<path d="M9.88 9.88a3 3 0 1 0 4.24 4.24"/><path d="M10.73 5.08A10.43 10.43 0 0 1 12 5c6.5 0 10 7 10 7a13.16 13.16 0 0 1-1.67 2.68"/><path d="M6.61 6.61A13.526 13.526 0 0 0 2 12s3.5 7 10 7a9.74 9.74 0 0 0 5.39-1.61"/><line x1="2" y1="2" x2="22" y2="22"/>',
    "x": '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
    "download": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/>',
    "play": '<polygon points="6 4 20 12 6 20 6 4"/>',
    "pause": '<rect x="6" y="4" width="4" height="16" rx="1"/><rect x="14" y="4" width="4" height="16" rx="1"/>',
    "scissors": '<circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><line x1="20" y1="4" x2="8.12" y2="15.88"/><line x1="14.47" y1="14.48" x2="20" y2="20"/><line x1="8.12" y1="8.12" x2="12" y2="12"/>',
    "gauge": '<path d="m12 14 4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/>',
    "diamond": '<path d="M2.7 10.3a2.41 2.41 0 0 0 0 3.41l7.59 7.59a2.41 2.41 0 0 0 3.41 0l7.59-7.59a2.41 2.41 0 0 0 0-3.41l-7.59-7.59a2.41 2.41 0 0 0-3.41 0Z"/>',
    "music": '<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>',
    "type": '<polyline points="4 7 4 4 20 4 20 7"/><line x1="9" y1="20" x2="15" y2="20"/><line x1="12" y1="4" x2="12" y2="20"/>',
    "captions": '<rect x="2" y="5" width="20" height="14" rx="2"/><path d="M7 15h4"/><path d="M15 15h2"/><path d="M7 11h2"/><path d="M13 11h4"/>',
    "smile": '<circle cx="12" cy="12" r="10"/><path d="M8 14s1.5 2 4 2 4-2 4-2"/><line x1="9" y1="9" x2="9.01" y2="9"/><line x1="15" y1="9" x2="15.01" y2="9"/>',
    "sparkles": '<path d="m12 3-1.9 5.8a2 2 0 0 1-1.3 1.3L3 12l5.8 1.9a2 2 0 0 1 1.3 1.3L12 21l1.9-5.8a2 2 0 0 1 1.3-1.3L21 12l-5.8-1.9a2 2 0 0 1-1.3-1.3Z"/>',
    "palette": '<circle cx="13.5" cy="6.5" r=".5" fill="currentColor"/><circle cx="17.5" cy="10.5" r=".5" fill="currentColor"/><circle cx="8.5" cy="7.5" r=".5" fill="currentColor"/><circle cx="6.5" cy="12.5" r=".5" fill="currentColor"/><path d="M12 2C6.5 2 2 6.5 2 12s4.5 10 10 10c.926 0 1.648-.746 1.648-1.688 0-.437-.18-.835-.437-1.125-.29-.289-.438-.652-.438-1.125a1.64 1.64 0 0 1 1.668-1.668h1.996c3.051 0 5.555-2.503 5.555-5.554C21.965 6.012 17.461 2 12 2Z"/>',
    "sliders": '<line x1="4" y1="21" x2="4" y2="14"/><line x1="4" y1="10" x2="4" y2="3"/><line x1="12" y1="21" x2="12" y2="12"/><line x1="12" y1="8" x2="12" y2="3"/><line x1="20" y1="21" x2="20" y2="16"/><line x1="20" y1="12" x2="20" y2="3"/><line x1="2" y1="14" x2="6" y2="14"/><line x1="10" y1="8" x2="14" y2="8"/><line x1="18" y1="16" x2="22" y2="16"/>',
    "transition": '<path d="M4 6h7v12H4z"/><path d="M13 6h7v12h-7z"/><path d="m10 9 4 3-4 3"/>',
    "crop": '<path d="M6 2v14a2 2 0 0 0 2 2h14"/><path d="M18 22V8a2 2 0 0 0-2-2H2"/>',
    "layers": '<polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/>',
    "wand": '<path d="M15 4V2"/><path d="M15 16v-2"/><path d="M8 9h2"/><path d="M20 9h2"/><path d="M17.8 11.8 19 13"/><path d="M15 9h.01"/><path d="M17.8 6.2 19 5"/><path d="m3 21 9-9"/><path d="M12.2 6.2 11 5"/>',
    "brush": '<path d="m9.06 11.9 8.07-8.06a2.85 2.85 0 1 1 4.03 4.03l-8.06 8.08"/><path d="M7.07 14.94c-1.66 0-3 1.35-3 3.02 0 1.33-2.5 1.52-2 2.02 1.08 1.1 2.49 2.02 4 2.02 2.2 0 4-1.8 4-4.04a3.01 3.01 0 0 0-3-3.02Z"/>',
    "select": '<path d="M5 3a2 2 0 0 0-2 2"/><path d="M19 3a2 2 0 0 1 2 2"/><path d="M21 19a2 2 0 0 1-2 2"/><path d="M5 21a2 2 0 0 1-2-2"/><path d="M9 3h1"/><path d="M9 21h1"/><path d="M14 3h1"/><path d="M14 21h1"/><path d="M3 9v1"/><path d="M21 9v1"/><path d="M3 14v1"/><path d="M21 14v1"/>',
    "mask": '<circle cx="12" cy="12" r="9"/><path d="M12 3a9 9 0 0 0 0 18Z" fill="currentColor" opacity="0.35"/>',
    "image-plus": '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><path d="m21 15-5-5L5 21"/>',
    "film": '<rect x="2" y="3" width="20" height="18" rx="2"/><line x1="7" y1="3" x2="7" y2="21"/><line x1="17" y1="3" x2="17" y2="21"/><line x1="2" y1="12" x2="22" y2="12"/>',
    "magnet": '<path d="m6 15-4-4 6.75-6.77a7.79 7.79 0 0 1 11 11L13 22l-4-4 6.39-6.36a2.14 2.14 0 0 0-3-3L6 15Z"/>',
    "plus": '<line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/>',
    "minus": '<line x1="5" y1="12" x2="19" y2="12"/>',
    "copy": '<rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>',
    "trash": '<polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>',
    "lock": '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
    "unlock": '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M7 11V7a5 5 0 0 1 9.9-1"/>',
    "volume": '<polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/>',
    "volume-x": '<polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><line x1="22" y1="9" x2="16" y2="15"/><line x1="16" y1="9" x2="22" y2="15"/>',
    "mic": '<path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" y1="19" x2="12" y2="22"/>',
    "rotate-cw": '<path d="M21 12a9 9 0 1 1-9-9c2.52 0 4.93 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/>',
    "rotate-ccw": '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/>',
    "flip-h": '<path d="M8 3H5a2 2 0 0 0-2 2v14c0 1.1.9 2 2 2h3"/><path d="M16 3h3a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-3"/><path d="M12 20v2"/><path d="M12 14v2"/><path d="M12 8v2"/><path d="M12 2v2"/>',
    "rewind": '<polygon points="11 19 2 12 11 5 11 19"/><polygon points="22 19 13 12 22 5 22 19"/>',
    "snowflake": '<line x1="2" y1="12" x2="22" y2="12"/><line x1="12" y1="2" x2="12" y2="22"/><path d="m20 16-4-4 4-4"/><path d="m4 8 4 4-4 4"/><path d="m16 4-4 4-4-4"/><path d="m8 20 4-4 4 4"/>',
    "replace": '<path d="M14 4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v4a2 2 0 0 1-2 2h-4a2 2 0 0 1-2-2Z"/><path d="M2 16a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v4a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2Z"/><path d="M3 10a7 7 0 0 1 7-7"/><path d="M21 14a7 7 0 0 1-7 7"/>',
    "merge": '<path d="m8 6 4-4 4 4"/><path d="M12 2v10.3a4 4 0 0 1-1.172 2.872L4 22"/><path d="m20 22-5-5"/>',
    "chevron-up": '<path d="m18 15-6-6-6 6"/>',
    "chevron-down": '<path d="m6 9 6 6 6-6"/>',
    "chevron-left": '<path d="m15 18-6-6 6-6"/>',
    "chevron-right": '<path d="m9 18 6-6-6-6"/>',
    "maximize": '<path d="M8 3H5a2 2 0 0 0-2 2v3"/><path d="M21 8V5a2 2 0 0 0-2-2h-3"/><path d="M3 16v3a2 2 0 0 0 2 2h3"/><path d="M16 21h3a2 2 0 0 0 2-2v-3"/>',
    "check": '<polyline points="20 6 9 17 4 12"/>',
  };

  function icon(name, size) {
    const s = Number(size) || 18;
    const body = ICON_PATHS[name] || ICON_PATHS.sparkles;
    return `<svg class="fpe-svg-ic" width="${s}" height="${s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${body}</svg>`;
  }

  /* IndexedDB + localStorage + in-memory fallback для проектов */
  const DB_NAME = "FrankPhotoStudioDB_v74";
  const STORE_NAME = "projects";
  const LS_PREFIX = "fp_studio_proj_v74:";
  const memoryStore = new Map();

  function openDb() {
    return new Promise((resolve) => {
      if (typeof indexedDB === "undefined") { resolve(null); return; }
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
    try { localStorage.setItem(LS_PREFIX + payload.id, JSON.stringify(payload)); } catch (_) {}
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
    memoryStore.delete(key);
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
    try { localStorage.removeItem(LS_PREFIX + key); } catch (_) {}
  }

  async function listProjects(mediaType) {
    const map = new Map();
    memoryStore.forEach((p, k) => { if (!mediaType || p.mediaType === mediaType) map.set(k, p); });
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
        all.forEach((p) => { if (!mediaType || p.mediaType === mediaType) map.set(p.id, p); });
      } catch (_) {
        try { db.close(); } catch (__) {}
      }
    } else {
      try {
        for (let i = 0; i < localStorage.length; i += 1) {
          const k = localStorage.key(i);
          if (!k || !k.startsWith(LS_PREFIX)) continue;
          const p = JSON.parse(localStorage.getItem(k) || "null");
          if (p && (!mediaType || p.mediaType === mediaType)) map.set(p.id, p);
        }
      } catch (_) {}
    }
    return Array.from(map.values()).sort((a, b) => (b.updatedAt || 0) - (a.updatedAt || 0));
  }

  /* 10 параметров цветокоррекции */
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

  /* 16 фильтров */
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

  /* 11 эффектов (одинаково работают в превью и при экспорте фото/видео) */
  const EFFECTS = [
    { id: "none", name: "Без эффекта", cat: "Базовые" },
    { id: "glow", name: "Свечение", cat: "Световые эффекты" },
    { id: "blur", name: "Размытие", cat: "Размытие" },
    { id: "cinema_bars", name: "Кинорамка", cat: "Кинематографические" },
    { id: "vintage_film", name: "Винтаж 35мм", cat: "Винтажные" },
    { id: "light_leak", name: "Световой блик", cat: "Световые эффекты" },
    { id: "glitch", name: "Глитч RGB", cat: "Глитч" },
    { id: "noise", name: "Цифровой шум", cat: "Шум" },
    { id: "grain", name: "Кинозерно", cat: "Зернистость" },
    { id: "duotone", name: "Дуотон", cat: "Цветовые эффекты" },
    { id: "distort", name: "Волна", cat: "Искажения" },
    { id: "motion", name: "Движение", cat: "Эффекты движения" },
  ];

  /* 11 профессиональных переходов */
  const TRANSITIONS = [
    { id: "none", name: "Нет" },
    { id: "dissolve", name: "Растворение" },
    { id: "fade_black", name: "Затемнение" },
    { id: "fade_white", name: "Осветление" },
    { id: "flash", name: "Вспышка" },
    { id: "slide_left", name: "Сдвиг влево" },
    { id: "slide_right", name: "Сдвиг вправо" },
    { id: "wipe_left", name: "Вытеснение" },
    { id: "zoom", name: "Масштаб" },
    { id: "blur", name: "Размытие" },
    { id: "spin", name: "Поворот" },
  ];

  /* Единая библиотека анимаций (Вход, Выход, Комбо) + функции плавности */
  const ANIM_IN = [
    { id: "none", name: "Нет" },
    { id: "fade", name: "Появление" },
    { id: "zoom_in", name: "Увеличение" },
    { id: "zoom_out_in", name: "Приближение издали" },
    { id: "slide_up", name: "Снизу вверх" },
    { id: "slide_down", name: "Сверху вниз" },
    { id: "slide_left", name: "Справа налево" },
    { id: "slide_right", name: "Слева направо" },
    { id: "rotate_in", name: "Поворот" },
    { id: "bounce", name: "Пружина" },
    { id: "typewriter", name: "Печатающийся текст" },
  ];

  const ANIM_OUT = [
    { id: "none", name: "Нет" },
    { id: "fade", name: "Исчезновение" },
    { id: "zoom_out", name: "Уменьшение" },
    { id: "slide_down", name: "Уход вниз" },
    { id: "slide_up", name: "Уход вверх" },
    { id: "rotate_out", name: "Закручивание" },
  ];

  const ANIM_COMBO = [
    { id: "none", name: "Нет" },
    { id: "ken_burns", name: "Плавный наезд" },
    { id: "pulse", name: "Пульсация" },
    { id: "float", name: "Парение" },
    { id: "shake", name: "Тряска" },
    { id: "spin_slow", name: "Медленный поворот" },
  ];

  const EASINGS = [
    { id: "easeOut", name: "Плавная" },
    { id: "linear", name: "Линейная" },
    { id: "easeInOut", name: "Мягкая" },
    { id: "bounce", name: "Упругая" },
  ];

  function applyEasing(t, easing) {
    const x = Math.max(0, Math.min(1, t));
    if (easing === "linear") return x;
    if (easing === "easeInOut") return x * x * (3 - 2 * x);
    if (easing === "bounce") {
      if (x < 0.7) return (x / 0.7) * (x / 0.7) * 1.08;
      const r = (x - 0.7) / 0.3;
      return 1.08 - 0.08 * r;
    }
    return 1 - Math.pow(1 - x, 3);
  }

  function evalObjectAnimation(obj, localT, dur) {
    let dx = 0, dy = 0, scale = 1, rotate = 0, opacity = 1;
    const delay = Math.max(0, Number(obj.animDelay) || 0);
    const aDur = Math.max(0.15, Math.min(dur, Number(obj.animDur) || 0.6));
    const easing = obj.animEasing || "easeOut";
    const tEff = localT - delay;

    if (obj.animIn && obj.animIn !== "none") {
      if (tEff < 0) {
        opacity = 0;
      } else if (tEff < aDur) {
        const p = applyEasing(tEff / aDur, easing);
        if (obj.animIn === "fade") opacity *= p;
        else if (obj.animIn === "zoom_in") { scale *= (0.55 + 0.45 * p); opacity *= Math.min(1, p * 1.4); }
        else if (obj.animIn === "zoom_out_in") { scale *= (1.45 - 0.45 * p); opacity *= p; }
        else if (obj.animIn === "slide_up") { dy += (1 - p) * 28; opacity *= Math.min(1, p * 1.5); }
        else if (obj.animIn === "slide_down") { dy -= (1 - p) * 28; opacity *= Math.min(1, p * 1.5); }
        else if (obj.animIn === "slide_left") { dx += (1 - p) * 32; opacity *= Math.min(1, p * 1.5); }
        else if (obj.animIn === "slide_right") { dx -= (1 - p) * 32; opacity *= Math.min(1, p * 1.5); }
        else if (obj.animIn === "rotate_in") { rotate += (1 - p) * -45; scale *= (0.7 + 0.3 * p); opacity *= p; }
        else if (obj.animIn === "bounce") {
          const bp = applyEasing(tEff / aDur, "bounce");
          scale *= (0.4 + 0.6 * bp);
          opacity *= Math.min(1, (tEff / aDur) * 2);
        }
      }
    }

    if (obj.animOut && obj.animOut !== "none" && localT > dur - aDur) {
      const p = applyEasing((dur - localT) / aDur, easing);
      if (obj.animOut === "fade") opacity *= p;
      else if (obj.animOut === "zoom_out") { scale *= (0.6 + 0.4 * p); opacity *= p; }
      else if (obj.animOut === "slide_down") { dy += (1 - p) * 28; opacity *= p; }
      else if (obj.animOut === "slide_up") { dy -= (1 - p) * 28; opacity *= p; }
      else if (obj.animOut === "rotate_out") { rotate += (1 - p) * 45; scale *= (0.65 + 0.35 * p); opacity *= p; }
    }

    if (obj.animCombo && obj.animCombo !== "none") {
      const spd = Math.max(0.25, Number(obj.comboSpeed) || 1);
      const u = dur > 0 ? Math.max(0, Math.min(1, localT / dur)) : 0;
      if (obj.animCombo === "ken_burns") {
        scale *= (1 + 0.16 * u * spd);
        dx += (u - 0.5) * 4 * spd;
      } else if (obj.animCombo === "pulse") {
        scale *= (1 + 0.08 * Math.sin(localT * 5 * spd));
      } else if (obj.animCombo === "float") {
        dy += Math.sin(localT * 3.2 * spd) * 4.5;
      } else if (obj.animCombo === "shake") {
        dx += Math.sin(localT * 28 * spd) * 2.2;
        dy += Math.cos(localT * 24 * spd) * 1.6;
      } else if (obj.animCombo === "spin_slow") {
        rotate += localT * 24 * spd;
      }
    }

    return { dx, dy, scale, rotate, opacity: Math.max(0, Math.min(1, opacity)) };
  }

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
    if (effectId === "glow" && st > 0) parts.push(`brightness(${(1 + 0.22 * st).toFixed(2)}) contrast(${(1 + 0.14 * st).toFixed(2)}) drop-shadow(0 0 ${(14 * st).toFixed(1)}px rgba(255,255,255,${(0.55 * st).toFixed(2)}))`);
    if (effectId === "vintage_film" && st > 0) parts.push(`sepia(${(0.38 * st).toFixed(2)}) contrast(${(1 - 0.1 * st).toFixed(2)})`);
    if (effectId === "duotone" && st > 0) parts.push(`hue-rotate(${(165 * st).toFixed(0)}deg) saturate(${(1 + 1.25 * st).toFixed(2)})`);
    if (effectId === "motion" && st > 0) parts.push(`blur(${(st * 3.5).toFixed(2)}px) contrast(${(1 + 0.15 * st).toFixed(2)})`);
    return parts.join(" ");
  }

  /* Общий рендерер эффектов на Canvas (для фото и для экспорта видео — 100% паритет) */
  function clamp255(v) { return v < 0 ? 0 : (v > 255 ? 255 : v); }

  function applyCanvasEffectOverlay(g, w, h, effId, strength, vignetteVal) {
    const st = Math.max(0, Math.min(100, Number(strength || 50))) / 100;
    if (effId && effId !== "none" && st > 0) {
      if (effId === "cinema_bars") {
        const barH = Math.round(h * 0.125 * st);
        g.fillStyle = "#000";
        g.fillRect(0, 0, w, barH);
        g.fillRect(0, h - barH, w, barH);
      } else if (effId === "glow") {
        const grad = g.createRadialGradient(w / 2, h / 2, 0, w / 2, h / 2, Math.max(w, h) * 0.65);
        grad.addColorStop(0, `rgba(255,255,255,${(0.24 * st).toFixed(2)})`);
        grad.addColorStop(1, "rgba(255,255,255,0)");
        g.save();
        g.globalCompositeOperation = "screen";
        g.fillStyle = grad;
        g.fillRect(0, 0, w, h);
        g.restore();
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
        try {
          const snap = g.getImageData(0, 0, w, h);
          const out = g.createImageData(w, h);
          const shift = Math.max(2, Math.round(w * 0.016 * st));
          const sd = snap.data, od = out.data;
          for (let y = 0; y < h; y += 1) {
            const sliceOff = (y % 23 < 4) ? Math.round(Math.sin(y * 0.7) * shift * 1.4) : 0;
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
        } catch (_) {}
      } else if (effId === "noise" || effId === "grain") {
        try {
          const imgData = g.getImageData(0, 0, w, h);
          const d = imgData.data;
          const amp = (effId === "noise" ? 56 : 32) * st;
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
        } catch (_) {}
      } else if (effId === "distort") {
        const tmp = document.createElement("canvas");
        tmp.width = w; tmp.height = h;
        tmp.getContext("2d").drawImage(g.canvas, 0, 0);
        g.clearRect(0, 0, w, h);
        const amp = Math.max(2, w * 0.018 * st);
        for (let y = 0; y < h; y += 3) {
          const dx = Math.sin((y / h) * Math.PI * 6) * amp;
          g.drawImage(tmp, 0, y, w, 3, dx, y, w, 3);
        }
      }
    }
    if ((vignetteVal || 0) > 0) {
      const vg = g.createRadialGradient(w / 2, h / 2, Math.min(w, h) * 0.25, w / 2, h / 2, Math.max(w, h) * 0.72);
      vg.addColorStop(0, "rgba(0,0,0,0)");
      vg.addColorStop(1, `rgba(0,0,0,${Math.min(0.9, vignetteVal / 100).toFixed(2)})`);
      g.fillStyle = vg;
      g.fillRect(0, 0, w, h);
    }
  }

  /* Синтез реальных звуковых эффектов (SFX) в WAV Blob */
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
    const blockAlign = numCh * 2;
    const dataSize = len * blockAlign;
    const ab = new ArrayBuffer(44 + dataSize);
    const dv = new DataView(ab);
    const ws = (off, s) => { for (let i = 0; i < s.length; i += 1) dv.setUint8(off + i, s.charCodeAt(i)); };
    ws(0, "RIFF"); dv.setUint32(4, 36 + dataSize, true); ws(8, "WAVE");
    ws(12, "fmt "); dv.setUint32(16, 16, true); dv.setUint16(20, 1, true);
    dv.setUint16(22, numCh, true); dv.setUint32(24, sampleRate, true);
    dv.setUint32(28, sampleRate * blockAlign, true); dv.setUint16(32, blockAlign, true);
    dv.setUint16(34, 16, true); ws(36, "data"); dv.setUint32(40, dataSize, true);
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
      const t = i / sr, p = i / len;
      let v = 0;
      if (def.id === "whoosh") {
        const env = Math.sin(Math.PI * p);
        v = (Math.random() * 2 - 1) * env * 0.55 + Math.sin(2 * Math.PI * (140 + 420 * p) * t) * env * 0.25;
      } else if (def.id === "pop") {
        v = Math.sin(2 * Math.PI * (520 - 380 * p) * t) * Math.exp(-t * 28) * 0.85;
      } else if (def.id === "bass_drop") {
        v = Math.sin(2 * Math.PI * (120 * Math.pow(0.28, p)) * t) * Math.exp(-t * 2.6) * 0.9;
      } else if (def.id === "chime") {
        v = (Math.sin(2 * Math.PI * 880 * t) * 0.5 + Math.sin(2 * Math.PI * 1320 * t) * 0.35) * Math.exp(-t * 4.2);
      } else if (def.id === "glitch") {
        const freq = 180 + ((Math.floor(p * 14) * 271) % 900);
        v = ((Math.sin(2 * Math.PI * freq * t) > 0 ? 1 : -1) * 0.4 + (Math.random() * 2 - 1) * 0.3) * (1 - p);
      } else if (def.id === "riser") {
        v = Math.sin(2 * Math.PI * (120 + 1100 * p * p) * t) * Math.pow(p, 1.5) * 0.65;
      }
      data[i] = Math.max(-1, Math.min(1, v));
    }
    return {
      blob: audioBufferToWavBlob({ numberOfChannels: 1, sampleRate: sr, length: len, getChannelData: () => data }),
      duration: def.dur,
      name: def.name,
    };
  }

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
        const start = i * step, end = Math.min(ch.length, start + step);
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


  /* CapCut-уровень: библиотека шрифтов, шаблонов, эффектов, пузырьков и рендерер текста */
  const TEXT_FONTS = [
    { id: "system-ui, -apple-system, sans-serif", name: "Стандарт" },
    { id: "Impact, 'Arial Black', sans-serif", name: "Плакат" },
    { id: "Georgia, 'Times New Roman', serif", name: "Классика" },
    { id: "'Courier New', monospace", name: "Моно" },
    { id: "'Trebuchet MS', sans-serif", name: "Модерн" },
    { id: "Verdana, Geneva, sans-serif", name: "Широкий" },
    { id: "'Palatino Linotype', Georgia, serif", name: "Кино" },
    { id: "'Comic Sans MS', cursive", name: "Рукописный" },
    { id: "Tahoma, sans-serif", name: "Чёткий" },
    { id: "'Segoe UI', Helvetica, Arial, sans-serif", name: "Минимал" },
  ];

  const TEXT_EFFECTS = [
    { id: "none", name: "Нет" },
    { id: "neon", name: "Неон" },
    { id: "shadow3d", name: "3D-тень" },
    { id: "glitch", name: "Глитч RGB" },
    { id: "gold", name: "Золото" },
    { id: "cyber", name: "Кибер" },
    { id: "outline", name: "Контур" },
    { id: "fire", name: "Огонь" },
  ];

  const TEXT_BUBBLES = [
    { id: "none", name: "Нет" },
    { id: "classic", name: "Плашка" },
    { id: "pill", name: "Капсула" },
    { id: "speech", name: "Облако речи" },
    { id: "thought", name: "Мысль" },
    { id: "tape", name: "Стикер" },
    { id: "neon_box", name: "Неон-рамка" },
    { id: "comic", name: "Комикс" },
  ];

  const TEXT_TEMPLATES = [
    {
      id: "headline", name: "Заголовок",
      patch: { font: TEXT_FONTS[1].id, fontSize: 42, color: "#ffffff", strokeWidth: 3, strokeColor: "#000000", shadow: true, gradientOn: false, effect: "none", bubble: "none", bgOpacity: 0, animIn: "zoom_in" },
    },
    {
      id: "youtube", name: "YouTube",
      patch: { font: TEXT_FONTS[0].id, fontSize: 32, color: "#ffffff", strokeWidth: 0, shadow: false, gradientOn: false, effect: "none", bubble: "classic", bgColor: "#e11d48", bgOpacity: 0.92, bgRadius: 10, bgPadding: 10, animIn: "slide_up" },
    },
    {
      id: "cyber_neon", name: "Кибер Неон",
      patch: { font: TEXT_FONTS[4].id, fontSize: 38, color: "#38bdf8", gradientOn: true, gradColor1: "#38bdf8", gradColor2: "#ec4899", glowBlur: 18, glowColor: "#38bdf8", strokeWidth: 1, strokeColor: "#0f172a", effect: "neon", bubble: "neon_box", bgColor: "#090d16", bgOpacity: 0.55, animIn: "fade" },
    },
    {
      id: "cinema", name: "Кино Титры",
      patch: { font: TEXT_FONTS[6].id, fontSize: 30, color: "#f8fafc", letterSpacing: 4, lineHeight: 1.35, shadow: true, strokeWidth: 0, gradientOn: false, effect: "none", bubble: "none", bgOpacity: 0, animIn: "typewriter" },
    },
    {
      id: "gold_lux", name: "Золото",
      patch: { font: TEXT_FONTS[2].id, fontSize: 40, gradientOn: true, gradColor1: "#fef08a", gradColor2: "#d97706", strokeWidth: 2, strokeColor: "#451a03", shadow: true, effect: "gold", bubble: "none", bgOpacity: 0, animIn: "zoom_in" },
    },
    {
      id: "comic_pop", name: "Комикс",
      patch: { font: TEXT_FONTS[1].id, fontSize: 34, color: "#111827", strokeWidth: 0, shadow: false, gradientOn: false, effect: "none", bubble: "comic", bgColor: "#facc15", bgOpacity: 1, bgRadius: 12, bgPadding: 12, animIn: "bounce" },
    },
    {
      id: "speech_note", name: "Реплика",
      patch: { font: TEXT_FONTS[0].id, fontSize: 28, color: "#0f172a", strokeWidth: 0, shadow: false, gradientOn: false, effect: "none", bubble: "speech", bgColor: "#ffffff", bgOpacity: 0.96, bgRadius: 14, bgPadding: 12, animIn: "bounce" },
    },
    {
      id: "minimal_pill", name: "Бейдж",
      patch: { font: TEXT_FONTS[9].id, fontSize: 26, color: "#ffffff", letterSpacing: 1, strokeWidth: 0, shadow: false, gradientOn: false, effect: "none", bubble: "pill", bgColor: "#111827", bgOpacity: 0.85, bgRadius: 99, bgPadding: 10, animIn: "slide_left" },
    },
  ];

  function createDefaultTextProps(overrides) {
    return Object.assign({
      text: "Новый текст",
      font: TEXT_FONTS[0].id,
      fontSize: 34,
      color: "#ffffff",
      gradientOn: false,
      gradColor1: "#38bdf8",
      gradColor2: "#a855f7",
      opacity: 1,
      align: "center",
      lineHeight: 1.25,
      letterSpacing: 0,
      maxWidthPct: 86,
      strokeColor: "#000000",
      strokeWidth: 2,
      shadow: true,
      glowColor: "#38bdf8",
      glowBlur: 0,
      bgColor: "#000000",
      bgOpacity: 0,
      bgRadius: 10,
      bgPadding: 10,
      rotate: 0,
      curve: 0,
      effect: "none",
      bubble: "none",
      animIn: "fade",
      animOut: "none",
      animCombo: "none",
      animDur: 0.6,
      animDelay: 0,
      animEasing: "easeOut",
      comboSpeed: 1,
      visible: true,
      locked: false,
    }, overrides || {});
  }

  function applyTextEffectPreset(tx, effId) {
    tx.effect = effId;
    if (effId === "none") {
      tx.glowBlur = 0; tx.gradientOn = false;
    } else if (effId === "neon") {
      tx.glowColor = tx.color || "#38bdf8"; tx.glowBlur = 18; tx.strokeWidth = 1; tx.strokeColor = "#ffffff";
    } else if (effId === "shadow3d") {
      tx.shadow = true; tx.strokeWidth = 2; tx.strokeColor = "#0f172a"; tx.glowBlur = 0;
    } else if (effId === "glitch") {
      tx.shadow = true; tx.glowColor = "#ec4899"; tx.glowBlur = 10; tx.strokeWidth = 1; tx.strokeColor = "#22d3ee";
    } else if (effId === "gold") {
      tx.gradientOn = true; tx.gradColor1 = "#fef08a"; tx.gradColor2 = "#d97706"; tx.strokeWidth = 2; tx.strokeColor = "#451a03"; tx.shadow = true;
    } else if (effId === "cyber") {
      tx.gradientOn = true; tx.gradColor1 = "#38bdf8"; tx.gradColor2 = "#f472b6"; tx.glowColor = "#f472b6"; tx.glowBlur = 16;
    } else if (effId === "outline") {
      tx.strokeWidth = Math.max(3, tx.strokeWidth || 3); tx.strokeColor = tx.color || "#ffffff"; tx.glowBlur = 0;
    } else if (effId === "fire") {
      tx.gradientOn = true; tx.gradColor1 = "#fde047"; tx.gradColor2 = "#ef4444"; tx.glowColor = "#f97316"; tx.glowBlur = 16;
    }
  }

  function hexAlpha(hex, a) {
    const h = String(hex || "#000000").replace("#", "");
    const n = parseInt(h.length === 3 ? h.split("").map((c) => c + c).join("") : h, 16) || 0;
    return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${Math.max(0, Math.min(1, Number(a) || 0)).toFixed(2)})`;
  }

  function getVisibleTextForTime(tx, localT) {
    const raw = String(tx.text || "");
    if (tx.animIn === "typewriter" && typeof localT === "number") {
      const delay = Math.max(0, Number(tx.animDelay) || 0);
      const aDur = Math.max(0.2, Number(tx.animDur) || 0.8);
      const p = Math.max(0, Math.min(1, (localT - delay) / aDur));
      const count = Math.ceil(raw.length * p);
      return raw.slice(0, count);
    }
    return raw;
  }

  function wrapLinesCanvas(g, text, maxPx, letterSp) {
    const out = [];
    const paras = String(text || "").split("\n");
    const measure = (str) => g.measureText(str).width + Math.max(0, str.length - 1) * letterSp;
    paras.forEach((p) => {
      if (!maxPx || measure(p) <= maxPx) { out.push(p); return; }
      const words = p.split(/\s+/);
      let line = "";
      words.forEach((w) => {
        const cand = line ? `${line} ${w}` : w;
        if (measure(cand) <= maxPx || !line) line = cand;
        else { out.push(line); line = w; }
      });
      if (line) out.push(line);
    });
    return out.length ? out : [""];
  }

  /* Универсальный Canvas-рендерер текста для фоторедактора и экспорта видео (100% соответствие всем настройкам) */
  function drawRichTextOnCanvas(g, tx, outW, outH, localT, dur) {
    const visibleText = getVisibleTextForTime(tx, localT);
    if (!visibleText && tx.animIn === "typewriter") return;

    const anim = (typeof localT === "number" && typeof dur === "number")
      ? evalObjectAnimation(tx, localT, Math.max(0.1, dur))
      : { dx: 0, dy: 0, scale: 1, rotate: 0, opacity: 1 };

    const scaleK = outW / 420;
    const fs = Math.max(12, Math.round((tx.fontSize || 34) * scaleK));
    const lh = fs * (Number(tx.lineHeight) || 1.25);
    const lsp = (Number(tx.letterSpacing) || 0) * scaleK;
    const maxW = outW * (Math.max(25, Math.min(100, Number(tx.maxWidthPct) || 86)) / 100);

    g.save();
    g.globalAlpha = Math.max(0, Math.min(1, Number(tx.opacity ?? 1) * anim.opacity));
    const cx = ((tx.x ?? 0.5) + anim.dx / 100) * outW;
    const cy = ((tx.y ?? 0.5) + anim.dy / 100) * outH;
    g.translate(cx, cy);
    g.rotate((((tx.rotate || 0) + anim.rotate) * Math.PI) / 180);
    const sc = (tx.scale || 1) * anim.scale;
    g.scale(sc, sc);
    g.font = `800 ${fs}px ${tx.font || TEXT_FONTS[0].id}`;
    g.textBaseline = "middle";

    const lines = wrapLinesCanvas(g, visibleText, maxW, lsp);
    const measureLine = (str) => g.measureText(str).width + Math.max(0, str.length - 1) * lsp;
    let boxW = 0;
    lines.forEach((l) => { boxW = Math.max(boxW, measureLine(l)); });
    const boxH = lines.length * lh;
    const pad = Math.max(4, (Number(tx.bgPadding) || 10) * scaleK);

    /* Фон / Пузырёк */
    const bubble = tx.bubble || "none";
    const bgOp = Number(tx.bgOpacity) || 0;
    const hasBubble = bubble !== "none" || bgOp > 0.01;
    if (hasBubble) {
      const rw = boxW + pad * 2.2;
      const rh = boxH + pad * 1.6;
      const rad = bubble === "pill" ? rh / 2 : (bubble === "classic" || bubble === "speech" || bubble === "comic" ? Math.max(6, (Number(tx.bgRadius) || 10) * scaleK) : (Number(tx.bgRadius) || 10) * scaleK);
      const fillAlpha = bgOp > 0.01 ? bgOp : (bubble === "neon_box" ? 0.45 : 0.9);
      g.save();
      if (bubble === "tape") g.rotate(-0.04);
      if (bubble === "comic") {
        g.fillStyle = "#000000";
        g.beginPath(); g.roundRect(-rw / 2 + 5 * scaleK, -rh / 2 + 5 * scaleK, rw, rh, rad); g.fill();
      }
      g.fillStyle = hexAlpha(tx.bgColor || (bubble === "speech" || bubble === "thought" ? "#ffffff" : "#111827"), fillAlpha);
      g.beginPath();
      g.roundRect(-rw / 2, -rh / 2, rw, rh, rad);
      g.fill();
      if (bubble === "speech") {
        g.beginPath();
        g.moveTo(-rw * 0.16, rh / 2 - 1);
        g.lineTo(-rw * 0.28, rh / 2 + 12 * scaleK);
        g.lineTo(-rw * 0.02, rh / 2 - 1);
        g.closePath();
        g.fill();
      } else if (bubble === "thought") {
        g.beginPath(); g.arc(-rw * 0.2, rh / 2 + 7 * scaleK, 5 * scaleK, 0, Math.PI * 2); g.fill();
        g.beginPath(); g.arc(-rw * 0.28, rh / 2 + 15 * scaleK, 3 * scaleK, 0, Math.PI * 2); g.fill();
      } else if (bubble === "neon_box") {
        g.strokeStyle = tx.glowColor || "#38bdf8";
        g.lineWidth = Math.max(2, 2.2 * scaleK);
        g.shadowColor = tx.glowColor || "#38bdf8";
        g.shadowBlur = 12 * scaleK;
        g.stroke();
      } else if (bubble === "comic") {
        g.strokeStyle = "#000000";
        g.lineWidth = Math.max(2, 2.8 * scaleK);
        g.stroke();
      }
      g.restore();
    }

    /* Заливка (цвет или градиент) */
    let fillStyle = tx.color || "#ffffff";
    if (tx.gradientOn) {
      const grad = g.createLinearGradient(-boxW / 2, -boxH / 2, boxW / 2, boxH / 2);
      grad.addColorStop(0, tx.gradColor1 || "#38bdf8");
      grad.addColorStop(1, tx.gradColor2 || "#a855f7");
      fillStyle = grad;
    }

    const drawSingleLine = (str, yPos) => {
      const wLine = measureLine(str);
      let startX = -wLine / 2;
      if (tx.align === "left") startX = -boxW / 2;
      else if (tx.align === "right") startX = boxW / 2 - wLine;

      /* Кривая / дуга текста */
      const curveVal = Number(tx.curve) || 0;
      if (Math.abs(curveVal) >= 5 && str.length > 1) {
        const radius = Math.max(fs * 1.4, (outW * 1.35) / (Math.abs(curveVal) / 18));
        const sign = curveVal > 0 ? 1 : -1;
        const totalAngle = wLine / radius;
        let curAng = -totalAngle / 2;
        for (let i = 0; i < str.length; i += 1) {
          const ch = str[i];
          const cw = g.measureText(ch).width + lsp;
          const midAng = curAng + (cw / 2) / radius;
          g.save();
          g.translate(0, yPos + sign * radius);
          g.rotate(sign * midAng);
          g.translate(0, -sign * radius);
          paintGlyph(g, ch, 0, 0, tx, fillStyle, scaleK, fs);
          g.restore();
          curAng += cw / radius;
        }
        return;
      }

      if (Math.abs(lsp) > 0.2) {
        let curX = startX;
        for (let i = 0; i < str.length; i += 1) {
          const ch = str[i];
          const cw = g.measureText(ch).width;
          paintGlyph(g, ch, curX + cw / 2, yPos, tx, fillStyle, scaleK, fs);
          curX += cw + lsp;
        }
      } else {
        g.textAlign = "center";
        paintGlyph(g, str, startX + wLine / 2, yPos, tx, fillStyle, scaleK, fs);
      }
    };

    lines.forEach((line, idx) => {
      const ly = (idx - (lines.length - 1) / 2) * lh;
      drawSingleLine(line, ly);
    });
    g.restore();
  }

  function paintGlyph(g, str, x, y, tx, fillStyle, scaleK, fs) {
    g.textAlign = "center";
    if (tx.effect === "glitch") {
      g.fillStyle = "rgba(34,211,238,0.85)";
      g.fillText(str, x - 2.5 * scaleK, y);
      g.fillStyle = "rgba(244,63,94,0.85)";
      g.fillText(str, x + 2.5 * scaleK, y);
    } else if (tx.effect === "shadow3d") {
      g.fillStyle = "rgba(15,23,42,0.9)";
      for (let d = 1; d <= 4; d += 1) g.fillText(str, x + d * 1.4 * scaleK, y + d * 1.4 * scaleK);
    }
    g.save();
    if ((tx.glowBlur || 0) > 0) {
      g.shadowColor = tx.glowColor || "#38bdf8";
      g.shadowBlur = tx.glowBlur * scaleK;
    } else if (tx.shadow) {
      g.shadowColor = "rgba(0,0,0,0.8)";
      g.shadowBlur = Math.max(4, fs * 0.22);
      g.shadowOffsetY = Math.max(2, fs * 0.08);
    }
    if ((tx.strokeWidth || 0) > 0) {
      g.lineWidth = tx.strokeWidth * scaleK;
      g.strokeStyle = tx.strokeColor || "#000000";
      g.lineJoin = "round";
      g.strokeText(str, x, y);
    }
    if (tx.effect !== "outline") {
      g.fillStyle = fillStyle;
      g.fillText(str, x, y);
    }
    g.restore();
  }

  window.FrankPhotoStudioCore = {
    icon,
    saveProject,
    loadProject,
    deleteProject,
    listProjects,
    COLOR_CONTROLS,
    defaultColorState,
    FILTERS,
    EFFECTS,
    TRANSITIONS,
    ANIM_IN,
    ANIM_OUT,
    ANIM_COMBO,
    EASINGS,
    applyEasing,
    evalObjectAnimation,
    computeEffectiveColor,
    buildCssFilterFromColor,
    applyCanvasEffectOverlay,
    BUILTIN_SFX,
    synthesizeSfxBlob,
    extractWaveformPeaks,
    TEXT_FONTS,
    TEXT_EFFECTS,
    TEXT_BUBBLES,
    TEXT_TEMPLATES,
    createDefaultTextProps,
    applyTextEffectPreset,
    getVisibleTextForTime,
    drawRichTextOnCanvas,
  };
})();
