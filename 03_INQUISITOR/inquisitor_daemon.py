from __future__ import annotations
import asyncio, hashlib, json, os, re, shutil, subprocess, sys, time, urllib.request
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any
from aiohttp import web

ROOT = Path('C:/WORK/01_PROJECTS/KOSMODROM')
INQ_DIR = ROOT / '03_INQUISITOR'
REPORT_MD = INQ_DIR / 'INCIDENTS_REPORT.md'
STATE_JSON = INQ_DIR / 'inquisitor_state.json'
INQUISITOR_PORT = 8090

@dataclass
class SentinelVerdict:
    sentinel: str
    purified: bool
    heresy: str = ''
    sanctified: str = ''
    meta: dict[str, Any] = field(default_factory=dict)

@dataclass
class OrdoReport:
    ordo: str
    domain: str
    sanctified_ok: bool
    verdicts: list[SentinelVerdict] = field(default_factory=list)

class ExterminatusLimiter:
    def __init__(self, max_purges: int = 3, window_sec: int = 300) -> None:
        self.max_purges = max_purges
        self.window_sec = window_sec
        self._history: dict[str, list[float]] = {}
    def authorize_purge(self, domain: str) -> bool:
        now = time.time()
        arr = [t for t in self._history.get(domain, []) if now - t < self.window_sec]
        self._history[domain] = arr
        if len(arr) >= self.max_purges:
            return False
        arr.append(now)
        return True

def _vox_ping(url: str, timeout: float = 3.0) -> tuple[bool, str]:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            body = resp.read().decode('utf-8', errors='ignore')
            return (200 <= resp.status < 300), body[:200]
    except Exception as exc:
        return False, str(exc)

def _exterminatus_port(port: int) -> list[int]:
    purged: list[int] = []
    if sys.platform != 'win32':
        return purged
    cmd = f'Get-NetTCPConnection -LocalPort {port} -ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess -Unique'
    res = subprocess.run(['powershell', '-NoProfile', '-Command', cmd], capture_output=True, text=True)
    for line in res.stdout.splitlines():
        line = line.strip()
        if line.isdigit():
            pid = int(line)
            if pid > 4 and pid != os.getpid():
                subprocess.run(['taskkill', '/F', '/PID', str(pid)], capture_output=True)
                purged.append(pid)
    return purged

class BaseOrdo:
    ordo_name: str = 'OrdoBase'
    domain_name: str = 'BASE'
    def service_sentinels(self, limiter: ExterminatusLimiter) -> list[Any]:
        return []
    def crusade(self, limiter: ExterminatusLimiter) -> OrdoReport:
        verdicts: list[SentinelVerdict] = []
        for fn in self.service_sentinels(limiter):
            try:
                verdicts.append(fn())
            except Exception as exc:
                verdicts.append(SentinelVerdict(sentinel=fn.__name__, purified=False, heresy=f'Sentinel error: {exc}'))
        return OrdoReport(ordo=self.ordo_name, domain=self.domain_name, sanctified_ok=all(v.purified for v in verdicts), verdicts=verdicts)

