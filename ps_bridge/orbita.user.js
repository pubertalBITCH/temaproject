// ==UserScript==
// @name         KOSMODROM ORBITA 4.5
// @namespace    http://tampermonkey.net
// @version      4.5
// @match        *://*.google.com/*
// @grant        GM_xmlhttpRequest
// @connect      127.0.0.1
// ==/UserScript==
(function () {
    'use strict';
    const URL = 'http://' + '127.0.0.1' + ':8765';
    const TOK = '7edd38ebd87145babc1f743838632585';
    const MAX = 10;
    const BT = String.fromCharCode(96).repeat(3);
    let auto = false, askMode = false, busy = false, step = 0, done = new Set(), cand = '', ticks = 0;
    let st, dot, tBtn, shieldBtn, profSelect, miniDot, panelEl, miniEl;
    function log(m, c = '#9aa0a6') { if (st) { st.textContent = m; st.style.color = c; } }
    function snap() { document.querySelectorAll('code, pre').forEach(e => { const t = (e.innerText || '').trim(); if (t.startsWith('#PS_EXEC')) { const c = t.replace(/^#PS_EXEC\s*/i, '').trim(); if (c) done.add(c); } }); }
    function toggleAuto() { auto = !auto; if (auto) { step = 0; snap(); tBtn.textContent = 'Авто: ВКЛ'; tBtn.style.background = '#137333'; log('Жду команду ИИ...', '#81c995'); } else { tBtn.textContent = 'Авто: ВЫКЛ'; tBtn.style.background = '#2d2e30'; log('Пауза'); } }
    function toggleMinimize() { if (!panelEl || !miniEl) return; const h = panelEl.style.display === 'none'; panelEl.style.display = h ? 'flex' : 'none'; miniEl.style.display = h ? 'none' : 'flex'; }
    /*orbita_clamp*/ window.addEventListener("resize",()=>{const e=document.getElementById("k-ps");if(e&&(e.offsetLeft>window.innerWidth-160||e.offsetTop>window.innerHeight-50)){e.style.left="auto";e.style.top="auto";e.style.right="14px";e.style.bottom="14px";}}); window.addEventListener('keydown', (e) => { if (e.code === 'F9' || e.key === 'F9') { e.preventDefault(); e.stopPropagation(); toggleMinimize(); } if (e.altKey && e.code === 'KeyQ') { e.preventDefault(); toggleMinimize(); } if (e.altKey && e.code === 'KeyA') { e.preventDefault(); toggleAuto(); } }, true);
    function askApproval(cmd) {
        return new Promise((resolve) => {
            const ov = document.createElement('div'); ov.style.cssText = 'position:fixed;inset:0;z-index:2147483647;background:rgba(0,0,0,0.65);display:flex;align-items:center;justify-content:center;font-family:system-ui,sans-serif;';
            const box = document.createElement('div'); box.style.cssText = 'background:#202124;color:#e8eaed;border:1px solid #5f6368;border-radius:14px;padding:18px;width:540px;max-width:90vw;box-shadow:0 12px 32px rgba(0,0,0,0.8);';
            const hdr = document.createElement('div'); hdr.textContent = 'ORBITA 4.5 — Подтверждение команды PowerShell'; hdr.style.cssText = 'font-weight:700;font-size:14px;color:#8ab4f8;margin-bottom:10px;';
            const pre = document.createElement('pre'); pre.textContent = cmd; pre.style.cssText = 'background:#121316;border:1px solid #3c4043;border-radius:8px;padding:10px;max-height:240px;overflow:auto;font-size:12px;color:#81c995;white-space:pre-wrap;margin-bottom:14px;';
            const row = document.createElement('div'); row.style.cssText = 'display:flex;gap:10px;justify-content:flex-end;';
            const bNo = document.createElement('button'); bNo.textContent = 'Отклонить (Esc)'; bNo.style.cssText = 'background:#3c4043;color:#f28b82;border:1px solid #5f6368;border-radius:8px;padding:6px 14px;cursor:pointer;font-weight:600;';
            const bYes = document.createElement('button'); bYes.textContent = 'Выполнить (Enter)'; bYes.style.cssText = 'background:#137333;color:#fff;border:none;border-radius:8px;padding:6px 14px;cursor:pointer;font-weight:600;';
            const doneFn = (r) => { window.removeEventListener('keydown', kh); ov.remove(); resolve(r); };
            const kh = (e) => { if (e.key === 'Enter') { e.preventDefault(); doneFn(true); } if (e.key === 'Escape') { e.preventDefault(); doneFn(false); } };
            /*orbita_clamp*/ window.addEventListener("resize",()=>{const e=document.getElementById("k-ps");if(e&&(e.offsetLeft>window.innerWidth-160||e.offsetTop>window.innerHeight-50)){e.style.left="auto";e.style.top="auto";e.style.right="14px";e.style.bottom="14px";}}); window.addEventListener('keydown', kh); bYes.onclick = () => doneFn(true); bNo.onclick = () => doneFn(false);
            row.append(bNo, bYes); box.append(hdr, pre, row); ov.appendChild(box); document.body.appendChild(ov);
        });
    }
    function ui() {
        if (document.getElementById('k-ps')) return;
        panelEl = document.createElement('div'); panelEl.id = 'k-ps'; panelEl.style.cssText = 'position:fixed;bottom:14px;right:14px;z-index:2147483647;background:#18191c;color:#e3e3e3;border:1px solid #3c4043;border-radius:12px;padding:7px 12px;font-family:system-ui,sans-serif;font-size:12px;box-shadow:0 6px 24px rgba(0,0,0,0.65);display:flex;gap:7px;align-items:center;';
        dot = document.createElement('span'); dot.textContent = '●'; dot.style.cssText = 'color:#888;font-size:13px;';
        const ttl = document.createElement('span'); ttl.textContent = 'ORBITA 4.5'; ttl.style.cssText = 'font-weight:700;color:#8ab4f8;';
        profSelect = document.createElement('select'); profSelect.style.cssText = 'background:#282a2d;color:#e8eaed;border:1px solid #5f6368;border-radius:6px;padding:3px 6px;font-size:11px;cursor:pointer;';
        ['Sandbox', 'KOSMODROM'].forEach(n => { const o = document.createElement('option'); o.value = n; o.textContent = n; profSelect.appendChild(o); });
        profSelect.onchange = async () => { const r = await api('/profile', 'POST', { profile: profSelect.value }); if (r && r.ok) log('Зона: ' + r.active_profile, '#81c995'); };
        shieldBtn = document.createElement('button'); shieldBtn.textContent = 'Щит: АВТО'; shieldBtn.style.cssText = 'background:#2d2e30;color:#81c995;border:1px solid #5f6368;border-radius:6px;padding:4px 8px;cursor:pointer;font-size:11px;font-weight:600;';
        shieldBtn.onclick = () => { askMode = !askMode; shieldBtn.textContent = askMode ? 'Щит: СПРОС' : 'Щит: АВТО'; shieldBtn.style.color = askMode ? '#fdd663' : '#81c995'; };
        tBtn = document.createElement('button'); tBtn.textContent = 'Авто: ВЫКЛ'; tBtn.style.cssText = 'background:#2d2e30;color:#fff;border:1px solid #5f6368;border-radius:6px;padding:4px 9px;cursor:pointer;font-weight:600;'; tBtn.onclick = toggleAuto;
        const sBtn = document.createElement('button'); sBtn.textContent = '▶ 1'; sBtn.style.cssText = 'background:#3c4043;color:#e8eaed;border:none;border-radius:6px;padding:4px 7px;cursor:pointer;';
        sBtn.onclick = async () => { const c = getCmd(); if (!c) { log('Нет #PS_EXEC', '#f28b82'); return; } done.delete(c); await runStep(c); };
        const pBtn = document.createElement('button'); pBtn.textContent = 'ТЗ'; pBtn.style.cssText = 'background:#1a73e8;color:#fff;border:none;border-radius:6px;padding:4px 9px;cursor:pointer;font-weight:600;';
        pBtn.onclick = () => send('Ты подключён к исполнительному контуру KOSMODROM ORBITA 4.5.\nДля выполнения команды PowerShell выведи ОДИН блок кода с #PS_EXEC первой строкой:\n' + BT + 'powershell\n#PS_EXEC\nкоманда\n' + BT + '\nВАЖНО: ты уже в корне проекта — НИКОГДА не пиши абсолютные пути с буквой диска и не используй выход из папки (иначе будет exit_code=-1). Если команда получила exit_code=-1, не повторяй её, а исправь путь на относительный или заверши отчёт. Жди STDOUT/STDERR. Когда задача выполнена — напиши итоговый отчёт БЕЗ #PS_EXEC.\nМоё ТЗ: ', false);
        st = document.createElement('span'); st.textContent = 'Готов'; st.style.cssText = 'color:#9aa0a6;margin-left:2px;max-width:150px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;';
        const minBtn = document.createElement('button'); minBtn.textContent = '—'; minBtn.style.cssText = 'background:transparent;color:#9aa0a6;border:1px solid #3c4043;border-radius:6px;padding:2px 6px;cursor:pointer;font-weight:bold;'; minBtn.onclick = toggleMinimize;
        miniEl = document.createElement('div'); miniEl.id = 'k-ps-mini'; miniEl.style.cssText = 'position:fixed;bottom:14px;right:14px;z-index:2147483647;width:28px;height:28px;border-radius:50%;background:rgba(24,25,28,0.6);border:1px solid rgba(255,255,255,0.18);display:none;align-items:center;justify-content:center;cursor:pointer;';
        miniDot = document.createElement('span'); miniDot.textContent = '●'; miniDot.style.cssText = 'color:#888;font-size:13px;';
        miniEl.appendChild(miniDot); miniEl.onclick = toggleMinimize;
        panelEl.append(dot, ttl, profSelect, shieldBtn, tBtn, sBtn, pBtn, st, minBtn);
        (document.body || document.documentElement).append(panelEl, miniEl);

        // Drag support for ORBITA panel (save pos in localStorage)
        const saved = null;
        if (saved) { try { const p = JSON.parse(saved); panelEl.style.left = p.left; panelEl.style.top = p.top; panelEl.style.right = 'auto'; panelEl.style.bottom = 'auto'; } catch (_) {} }
        let dragging = false, ox = 0, oy = 0;
        panelEl.addEventListener('mousedown', (e) => {
            if (e.target.tagName === 'BUTTON' || e.target.tagName === 'SELECT') return;
            dragging = true; ox = e.clientX - panelEl.offsetLeft; oy = e.clientY - panelEl.offsetTop; e.preventDefault();
        });
        document.addEventListener('mousemove', (e) => { if (!dragging) return; panelEl.style.left = (e.clientX - ox) + 'px'; panelEl.style.top = (e.clientY - oy) + 'px'; panelEl.style.right = 'auto'; panelEl.style.bottom = 'auto'; });
        document.addEventListener('mouseup', () => { if (!dragging) return; dragging = false; localStorage.setItem('orbita_panel_pos', JSON.stringify({ left: panelEl.style.left, top: panelEl.style.top })); });
    }
    function send(txt, sub = true) {
        const eds = Array.from(document.querySelectorAll('textarea, div[contenteditable="true"], [role="textbox"]')).filter(e => e.offsetParent !== null && !e.closest('#k-ps'));
        const ed = eds[eds.length - 1];
        if (!ed) { log('Нет поля ввода', '#f28b82'); return; }
        ed.focus();
        if (ed.tagName === 'TEXTAREA' || ed.tagName === 'INPUT') {
            const pr = ed.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
            Object.getOwnPropertyDescriptor(pr, 'value').set.call(ed, txt);
            ed.dispatchEvent(new Event('input', { bubbles: true })); ed.dispatchEvent(new Event('change', { bubbles: true }));
            // Переводим курсор в конец, чтобы пользователь мог сразу дописать ТЗ
            if (ed.selectionStart !== undefined && ed.selectionEnd !== undefined) {
                ed.selectionStart = ed.selectionEnd = txt.length;
            } else if (ed.setSelectionRange) {
                ed.setSelectionRange(txt.length, txt.length);
            }
            ed.focus();
        } else {
            ed.textContent = ''; document.execCommand('insertText', false, txt); ed.dispatchEvent(new Event('input', { bubbles: true }));
            ed.focus();
        }
        if (sub) setTimeout(async () => { ed.focus(); const b=document.querySelector('button[aria-label*=Send i],button[aria-label*=Отправить i]');if(b)b.click();else await api('/submit','GET'); log('Шаг ' + step + '/10: готово', '#8ab4f8'); }, 600);
    }
    function api(path, m = 'GET', body = null) {
        return new Promise(res => {
            GM_xmlhttpRequest({ method: m, url: URL + path, headers: { 'Content-Type': 'application/json', 'X-Bridge-Token': TOK }, data: body ? JSON.stringify(body) : undefined, onload: r => { try { res(JSON.parse(r.responseText)); } catch (e) { res(null); } }, onerror: () => res(null) });
        });
    }
    function getCmd() {
        const bs = Array.from(document.querySelectorAll('code, pre'));
        for (let i = bs.length - 1; i >= 0; i--) {
            const t = (bs[i].innerText || '').trim();
            if (t.startsWith('#PS_EXEC')) { const c = t.replace(/^#PS_EXEC\s*/i, '').trim(); if (c && c !== 'команда') return c; }
        }
        return null;
    }
    async function runStep(cmd) {
        if (busy) return;
        if (step >= MAX) { auto = false; tBtn.textContent = 'Авто: ВЫКЛ'; tBtn.style.background = '#2d2e30'; log('Лимит шагов', '#f28b82'); return; }
        busy = true; done.add(cmd); step++;
        if (askMode) {
            log('Жду подтверждения...', '#fdd663');
            if (!(await askApproval(cmd))) { busy = false; send('[ORBITA 4.5 | Отклонено]\nПользователь запретил команду.', true); return; }
        }
        log('Шаг ' + step + '/10: выполняю...', '#fdd663');
        try {
            const r = await api('/exec', 'POST', { command: cmd });
            if (!r) { log('Сервер оффлайн!', '#f28b82'); return; }
            send('[ORBITA 4.5 | Шаг ' + step + ' | exit_code=' + r.exit_code + ']\nSTDOUT:\n' + (r.stdout || '(пусто)') + '\nSTDERR:\n' + (r.stderr || '(пусто)') + '\n\nПродолжай по ТЗ.', true);
        } finally { busy = false; }
    }
    setInterval(async () => {
        ui();
        const h = await api('/health', 'GET');
        const col = (h && h.status === 'online') ? '#34a853' : '#ea4335';
        if (dot) dot.style.color = col; if (miniDot) miniDot.style.color = col;
        if (h && h.active_profile && profSelect && document.activeElement !== profSelect) profSelect.value = h.active_profile;
    }, 5000);
    let __orbitaLastText = '', __orbitaLastChange = 0;
    setInterval(async () => {
        ui();
        if (!auto || busy) return;
        const stopBtn = document.querySelector('button[aria-label*="Stop" i], button[aria-label*="Остановить" i]');
        const now = Date.now();
        const lastMsg = (document.querySelector('div[role="presentation"]') || document.body).innerText || '';
        if (lastMsg !== __orbitaLastText) { __orbitaLastText = lastMsg; __orbitaLastChange = now; }
        if (stopBtn && (now - __orbitaLastChange) < 2500) { log('ИИ печатает...', '#fdd663'); cand = ''; ticks = 0; return; }
        const c = getCmd();
        if (!c || done.has(c)) return;
        if (c === cand) ticks++; else { cand = c; ticks = 1; log('Проверяю код...', '#fdd663'); }
        if (ticks >= 2) { cand = ''; ticks = 0; await runStep(c); }
    }, 800);
})();

