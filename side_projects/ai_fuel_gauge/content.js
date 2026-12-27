(function () {
  if (document.getElementById("ai-fuel-gauge-pill")) return;
  const LIMITS = { "chatgpt.com": 80, "claude.ai": 45, "google.com": 100, "deepseek.com": 120 };
  const host = Object.keys(LIMITS).find(h => location.hostname.includes(h));
  if (!host) return;
  const maxMsgs = LIMITS[host];
  const key = "ai_fuel_" + host + "_" + new Date().toISOString().slice(0, 10);
  let used = Number(localStorage.getItem(key) || "0");
  const pill = document.createElement("div");
  pill.id = "ai-fuel-gauge-pill";
  pill.style.cssText = "position:fixed;top:12px;right:16px;z-index:2147483640;background:#18191c;color:#e8eaed;border:1px solid #3c4043;border-radius:999px;padding:4px 10px;font:600 11px system-ui,sans-serif;box-shadow:0 4px 14px rgba(0,0,0,0.5);cursor:pointer;";
  function render() {
    const left = Math.max(0, maxMsgs - used);
    const pct = Math.round((left / maxMsgs) * 100);
    const col = pct > 40 ? "#81c995" : (pct > 15 ? "#fdd663" : "#f28b82");
    pill.innerHTML = `⛽ <span style="color:${col}">${pct}%</span> (${left}/${maxMsgs})`;
  }
  pill.onclick = () => { used = 0; localStorage.setItem(key, "0"); render(); };
  document.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) { used++; localStorage.setItem(key, String(used)); render(); }
  }, true);
  render();
  (document.body || document.documentElement).appendChild(pill);
})();