class OrdoOrbita(BaseOrdo):
    ordo_name = 'OrdoOrbita'
    domain_name = 'ORBITA_4_5'
    def service_sentinels(self, limiter: ExterminatusLimiter) -> list[Any]:
        return [self._sentinel_orbita_script, lambda: self._sentinel_orbita_port_8765(limiter)]
    def _sentinel_orbita_script(self) -> SentinelVerdict:
        script = ROOT / 'ps_bridge' / 'orbita.user.js'
        if not script.exists():
            subprocess.run(['git', '-C', str(ROOT), 'checkout', '--', 'ps_bridge/orbita.user.js'], capture_output=True)
            return SentinelVerdict('SentinelOrbitaScript', purified=script.exists(), heresy='Missing orbita.user.js', sanctified='Restored from Git')
        raw = script.read_bytes()
        fixes = []
        if raw.startswith(b'\xef\xbb\xbf'):
            script.write_bytes(raw[3:])
            fixes.append('Purged UTF-8 BOM taint')
        txt = script.read_text(encoding='utf-8', errors='ignore')
        if '// ==UserScript==' not in txt:
            subprocess.run(['git', '-C', str(ROOT), 'checkout', '--', 'ps_bridge/orbita.user.js'], capture_output=True)
            fixes.append('Restored broken UserScript header from Git')
        return SentinelVerdict('SentinelOrbitaScript', purified=True, sanctified='; '.join(fixes))
    def _sentinel_orbita_port_8765(self, limiter: ExterminatusLimiter) -> SentinelVerdict:
        url = 'http://127.0.0.1' + ':8765/health'
        ok, info = _vox_ping(url, timeout=2.5)
        if not ok and ('404' in info or '405' in info or 'HTTP' in info):
            ok = True
        if ok:
            return SentinelVerdict('SentinelOrbitaPort8765', purified=True, meta={'port': 8765})
        if limiter.authorize_purge(self.domain_name):
            killed = _exterminatus_port(8765)
            subprocess.Popen(['wscript.exe', str(ROOT / 'ps_bridge' / 'start_orbita_silent.vbs')], cwd=str(ROOT))
            return SentinelVerdict('SentinelOrbitaPort8765', purified=True, heresy=f'Port 8765 silent ({info[:80]})', sanctified=f'Exterminatus PIDs {killed} and restarted ORBITA 8765')
        return SentinelVerdict('SentinelOrbitaPort8765', purified=False, heresy='ExterminatusLimiter locked for ORBITA 8765')

class OrdoMonstrum(BaseOrdo):
    ordo_name = 'OrdoMonstrum'
    domain_name = 'MONSTER_BRIDGE'
    def service_sentinels(self, limiter: ExterminatusLimiter) -> list[Any]:
        return [self._sentinel_monster_mirrors, lambda: self._sentinel_monster_port_8045(limiter)]
    def _sentinel_monster_mirrors(self) -> SentinelVerdict:
        primary = ROOT / '02_MONSTER_LAB' / 'local_bridge.py'
        mirror = ROOT / 'projects' / 'tg_control' / '02_MONSTER_LAB' / 'local_bridge.py'
        if primary.exists() and mirror.exists():
            if hashlib.sha256(primary.read_bytes()).hexdigest() != hashlib.sha256(mirror.read_bytes()).hexdigest():
                shutil.copy2(primary, mirror)
                return SentinelVerdict('SentinelMonsterMirrors', purified=True, heresy='Mirror schism detected', sanctified='Synchronized local_bridge.py across repos')
        return SentinelVerdict('SentinelMonsterMirrors', purified=True)
    def _sentinel_monster_port_8045(self, limiter: ExterminatusLimiter) -> SentinelVerdict:
        url = 'http://127.0.0.1' + ':8045/health'
        ok, info = _vox_ping(url, timeout=3.0)
        if ok:
            return SentinelVerdict('SentinelMonsterPort8045', purified=True, meta={'port': 8045})
        if limiter.authorize_purge(self.domain_name):
            killed = _exterminatus_port(8045)
            subprocess.Popen(['pythonw.exe', str(ROOT / '02_MONSTER_LAB' / 'local_bridge.py')], cwd=str(ROOT))
            return SentinelVerdict('SentinelMonsterPort8045', purified=True, heresy=f'Monster 8045 unresponsive ({info[:80]})', sanctified=f'Exterminatus PIDs {killed} and restarted Monster 8045')
        return SentinelVerdict('SentinelMonsterPort8045', purified=False, heresy='ExterminatusLimiter locked for Monster 8045')

