// ==UserScript==
// @name         KOSMODROM ORBITA 5.5
// @namespace    http://tampermonkey.net
// @version      5.5
// @match        *://*.google.com/*
// @grant        GM_xmlhttpRequest
// @connect      127.0.0.1
// ==/UserScript==

(function () {
    'use strict';

    const URL = 'http://' + '127.0.0.1' + ':8765';
    const TOK = '7edd38ebd87145babc1f743838632585';
    const BT = String.fromCharCode(96).repeat(3);

    let maxSteps = parseInt(localStorage.getItem('orbita_max_steps') || '20', 10) || 20;
    let auto = false, askMode = false, busy = false, aborted = false;
    let step = 0, errStreak = 0, watchdogRetries = 0, lastActivity = Date.now(), initialTask = '';
    let done = new Set(), failedCmds = new Set();
    let panelEl, miniEl, dot, miniDot, miniLabel, profSelect, stepsInput, shieldBtn, tBtn, stEl, logModal;

    const traceTail = [];
    function pushTrace(layer, msg, isErr = false) {
        const ts = new Date().toLocaleTimeString('ru-RU', { hour12: false });
        traceTail.push({ ts, layer, msg, isErr });
        if (traceTail.length > 50) traceTail.shift();
        if (isErr) {
            const safe = msg.replace(/["`]/g, "'").slice(0, 180);
            api('/exec', 'POST', { command: 'Add-Content -Path "ps_bridge\\orbita_e2e.log" -Value "[' + ts + '] [' + layer + '] ' + safe + '" -Encoding UTF8' });
        }
    }

    function sanitize(s) {
        if (!s) return s;
        return s.replace(/7edd38ebd87145babc1f743838632585/g, '[REDACTED_TOK]')
                .replace(/(sk-[a-zA-Z0-9_-]{20,}|AIza[0-9A-Za-z_-]{30,}|ghp_[a-zA-Z0-9]{20,})/g, '[REDACTED_KEY]')
                .replace(/((?:PASSWORD|SECRET|TOKEN|API_KEY)\s*[=:]\s*)([^\s"'`]+)/gi, '$1[REDACTED]');
    }

    function updateMini() {
        if (!miniEl || !miniLabel) return;
        if (auto) {
            miniLabel.textContent = ' ' + step + '/' + maxSteps;
            miniLabel.style.display = 'inline';
            miniEl.style.borderRadius = '16px'; miniEl.style.padding = '0 9px'; miniEl.style.width = 'auto';
            miniEl.style.borderColor = busy ? '#fdd663' : '#34a853';
        } else {
            miniLabel.textContent = ''; miniLabel.style.display = 'none';
            miniEl.style.borderRadius = '50%'; miniEl.style.padding = '0'; miniEl.style.width = '28px';
            miniEl.style.borderColor = 'rgba(255,255,255,0.22)';
        }
    }

    function setStatus(text, color = '#9aa0a6') {
        if (stEl) { stEl.textContent = text; stEl.style.color = color; }
        updateMini();
    }

    function syncPos(leftPx, topPx, smooth = false) {
        if (!panelEl || !miniEl) return;
        const w = window.innerWidth, h = window.innerHeight;
        const activeEl = panelEl.style.display === 'none' ? miniEl : panelEl;
        const rect = activeEl.getBoundingClientRect();
        const nl = Math.min(Math.max(6, leftPx), Math.max(6, w - (rect.width || 60) - 8)) + 'px';
        const nt = Math.min(Math.max(6, topPx), Math.max(6, h - (rect.height || 36) - 8)) + 'px';
        const tr = smooth ? 'left 0.16s ease-out, top 0.16s ease-out' : 'none';
        panelEl.style.transition = tr; miniEl.style.transition = tr;
        panelEl.style.right = 'auto'; panelEl.style.bottom = 'auto';
        miniEl.style.right = 'auto'; miniEl.style.bottom = 'auto';
        panelEl.style.left = nl; panelEl.style.top = nt;
        miniEl.style.left = nl; miniEl.style.top = nt;
        localStorage.setItem('orbita_pos_55', JSON.stringify({ left: nl, top: nt }));
    }

    function adaptScreen(smooth = true) {
        if (!panelEl || !miniEl) return;
        const w = window.innerWidth, compact = w < 1000;
        panelEl.style.maxWidth = (w - 20) + 'px';
        panelEl.style.flexWrap = compact ? 'wrap' : 'nowrap';
        panelEl.style.padding = compact ? '5px 8px' : '6px 11px';
        panelEl.style.gap = compact ? '4px' : '7px';
        panelEl.style.fontSize = compact ? '11px' : '12px';
        if (stEl) stEl.style.maxWidth = compact ? '115px' : '185px';
        const saved = JSON.parse(localStorage.getItem('orbita_pos_55') || 'null');
        if (saved && saved.left && saved.top) syncPos(parseFloat(saved.left), parseFloat(saved.top), smooth);
    }
    function captureInitialTask() {
        const msgs = Array.from(document.querySelectorAll('[data-message-author-role="user"], .user-query, [role="listitem"]'));
        for (let i = msgs.length - 1; i >= 0; i--) {
            const t = (msgs[i].innerText || '').trim();
            if (t && !t.startsWith('[ORBITA') && t.length > 3) { initialTask = t.replace(/\s+/g, ' ').slice(0, 140); break; }
        }
    }

    function stopAll(reason = 'СТОП (Esc)') {
        auto = false; aborted = true;
        const ov = document.getElementById('orbita-confirm-ov'); if (ov) ov.remove();
        if (tBtn) { tBtn.textContent = 'Авто: ВЫКЛ'; tBtn.style.background = '#2d2e30'; }
        setStatus(reason, '#f28b82'); pushTrace('UI', reason, true);
    }

    function toggleAuto() {
        if (auto) { stopAll('Пауза'); return; }
        auto = true; aborted = false; step = 0; errStreak = 0; watchdogRetries = 0; lastActivity = Date.now();
        captureInitialTask();
        const all = Array.from(document.querySelectorAll('pre, code'));
        all.slice(0, -3).forEach(el => {
            el.dataset.orbitaSeen = '1';
            const t = (el.innerText || '').trim();
            const m = t.match(/(?:^|\n)\s*#PS_EXEC\s*\n([\s\S]+)/i); if (m) { const c = m[1].trim(); if (c) done.add(c); }
        });
        tBtn.textContent = 'Авто: ВКЛ'; tBtn.style.background = '#137333';
        setStatus('0/' + maxSteps + ' · Старт…', '#81c995'); pushTrace('UI', 'Автопилот 5.5 запущен');
    }

    function toggleMin() {
        if (!panelEl || !miniEl) return;
        const r = (panelEl.style.display === 'none' ? miniEl : panelEl).getBoundingClientRect();
        const h = panelEl.style.display === 'none';
        panelEl.style.display = h ? 'flex' : 'none'; miniEl.style.display = h ? 'none' : 'flex';
        updateMini(); syncPos(h ? Math.max(10, window.innerWidth - panelEl.offsetWidth - 16) : window.innerWidth - 46, r.top, true);
    }

    window.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            if (logModal && logModal.style.display === 'flex') { logModal.style.display = 'none'; return; }
            if (auto || busy || document.getElementById('orbita-confirm-ov')) { e.preventDefault(); e.stopPropagation(); stopAll('СТОП (Esc)'); }
        }
        if (e.code === 'F9') { e.preventDefault(); toggleMin(); }
        if (e.altKey && e.code === 'KeyA') { e.preventDefault(); toggleAuto(); }
    }, true);

    function attachDrag(el, isMini) {
        let drag = false, moved = false, dx = 0, dy = 0;
        el.addEventListener('mousedown', (e) => {
            if (!isMini && (e.target.tagName === 'BUTTON' || e.target.tagName === 'SELECT' || e.target.tagName === 'INPUT')) return;
            drag = true; moved = false; const r = el.getBoundingClientRect();
            dx = e.clientX - r.left; dy = e.clientY - r.top;
        });
        window.addEventListener('mousemove', (e) => { if (drag) { moved = true; syncPos(e.clientX - dx, e.clientY - dy, false); } });
        window.addEventListener('mouseup', () => { if (drag) { drag = false; if (isMini && !moved) toggleMin(); } });
    }

    function openLog() {
        if (!logModal) {
            logModal = document.createElement('div');
            logModal.style.cssText = 'position:fixed;inset:0;z-index:2147483647;background:rgba(0,0,0,0.65);display:none;align-items:center;justify-content:center;font-family:system-ui,sans-serif;';
            const card = document.createElement('div'); card.id = 'orbita-diag-card';
            card.style.cssText = 'background:#18191c;color:#e8eaed;border:1px solid #3c4043;border-radius:14px;padding:16px;width:620px;max-width:92vw;display:flex;flex-direction:column;gap:10px;';
            logModal.appendChild(card); logModal.onclick = (e) => { if (e.target === logModal) logModal.style.display = 'none'; };
            document.body.appendChild(logModal);
        }
        const card = document.getElementById('orbita-diag-card'); card.innerHTML = '';
        const body = document.createElement('pre');
        body.style.cssText = 'background:#101114;border:1px solid #2d2e30;border-radius:8px;padding:10px;max-height:240px;overflow:auto;font-size:11px;color:#bdc1c6;margin:0;white-space:pre-wrap;';
        body.textContent = traceTail.length ? traceTail.map(x => x.ts + ' [' + x.layer + '] ' + (x.isErr ? 'ERR: ' : '') + x.msg).join('\n') : 'Лог пуст.';
        const row = document.createElement('div'); row.style.cssText = 'display:flex;gap:8px;justify-content:flex-end;';
        const healBtn = document.createElement('button'); healBtn.textContent = 'Автопочинка';
        healBtn.style.cssText = 'background:#137333;color:#fff;border:none;border-radius:6px;padding:6px 12px;cursor:pointer;';
        healBtn.onclick = () => { done.clear(); failedCmds.clear(); aborted = false; busy = false; errStreak = 0; watchdogRetries = 0; document.querySelectorAll('pre, code').forEach(el => delete el.dataset.orbitaSeen); setStatus('Сброшено · Готов', '#81c995'); openLog(); };
        row.append(healBtn); card.append(body, row); logModal.style.display = 'flex';
    }
    function buildUI() {
        if (document.getElementById('k-ps')) return;
        panelEl = document.createElement('div'); panelEl.id = 'k-ps';
        panelEl.style.cssText = 'position:fixed;bottom:14px;right:14px;z-index:2147483647;background:#18191c;color:#e3e3e3;border:1px solid #3c4043;border-radius:12px;padding:6px 11px;font-family:system-ui,sans-serif;font-size:12px;box-shadow:0 6px 24px rgba(0,0,0,0.7);display:flex;gap:7px;align-items:center;';
        dot = document.createElement('span'); dot.textContent = '●'; dot.style.cssText = 'color:#888;font-size:13px;';
        const ttl = document.createElement('span'); ttl.textContent = 'ORBITA 5.5'; ttl.style.cssText = 'font-weight:700;color:#8ab4f8;white-space:nowrap;cursor:move;user-select:none;';

        profSelect = document.createElement('select');
        profSelect.style.cssText = 'background:#282a2d;color:#e8eaed;border:1px solid #5f6368;border-radius:6px;padding:3px 6px;font-size:11px;cursor:pointer;';
        new Array('Sandbox', 'KOSMODROM').forEach(n => { const o = document.createElement('option'); o.value = n; o.textContent = n; profSelect.appendChild(o); });
        profSelect.onchange = async () => { const r = await api('/profile', 'POST', { profile: profSelect.value }); if (r && r.ok) setStatus('Зона: ' + r.active_profile, '#81c995'); };

        const dl = document.createElement('datalist'); dl.id = 'orbita-steps-list';
        new Array(10, 20, 30, 50, 100).forEach(num => { const opt = document.createElement('option'); opt.value = String(num); dl.appendChild(opt); });
        stepsInput = document.createElement('input'); stepsInput.type = 'number'; stepsInput.min = '1'; stepsInput.max = '200';
        stepsInput.setAttribute('list', 'orbita-steps-list'); stepsInput.value = String(maxSteps);
        stepsInput.style.cssText = 'width:46px;background:#282a2d;color:#e8eaed;border:1px solid #5f6368;border-radius:6px;padding:3px 5px;font-size:11px;text-align:center;';
        stepsInput.onchange = () => { maxSteps = Math.max(1, Math.min(200, parseInt(stepsInput.value, 10) || 20)); stepsInput.value = String(maxSteps); localStorage.setItem('orbita_max_steps', String(maxSteps)); setStatus('Лимит: ' + maxSteps, '#8ab4f8'); };

        shieldBtn = document.createElement('button'); shieldBtn.textContent = 'Щит: АВТО';
        shieldBtn.style.cssText = 'background:#2d2e30;color:#81c995;border:1px solid #5f6368;border-radius:6px;padding:4px 8px;cursor:pointer;font-size:11px;font-weight:600;white-space:nowrap;';
        shieldBtn.onclick = () => { askMode = !askMode; shieldBtn.textContent = askMode ? 'Щит: СПРОС' : 'Щит: АВТО'; shieldBtn.style.color = askMode ? '#fdd663' : '#81c995'; };

        tBtn = document.createElement('button'); tBtn.textContent = 'Авто: ВЫКЛ';
        tBtn.style.cssText = 'background:#2d2e30;color:#fff;border:1px solid #5f6368;border-radius:6px;padding:4px 9px;cursor:pointer;font-weight:600;white-space:nowrap;';
        tBtn.onclick = toggleAuto;

        const sBtn = document.createElement('button'); sBtn.textContent = '▶ 1';
        sBtn.style.cssText = 'background:#3c4043;color:#e8eaed;border:none;border-radius:6px;padding:4px 7px;cursor:pointer;';
        sBtn.onclick = async () => { aborted = false; const c = getCmd(true); if (!c) { setStatus('Нет #PS_EXEC', '#f28b82'); return; } done.delete(c.cmd); await runStep(c); };

        const pBtn = document.createElement('button'); pBtn.textContent = 'ТЗ';
        pBtn.style.cssText = 'background:#1a73e8;color:#fff;border:none;border-radius:6px;padding:4px 9px;cursor:pointer;font-weight:600;';
        pBtn.onclick = () => send('Ты подключён к KOSMODROM ORBITA 5.5.\nВыведи ОДИН блок кода с #PS_EXEC первой строкой:\n' + BT + 'powershell\n#PS_EXEC\nкоманда\n' + BT + '\nЖди STDOUT/STDERR. Итог пиши БЕЗ #PS_EXEC.\nТЗ: ', false);

        const logBtn = document.createElement('button'); logBtn.textContent = 'Лог';
        logBtn.style.cssText = 'background:#2d2e30;color:#9aa0a6;border:1px solid #3c4043;border-radius:6px;padding:4px 7px;cursor:pointer;font-size:11px;';
        logBtn.onclick = openLog;

        stEl = document.createElement('span'); stEl.textContent = 'Готов (0/' + maxSteps + ')';
        stEl.style.cssText = 'color:#9aa0a6;margin-left:2px;min-width:110px;max-width:185px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;display:inline-block;';

        const minBtn = document.createElement('button'); minBtn.textContent = '—';
        minBtn.style.cssText = 'background:transparent;color:#9aa0a6;border:1px solid #3c4043;border-radius:6px;padding:2px 6px;cursor:pointer;font-weight:bold;';
        minBtn.onclick = toggleMin;

        miniEl = document.createElement('div'); miniEl.id = 'k-ps-mini';
        miniEl.style.cssText = 'position:fixed;bottom:14px;right:14px;z-index:2147483647;width:28px;height:28px;border-radius:50%;background:rgba(24,25,28,0.85);border:1px solid rgba(255,255,255,0.22);display:none;align-items:center;justify-content:center;cursor:move;user-select:none;font-size:11px;font-weight:700;color:#e8eaed;';
        miniDot = document.createElement('span'); miniDot.textContent = '●'; miniDot.style.cssText = 'color:#888;font-size:13px;';
        miniLabel = document.createElement('span'); miniLabel.style.cssText = 'display:none;margin-left:2px;';
        miniEl.append(miniDot, miniLabel);

        attachDrag(panelEl, false); attachDrag(miniEl, true);
        panelEl.append(dot, ttl, profSelect, dl, stepsInput, shieldBtn, tBtn, sBtn, pBtn, logBtn, stEl, minBtn);
        (document.body || document.documentElement).append(panelEl, miniEl);
        adaptScreen(false);
        window.addEventListener('resize', () => adaptScreen(true));
        new ResizeObserver(() => adaptScreen(false)).observe(document.documentElement);
    }
    function send(txt, sub = true) {
        if (aborted && sub) return;
        const eds = Array.from(document.querySelectorAll('textarea, div[contenteditable="true"], [role="textbox"]')).filter(e => e.offsetParent !== null && !e.closest('#k-ps'));
        const ed = eds.pop();
        if (!ed) { setStatus('Нет поля ввода', '#f28b82'); return; }
        if (document.hasFocus()) ed.focus();
        if (ed.tagName === 'TEXTAREA' || ed.tagName === 'INPUT') {
            const pr = ed.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
            Object.getOwnPropertyDescriptor(pr, 'value').set.call(ed, txt);
            ed.dispatchEvent(new Event('input', { bubbles: true })); ed.dispatchEvent(new Event('change', { bubbles: true }));
        } else {
            ed.textContent = ''; document.execCommand('insertText', false, txt); ed.dispatchEvent(new Event('input', { bubbles: true }));
        }
        if (sub) {
            setTimeout(async () => {
                if (aborted) return;
                const fireSubmit = async () => {
                    const btns = Array.from(document.querySelectorAll('button[aria-label*="Send" i], button[aria-label*="Отправить" i], button[type="submit"], button[data-testid*="send" i]')).filter(b => b.offsetParent !== null && !b.disabled && !b.closest('#k-ps'));
                    if (btns.length) {
                        const btn = btns.pop();
                        btn.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true }));
                        btn.dispatchEvent(new MouseEvent('mousedown', { bubbles: true }));
                        btn.click();
                    } else {
                        ed.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true }));
                        if (document.hasFocus()) { ed.focus(); await api('/submit', 'GET'); }
                    }
                };
                await fireSubmit();
                setTimeout(async () => {
                    if (aborted) return;
                    const rem = (ed.value !== undefined ? ed.value : ed.textContent || '').trim();
                    if (rem.length > 10) {
                        pushTrace('E2E', 'Дожим отправки сообщения', true);
                        await fireSubmit();
                    }
                    lastActivity = Date.now();
                    watchdogRetries = 0;
                    setStatus(step + '/' + maxSteps + ' · Отправлено', '#8ab4f8');
                }, 1100);
            }, 400);
        }
    }

    function api(path, m = 'GET', body = null) {
        return new Promise(res => {
            GM_xmlhttpRequest({ method: m, url: URL + path, headers: { 'Content-Type': 'application/json', 'X-Bridge-Token': TOK }, data: body ? JSON.stringify(body) : undefined, onload: r => { try { res(JSON.parse(r.responseText)); } catch (e) { res(null); } }, onerror: () => res(null) });
        });
    }

    function getCmd(force = false) {
        const bs = Array.from(document.querySelectorAll('pre, code')).slice(-8);
        for (let i = bs.length - 1; i >= 0; i--) {
            if (!force && bs[i].dataset.orbitaSeen === '1') continue;
            const t = (bs[i].innerText || '').trim();
            const m = t.match(/(?:^|\n)\s*#PS_EXEC\s*\n([\s\S]+)/i); if (m) { const c = m[1].trim(); if (c && c !== 'команда') return { cmd: c, el: bs[i] }; }
        }
        return null;
    }

    async function runStep(cmdObj) {
        const cmd = cmdObj.cmd, el = cmdObj.el;
        if (busy || aborted) return;
        if (step >= maxSteps) { stopAll('Лимит ' + maxSteps + ' шагов'); return; }
        if (failedCmds.has(cmd)) {
            if (el) el.dataset.orbitaSeen = '1';
            pushTrace('E2E', 'Anti-Loop: повтор упавшей команды', true);
            send('[ORBITA 5.5 | Anti-Loop]' + String.fromCharCode(10) + 'Эта команда уже вызвала ошибку. Выбери другой путь или заверши без #PS_EXEC.', true);
            return;
        }
        busy = true; done.add(cmd); if (el) el.dataset.orbitaSeen = '1';
        step++; lastActivity = Date.now(); watchdogRetries = 0;

        if (askMode) {
            setStatus(step + '/' + maxSteps + ' · Жду Щит', '#fdd663');
            const ok = await new Promise((resolve) => {
                const ov = document.createElement('div'); ov.id = 'orbita-confirm-ov';
                ov.style.cssText = 'position:fixed;inset:0;z-index:2147483647;background:rgba(0,0,0,0.68);display:flex;align-items:center;justify-content:center;font-family:system-ui,sans-serif;';
                const box = document.createElement('div'); box.style.cssText = 'background:#202124;color:#e8eaed;border:1px solid #5f6368;border-radius:14px;padding:18px;width:520px;max-width:90vw;';
                const pre = document.createElement('pre'); pre.textContent = cmd; pre.style.cssText = 'background:#121316;padding:10px;border-radius:8px;max-height:220px;overflow:auto;color:#81c995;white-space:pre-wrap;margin-bottom:12px;';
                const bYes = document.createElement('button'); bYes.textContent = 'Выполнить'; bYes.style.cssText = 'background:#137333;color:#fff;border:none;border-radius:6px;padding:6px 14px;cursor:pointer;margin-right:8px;';
                const bNo = document.createElement('button'); bNo.textContent = 'Стоп'; bNo.style.cssText = 'background:#3c4043;color:#f28b82;border:none;border-radius:6px;padding:6px 14px;cursor:pointer;';
                bYes.onclick = () => { ov.remove(); resolve(true); }; bNo.onclick = () => { ov.remove(); resolve(false); };
                box.append(pre, bYes, bNo); ov.appendChild(box); document.body.appendChild(ov);
            });
            if (!ok || aborted) { busy = false; if (!aborted) send('[ORBITA 5.5 | Отклонено]' + String.fromCharCode(10) + 'Пользователь запретил команду.', true); return; }
        }

        setStatus(step + '/' + maxSteps + ' · Выполняю…', '#fdd663'); pushTrace('EXEC', 'Шаг ' + step + ': старт');
        try {
            const r = await api('/exec', 'POST', { command: cmd });
            if (aborted) return;
            if (!r) { setStatus('Сервер оффлайн', '#f28b82'); pushTrace('NET', 'Сервер 8765 оффлайн', true); return; }
            if (r.exit_code !== 0) {
                errStreak++; failedCmds.add(cmd);
                pushTrace('EXEC', 'Шаг ' + step + ' код ' + r.exit_code + ': ' + (r.stderr || '').slice(0, 90), true);
                if (errStreak >= 3) { stopAll('3 ошибки подряд'); openLog(); return; }
            } else { errStreak = 0; pushTrace('EXEC', 'Шаг ' + step + ' ОК'); }
            const nl = String.fromCharCode(10);
            const anchor = (step % 5 === 0 && initialTask) ? (nl + '[Цель ТЗ: ' + initialTask + ']') : '';
            send('[ORBITA 5.5 | Шаг ' + step + '/' + maxSteps + ' | exit_code=' + r.exit_code + ']' + nl + 'STDOUT:' + nl + sanitize(r.stdout || '(пусто)') + nl + 'STDERR:' + nl + sanitize(r.stderr || '(пусто)') + anchor + nl + nl + 'Продолжай по ТЗ.', true);
        } finally { busy = false; lastActivity = Date.now(); }
    }

    setInterval(async () => {
        buildUI();
        const h = await api('/health', 'GET');
        const col = (h && h.status === 'online') ? '#34a853' : '#ea4335';
        if (dot) dot.style.color = col; if (miniDot) miniDot.style.color = col;
        if (h && h.active_profile && profSelect && document.activeElement !== profSelect) profSelect.value = h.active_profile;
    }, 5000);

    setInterval(async () => {
        buildUI();
        if (!auto || busy || aborted) return;
        const bodyTxt = (document.body.innerText || '').slice(-900);
        if (bodyTxt.includes('ГОТОВОГОТОВО') && !getCmd(false)) {
            stopAll('ТЗ выполнено (ГОТОВО)');
            return;
        }
        const stopBtn = Array.from(document.querySelectorAll('button[aria-label*="Stop generating" i], button[aria-label*="Остановить генерацию" i]')).find(b => {
            const r = b.getBoundingClientRect();
            const st = window.getComputedStyle(b);
            return b.offsetParent !== null && st.display !== 'none' && st.visibility !== 'hidden' && parseFloat(st.opacity || '1') > 0.1 && r.width > 4 && r.height > 4 && !b.disabled;
        });
        const elapsedSec = Math.floor((Date.now() - lastActivity) / 1000);
        if (stopBtn && elapsedSec < 180) { setStatus(step + '/' + maxSteps + ' · ИИ пишет… ' + elapsedSec + 'с', '#fdd663'); return; }
        if (Date.now() - lastActivity > 90000 && !document.getElementById('orbita-confirm-ov')) {
            if (watchdogRetries < 2) {
                watchdogRetries++; lastActivity = Date.now();
                pushTrace('WATCHDOG', 'Затуп >90с — импульс (' + watchdogRetries + '/2)', true);
                setStatus(step + '/' + maxSteps + ' · Watchdog (' + watchdogRetries + '/2)', '#fdd663');
                send('[ORBITA 5.5 | Watchdog]' + String.fromCharCode(10) + 'Продолжай выполнение ТЗ с текущего шага.', true);
                return;
            } else { stopAll('Зависание (Watchdog)'); return; }
        }
        const found = getCmd(false);
        if (!found) return;
        if (done.has(found.cmd)) { found.el.dataset.orbitaSeen = '1'; return; }
        await runStep(found);
    }, 700);
})();
