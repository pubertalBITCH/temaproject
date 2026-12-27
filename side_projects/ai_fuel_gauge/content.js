(function () {
  if (window.__aiFuelGaugeLoaded) return;
  window.__aiFuelGaugeLoaded = true;
  const FALLBACK_SPECS = {
    "chatgpt.com": { label: "ChatGPT", windowHours: 3, tiers: { free: 15, plus: 80, pro: 400 }, defaultTier: "plus", contextWeight: 0.25 },
    "claude.ai": { label: "Claude", windowHours: 5, tiers: { free: 18, pro: 45, max5x: 225 }, defaultTier: "pro", contextWeight: 0.65 },
    "google.com": { label: "Gemini", windowHours: 24, tiers: { free: 35, pro: 100, ultra: 300 }, defaultTier: "pro", contextWeight: 0.30 },
    "deepseek.com": { label: "DeepSeek", windowHours: 4, tiers: { free: 120, pro: 120 }, defaultTier: "free", contextWeight: 0.20 }
  };
  const host = Object.keys(FALLBACK_SPECS).find(h => location.hostname.includes(h));
  if (!host) return;
  const API_RX = [/conversation/i, /completion/i, /StreamGenerate/i];
  const stateKey = "ai_fuel_v21_" + host, legacyKey = "ai_fuel_v2_" + host, posKey = "ai_fuel_pos_" + host, minKey = "ai_fuel_min_" + host;
  let cfg = FALLBACK_SPECS[host], auditDate = "2026-12-27", minimized = localStorage.getItem(minKey) === "1";
  function defaultState() {
    return { tier: cfg.defaultTier, usedUnits: 0, windowStartTs: Date.now(), blockedUntilTs: 0, realApiHits: 0, tierProfiles: {} };
  }
  function loadState() {
    try {
      const r = JSON.parse(localStorage.getItem(stateKey) || "null");
      if (r && typeof r === "object") { if (!r.tierProfiles || typeof r.tierProfiles !== "object") r.tierProfiles = {}; return r; }
      const old = JSON.parse(localStorage.getItem(legacyKey) || "null");
      if (old && typeof old === "object") {
        const m = defaultState(); m.tier = old.tier || cfg.defaultTier; m.usedUnits = old.usedUnits || 0; m.windowStartTs = old.windowStartTs || Date.now(); m.blockedUntilTs = old.blockedUntilTs || 0; m.realApiHits = old.realApiHits || 0;
        if (old.learnedCap) m.tierProfiles[m.tier] = { history: [Number(old.learnedCap)], emaCap: Number(old.learnedCap), updatedAt: new Date().toISOString().slice(0, 10) };
        return m;
      }
    } catch (e) {}
    return defaultState();
  }
  let st = loadState();
  function saveState() { localStorage.setItem(stateKey, JSON.stringify(st)); }
  function getTierProfile(t) {
    if (!st.tierProfiles) st.tierProfiles = {};
    const p = st.tierProfiles[t];
    return (p && typeof p === "object" && Array.isArray(p.history)) ? p : { history: [], emaCap: null, updatedAt: null };
  }
  function computeEma(hist) {
    if (!hist || !hist.length) return null;
    let ema = Number(hist[0]);
    for (let i = 1; i < hist.length; i++) ema = 0.45 * Number(hist[i]) + 0.55 * ema;
    return Math.round(ema);
  }
  function effectiveCap() {
    const base = (cfg.tiers && cfg.tiers[st.tier]) || cfg.tiers[cfg.defaultTier] || 80;
    const prof = getTierProfile(st.tier);
    if (prof.emaCap && prof.history.length > 0) {
      const w = Math.min(0.85, 0.5 + prof.history.length * 0.07);
      return Math.round(base * (1 - w) + prof.emaCap * w);
    }
    return base;
  }
  function checkWindowReset() {
    const winMs = (cfg.windowHours || 5) * 3600000;
    if (st.blockedUntilTs && Date.now() >= st.blockedUntilTs) { st.blockedUntilTs = 0; st.usedUnits = 0; st.windowStartTs = Date.now(); saveState(); }
    else if (Date.now() - (st.windowStartTs || 0) >= winMs) { st.usedUnits = 0; st.windowStartTs = Date.now(); saveState(); }
  }
  function estimateCost(bodyStr) {
    const len = Math.min(80000, document.body ? document.body.innerText.length : 2000);
    const ctx = 1 + (len / 25000) * (cfg.contextWeight || 0.3);
    const heavy = /thinking|reasoner|deep|o1|o3|pro|opus/i.test(String(bodyStr || "") + " " + document.title);
    return Number((ctx * (heavy ? 2.2 : 1.0)).toFixed(2));
  }
  function recordUsage(cost, resetTs, hard) {
    checkWindowReset(); st.realApiHits = (st.realApiHits || 0) + 1;
    if (hard) {
      if (st.usedUnits >= 3) {
        const prof = getTierProfile(st.tier);
        const hist = prof.history.slice(-4);
        hist.push(Math.round(st.usedUnits));
        st.tierProfiles[st.tier] = { history: hist, emaCap: computeEma(hist), updatedAt: new Date().toISOString().slice(0, 10) };
      }
      st.usedUnits = effectiveCap();
      st.blockedUntilTs = resetTs || (Date.now() + (cfg.windowHours || 5) * 3600000);
    } else {
      if (st.usedUnits === 0) st.windowStartTs = Date.now();
      st.usedUnits = Number((st.usedUnits + cost).toFixed(2));
    }
    saveState(); render();
  }
  const origFetch = window.fetch;
  if (typeof origFetch === "function") {
    window.fetch = function () {
      const a0 = arguments[0], a1 = arguments[1] || {};
      const u = typeof a0 === "string" ? a0 : (a0 && a0.url ? a0.url : "");
      const m = (a1.method || (a0 && a0.method) || "GET").toUpperCase();
      const isGen = m === "POST" && API_RX.some(rx => rx.test(u));
      if (isGen) recordUsage(estimateCost(a1.body ? String(a1.body) : ""), 0, false);
      return origFetch.apply(this, arguments).then(function (resp) {
        if (isGen && resp && resp.ok && st.blockedUntilTs) { st.blockedUntilTs = 0; st.usedUnits = Math.min(st.usedUnits, effectiveCap() - 1); saveState(); render(); } if (isGen && resp && resp.status === 429) { const s = Number(resp.headers.get("retry-after") || "0"); recordUsage(0, s > 0 ? Date.now() + s * 1000 : 0, true); }
        return resp;
      });
    };
  }
  function scanDomForQuotaBanner() {
    const tail = (document.body ? document.body.innerText : "").slice(-1600);
    if (/reached (your|the) (usage )?limit|too many requests|лимит запросов исчерпан|достигнут лимит/i.test(tail)) {
      if (!st.blockedUntilTs || Date.now() > st.blockedUntilTs) recordUsage(0, 0, true);
    }
  }
  let pill, labelSpan, tierSel, resetBtn, auditBtn, toggleBtn;
  function fmtTime() {
    const t = st.blockedUntilTs || ((st.windowStartTs || Date.now()) + (cfg.windowHours || 5) * 3600000);
    const mins = Math.ceil(Math.max(0, t - Date.now()) / 60000);
    return mins >= 60 ? (Math.floor(mins / 60) + "ч " + (mins % 60) + "м") : (mins + "м");
  }
  function buildHoverTooltip() {
    const lines = [cfg.label + " (" + host + ") — Тариф: " + st.tier.toUpperCase()];
    Object.keys(cfg.tiers).forEach(t => {
      const base = cfg.tiers[t], prof = getTierProfile(t);
      if (prof.emaCap && prof.history.length > 0) lines.push("• " + t.toUpperCase() + ": база " + base + " → выучено EMA " + prof.emaCap + " (замеров: " + prof.history.length + ", [" + prof.history.join(", ") + "])");
      else lines.push("• " + t.toUpperCase() + ": база " + base + " (ожидает 1-й лимит)");
    });
    lines.push("API-перехватов в окне: " + (st.realApiHits || 0));
    return lines.join("\\n");
  }
  function render() {
    if (!pill || !labelSpan) return;
    checkWindowReset(); const cap = effectiveCap(), left = Math.max(0, cap - st.usedUnits);
    const pct = st.blockedUntilTs > Date.now() ? 0 : Math.round((left / cap) * 100);
    const col = pct > 40 ? "#81c995" : (pct > 15 ? "#fdd663" : "#f28b82");
    const prof = getTierProfile(st.tier);
    const badge = prof.history.length > 0 ? ("🎯" + prof.history.length) : "";
    labelSpan.textContent = minimized ? ("⛽ " + pct + "%") : ("⛽ " + pct + "% (" + Math.round(left) + "/" + cap + badge + ") · ⏱" + fmtTime());
    labelSpan.style.color = col;
    labelSpan.title = buildHoverTooltip();
    tierSel.style.display = minimized ? "none" : "inline-block";
    resetBtn.style.display = minimized ? "none" : "inline-block";
    auditBtn.style.display = minimized ? "none" : "inline-block";
    toggleBtn.textContent = minimized ? "+" : "—";
  }
  function mountUI() {
    if (document.getElementById("ai-fuel-gauge-pill") || !document.body) return;
    pill = document.createElement("div"); pill.id = "ai-fuel-gauge-pill";
    pill.style.cssText = "position:fixed;top:12px;right:16px;z-index:2147483640;background:#18191c;color:#e8eaed;border:1px solid #3c4043;border-radius:999px;padding:4px 10px;font:600 11px system-ui,sans-serif;box-shadow:0 4px 14px rgba(0,0,0,0.6);display:flex;align-items:center;gap:6px;cursor:move;user-select:none;";
    try { const sp = JSON.parse(localStorage.getItem(posKey) || "null"); if (sp && typeof sp.left === "number") { pill.style.left = Math.max(4, Math.min(window.innerWidth - 60, sp.left)) + "px"; pill.style.top = Math.max(4, Math.min(window.innerHeight - 36, sp.top)) + "px"; pill.style.right = "auto"; } } catch (e) {}
    labelSpan = document.createElement("span");
    tierSel = document.createElement("select"); tierSel.style.cssText = "background:#282a2d;color:#8ab4f8;border:1px solid #5f6368;border-radius:6px;padding:1px 4px;font-size:10px;cursor:pointer;";
    Object.keys(cfg.tiers).forEach(t => { const o = document.createElement("option"); o.value = t; o.textContent = t.toUpperCase(); if (t === st.tier) o.selected = true; tierSel.appendChild(o); });
    tierSel.onchange = (e) => { e.stopPropagation(); st.tier = tierSel.value; saveState(); render(); };
    auditBtn = document.createElement("button"); auditBtn.textContent = "✓"; auditBtn.title = "Самопроверка спеков провайдеров"; auditBtn.style.cssText = "background:transparent;color:#81c995;border:none;padding:0 2px;font-size:11px;cursor:pointer;";
    auditBtn.onclick = (e) => { e.stopPropagation(); if (typeof chrome !== "undefined" && chrome.runtime && chrome.runtime.sendMessage) chrome.runtime.sendMessage({ type: "RUN_AUDIT_NOW" }, r => { if (r && r.report) { auditDate = r.report.lastAuditDate; auditBtn.textContent = "✓" + auditDate.slice(5); } }); };
    resetBtn = document.createElement("button"); resetBtn.textContent = "↺"; resetBtn.title = "Сбросить расход текущего окна (калибровка сохраняется)"; resetBtn.style.cssText = "background:transparent;color:#9aa0a6;border:none;padding:0 2px;font-size:12px;cursor:pointer;";
    resetBtn.onclick = (e) => { e.stopPropagation(); st.usedUnits = 0; st.blockedUntilTs = 0; st.windowStartTs = Date.now(); saveState(); render(); };
    toggleBtn = document.createElement("button"); toggleBtn.style.cssText = "background:transparent;color:#9aa0a6;border:none;padding:0 2px;font-size:12px;cursor:pointer;";
    toggleBtn.onclick = (e) => { e.stopPropagation(); minimized = !minimized; localStorage.setItem(minKey, minimized ? "1" : "0"); render(); };
    let sx = 0, sy = 0, ox = 0, oy = 0, drag = false;
    pill.addEventListener("mousedown", e => { if (["BUTTON","SELECT"].includes(e.target.tagName)) return; drag = true; const r = pill.getBoundingClientRect(); sx = e.clientX; sy = e.clientY; ox = r.left; oy = r.top; pill.style.left = ox + "px"; pill.style.top = oy + "px"; pill.style.right = "auto"; e.preventDefault(); });
    window.addEventListener("mousemove", e => { if (!drag) return; pill.style.left = Math.max(4, Math.min(window.innerWidth - 60, ox + e.clientX - sx)) + "px"; pill.style.top = Math.max(4, Math.min(window.innerHeight - 36, oy + e.clientY - sy)) + "px"; });
    window.addEventListener("mouseup", () => { if (!drag) return; drag = false; const r = pill.getBoundingClientRect(); localStorage.setItem(posKey, JSON.stringify({ left: Math.round(r.left), top: Math.round(r.top) })); });
    pill.append(labelSpan, tierSel, auditBtn, resetBtn, toggleBtn); document.body.appendChild(pill); render();
  }
  if (typeof chrome !== "undefined" && chrome.runtime && chrome.runtime.sendMessage) {
    chrome.runtime.sendMessage({ type: "GET_SPECS" }, r => { if (r && r.specs && r.specs.providers && r.specs.providers[host]) cfg = r.specs.providers[host]; render(); });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", mountUI); else mountUI();
  setInterval(() => { mountUI(); render(); }, 15000);
})();