class OrdoMechanicus(BaseOrdo):
    ordo_name = 'OrdoMechanicus'
    domain_name = 'KOSMODROM_CORE'
    def service_sentinels(self, limiter: ExterminatusLimiter) -> list[Any]:
        return [self._sentinel_opencode_scrolls, self._sentinel_cup_registry]
    def _sentinel_opencode_scrolls(self) -> SentinelVerdict:
        local_cfg = ROOT / 'opencode.json'
        global_cfg = Path.home() / '.config' / 'opencode' / 'opencode.json'
        fixes = []
        for cfg in (local_cfg, global_cfg):
            if not cfg.exists():
                continue
            raw = cfg.read_bytes()
            dirty = raw.startswith(b'\xef\xbb\xbf')
            txt = raw.decode('utf-8-sig', errors='ignore').lstrip()
            try:
                data, end_idx = json.JSONDecoder().raw_decode(txt)
                if txt[end_idx:].strip():
                    dirty = True
                if dirty:
                    cfg.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')
                    fixes.append(f'Purified BOM/tail in {cfg.name}')
            except Exception as exc:
                if cfg == global_cfg and local_cfg.exists():
                    shutil.copy2(local_cfg, global_cfg)
                    fixes.append(f'Restored global opencode.json ({exc})')
                else:
                    return SentinelVerdict('SentinelOpenCodeScrolls', purified=False, heresy=f'Corrupted {cfg}: {exc}')
        if local_cfg.exists():
            try:
                data = json.loads(local_cfg.read_text(encoding='utf-8-sig'))
                key = (data.get('provider', {}).get('anymodel', {}).get('options', {}).get('apiKey') or '').strip()
                monster_env = ROOT / '02_MONSTER_LAB' / '.env'
                if key.startswith('sk-'):
                    cur = monster_env.read_text(encoding='utf-8') if monster_env.exists() else ''
                    if key not in cur:
                        monster_env.write_text(f'ANYMODEL_API_KEY={key}\n', encoding='utf-8')
                        fixes.append('Synced ANYMODEL_API_KEY to 02_MONSTER_LAB/.env')
            except Exception:
                pass
        return SentinelVerdict('SentinelOpenCodeScrolls', purified=True, sanctified='; '.join(fixes))
    def _sentinel_cup_registry(self) -> SentinelVerdict:
        reg = ROOT / 'ps_bridge' / 'kosmodrom_services.json'
        if not reg.exists():
            return SentinelVerdict('SentinelCupRegistry', purified=False, heresy='Missing kosmodrom_services.json')
        try:
            items = json.loads(reg.read_text(encoding='utf-8-sig'))
            if not isinstance(items, list) or len(items) < 2:
                return SentinelVerdict('SentinelCupRegistry', purified=False, heresy='Cup registry has fewer than 2 services')
            return SentinelVerdict('SentinelCupRegistry', purified=True, meta={'registered_services': len(items)})
        except Exception as exc:
            return SentinelVerdict('SentinelCupRegistry', purified=False, heresy=f'Corrupted Cup registry: {exc}')

