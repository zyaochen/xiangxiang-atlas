/* 想想的世界地图游历馆 v1.0 · 零广告离线 PWA 交互引擎 */
(function () {
  "use strict";

  const DATA = window.ATLAS_DATA;
  if (!DATA || !Array.isArray(DATA.places)) return;

  const PLACES = DATA.places;
  const RECORDS = DATA.records || [];
  const SVG_ASSETS = DATA.svgAssets || [];
  const BY_ID = Object.fromEntries(PLACES.map((p) => [p.id, p]));

  const SHELL_CACHE = "xiangxiang-atlas-shell-v11";
  const MEDIA_CACHE = "xiangxiang-atlas-media-v1";
  const PROFILE_KEY = "xiangxiang_atlas_profile_v1";
  const IDB_NAME = "xiangxiang_atlas_photos_v1";
  const IDB_STORE = "place_photos";

  // ---------- Local Private Profile (zero upload, full JSON backup) ----------
  function loadProfile() {
    const base = {
      version: "1.0",
      age_band: "age3",
      night_mode: false,
      theme_mode: "day",
      font_size: "md",
      sfx_enabled: true,
      map_scope: "china",
      visited_places: {},
      quiz_done: [],
    };
    try {
      const raw = localStorage.getItem(PROFILE_KEY);
      if (!raw) return base;
      const saved = JSON.parse(raw);
      return {
        ...base,
        ...saved,
        visited_places: saved.visited_places && typeof saved.visited_places === "object" ? saved.visited_places : {},
        quiz_done: Array.isArray(saved.quiz_done) ? saved.quiz_done : [],
      };
    } catch (_) {
      return base;
    }
  }
  const profile = loadProfile();
  function saveProfile() {
    try {
      localStorage.setItem(PROFILE_KEY, JSON.stringify(profile));
    } catch (_) {
      /* ignore */
    }
  }

  // ---------- Lightweight chime ----------
  let audioCtx = null;
  function playChime(kind) {
    if (!profile.sfx_enabled) return;
    try {
      const Ctx = window.AudioContext || window.webkitAudioContext;
      if (!Ctx) return;
      if (!audioCtx) audioCtx = new Ctx();
      const t0 = audioCtx.currentTime;
      const seq =
        kind === "win"
          ? [[523.25, 0], [659.25, 0.08], [783.99, 0.16]]
          : kind === "err"
            ? [[220, 0], [196, 0.1]]
            : [[659.25, 0]];
      seq.forEach(([f, d]) => {
        const osc = audioCtx.createOscillator();
        const gain = audioCtx.createGain();
        osc.type = "triangle";
        osc.frequency.value = f;
        gain.gain.setValueAtTime(0.12, t0 + d);
        gain.gain.exponentialRampToValueAtTime(0.001, t0 + d + 0.18);
        osc.connect(gain);
        gain.connect(audioCtx.destination);
        osc.start(t0 + d);
        osc.stop(t0 + d + 0.19);
      });
    } catch (_) {
      /* ignore */
    }
  }

  // ---------- Gentle Neural Voice + Smart Speech Engine ----------
  let voicePlayer = null;
  let cachedVoices = [];
  let speakSeq = 0;
  function refreshVoices() {
    if (!("speechSynthesis" in window)) return;
    try { cachedVoices = window.speechSynthesis.getVoices() || []; } catch (_) { cachedVoices = []; }
  }
  if ("speechSynthesis" in window) {
    refreshVoices();
    try { window.speechSynthesis.addEventListener("voiceschanged", refreshVoices); } catch (_) {}
  }
  function pickGentleVoice(lang) {
    if (!cachedVoices.length) refreshVoices();
    const pref = (lang || "zh-CN").toLowerCase().slice(0, 2);
    const pool = cachedVoices.filter((v) => (v.lang || "").toLowerCase().startsWith(pref));
    if (!pool.length) return null;
    const ranks = pref === "zh"
      ? [/xiaoxiao/i, /yunxi/i, /tingting.*enhanced|tingting.*premium/i, /ting-?ting/i, /siri/i, /google.*普通话|google.*中文/i]
      : [/jenny/i, /aria/i, /samantha.*enhanced|samantha/i, /siri/i, /google us english/i];
    for (const rx of ranks) {
      const hit = pool.find((v) => rx.test(v.name || ""));
      if (hit) return hit;
    }
    return pool.find((v) => !/compact|novelty|bad|boing|albert/i.test(v.name || "")) || pool[0];
  }
  function playVoiceClip(stem, onEnd = null) {
    stopAllAudio();
    try {
      voicePlayer = new Audio(`./audio/voice/${stem}.mp3`);
      voicePlayer.volume = 0.92;
      if (onEnd) { voicePlayer.onended = onEnd; voicePlayer.onerror = onEnd; }
      voicePlayer.play().catch(() => { if (onEnd) onEnd(); });
    } catch (_) { if (onEnd) onEnd(); }
  }
  function splitChunks(text) {
    const clean = String(text || "").replace(/\s+/g, " ").trim();
    if (!clean) return [];
    const parts = clean.split(/(?<=[。！？!?；;\n])/).map((s) => s.trim()).filter(Boolean);
    const out = [];
    for (const p of parts) {
      if (p.length <= 85) out.push(p);
      else for (let i = 0; i < p.length; i += 80) out.push(p.slice(i, i + 80));
    }
    return out.length ? out : [clean];
  }
  function speakText(text, lang = "zh-CN", rate = 0.88, onEnd = null) {
    stopAllAudio();
    if (!("speechSynthesis" in window)) {
      if (onEnd) onEnd();
      return;
    }
    const chunks = splitChunks(text);
    if (!chunks.length) { if (onEnd) onEnd(); return; }
    const seq = ++speakSeq;
    const chosen = pickGentleVoice(lang);
    let idx = 0;
    const next = () => {
      if (seq !== speakSeq) return;
      if (idx >= chunks.length) { if (onEnd) onEnd(); return; }
      const u = new SpeechSynthesisUtterance(chunks[idx++]);
      u.lang = lang;
      if (chosen) u.voice = chosen;
      u.rate = rate;
      u.pitch = 1.0;
      u.onend = next;
      u.onerror = next;
      window.speechSynthesis.speak(u);
    };
    next();
  }
  function stopAllAudio() {
    speakSeq += 1;
    if (voicePlayer) {
      try { voicePlayer.pause(); voicePlayer.currentTime = 0; } catch (_) {}
      voicePlayer = null;
    }
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
  }

  // ---------- Helpers ----------
  function esc(str) {
    return String(str ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;");
  }
  function formatKm(km) {
    if (km <= 0) return "就在家门口北京";
    return `${km.toLocaleString("zh-CN")} 公里`;
  }
  function placeTime(offset) {
    const now = new Date();
    const utc = now.getTime() + now.getTimezoneOffset() * 60000;
    const localMs = utc + (8 + Number(offset || 0)) * 3600000;
    const d = new Date(localMs);
    const hh = d.getHours();
    const mm = String(d.getMinutes()).padStart(2, "0");
    const label = hh >= 6 && hh < 18 ? "☀️ 白天" : "🌙 夜晚";
    return { hh, text: `${String(hh).padStart(2, "0")}:${mm}`, label };
  }

  // ---------- IndexedDB kid photos (private, local-only) ----------
  function openPhotoDB() {
    return new Promise((resolve, reject) => {
      const req = indexedDB.open(IDB_NAME, 1);
      req.onupgradeneeded = (ev) => {
        ev.target.result.createObjectStore(IDB_STORE);
      };
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => reject(req.error);
    });
  }
  async function getPlacePhoto(placeId) {
    try {
      const db = await openPhotoDB();
      return await new Promise((resolve) => {
        const tx = db.transaction(IDB_STORE, "readonly");
        const rq = tx.objectStore(IDB_STORE).get(placeId);
        rq.onsuccess = () => resolve(rq.result || null);
        rq.onerror = () => resolve(null);
      });
    } catch (_) {
      return null;
    }
  }
  async function savePlacePhoto(placeId, dataUrl) {
    const db = await openPhotoDB();
    return await new Promise((resolve, reject) => {
      const tx = db.transaction(IDB_STORE, "readwrite");
      tx.objectStore(IDB_STORE).put(dataUrl, placeId);
      tx.oncomplete = () => resolve(true);
      tx.onerror = () => reject(tx.error);
    });
  }
  async function deletePlacePhoto(placeId) {
    const db = await openPhotoDB();
    return await new Promise((resolve, reject) => {
      const tx = db.transaction(IDB_STORE, "readwrite");
      tx.objectStore(IDB_STORE).delete(placeId);
      tx.oncomplete = () => resolve(true);
      tx.onerror = () => reject(tx.error);
    });
  }
  function resizeFileToDataUrl(file, maxW = 640) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onerror = () => reject(new Error("读取图片失败"));
      reader.onload = () => {
        const img = new Image();
        img.onerror = () => reject(new Error("图片解码失败"));
        img.onload = () => {
          const scale = Math.min(1, maxW / Math.max(img.width, img.height));
          const canvas = document.createElement("canvas");
          canvas.width = Math.round(img.width * scale);
          canvas.height = Math.round(img.height * scale);
          canvas.getContext("2d").drawImage(img, 0, 0, canvas.width, canvas.height);
          resolve(canvas.toDataURL("image/jpeg", 0.82));
        };
        img.src = reader.result;
      };
      reader.readAsDataURL(file);
    });
  }

  // ---------- Eye-Care Theme (Day / Sepia / Night), Font Size & SFX ----------
  const btnNight = document.getElementById("btn-night");
  const THEMES = ["day", "sepia", "night"];
  const THEME_LABELS = { day: "☀️ 暖纸", sepia: "📜 暖杏护眼", night: "🌙 柔和暗夜" };
  function currentTheme() {
    if (window.XXCore) return window.XXCore.getShared().theme;
    if (profile.theme_mode && THEMES.includes(profile.theme_mode)) return profile.theme_mode;
    return profile.night_mode ? "night" : "day";
  }
  function applyTheme() {
    const mode = currentTheme();
    document.body.classList.toggle("sepia", mode === "sepia");
    document.body.classList.toggle("night", mode === "night");
    btnNight.textContent = THEME_LABELS[mode];
  }
  btnNight.addEventListener("click", () => {
    const idx = THEMES.indexOf(currentTheme());
    const next = THEMES[(idx + 1) % THEMES.length];
    profile.theme_mode = next;
    profile.night_mode = next === "night";
    saveProfile();
    if (window.XXCore) window.XXCore.setShared({ theme: next });
    applyTheme();
  });
  applyTheme();

  const btnFont = document.getElementById("btn-font-size");
  const FONTS = ["md", "lg", "xl"];
  const FONT_LABELS = { md: "A 标准字", lg: "A+ 大字", xl: "A++ 特大字" };
  function applyFont() {
    const raw = window.XXCore ? window.XXCore.getShared().font : profile.font_size;
    const sz = FONTS.includes(raw) ? raw : "md";
    document.body.classList.toggle("font-lg", sz === "lg");
    document.body.classList.toggle("font-xl", sz === "xl");
    if (btnFont) btnFont.textContent = FONT_LABELS[sz];
  }
  if (btnFont) {
    btnFont.addEventListener("click", () => {
      const cur = window.XXCore ? window.XXCore.getShared().font : profile.font_size;
      const idx = FONTS.indexOf(FONTS.includes(cur) ? cur : "md");
      profile.font_size = FONTS[(idx + 1) % FONTS.length];
      saveProfile();
      if (window.XXCore) window.XXCore.setShared({ font: profile.font_size });
      applyFont();
    });
  }
  applyFont();

  const btnSfx = document.getElementById("btn-sfx");
  function applySfx() {
    btnSfx.textContent = profile.sfx_enabled ? "🔔 音效：开" : "🔕 音效：关";
  }
  btnSfx.addEventListener("click", () => {
    profile.sfx_enabled = !profile.sfx_enabled;
    saveProfile();
    applySfx();
    if (profile.sfx_enabled) playChime("tap");
  });
  applySfx();

  const btnRandom = document.getElementById("btn-random");
  btnRandom.addEventListener("click", () => {
    playChime("tap");
    const pick = PLACES[Math.floor(Math.random() * PLACES.length)];
    openDetailModal(pick.id);
  });

  // Tonight 3-min quick pick strip
  (function renderTonightPick() {
    const box = document.getElementById("tonight-strip");
    if (!box || !PLACES.length) return;
    const pool = PLACES.filter((p) => p.scope === profile.map_scope);
    const daySeed = Math.floor(Date.now() / 86400000);
    const pick = (pool.length ? pool : PLACES)[daySeed % (pool.length || PLACES.length)];
    box.innerHTML = `
      <span>✨ <strong>今晚 3 分钟环球游</strong>：${esc(pick.name)}（${esc(pick.en)}）· ${esc(pick.landmark)}</span>
      <span style="display:flex;gap:0.45rem;flex-wrap:wrap;">
        <button id="btn-tonight-open" class="primary-btn" type="button" style="padding:0.34rem 0.78rem;font-size:0.8rem;">立刻打开看 →</button>
        <button id="btn-tonight-quiz" class="pill-btn" type="button" style="padding:0.34rem 0.72rem;font-size:0.8rem;">🎯 看图猜一题</button>
      </span>`;
    document.getElementById("btn-tonight-open").addEventListener("click", () => openDetailModal(pick.id));
    document.getElementById("btn-tonight-quiz").addEventListener("click", () => {
      switchTab("quiz");
      nextQuizQuestion();
    });
  })();

  // Cross-museum cumulative 15-min eye-rest reminder
  if (window.XXCore) {
    window.XXCore.startEyeTimer({
      pillContainer: document.querySelector(".topbar-actions"),
      tip: "抱想想看看窗外远处 20 秒，或去「🖨️ A4 打印中心」打出来贴在墙上慢慢看吧。",
    });
  }

  // 1-Click full offline pack (dual-cache: shell + persistent media)
  const btnOffline = document.getElementById("btn-offline-pack");
  let offlineBusy = false;
  btnOffline.addEventListener("click", async () => {
    if (offlineBusy) return;
    offlineBusy = true;
    const shellUrls = [
      "./",
      "./index.html",
      "./style.css",
      "./xx_core.css",
      "./xx_core.js",
      "./data.js",
      "./app.js",
      "./manifest.json",
      "./icons/icon-192.png",
      "./icons/apple-touch-icon.png",
    ];
    const mediaUrls = [
      ...PLACES.map((p) => p.photo),
      ...SVG_ASSETS,
    ];
    try {
      if (window.XXCore) {
        await window.XXCore.downloadOfflinePack({
          shellCacheName: SHELL_CACHE,
          mediaCacheName: MEDIA_CACHE,
          shellUrls,
          mediaUrls,
          button: btnOffline,
          onDone: () => playChime("win"),
        });
      }
    } finally {
      offlineBusy = false;
    }
  });

  // ---------- UI State ----------
  const state = {
    tab: "explore",
    scope: "all",
    region: "all",
    query: "",
    quizCurrent: null,
    quizStreak: 0,
    currentModalId: null,
    printMode: "bingo",
    printScope: "china",
    printFlashSeed: 0,
  };

  const CHINA_REGIONS = ["华北", "东北", "华东", "华中", "华南", "西南", "西北"];
  const WORLD_REGIONS = ["亚洲", "亚洲/欧洲", "欧洲", "欧洲/亚洲", "非洲", "北美洲", "北美洲（丹麦自治领）", "南美洲", "大洋洲", "南极与北极"];

  // ---------- Tabs ----------
  const tabBtns = [...document.querySelectorAll(".tab-btn")];
  const panels = {
    explore: document.getElementById("panel-explore"),
    footprint: document.getElementById("panel-footprint"),
    clock: document.getElementById("panel-clock"),
    greetings: document.getElementById("panel-greetings"),
    quiz: document.getElementById("panel-quiz"),
    passport: document.getElementById("panel-passport"),
    print: document.getElementById("panel-print"),
  };
  function switchTab(tab) {
    if (!panels[tab]) tab = "explore";
    state.tab = tab;
    tabBtns.forEach((b) => b.classList.toggle("active", b.dataset.tab === tab));
    Object.entries(panels).forEach(([k, el]) => el.classList.toggle("active", k === tab));
    if (tab === "footprint") renderFootprintMap();
    if (tab === "clock") renderEarthClock();
    if (tab === "greetings") renderGreetingsWall();
    if (tab === "quiz" && !state.quizCurrent) nextQuizQuestion();
    if (tab === "passport") renderPassport();
    if (tab === "print") renderPrintPreview();
  }
  tabBtns.forEach((b) => b.addEventListener("click", () => switchTab(b.dataset.tab)));

  // ---------- Age pills ----------
  const ageBtns = [...document.querySelectorAll(".age-pill")];
  function applyAgeUI() {
    ageBtns.forEach((b) => b.classList.toggle("active", b.dataset.age === profile.age_band));
  }
  ageBtns.forEach((b) => {
    b.addEventListener("click", () => {
      profile.age_band = b.dataset.age;
      saveProfile();
      applyAgeUI();
      playChime("tap");
      renderExplore();
      if (state.currentModalId) openDetailModal(state.currentModalId);
    });
  });
  applyAgeUI();

  // ---------- TAB 1: Explore ----------
  function renderScopeChips() {
    const wrap = document.getElementById("scope-chips");
    const opts = [["all", "🌏 全部"], ["china", "🇨🇳 中国 34 省"], ["world", "🌍 世界 48 国"]];
    wrap.innerHTML = opts
      .map(([k, lbl]) => `<button class="chip ${state.scope === k ? "active" : ""}" data-scope="${k}" type="button">${lbl}</button>`)
      .join("");
    wrap.querySelectorAll(".chip").forEach((b) =>
      b.addEventListener("click", () => {
        state.scope = b.dataset.scope;
        playChime("tap");
        renderScopeChips();
        renderRegionChips();
        renderExplore();
      })
    );
  }

  function allRegions() {
    if (state.scope === "china") return ["all", ...CHINA_REGIONS];
    if (state.scope === "world") return ["all", ...WORLD_REGIONS];
    return ["all", ...CHINA_REGIONS.slice(0, 3), ...WORLD_REGIONS.slice(0, 5)];
  }

  function renderRegionChips() {
    const wrap = document.getElementById("region-chips");
    const list = allRegions();
    wrap.innerHTML = list
      .map(
        (r) =>
          `<button class="chip ${state.region === r ? "active" : ""}" data-region="${esc(r)}" type="button">${r === "all" ? "全部片区" : esc(r)}</button>`
      )
      .join("");
    wrap.querySelectorAll(".chip").forEach((b) =>
      b.addEventListener("click", () => {
        state.region = b.dataset.region;
        playChime("tap");
        renderRegionChips();
        renderExplore();
      })
    );
  }

  function filteredPlaces() {
    return PLACES.filter((p) => {
      if (state.scope !== "all" && p.scope !== state.scope) return false;
      if (state.region !== "all" && p.region !== state.region) return false;
      if (state.query) {
        const hay = `${p.code} ${p.name} ${p.pinyin} ${p.en} ${p.region} ${p.hub} ${p.landmark} ${p.food} ${p.greeting} ${p.fun_fact}`.toLowerCase();
        if (!hay.includes(state.query)) return false;
      }
      return true;
    });
  }

  function renderExplore() {
    renderScopeChips();
    const list = filteredPlaces();
    const visitedCount = Object.keys(profile.visited_places).length;
    document.getElementById("explore-count").textContent = `当前显示 ${list.length} / ${PLACES.length} 处目的地`;
    document.getElementById("passport-mini-stat").textContent = `🛂 旅行护照已点亮 ${visitedCount} / ${PLACES.length} 个足迹`;

    const grid = document.getElementById("entry-grid");
    if (!list.length) {
      grid.innerHTML = `<div class="filter-box" style="grid-column:1/-1;text-align:center;">没有找到匹配的地方，点「重置」看看全部 ${PLACES.length} 处目的地吧！</div>`;
      return;
    }

    grid.innerHTML = list
      .map((p) => {
        const visited = Boolean(profile.visited_places[p.id]);
        const snippet = p[profile.age_band] || p.age3;
        return `
          <button class="entry-card" data-open="${esc(p.id)}" type="button">
            <div class="entry-thumb-wrap">
              <img class="entry-thumb" src="${esc(p.photo)}" alt="${esc(p.name)}" loading="lazy" width="480" height="360">
              <span class="code-badge">${esc(p.code)}</span>
              ${visited ? '<span class="stamp-badge">✓ 到过啦</span>' : ""}
              <span class="dino-badge">${p.scope === "china" ? "🇨🇳" : "🌍"} ${esc(p.region)}</span>
            </div>
            <div class="entry-body">
              <div class="entry-title-row">
                <span class="entry-name">${esc(p.name)}</span>
                <span class="entry-pinyin">${esc(p.pinyin)}</span>
              </div>
              <div class="entry-en">${esc(p.en)} · ${esc(p.landmark)}</div>
              <div class="entry-snippet">${esc(snippet)}</div>
            </div>
          </button>`;
      })
      .join("");

    grid.querySelectorAll("[data-open]").forEach((btn) =>
      btn.addEventListener("click", () => openDetailModal(btn.dataset.open))
    );
  }

  const searchInput = document.getElementById("search-input");
  searchInput.addEventListener("input", () => {
    state.query = searchInput.value.trim().toLowerCase();
    renderExplore();
  });
  document.getElementById("btn-reset-filter").addEventListener("click", () => {
    state.scope = "all";
    state.region = "all";
    state.query = "";
    searchInput.value = "";
    renderScopeChips();
    renderRegionChips();
    renderExplore();
  });

  // ---------- Detail Modal ----------
  const modal = document.getElementById("detail-modal");
  const modalTitle = document.getElementById("modal-title");
  const modalSub = document.getElementById("modal-sub");
  const modalBody = document.getElementById("modal-body");

  function closeModal() {
    stopAllAudio();
    modal.classList.remove("open");
    state.currentModalId = null;
  }
  document.getElementById("btn-close-modal").addEventListener("click", closeModal);
  modal.addEventListener("click", (ev) => {
    if (ev.target === modal) closeModal();
  });
  document.addEventListener("keydown", (ev) => {
    if (ev.key === "Escape" && modal.classList.contains("open")) closeModal();
  });
  document.getElementById("btn-stop-speak").addEventListener("click", stopAllAudio);
  document.getElementById("btn-speak-card").addEventListener("click", () => {
    const p = BY_ID[state.currentModalId];
    if (!p) return;
    const text = `${p.name}。${p[profile.age_band] || p.age3}。哇，原来如此：${p.fun_fact}。旅行小提醒：${p.safety}`;
    speakText(text, "zh-CN", 0.9);
  });
  document.getElementById("btn-speak-greeting").addEventListener("click", () => {
    const p = BY_ID[state.currentModalId];
    if (!p) return;
    speakText(`${p.greeting}。${p.greeting}。`, p.greet_lang || "zh-CN", 0.72);
  });

  async function openDetailModal(placeId) {
    const p = BY_ID[placeId];
    if (!p) return;
    state.currentModalId = placeId;

    modalTitle.textContent = `${p.code} · ${p.name}（${p.pinyin}）`;
    modalSub.textContent = `${p.en} ｜ ${p.region} ｜ 📍 ${p.hub}`;
    const visited = profile.visited_places[p.id] || null;
    const kidPhoto = await getPlacePhoto(p.id);
    const today = new Date().toISOString().slice(0, 10);
    const tm = placeTime(p.tz_offset);

    const bandData = [
      { key: "age3", label: "👶 3 岁 · 指着看", text: p.age3 },
      { key: "age4", label: "🤔 4 岁 · 神奇为什么", text: p.age4 },
      { key: "age5", label: "🔬 5–6 岁 · 小科学家", text: p.age5 },
    ];
    const activeBand = bandData.find((b) => b.key === profile.age_band) || bandData[0];
    const others = bandData.filter((b) => b.key !== activeBand.key);

    modalBody.innerHTML = `
      <div class="modal-hero">
        <div>
          <img class="modal-photo" src="${esc(p.photo)}" alt="${esc(p.name)}">
          <div class="credit-line">
            实拍图源：${esc(p.credit)}（${p.source_url ? `<a href="${esc(p.source_url)}" target="_blank" rel="noopener">原图页面</a>` : ""}）
          </div>
        </div>
        <div>
          <div class="age-box highlight" style="font-size:1.02rem;line-height:1.88;padding:0.95rem 1.05rem;">
            <strong>${activeBand.label}（当前朗读版）：</strong><br>${esc(activeBand.text)}
          </div>
          <details class="other-ages">
            <summary>👀 展开另外两个年龄段怎么讲 ▾</summary>
            ${others.map((b) => `<div class="age-box" style="margin-bottom:0.45rem;"><strong>${b.label}：</strong>${esc(b.text)}</div>`).join("")}
          </details>
        </div>
      </div>

      <div class="info-grid">
        <div class="info-tile">
          <strong>🏙️ 代表地标与风景</strong>
          <p style="margin:0.35rem 0 0;">${esc(p.landmark)}</p>
        </div>
        <div class="info-tile">
          <strong>🍽️ 当地小朋友喜欢的美食</strong>
          <p style="margin:0.35rem 0 0;">${esc(p.food)}</p>
        </div>
        <div class="info-tile">
          <strong>💬 用当地话打招呼</strong>
          <p style="margin:0.35rem 0 0;">${esc(p.greeting)}</p>
        </div>
        <div class="info-tile">
          <strong>🧭 从北京出发有多远</strong>
          <p style="margin:0.35rem 0 0;">${esc(formatKm(p.km_from_beijing))} · 此刻当地 ${tm.text}（${tm.label}）</p>
        </div>
        <div class="info-tile">
          <strong>🐾 联动《想想的自然万物大百科》</strong>
          <p style="margin:0.35rem 0 0;">${esc(p.animal_name)}</p>
        </div>
        <div class="info-tile">
          <strong>✨ 哇！地图冷知识</strong>
          <p style="margin:0.35rem 0 0;">${esc(p.fun_fact)}</p>
        </div>
      </div>

      <div class="safety-box">
        <strong>🛡️ 安全与文明旅行提醒：</strong>${esc(p.safety_tip || p.safety)}
      </div>

      ${(p.habitat || p.era_background || (Array.isArray(p.magnifier_3) && p.magnifier_3.length) || p.poem_or_song || p.hands_on) ? `
      <div class="info-grid" style="margin-top:0.65rem;">
        ${p.habitat ? `<div class="info-tile"><strong>🌏 实地氛围</strong><p style="margin:0.35rem 0 0;">${esc(p.habitat)}</p></div>` : ""}
        ${p.era_background ? `<div class="info-tile"><strong>📜 时代背景</strong><p style="margin:0.35rem 0 0;">${esc(p.era_background)}</p></div>` : ""}
        ${Array.isArray(p.magnifier_3) && p.magnifier_3.length ? `<div class="info-tile"><strong>🔍 放大镜 3 个特征</strong><ul style="margin:0.35rem 0 0 1.1rem;padding:0;line-height:1.55;">${p.magnifier_3.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></div>` : ""}
        ${p.poem_or_song ? `<div class="info-tile"><strong>🎵 诗与歌谣</strong><p style="margin:0.35rem 0 0;">${esc(p.poem_or_song)}</p></div>` : ""}
        ${p.hands_on ? `<div class="info-tile"><strong>🎨 亲子手工</strong><p style="margin:0.35rem 0 0;">${esc(p.hands_on)}</p></div>` : ""}
      </div>` : ""}

      <div class="quiz-box">
        <strong>🎯 亲子小问答：${esc(p.quiz.q)}</strong>
        <div class="quiz-opts">
          ${p.quiz.options.map((opt, idx) => `<button class="quiz-opt" data-qidx="${idx}" type="button">${"ABC"[idx]}. ${esc(opt)}</button>`).join("")}
        </div>
        <div id="modal-quiz-explain" style="margin-top:0.55rem;font-size:0.85rem;font-weight:700;"></div>
      </div>

      <div class="passport-box">
        <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:0.5rem;">
          <strong>🛂 想想的旅行足迹印章（纯本机保存，绝不上传）</strong>
          <button id="btn-toggle-visited" class="${visited ? "pill-btn" : "coral-btn"}" type="button">
            ${visited ? "✓ 已点亮足迹（点此取消）" : "🌟 我们亲自来过！点亮足迹"}
          </button>
        </div>
        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:0.5rem;margin-top:0.65rem;">
          <input id="visit-date" class="search-input" type="date" value="${esc(visited?.date || today)}">
          <input id="visit-place" class="search-input" type="text" placeholder="具体去了哪里？（如：故宫、鼓浪屿）" value="${esc(visited?.note || "")}">
          <input id="visit-quote" class="search-input" type="text" placeholder="想想当时说了一句什么可爱的话？" value="${esc(visited?.quote || "")}">
        </div>
        <div style="display:flex;flex-wrap:wrap;gap:0.5rem;align-items:center;margin-top:0.65rem;">
          <button id="btn-save-visit" class="pill-btn" type="button">💾 保存旅行笔记</button>
          <label class="pill-btn" style="display:inline-flex;align-items:center;gap:0.3rem;">
            📷 贴上想想的旅行照片
            <input id="input-kid-photo" type="file" accept="image/*" style="display:none;">
          </label>
          ${kidPhoto ? '<button id="btn-del-kid-photo" class="pill-btn" type="button">🗑️ 移除本地照片</button>' : ""}
        </div>
        ${kidPhoto ? `<img class="kid-photo-preview" src="${kidPhoto}" alt="想想的旅行纪念">` : ""}
      </div>
    `;

    modalBody.querySelectorAll(".quiz-opt").forEach((btn) => {
      btn.addEventListener("click", () => {
        const picked = Number(btn.dataset.qidx);
        const ok = picked === p.quiz.answer;
        modalBody.querySelectorAll(".quiz-opt").forEach((b, i) => {
          if (i === p.quiz.answer) b.classList.add("correct");
          else if (i === picked) b.classList.add("wrong");
          b.disabled = true;
        });
        playChime(ok ? "win" : "err");
        const explainEl = document.getElementById("modal-quiz-explain");
        if (explainEl) explainEl.textContent = (ok ? "🎉 " : "💡 ") + p.quiz.explain;
      });
    });

    document.getElementById("btn-toggle-visited").addEventListener("click", () => {
      if (profile.visited_places[p.id]) {
        delete profile.visited_places[p.id];
        playChime("tap");
      } else {
        profile.visited_places[p.id] = {
          date: document.getElementById("visit-date").value || today,
          note: document.getElementById("visit-place").value.trim() || "家庭旅行",
          quote: document.getElementById("visit-quote").value.trim(),
        };
        playChime("win");
        speakText(`太棒啦，想想在${p.name}点亮了新的旅行足迹！`, "zh-CN", 0.9);
      }
      saveProfile();
      renderExplore();
      if (state.tab === "footprint") renderFootprintMap();
      if (state.tab === "passport") renderPassport();
      openDetailModal(p.id);
    });

    document.getElementById("btn-save-visit").addEventListener("click", () => {
      playChime("win");
      profile.visited_places[p.id] = {
        date: document.getElementById("visit-date").value || today,
        note: document.getElementById("visit-place").value.trim() || "家庭旅行",
        quote: document.getElementById("visit-quote").value.trim(),
      };
      saveProfile();
      renderExplore();
      if (state.tab === "footprint") renderFootprintMap();
      if (state.tab === "passport") renderPassport();
      openDetailModal(p.id);
    });

    document.getElementById("input-kid-photo").addEventListener("change", async (ev) => {
      const file = ev.target.files?.[0];
      if (!file) return;
      try {
        const dataUrl = await resizeFileToDataUrl(file);
        await savePlacePhoto(p.id, dataUrl);
        playChime("win");
        if (!profile.visited_places[p.id]) {
          profile.visited_places[p.id] = {
            date: document.getElementById("visit-date").value || today,
            note: document.getElementById("visit-place").value.trim() || "家庭旅行",
            quote: document.getElementById("visit-quote").value.trim(),
          };
          saveProfile();
        }
        renderExplore();
        if (state.tab === "footprint") renderFootprintMap();
        openDetailModal(p.id);
      } catch {
        // Ignore broken uploads
      }
    });

    const delBtn = document.getElementById("btn-del-kid-photo");
    if (delBtn) {
      delBtn.addEventListener("click", async () => {
        await deletePlacePhoto(p.id);
        openDetailModal(p.id);
      });
    }

    modal.classList.add("open");
  }

  // ---------- TAB 2: Footprint Map ----------
  const btnMapChina = document.getElementById("btn-map-china");
  const btnMapWorld = document.getElementById("btn-map-world");
  function applyMapScopeUI() {
    btnMapChina.classList.toggle("active", profile.map_scope === "china");
    btnMapWorld.classList.toggle("active", profile.map_scope === "world");
    document.getElementById("map-title").textContent =
      profile.map_scope === "china"
        ? "🗺️ 想想的中国 34 省旅行足迹"
        : "🗺️ 想想的世界七大洲旅行足迹";
  }
  btnMapChina.addEventListener("click", () => {
    profile.map_scope = "china";
    saveProfile();
    applyMapScopeUI();
    renderFootprintMap();
  });
  btnMapWorld.addEventListener("click", () => {
    profile.map_scope = "world";
    saveProfile();
    applyMapScopeUI();
    renderFootprintMap();
  });

  function renderFootprintMap() {
    applyMapScopeUI();
    const scope = profile.map_scope;
    const list = PLACES.filter((p) => p.scope === scope);
    const visitedCnt = list.filter((p) => profile.visited_places[p.id]).length;
    document.getElementById("footprint-stat").textContent =
      `已点亮 ${visitedCnt} / ${list.length} 个${scope === "china" ? "省级行政区" : "世界目的地"}足迹`;

    const wrap = document.getElementById("atlas-map-wrap");
    const dots = list
      .map((p) => {
        const visited = Boolean(profile.visited_places[p.id]);
        const sz = visited ? 13 : 9;
        return `
          <button class="map-dot ${visited ? "visited" : ""}" data-open="${esc(p.id)}" type="button"
            style="left:${p.map_x}%;top:${p.map_y}%;width:${sz * 2}px;height:${sz * 2}px;"
            title="${esc(p.name)}"
            aria-label="${esc(p.name)}">
            <span class="map-dot-tip">${esc(p.name)}</span>
          </button>`;
      })
      .join("");

    wrap.innerHTML = `
      <div class="atlas-map-canvas ${scope === "china" ? "scope-china" : "scope-world"}">
        ${dots}
      </div>`;
    wrap.querySelectorAll("[data-open]").forEach((btn) =>
      btn.addEventListener("click", () => openDetailModal(btn.dataset.open))
    );
  }

  // ---------- TAB 3: Earth Clock ----------
  let clockTimer = null;
  function renderEarthClock() {
    const grid = document.getElementById("clock-grid");
    const groups = [
      ["china", "🇨🇳 中国 34 省（统一北京时间）"],
      ["world", "🌍 世界七大洲（当地时差）"],
    ];
    grid.innerHTML = groups
      .map(([scope, label]) => {
        const list = PLACES.filter((p) => p.scope === scope);
        return `
          <div style="grid-column:1/-1;font-weight:800;font-size:0.95rem;color:var(--accent);margin-top:0.35rem;">${label}</div>
          ${list
            .map((p) => {
              const tm = placeTime(p.tz_offset);
              return `
                <button class="entry-card" data-open="${esc(p.id)}" type="button" style="padding:0.65rem;">
                  <div style="display:flex;align-items:center;gap:0.6rem;text-align:left;">
                    <img src="${esc(p.photo)}" alt="${esc(p.name)}" style="width:64px;height:48px;object-fit:cover;border-radius:9px;">
                    <div style="flex:1;">
                      <strong style="font-size:0.92rem;">${esc(p.name)}</strong>
                      <div style="font-size:0.8rem;color:var(--muted);">${esc(p.en)}</div>
                    </div>
                    <div style="text-align:right;">
                      <div style="font-weight:800;font-size:1rem;color:${tm.label.startsWith("☀️") ? "var(--amber)" : "var(--purple)"};" data-clock-live="${esc(p.id)}">${tm.text}</div>
                      <div style="font-size:0.78rem;">${tm.label}</div>
                    </div>
                  </div>
                </button>`;
            })
            .join("")}`;
      })
      .join("");

    grid.querySelectorAll("[data-open]").forEach((btn) =>
      btn.addEventListener("click", () => openDetailModal(btn.dataset.open))
    );
    refreshClockLive();
    if (clockTimer) clearInterval(clockTimer);
    clockTimer = setInterval(refreshClockLive, 30000);
  }
  function refreshClockLive() {
    if (state.tab !== "clock") return;
    document.querySelectorAll("[data-clock-live]").forEach((el) => {
      const p = BY_ID[el.dataset.clockLive];
      if (p) el.textContent = placeTime(p.tz_offset).text;
    });
    document.getElementById("clock-now").textContent = `北京现在 ${placeTime(0).text}`;
  }

  // ---------- TAB 4: Greetings ----------
  function renderGreetingsWall() {
    const grid = document.getElementById("greeting-grid");
    grid.innerHTML = PLACES.map((p) => {
      return `
        <button class="entry-card" data-say="${esc(p.id)}" type="button" style="padding:0.7rem;text-align:left;">
          <div style="font-size:0.81rem;color:var(--muted);">${esc(p.name)}（${esc(p.en)}）</div>
          <div style="font-size:0.95rem;font-weight:800;margin:0.18rem 0;">${esc(p.greeting)}</div>
          <div style="font-size:0.78rem;color:var(--accent);font-weight:700;">🔊 点一下，跟我读</div>
        </button>`;
    }).join("");
    grid.querySelectorAll("[data-say]").forEach((btn) =>
      btn.addEventListener("click", () => {
        const p = BY_ID[btn.dataset.say];
        if (!p) return;
        playChime("tap");
        speakText(`${p.greeting}。${p.greeting}。`, p.greet_lang || "zh-CN", 0.72);
      })
    );
  }

  // ---------- TAB 5: Photo Quiz ----------
  const quizScope = document.getElementById("quiz-scope");
  function nextQuizQuestion() {
    const scope = quizScope.value;
    const pool = scope === "all" ? PLACES : PLACES.filter((p) => p.scope === scope);
    const target = pool[Math.floor(Math.random() * pool.length)];
    const sameScope = pool.filter((p) => p.id !== target.id);
    const distractors = [];
    while (distractors.length < 2 && sameScope.length) {
      const idx = Math.floor(Math.random() * sameScope.length);
      distractors.push(sameScope.splice(idx, 1)[0]);
    }
    const opts = [target, ...distractors].sort(() => Math.random() - 0.5);
    state.quizCurrent = { target, opts, answered: false };

    document.getElementById("quiz-score-line").textContent =
      `当前连对：${state.quizStreak} 题 ｜ 累计猜对不同目的地：${profile.quiz_done.length} / ${PLACES.length}`;
    document.getElementById("quiz-clue-box").innerHTML = `
      <div style="font-size:0.95rem;font-weight:800;margin-bottom:0.4rem;">🔎 看看这张实拍照片，猜猜想想来到了哪里？</div>
      <div style="margin-top:0.45rem;font-size:0.86rem;"><strong>小提示：</strong>这里有「${esc(target.landmark)}」，当地小朋友爱吃「${esc(target.food)}」。</div>
    `;
    document.getElementById("quiz-feedback").textContent = "";

    const optsEl = document.getElementById("quiz-options");
    optsEl.innerHTML = opts
      .map(
        (o) => `
          <button class="game-opt" data-qid="${esc(o.id)}" type="button">
            <img src="${esc(o.photo)}" alt="${esc(o.name)}">
            <strong>${esc(o.name)}</strong>
            <span style="font-size:0.78rem;color:var(--muted);">${esc(o.en)}</span>
          </button>`
      )
      .join("");

    optsEl.querySelectorAll(".game-opt").forEach((btn) =>
      btn.addEventListener("click", () => {
        if (state.quizCurrent.answered) return;
        const picked = btn.dataset.qid;
        const ok = picked === target.id;
        state.quizCurrent.answered = true;
        optsEl.querySelectorAll(".game-opt").forEach((b) => {
          if (b.dataset.qid === target.id) b.classList.add("correct");
          else if (b.dataset.qid === picked) b.classList.add("wrong");
        });
        playChime(ok ? "win" : "err");
        if (ok) {
          state.quizStreak += 1;
          if (!profile.quiz_done.includes(target.id)) {
            profile.quiz_done.push(target.id);
            saveProfile();
          }
          document.getElementById("quiz-feedback").textContent = `🎉 太棒啦，就是 ${target.name}！${target.fun_fact}`;
          speakText(`太棒啦，就是${target.name}！${target.fun_fact}`, "zh-CN", 0.9);
        } else {
          state.quizStreak = 0;
          document.getElementById("quiz-feedback").textContent = `💡 这是 ${target.name}（${target.en}）哦！${target.fun_fact}`;
        }
        document.getElementById("quiz-score-line").textContent =
          `当前连对：${state.quizStreak} 题 ｜ 累计猜对不同目的地：${profile.quiz_done.length} / ${PLACES.length}`;
      })
    );
  }
  quizScope.addEventListener("change", nextQuizQuestion);
  document.getElementById("btn-quiz-next").addEventListener("click", nextQuizQuestion);

  // ---------- TAB 6: Passport ----------
  async function renderPassport() {
    const grid = document.getElementById("passport-grid");
    const chunks = await Promise.all(
      PLACES.map(async (p) => {
        const visited = profile.visited_places[p.id];
        const kidPhoto = visited ? await getPlacePhoto(p.id) : null;
        return { p, visited, kidPhoto };
      })
    );
    grid.innerHTML = chunks
      .map(({ p, visited, kidPhoto }) => {
        return `
          <button class="entry-card ${visited ? "" : "passport-locked"}" data-open="${esc(p.id)}" type="button">
            <div class="entry-thumb-wrap" style="aspect-ratio:1/1;">
              <img class="entry-thumb" src="${kidPhoto ? kidPhoto : p.photo}" alt="${esc(p.name)}" loading="lazy">
              ${visited ? '<span class="stamp-badge" style="font-size:1rem;">✓</span>' : ""}
            </div>
            <div class="entry-body" style="padding:0.55rem;">
              <strong style="font-size:0.86rem;">${esc(p.name)}</strong>
              <div style="font-size:0.74rem;color:var(--muted);">${visited ? esc(visited.date) : "还没点亮哦"}</div>
            </div>
          </button>`;
      })
      .join("");
    grid.querySelectorAll("[data-open]").forEach((btn) =>
      btn.addEventListener("click", () => openDetailModal(btn.dataset.open))
    );
  }

  // Export full JSON backup with photos
  async function exportPassport() {
    const photos = {};
    for (const id of Object.keys(profile.visited_places)) {
      photos[id] = await getPlacePhoto(id);
    }
    const payload = {
      app: "xiangxiang-atlas",
      version: "1.0",
      exported_at: new Date().toISOString(),
      profile,
      photos,
    };
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `想想的环球旅行护照_${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    URL.revokeObjectURL(a.href);
    playChime("win");
  }
  document.getElementById("btn-export-passport").addEventListener("click", exportPassport);
  document.getElementById("btn-export-passport2").addEventListener("click", exportPassport);

  document.getElementById("input-import-passport").addEventListener("change", async (ev) => {
    const file = ev.target.files?.[0];
    if (!file) return;
    try {
      const data = JSON.parse(await file.text());
      if (data.profile) {
        Object.assign(profile, data.profile);
        saveProfile();
      }
      if (data.photos && typeof data.photos === "object") {
        for (const [id, url] of Object.entries(data.photos)) {
          if (typeof url === "string" && url.startsWith("data:image/")) {
            await savePlacePhoto(id, url);
          }
        }
      }
      playChime("win");
      applyTheme();
      applyFont();
      applySfx();
      renderExplore();
      renderPassport();
      switchTab("passport");
      speakText("旅行护照已经完整恢复啦，想想的每一个足迹都回来啦！");
    } catch (err) {
      speakText("备份文件有点奇怪，没有成功恢复，可以再试一次哦。");
    }
  });

  // ---------- TAB 7: Print Center ----------
  const printModeBtns = [...document.querySelectorAll("[data-print-mode]")];
  const bingoCtl = document.getElementById("print-bingo-controls");
  const flashCtl = document.getElementById("print-flash-controls");
  const extraCtl = document.getElementById("print-extra-controls");
  const scopeSelect = document.getElementById("print-scope-select");
  const flashScope = document.getElementById("print-flash-scope");

  function scopeOptions() {
    return [
      ["china", "🇨🇳 中国 34 省"],
      ["world", "🌍 世界 48 国"],
      ["all", "🌏 全部 82 处"],
    ]
      .map(([k, lbl]) => `<option value="${k}" ${state.printScope === k ? "selected" : ""}>${lbl}</option>`)
      .join("");
  }
  scopeSelect.innerHTML = scopeOptions();
  flashScope.innerHTML = scopeOptions();
  scopeSelect.addEventListener("change", () => {
    state.printScope = scopeSelect.value;
    flashScope.value = scopeSelect.value;
    renderPrintPreview();
  });
  flashScope.addEventListener("change", () => {
    state.printScope = flashScope.value;
    scopeSelect.value = flashScope.value;
    renderPrintPreview();
  });

  printModeBtns.forEach((b) =>
    b.addEventListener("click", () => {
      state.printMode = b.dataset.printMode;
      printModeBtns.forEach((x) => x.classList.toggle("active", x === b));
      bingoCtl.style.display = state.printMode === "bingo" ? "flex" : "none";
      flashCtl.style.display = state.printMode === "flash" ? "flex" : "none";
      extraCtl.style.display = state.printMode === "passport" ? "flex" : "none";
      playChime("tap");
      renderPrintPreview();
    })
  );

  function poolForPrint() {
    if (state.printScope === "all") return PLACES;
    return PLACES.filter((p) => p.scope === state.printScope);
  }

  function renderPrintPreview() {
    const wrap = document.getElementById("print-preview");
    if (state.printMode === "bingo") {
      const list = [...poolForPrint()].sort(() => Math.random() - 0.5).slice(0, 9);
      wrap.innerHTML = `
        <div class="print-title">🗺️ 想想的旅行寻宝 Bingo（${scopeSelect.selectedOptions[0].textContent}）</div>
        <div class="print-sub">坐车/坐飞机去这里旅行时，亲眼看到地标、吃到美食、拍到照片就小手戳个章！</div>
        <div class="bingo-grid">
          ${list
            .map(
              (p) => `
            <div class="bingo-cell">
              <img src="${esc(p.photo)}" alt="${esc(p.name)}">
              <strong>${esc(p.name)}</strong>
              <span>${esc(p.landmark)}</span>
              <div class="bingo-stamp"></div>
            </div>`
            )
            .join("")}
        </div>
        <div class="print-footer">想想的世界地图游历馆 · A4 无屏打印</div>`;
    } else if (state.printMode === "flash") {
      const list = [...poolForPrint()].sort(() => Math.random() - 0.5).slice(0, 9);
      wrap.innerHTML = `
        <div class="print-title">🃏 9 宫格世界地标闪卡（${flashScope.selectedOptions[0].textContent}）</div>
        <div class="print-sub">剪成 9 张带圆角的小卡片，玩游戏或讲地理小百科。</div>
        <div class="bingo-grid">
          ${list
            .map(
              (p) => `
            <div class="bingo-cell">
              <img src="${esc(p.photo)}" alt="${esc(p.name)}">
              <strong>${esc(p.name)}</strong>
              <span>${esc(p.en)} · ${esc(p.greeting)}</span>
            </div>`
            )
            .join("")}
        </div>
        <div class="print-footer">想想的世界地图游历馆 · A4 无屏打印</div>`;
    } else {
      const visited = Object.keys(profile.visited_places).length;
      wrap.innerHTML = `
        <div class="print-title">🛂 想想的家庭环球旅行护照（已点亮 ${visited} 个足迹）</div>
        <div class="print-sub">每到一个城市/国家，就在这里画下听到的问候语和贴一张照片吧！</div>
        <div class="passport-check-grid">
          ${PLACES.map(
            (p) => `
            <div class="passport-check-cell">
              <span class="pc-box ${profile.visited_places[p.id] ? "done" : ""}"></span>
              <strong>${esc(p.name)}</strong>
              <span>${esc(p.en)}</span>
              <em>${esc(p.greeting)}</em>
            </div>`
          ).join("")}
        </div>
        <div class="print-footer">想想的世界地图游历馆 · A4 无屏打印</div>`;
    }
  }

  document.getElementById("btn-do-print").addEventListener("click", () => window.print());
  document.getElementById("btn-do-print-2").addEventListener("click", () => window.print());
  document.getElementById("btn-do-print-3").addEventListener("click", () => window.print());
  document.getElementById("btn-shuffle-flash").addEventListener("click", () => {
    playChime("tap");
    state.printFlashSeed += 1;
    renderPrintPreview();
  });

  // ---------- Geo Records (16 China & World Superlatives) ----------
  let recScope = "all";
  function renderRecords() {
    const grid = document.getElementById("records-grid");
    if (!grid || !RECORDS.length) return;
    const list = recScope === "all" ? RECORDS : RECORDS.filter((r) => r.scope === recScope);
    grid.innerHTML = list
      .map((r) => {
        const place = BY_ID[r.place_id];
        const photo = place ? place.photo : "";
        return `<article class="entry-card" data-rec-pid="${esc(r.place_id)}" style="text-align:left;cursor:pointer;">
          ${photo ? `<div class="entry-thumb-wrap"><img class="entry-thumb" src="${esc(photo)}" alt="${esc(r.title)}" loading="lazy"><span class="code-badge">${esc(r.badge)}</span></div>` : ""}
          <div class="entry-body">
            <div class="entry-title-row"><div class="entry-name">${esc(r.title)}</div></div>
            <div class="entry-en">📏 ${esc(r.metric)}</div>
            <div class="entry-snippet" style="margin-top:0.35rem;"><strong>👶 秒懂对比尺：</strong>${esc(r.kid_scale)}</div>
            <div style="font-size:0.8rem;color:var(--muted);margin-top:0.35rem;line-height:1.55;">✨ ${esc(r.fact)}</div>
            <div class="entry-tags" style="margin-top:0.45rem;">
              <span class="mini-tag">📖 点我看完整地标详情 →</span>
            </div>
          </div>
        </article>`;
      })
      .join("");
    grid.querySelectorAll("[data-rec-pid]").forEach((el) => {
      el.addEventListener("click", () => {
        const pid = el.dataset.recPid;
        if (BY_ID[pid]) openDetailModal(pid);
      });
    });
  }
  document.querySelectorAll("[data-rec-scope]").forEach((btn) => {
    btn.addEventListener("click", () => {
      recScope = btn.dataset.recScope;
      document.querySelectorAll("[data-rec-scope]").forEach((b) => b.classList.toggle("active", b === btn));
      playChime("tap");
      renderRecords();
    });
  });

  // ---------- K3 Math Link: Analog Clock Quiz (Hour & Half-Hour) ----------
  const CLOCK_ROUNDS = [
    { h: 7, m: 0, label: "7:00（7 点整）", cue: "🌅 早上起床洗脸刷牙啦！看看小闹钟现在是几点？", opts: ["7:00（7 点整）", "7:30（7 点半）", "8:00（8 点整）", "12:00（12 点整）"] },
    { h: 8, m: 30, label: "8:30（8 点半）", cue: "🎒 背上小书包高高兴兴进幼儿园啦！", opts: ["8:30（8 点半）", "8:00（8 点整）", "6:30（6 点半）", "9:30（9 点半）"] },
    { h: 12, m: 0, label: "12:00（12 点整）", cue: "🍚 阳光正暖，短针和长针一起指向 12，吃午饭时间到！", opts: ["12:00（12 点整）", "6:00（6 点整）", "12:30（12 点半）", "3:00（3 点整）"] },
    { h: 3, m: 30, label: "3:30（3 点半）", cue: "🏊 下午游泳和户外跳绳时间到！长蓝针指在 6 上面哦！", opts: ["3:30（3 点半）", "3:00（3 点整）", "6:00（6 点整）", "4:30（4 点半）"] },
    { h: 6, m: 0, label: "6:00（6 点整）", cue: "🍲 傍晚一家人围桌吃香喷喷的晚饭！", opts: ["6:00（6 点整）", "6:30（6 点半）", "12:00（12 点整）", "5:00（5 点整）"] },
    { h: 8, m: 0, label: "8:00（8 点整）", cue: "📖 钻进被窝听爸爸妈妈讲睡前绘本故事啦！", opts: ["8:00（8 点整）", "8:30（8 点半）", "9:00（9 点整）", "7:00（7 点整）"] },
  ];
  let clockQuizIdx = 0;
  let clockQuizSolved = false;

  function buildClockSvg(h, m) {
    const hAngle = ((h % 12) + m / 60) * 30;
    const mAngle = m * 6;
    let nums = "";
    for (let i = 1; i <= 12; i++) {
      const a = (i * 30 - 90) * (Math.PI / 180);
      const x = 90 + Math.cos(a) * 62;
      const y = 95 + Math.sin(a) * 62;
      nums += `<text x="${x.toFixed(1)}" y="${y.toFixed(1)}" text-anchor="middle" font-size="13" font-weight="800" fill="#1e293b">${i}</text>`;
    }
    return `<svg width="180" height="180" viewBox="0 0 180 180" role="img" aria-label="时钟表盘">
      <circle cx="90" cy="90" r="82" fill="#FFFDF7" stroke="#1D6FA5" stroke-width="5"/>
      <circle cx="90" cy="90" r="76" fill="none" stroke="#DBEAFE" stroke-width="2" stroke-dasharray="4 4"/>
      ${nums}
      <line x1="90" y1="90" x2="90" y2="46" stroke="#C85A32" stroke-width="6" stroke-linecap="round" transform="rotate(${hAngle} 90 90)"/>
      <line x1="90" y1="90" x2="90" y2="28" stroke="#1D6FA5" stroke-width="4" stroke-linecap="round" transform="rotate(${mAngle} 90 90)"/>
      <circle cx="90" cy="90" r="6" fill="#1e293b"/>
    </svg>`;
  }

  function renderClockQuiz() {
    const svgEl = document.getElementById("clock-quiz-svg");
    const cueEl = document.getElementById("clock-quiz-cue");
    const optEl = document.getElementById("clock-quiz-opts");
    const fbEl = document.getElementById("clock-quiz-fb");
    if (!svgEl || !optEl) return;
    clockQuizSolved = false;
    const r = CLOCK_ROUNDS[clockQuizIdx % CLOCK_ROUNDS.length];
    svgEl.innerHTML = buildClockSvg(r.h, r.m);
    if (cueEl) cueEl.textContent = r.cue;
    if (fbEl) fbEl.textContent = "";
    optEl.innerHTML = "";
    [...r.opts].sort(() => Math.random() - 0.5).forEach((opt) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "game-opt";
      b.textContent = opt;
      b.addEventListener("click", () => {
        if (clockQuizSolved) return;
        if (opt === r.label) {
          clockQuizSolved = true;
          b.classList.add("correct");
          if (fbEl) fbEl.textContent = `🎉 读对啦！就是 ${r.label}，大班认钟表太厉害啦！`;
          playChime("win");
          playVoiceClip(`clock_${clockQuizIdx % CLOCK_ROUNDS.length}`);
        } else {
          b.classList.add("wrong");
          if (fbEl) fbEl.textContent = "💡 小提示：先看短红针指向数字几，再看长蓝针指向 12（整点）还是 6（半点）！";
          playChime("tap");
          playVoiceClip("try_again");
        }
      });
      optEl.appendChild(b);
    });
  }
  document.getElementById("btn-clock-quiz-next")?.addEventListener("click", () => {
    clockQuizIdx += 1;
    renderClockQuiz();
  });

  // ---------- Boot ----------
  renderExplore();
  renderRegionChips();
  renderRecords();
  renderClockQuiz();
  renderPrintPreview();

  if (window.XXCore) {
    window.XXCore.initKidMode({ container: document.querySelector(".topbar-actions") });
    window.XXCore.initMinimalChrome({ slug: "atlas", primaryTabs: ["explore", "clock", "greetings"] });
    const dl = window.XXCore.parseDeepLink();
    if (dl.tab && document.querySelector(`.tab-btn[data-tab="${dl.tab}"]`)) {
      switchTab(dl.tab);
    }
    if (dl.id && BY_ID[dl.id]) {
      openDetailModal(dl.id);
    }
  }

  if ("serviceWorker" in navigator && location.protocol.startsWith("http")) {
    window.addEventListener("load", () => {
      navigator.serviceWorker.register("./sw.js").catch(() => {});
    });
  }
})();
