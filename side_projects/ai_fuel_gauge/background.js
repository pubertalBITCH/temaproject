const OFFICIAL_SPECS = {
  updatedAt: "2026-12-27",
  providers: {
    "chatgpt.com": { label: "ChatGPT", windowHours: 3, tiers: { free: 15, plus: 80, pro: 400 }, defaultTier: "plus", contextWeight: 0.25, docUrl: "https://openai.com" },
    "claude.ai": { label: "Claude", windowHours: 5, tiers: { free: 18, pro: 45, max5x: 225 }, defaultTier: "pro", contextWeight: 0.65, docUrl: "https://anthropic.com" },
    "google.com": { label: "Gemini", windowHours: 24, tiers: { free: 35, pro: 100, ultra: 300 }, defaultTier: "pro", contextWeight: 0.30, docUrl: "https://google.com" },
    "deepseek.com": { label: "DeepSeek", windowHours: 4, tiers: { free: 120, pro: 120 }, defaultTier: "free", contextWeight: 0.20, docUrl: "https://deepseek.com" }
  }
};
async function runWeeklySelfAudit() {
  const report = { lastAuditTs: Date.now(), lastAuditDate: new Date().toISOString().slice(0, 10), reachable: {}, specsVersion: OFFICIAL_SPECS.updatedAt };
  for (const [host, cfg] of Object.entries(OFFICIAL_SPECS.providers)) {
    try { await fetch(cfg.docUrl, { method: "HEAD", mode: "no-cors", cache: "no-store" }); report.reachable[host] = true; }
    catch (e) { report.reachable[host] = false; }
  }
  await chrome.storage.local.set({ officialSpecs: OFFICIAL_SPECS, auditReport: report });
  return report;
}
chrome.runtime.onInstalled.addListener(async () => { await runWeeklySelfAudit(); chrome.alarms.create("weekly_fuel_audit", { periodInMinutes: 10080 }); });
chrome.alarms.onAlarm.addListener(async (a) => { if (a.name === "weekly_fuel_audit") await runWeeklySelfAudit(); });
chrome.runtime.onMessage.addListener((msg, _s, sendResponse) => {
  if (!msg || !msg.type) return;
  if (msg.type === "RUN_AUDIT_NOW") { runWeeklySelfAudit().then(rep => sendResponse({ ok: true, report: rep })); return true; }
  if (msg.type === "GET_SPECS") { chrome.storage.local.get(["officialSpecs", "auditReport", "telemetryState"], d => sendResponse({ specs: d.officialSpecs || OFFICIAL_SPECS, audit: d.auditReport || null, telemetry: d.telemetryState || {} })); return true; }
  if (msg.type === "SYNC_TELEMETRY") { chrome.storage.local.get(["telemetryState"], d => { const all = d.telemetryState || {}; all[msg.host] = msg.payload; chrome.storage.local.set({ telemetryState: all }, () => sendResponse({ ok: true, all })); }); return true; }
});