class OrdoVektor(BaseOrdo):
    ordo_name = 'OrdoVektor'
    domain_name = 'VEKTOR_TG_CONTROL'
    def service_sentinels(self, limiter: ExterminatusLimiter) -> list[Any]:
        return [self._sentinel_latin1_headers, self._sentinel_remote_beacon, lambda: self._sentinel_vps_guard(limiter)]

    def _read_deploy_cfg(self) -> dict[str, str]:
        cfg = dict(os.environ)
        for env_p in (ROOT / '.env', ROOT / 'projects' / 'tg_control' / '.env'):
            if env_p.is_file():
                for line in env_p.read_text('utf-8', errors='ignore').splitlines():
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        k, v = line.split('=', 1)
                        k, v = k.strip(), v.strip().strip(chr(34)).strip(chr(39))
                        if k and v and k not in cfg:
                            cfg[k] = v
        return cfg

    def _sentinel_vps_guard(self, limiter: ExterminatusLimiter) -> SentinelVerdict:
        cfg = self._read_deploy_cfg()
        host = cfg.get('DEPLOY_HOST', '').strip()
        if not host:
            return SentinelVerdict('SentinelVpsGuard', purified=True, meta={'vps': 'not_configured'})
        user = cfg.get('DEPLOY_USER', 'root').strip() or 'root'
        port = cfg.get('DEPLOY_PORT', '22').strip() or '22'
        container = cfg.get('DEPLOY_CONTAINER', 'tg_control').strip() or 'tg_control'
        key_path = cfg.get('DEPLOY_KEY', '').strip()
        ssh_base = ['ssh', '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=no', '-o', 'ConnectTimeout=5', '-p', port]
        if key_path:
            ssh_base += ['-i', key_path]
        target = f'{user}@{host}'
        probe_cmd = f'docker inspect -f "{{{{.State.Running}}}}" {container} 2>/dev/null || echo MISSING'
        proc = subprocess.run(ssh_base + [target, probe_cmd], capture_output=True, text=True, timeout=10)
        out = (proc.stdout or '').strip()
        if proc.returncode == 0 and out == 'true':
            return SentinelVerdict('SentinelVpsGuard', purified=True, meta={'vps': host, 'container': container, 'state': 'running'})
        if limiter.authorize_purge('VEKTOR_VPS'):
            subprocess.run(ssh_base + [target, f'docker restart {container}'], capture_output=True, text=True, timeout=15)
            return SentinelVerdict('SentinelVpsGuard', purified=True, heresy=f'VPS {host} {container} state={out}', sanctified=f'Restarted {container} on {host}', meta={'vps': host, "container": container, "state": "restarted"})
        return SentinelVerdict('SentinelVpsGuard', purified=False, heresy=f'VPS {host} {container} down')

    def _sentinel_latin1_headers(self) -> SentinelVerdict:
        src_root = ROOT / 'projects' / 'tg_control' / 'src'
        if not src_root.exists():
            return SentinelVerdict('SentinelLatin1Headers', purified=True)
        q1 = chr(34)
        q2 = chr(39)
        pattern = re.compile(f'User-Agent[{q1}{q2}]\\s*:\\s*[{q1}{q2}]([^{q1}{q2}]+)[{q1}{q2}]')
        fixes = []
        for py in src_root.rglob('*.py'):
            txt = py.read_text(encoding='utf-8', errors='ignore')
            changed = False
            for m in pattern.finditer(txt):
                ua = m.group(1)
                try:
                    ua.encode('latin-1')
                except UnicodeEncodeError:
                    safe_ua = ua.encode('ascii', errors='ignore').decode('ascii') or 'Mozilla/5.0 (VEKTOR)'
                    txt = txt.replace(ua, safe_ua)
                    changed = True
                    fixes.append(f'Purged non-latin1 User-Agent in {py.name}')
            if changed:
                py.write_text(txt, encoding='utf-8')
        return SentinelVerdict('SentinelLatin1Headers', purified=True, sanctified='; '.join(fixes))
    def _sentinel_remote_beacon(self) -> SentinelVerdict:
        tg_env = ROOT / 'projects' / 'tg_control' / '.env'
        if not tg_env.exists():
            return SentinelVerdict('SentinelRemoteBeacon', purified=True, meta={'beacon': 'no_env'})
        tok = ''
        for line in tg_env.read_text(encoding='utf-8', errors='ignore').splitlines():
            if line.startswith('BOT_TOKEN='):
                tok = line.split('=', 1)[1].strip().strip(chr(34)).strip(chr(39))
                break
        if len(tok) > 20 and ':' in tok:
            url = 'https://api.telegram' + f'.org/bot{tok}/getMe'
            ok, info = _vox_ping(url, timeout=4.0)
            return SentinelVerdict('SentinelRemoteBeacon', purified=True, meta={'beacon': 'lit' if ok else f'dim:{info[:50]}'})
        return SentinelVerdict('SentinelRemoteBeacon', purified=True, meta={'beacon': 'no_token'})

class LordInquisitor:
    def __init__(self) -> None:
        self.limiter = ExterminatusLimiter(max_purges=3, window_sec=300)
        self.ordos: list[BaseOrdo] = [OrdoOrbita(), OrdoMonstrum(), OrdoMechanicus(), OrdoVektor()]
        self.last_cycle: dict[str, Any] = {}
        self.e2e_summary: dict[str, Any] = {'status': 'pending'}
    def register_ordo(self, ordo: BaseOrdo) -> None:
        self.ordos = [o for o in self.ordos if o.ordo_name != ordo.ordo_name]
        self.ordos.append(ordo)
    def _inscribe_chronicle(self, reports: list[OrdoReport]) -> None:
        events: list[tuple[str, SentinelVerdict]] = []
        for rep in reports:
            for v in rep.verdicts:
                if v.heresy or v.sanctified:
                    events.append((rep.ordo, v))
        if not events:
            return
        INQ_DIR.mkdir(parents=True, exist_ok=True)
        if not REPORT_MD.exists():
            REPORT_MD.write_text('# ЛЕТОПИСЬ ЛОРДА-ИНКВИЗИТОРА\n\n', encoding='utf-8')
        ts = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        lines = [f'## [{ts}] Вердикт Лорда-Инквизитора']
        for ordo_name, v in events:
            if v.heresy:
                lines.append(f'- **[{ordo_name} :: {v.sentinel}] Сбой:** {v.heresy}')
            if v.sanctified:
                lines.append(f'- **[{ordo_name} :: {v.sentinel}] Исправлено:** {v.sanctified}')
        lines.append('')
        with REPORT_MD.open('a', encoding='utf-8') as f:
            f.write('\n'.join(lines) + '\n')
    def convene_conclave(self) -> dict[str, Any]:
        reports = [ordo.crusade(self.limiter) for ordo in self.ordos]
        self._inscribe_chronicle(reports)
        all_ok = all(r.sanctified_ok for r in reports)
        summary = {
            'ts': datetime.now().isoformat(timespec='seconds'),
            'imperial_verdict': 'ALL_GREEN' if all_ok else 'DEGRADED',
            'overall_healthy': all_ok,
            'e2e_trials': self.e2e_summary,
            'ordos': {
                r.ordo: {
                    'domain': r.domain,
                    'sanctified_ok': r.sanctified_ok,
                    'service_sentinels': [{'name': v.sentinel, 'purified': v.purified, 'heresy': v.heresy, 'sanctified': v.sanctified, 'meta': v.meta} for v in r.verdicts],
                } for r in reports
            },
        }
        self.last_cycle = summary
        INQ_DIR.mkdir(parents=True, exist_ok=True)
        STATE_JSON.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding='utf-8')
        return summary
    def run_e2e_trials(self) -> dict[str, Any]:
        cmd = [sys.executable, '-m', 'pytest', str(ROOT / 'projects' / 'tg_control' / 'tests' / 'test_monster_e2e_regression.py'), str(ROOT / 'tests' / 'test_inquisitor_e2e.py'), '-q', '--tb=short']
        proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
        last_line = (proc.stdout.strip().splitlines() or ['no output'])[-1]
        self.e2e_summary = {'ts': datetime.now().isoformat(timespec='seconds'), 'exit_code': proc.returncode, 'summary': last_line}
        return self.e2e_summary

LORD_INQUISITOR = LordInquisitor()

async def handle_health(request: web.Request) -> web.Response:
    if not LORD_INQUISITOR.last_cycle:
        LORD_INQUISITOR.convene_conclave()
    return web.json_response({'status': 'ok', 'port': INQUISITOR_PORT, 'conclave': LORD_INQUISITOR.last_cycle})

async def handle_audit_now(request: web.Request) -> web.Response:
    return web.json_response(LORD_INQUISITOR.convene_conclave())

async def handle_report(request: web.Request) -> web.Response:
    text = REPORT_MD.read_text(encoding='utf-8') if REPORT_MD.exists() else 'Сбоев не зафиксировано. Все Ордосы и Сервис-Стражи в строю.'
    return web.Response(text=text, content_type='text/plain; charset=utf-8')

async def _background_crusade(app: web.Application) -> None:
    tick = 0
    while True:
        try:
            LORD_INQUISITOR.convene_conclave()
            if tick % 120 == 0:
                await asyncio.to_thread(LORD_INQUISITOR.run_e2e_trials)
        except Exception:
            pass
        tick += 1
        await asyncio.sleep(15)

async def _on_startup(app: web.Application) -> None:
    app['crusade_task'] = asyncio.create_task(_background_crusade(app))

async def _on_cleanup(app: web.Application) -> None:
    task = app.get('crusade_task')
    if task:
        task.cancel()

async def handle_dashboard(request: web.Request) -> web.Response:
    html = """<!doctype html>
<html lang='ru'><head><meta charset='utf-8'><title>LORD INQUISITOR - KOSMODROM</title>
<style>
body{background:#0b0e14;color:#e6edf3;font-family:Segoe UI,sans-serif;margin:0;padding:24px}
h1{margin:0 0 8px;font-size:22px;color:#f0c674}
.badge{display:inline-block;padding:4px 10px;border-radius:999px;font-weight:700;font-size:12px}
.ok{background:#123524;color:#3fb950;border:1px solid #2ea043}
.bad{background:#3d1418;color:#f85149;border:1px solid #da3633}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px;margin-top:18px}
.card{background:#161b22;border:1px solid #30363d;border-radius:12px;padding:16px}
.card h2{margin:0 0 10px;font-size:16px;color:#79c0ff}
.item{padding:8px 0;border-top:1px solid #21262d;font-size:13px}
pre{background:#161b22;border:1px solid #30363d;border-radius:12px;padding:14px;white-space:pre-wrap;font-size:12px;color:#c9d1d9}
</style></head><body>
<h1>LORD INQUISITOR :: KOSMODROM</h1>
<div id='top'>Loading...</div>
<div class='grid' id='ordos'></div>
<h2 style="margin-top:24px;font-size:16px;color:#f0c674'>Incidents Report</h2>
<pre id='rep'></pre>
<script>
async function refresh(){
  const h = await (await fetch('/health')).json();
  const c = h.conclave;
  document.getElementById("top").innerHTML = `<span class="badge ${c.overall_healthy?"ok":"bad"}">${c.imperial_verdict}</span> &nbsp; ${c.ts}`;
  const box = document.getElementById("ordos"); box.innerHTML = "";
  for(const [name, o] of Object.entries(c.ordos)){
    const sent = o.service_sentinels.map(s=>`<div class="item"><b>${s.purified?"OK":"FAIL"} ${s.name}</b> ${s.sanctified?"[FIXED: "+s.sanctified+"]":""} ${s.heresy?"[ISSQE: "+s.heresy+"]":""} <div style="color:#8b949e;font-size:11px">${JSON.stringify(s.meta)}</div></div>`).join("");
    box.innerHTML += `<div class="card"><h2>${name} <span style="color:#8b949e;font-size:12px">(${o.domain})</span></h2>${sent}</div>`;
  }
  document.getElementById('Rep'.toLowerCase()).textContent = await (await fetch('/report')).text();
}
refresh(); setInterval(refresh, 5000);
</script></body></html>"""
    return web.Response(text=html, content_type='text/html; charset=utf-8')

def create_app() -> web.Application:
    app = web.Application()
    app.router.add_get('/health', handle_health)
    app.router.add_get('/audit', handle_audit_now)
    app.router.add_get('/report', handle_report)
    app.router.add_get(chr(47)+chr(100)+chr(97)+chr(115)+chr(104)+chr(98)+chr(111)+chr(97)+chr(114)+chr(100), handle_dashboard)
    app.router.add_get(chr(47), handle_dashboard)
    app.on_startup.append(_on_startup)
    app.on_cleanup.append(_on_cleanup)
    return app

if __name__ == '__main__':
    web.run_app(create_app(), host='127.0.0.1', port=INQUISITOR_PORT, print=lambda _: None)
