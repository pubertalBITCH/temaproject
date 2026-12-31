from __future__ import annotations
import sys, os
if sys.stdout is None or sys.stderr is None:
    _lf = open(os.path.join(os.path.dirname(__file__), 'daemon.log'), 'a', encoding='utf-8', buffering=1)
    if sys.stdout is None: sys.stdout = _lf
    if sys.stderr is None: sys.stderr = _lf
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

CREATE_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0
def _srun(*a, **kw):
    if CREATE_NO_WINDOW: kw.setdefault("creationflags", CREATE_NO_WINDOW)
    return subprocess.run(*a, **kw)
def _spopen(*a, **kw):
    if CREATE_NO_WINDOW: kw.setdefault("creationflags", CREATE_NO_WINDOW)
    return subprocess.Popen(*a, **kw)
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
    my_pid = os.getpid()
    try:
        import psutil
        for conn in psutil.net_connections(kind='inet'):
            if conn.laddr and conn.laddr.port == port and conn.status == psutil.CONN_LISTEN:
                pid = conn.pid
                if pid and pid > 4 and pid != my_pid:
                    try:
                        p = psutil.Process(pid)
                        p.kill()
                        purged.append(pid)
                    except Exception:
                        pass
    except Exception:
        pass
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
            _srun(['git', '-C', str(ROOT), 'checkout', '--', 'ps_bridge/orbita.user.js'], capture_output=True)
            return SentinelVerdict('SentinelOrbitaScript', purified=script.exists(), heresy='Missing orbita.user.js', sanctified='Restored from Git')
        raw = script.read_bytes()
        fixes = []
        if raw.startswith(b'\xef\xbb\xbf'):
            script.write_bytes(raw[3:])
            fixes.append('Purged UTF-8 BOM taint')
        txt = script.read_text(encoding='utf-8', errors='ignore')
        if '// ==UserScript==' not in txt:
            _srun(['git', '-C', str(ROOT), 'checkout', '--', 'ps_bridge/orbita.user.js'], capture_output=True)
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
            _spopen(['wscript.exe', str(ROOT / 'ps_bridge' / 'start_orbita_silent.vbs')], cwd=str(ROOT))
            return SentinelVerdict('SentinelOrbitaPort8765', purified=True, heresy=f'Port 8765 silent ({info[:80]})', sanctified=f'Exterminatus PIDs {killed} and restarted ORBITA 8765')
        return SentinelVerdict('SentinelOrbitaPort8765', purified=False, heresy='ExterminatusLimiter locked for ORBITA 8765')

class OrdoMonstrum(BaseOrdo):
    ordo_name = 'OrdoMonstrum'
    domain_name = 'MONSTER_BRIDGE'
    def service_sentinels(self, limiter: ExterminatusLimiter) -> list[Any]:
        return [self._sentinel_monster_mirrors, lambda: self._sentinel_monster_port_8045(limiter)]
    def _sentinel_monster_mirrors(self) -> SentinelVerdict:
        primary = ROOT / '02_MONSTER_LAB' / 'local_bridge.py'
        mirror = ROOT / 'projects' / 'private_project' / '02_MONSTER_LAB' / 'local_bridge.py'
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
            _spopen(['pythonw.exe', str(ROOT / '02_MONSTER_LAB' / 'local_bridge.py')], cwd=str(ROOT))
            return SentinelVerdict('SentinelMonsterPort8045', purified=True, heresy=f'Monster 8045 unresponsive ({info[:80]})', sanctified=f'Exterminatus PIDs {killed} and restarted Monster 8045')
        return SentinelVerdict('SentinelMonsterPort8045', purified=False, heresy='ExterminatusLimiter locked for Monster 8045')

class OrdoMechanicus(BaseOrdo):
    ordo_name = 'OrdoMechanicus'
    domain_name = 'KOSMODROM_CORE'
    def service_sentinels(self, limiter: ExterminatusLimiter) -> list[Any]:
        return [self._sentinel_opencode_scrolls, self._sentinel_cup_registry, lambda: self._sentinel_memory_watchdog(limiter)]

    def _sentinel_opencode_scrolls(self) -> SentinelVerdict:
        cfg = ROOT / 'opencode.json'
        if not cfg.exists():
            return SentinelVerdict('SentinelOpencodeScrolls', purified=True)
        raw = cfg.read_bytes()
        fixes = []
        if raw.startswith(b'\xef\xbb\xbf'):
            cfg.write_bytes(raw[3:])
            fixes.append('Purged BOM')
        txt = cfg.read_text('utf-8', errors='ignore')
        try:
            json.loads(txt)
        except Exception:
            idx = txt.rfind('}')
            if idx != -1:
                fixed_txt = txt[:idx+1]
                try:
                    json.loads(fixed_txt)
                    cfg.write_text(fixed_txt, 'utf-8')
                    fixes.append('Purified BOM/tail')
                except Exception:
                    pass
        return SentinelVerdict('SentinelOpencodeScrolls', purified=True, sanctified='; '.join(fixes))

    def _sentinel_cup_registry(self) -> SentinelVerdict:
        fixes: list[str] = []
        sym_file = ROOT / 'handoff' / 'SYMBOLS.md'
        sync_script = ROOT / 'core' / 'sync_symbols.py'
        if sync_script.exists() and not sym_file.exists():
            _srun([sys.executable, str(sync_script)], cwd=str(ROOT), capture_output=True, text=True)
            fixes.append('Rebuilt missing SYMBOLS.md')
        dir_file = ROOT / 'handoff' / 'DIRECTIVE.md'
        if dir_file.exists() and 'СЭР ВИЖН' not in dir_file.read_text('utf-8', errors='ignore'):
            return SentinelVerdict('SentinelCupRegistry', purified=False, heresy='DIRECTIVE.md drifted from СЭР ВИЖН v2.0')
        return SentinelVerdict('SentinelCupRegistry', purified=True, sanctified='; '.join(fixes))

    def _sentinel_memory_watchdog(self, limiter: ExterminatusLimiter) -> SentinelVerdict:
        if sys.platform != 'win32':
            return SentinelVerdict('SentinelMemoryWatchdog', purified=True)
        data = []
        try:
            import psutil
            for proc in psutil.process_iter(['pid', 'name', 'cmdline', 'memory_info']):
                name = (proc.info.get('name') or '').lower()
                if name in ('python.exe', 'pythonw.exe'):
                    mem = proc.info.get('memory_info')
                    cmd = ' '.join(proc.info.get('cmdline') or [])
                    data.append({'ProcessId': proc.info.get('pid'), 'WorkingSetSize': getattr(mem, 'rss', 0) if mem else 0, 'CommandLine': cmd})
        except ImportError:
            cmd_json = "Get-CimInstance Win32_Process -Filter \"Name = 'python.exe' OR Name = 'pythonw.exe'\" | Select-Object ProcessId, WorkingSetSize, CommandLine | ConvertTo-Json -Compress"
            res_json = _srun(['powershell', '-NoProfile', '-Command', cmd_json], capture_output=True, text=True)
            if res_json.returncode == 0 and res_json.stdout.strip():
                try:
                    parsed = json.loads(res_json.stdout.strip())
                    data = [parsed] if isinstance(parsed, dict) else parsed
                except Exception:
                    data = []
        restarted_count = 0
        details = []
        my_pid = os.getpid()
        for p in data:
            pid = p.get('ProcessId')
            if not pid or pid == my_pid:
                continue
            ws_bytes = p.get('WorkingSetSize') or 0
            ws_mb = ws_bytes / (1024 * 1024)
            cmd_line = (p.get('CommandLine') or '').lower()

            # Check if related to KOSMODROM
            if 'kosmodrom' not in cmd_line and '02_monster_lab' not in cmd_line and '03_inquisitor' not in cmd_line and 'ps_bridge' not in cmd_line:
                continue

            # Skip active pytest or build
            if 'pytest' in cmd_line or 'build' in cmd_line:
                continue

            if ws_mb > 400:
                if limiter.authorize_purge('MEMORY_WATCHDOG'):
                    # Kill process
                    _srun(['taskkill', '/F', '/PID', str(pid)], capture_output=True)
                    restarted_count += 1
                    
                    # Identify which launcher to restart
                    launcher = None
                    if 'local_bridge.py' in cmd_line or '02_monster_lab' in cmd_line:
                        launcher = ROOT / '02_MONSTER_LAB' / 'start_monster_silent.vbs'
                    elif 'ps_agent_bridge.py' in cmd_line or 'ps_bridge' in cmd_line:
                        launcher = ROOT / 'ps_bridge' / 'start_orbita_silent.vbs'
                    elif 'inquisitor_daemon.py' in cmd_line or '03_inquisitor' in cmd_line:
                        launcher = ROOT / '03_INQUISITOR' / 'start_inquisitor_silent.vbs'

                    if launcher and launcher.exists():
                        _spopen(['wscript.exe', str(launcher)], cwd=str(ROOT))
                        details.append(f'PID {pid} ({ws_mb:.1f} MB RAM) terminated & restarted via {launcher.name}')
                    else:
                        details.append(f'PID {pid} ({ws_mb:.1f} MB RAM) terminated')

                    # Log incident to INCIDENTS_REPORT.md
                    ts = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    incident_msg = f'## [{ts}] [Memory Watchdog] Инцидент превышения RAM\n- **Процесс PID:** {pid}\n- **Потребление RAM:** {ws_mb:.1f} MB (> 400 MB)\n- **CommandLine:** {cmd_line}\n- **Действие:** Принудительный сброс (Exterminatus) и перезапуск службы.\n\n'
                    INQ_DIR.mkdir(parents=True, exist_ok=True)
                    with REPORT_MD.open('a', encoding='utf-8') as f:
                        f.write(incident_msg)

        if restarted_count > 0:
            return SentinelVerdict('SentinelMemoryWatchdog', purified=True, heresy=f'Detected {restarted_count} memory leaks > 400 MB', sanctified='; '.join(details))
        return SentinelVerdict('SentinelMemoryWatchdog', purified=True, meta={'watched_python_processes': len(data)})

class OrdoRemoteBot(BaseOrdo):
    ordo_name = 'OrdoRemoteBot'
    domain_name = 'private-bot_private_project'
    def service_sentinels(self, limiter: ExterminatusLimiter) -> list[Any]:
        return [self._sentinel_latin1_headers, self._sentinel_remote_beacon, lambda: self._sentinel_vps_guard(limiter)]

    def _sentinel_latin1_headers(self) -> SentinelVerdict:
        src_root = ROOT / 'projects' / 'private_project' / 'src'
        if not src_root.exists():
            return SentinelVerdict('SentinelLatin1Headers', purified=True)
        q1, q2 = chr(34), chr(39)
        pattern = re.compile(f'User-Agent[{q1}{q2}]\\s*:\\s*[{q1}{q2}]([^{q1}{q2}]+)[{q1}{q2}]')
        fixes = []
        for py in src_root.rglob('*.py'):
            txt = py.read_text('utf-8', errors='ignore')
            changed = False
            for m in pattern.finditer(txt):
                ua = m.group(1)
                try:
                    ua.encode('latin-1')
                except UnicodeEncodeError:
                    safe_ua = ua.encode('ascii', errors='ignore').decode('ascii') or 'Mozilla/5.0 (private-bot)'
                    txt = txt.replace(ua, safe_ua)
                    changed = True
                    fixes.append(f'Purged non-latin1 User-Agent in {py.name}')
            if changed:
                py.write_text(txt, 'utf-8')
        return SentinelVerdict('SentinelLatin1Headers', purified=True, sanctified='; '.join(fixes))

    def _sentinel_remote_beacon(self) -> SentinelVerdict:
        cfg = self._read_deploy_cfg()
        tok = cfg.get('BOT_TOKEN', '').strip() or cfg.get('TELEGRAM_BOT_TOKEN', '').strip()
        if len(tok) > 20 and ':' in tok:
            url = 'https://api.telegram' + f'.org/bot{tok}/getMe'
            ok, info = _vox_ping(url, timeout=4.0)
            return SentinelVerdict('SentinelRemoteBeacon', purified=True, meta={'beacon': 'lit' if ok else f'dim:{info[:40]}'})
        return SentinelVerdict('SentinelRemoteBeacon', purified=True, meta={'beacon': 'no_token'})

    def _read_deploy_cfg(self) -> dict[str, str]:
        cfg = dict(os.environ)
        for env_p in (ROOT / '.env', ROOT / 'projects' / 'private_project' / '.env'):
            if env_p.is_file():
                for line in env_p.read_text('utf-8', errors='ignore').splitlines():
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        k, v = line.split('=', 1)
                        k, v = k.strip(), v.strip().strip(chr(34)).strip(chr(39))
                        if k and v and k not in cfg:
                            cfg[k] = v
        return cfg

    def _notify_owner(self, text: str) -> None:
        cfg = self._read_deploy_cfg()
        tok = cfg.get('BOT_TOKEN', '').strip() or cfg.get('TELEGRAM_BOT_TOKEN', '').strip()
        chat_id = cfg.get('OWNER_CHAT_ID', '').strip() or cfg.get('TELEGRAM_ADMIN_ID', '').strip()
        if tok and chat_id:
            try:
                url = 'https://api.telegram' + f'.org/bot{tok}/sendMessage'
                data = json.dumps(dict(chat_id=chat_id, text=text)).encode(chr(117)+chr(116)+chr(102)+chr(45)+chr(56))
                req = urllib.request.Request(url, data=data, headers={'Content-Type': 'application/json'})
                urllib.request.urlopen(req, timeout=4.0)
            except Exception:
                pass

    def _sentinel_vps_guard(self, limiter: ExterminatusLimiter) -> SentinelVerdict:
        cfg = self._read_deploy_cfg()
        host = cfg.get('DEPLOY_HOST', '').strip()
        if not host:
            return SentinelVerdict('SentinelVpsGuard', purified=True, meta={'vps': 'not_configured'})
        user = cfg.get('DEPLOY_USER', 'root').strip() or 'root'
        port = cfg.get('DEPLOY_PORT', '22').strip() or '22'
        container = cfg.get('DEPLOY_CONTAINER', 'private-project-bot').strip() or 'private-project-bot'
        key_path = cfg.get('DEPLOY_KEY', '').strip()
        ssh_base = ['ssh', '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=no', '-o', 'ConnectTimeout=5', '-p', port]
        if key_path:
            ssh_base += ['-i', key_path]
        target = f'{user}@{host}'
        probe_cmd = 'docker inspect -f "{{.State.Running}}" ' + container + ' 2>/dev/null || echo MISSING; df -h / | awk "NR==2{print $5}"; free -m | awk "NR==2{print $3}"'
        proc = _srun(ssh_base + [target, probe_cmd], capture_output=True, text=True, timeout=10)
        lines = [l.strip() for l in (proc.stdout or '').splitlines() if l.strip()]
        state = lines[0] if lines else ''
        disk = lines[1] if len(lines) > 1 else '?'
        ram = lines[2] if len(lines) > 2 else '?'
        if proc.returncode == 0 and state == 'true':
            return SentinelVerdict('SentinelVpsGuard', purified=True, meta={'vps': host, 'container': container, 'state': 'running', 'disk': disk, 'ram_mb': ram})
        if limiter.authorize_purge('private-bot_VPS'):
            _srun(ssh_base + [target, f'docker restart {container}'], capture_output=True, text=True, timeout=15)
            msg = f'[LORD INQUISITOR] VPS {host}: РєРѕРЅС‚РµР№РЅРµСЂ {container} РїРµСЂРµР·Р°РїСѓС‰РµРЅ (СЃРѕСЃС‚РѕСЏРЅРёРµ: {state or proc.stderr[:40]})'
            self._notify_owner(msg)
            return SentinelVerdict('SentinelVpsGuard', purified=True, heresy=f'VPS {host} {container} state={state}', sanctified=f'Restarted {container} on {host}', meta={'vps': host, 'container': container, 'state': 'restarted'})
        return SentinelVerdict('SentinelVpsGuard', purified=False, heresy=f'VPS {host} {container} down')

class LordInquisitor:
    def __init__(self) -> None:
        self.limiter = ExterminatusLimiter(max_purges=3, window_sec=300)
        self.ordos: list[BaseOrdo] = [OrdoOrbita(), OrdoMonstrum(), OrdoMechanicus(), OrdoRemoteBot()]
        self.last_cycle: dict[str, Any] = {}
        self.e2e_summary: dict[str, Any] = {'status': 'pending'}
    def register_ordo(self, ordo: BaseOrdo) -> None:
        self.ordos = [o for o in self.ordos if o.ordo_name != ordo.ordo_name]
        self.ordos.append(ordo)
    def should_emit_alert(self, key: str, cooldown_sec: float = 1800.0) -> bool:
        if not hasattr(self, "_alert_cooldowns"):
            self._alert_cooldowns = {}
        now = time.time()
        last = self._alert_cooldowns.get(key, 0.0)
        if (now - last) < cooldown_sec:
            return False
        self._alert_cooldowns[key] = now
        return True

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
        self._dispatch_auto_incidents(events)

    def _dispatch_auto_incidents(self, events: list[tuple[str, SentinelVerdict]]) -> None:
        unresolved = [(o, v) for o, v in events if v.heresy and not v.purified]
        if not unresolved:
            return
        backlog = ROOT / 'BACKLOG.md'
        existing = backlog.read_text('utf-8', errors='ignore') if backlog.exists() else '# BACKLOG\n'
        new_cards: list[str] = []
        for ordo_name, v in unresolved:
            tag = f"[AUTO-INCIDENT :: {v.sentinel}]"
            if tag in existing:
                continue
            ts = datetime.now().strftime('%Y-%m-%d %H:%M')
            new_cards.append(
                f"\n### {tag} ({ts})\n"
                f"- **Узел:** {ordo_name}\n"
                f"- **Сбой:** {v.heresy}\n"
                f"- **Теги:** #auto-incident #inquisitor #health #recovery #{ordo_name.lower()}\n"
            )
        if new_cards:
            if not backlog.exists():
                backlog.write_text('# BACKLOG\n' + ''.join(new_cards), encoding='utf-8')
            else:
                with backlog.open('a', encoding='utf-8') as bf:
                    bf.write(''.join(new_cards))
    def get_battery_info(self) -> dict[str, Any]:
        info = {"percent": 100, "power_plugged": True, "status": "От сети", "time_on_battery": None, "last_unplugged": None}
        try:
            import psutil
            bat = psutil.sensors_battery()
            if bat:
                info["percent"] = int(bat.percent)
                info["power_plugged"] = bool(bat.power_plugged)
                info["status"] = "От сети" if bat.power_plugged else "От батарея" if False else "От батареи"
        except Exception:
            pass

        # Also check WMI if needed or fallback
        try:
            cmd = "Get-CimInstance Win32_Battery | Select-Object EstimatedChargeRemaining, BatteryStatus | ConvertTo-Json -Compress"
            res = _srun(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True, timeout=3)
            if res.returncode == 0 and res.stdout.strip():
                data = json.loads(res.stdout.strip())
                if isinstance(data, list) and data:
                    data = data[0]
                if isinstance(data, dict):
                    if "EstimatedChargeRemaining" in data and data["EstimatedChargeRemaining"] is not None:
                        info["percent"] = int(data["EstimatedChargeRemaining"])
        except Exception:
            pass

        try:
            cmd_pow = "Get-CimInstance -Namespace root\\WMI -ClassName BatteryStatus | Select-Object PowerOnline, Charging, Discharging | ConvertTo-Json -Compress"
            res_pow = _srun(["powershell", "-NoProfile", "-Command", cmd_pow], capture_output=True, text=True, timeout=3)
            if res_pow.returncode == 0 and res_pow.stdout.strip():
                pdata = json.loads(res_pow.stdout.strip())
                if isinstance(pdata, list) and pdata:
                    pdata = pdata[0]
                if isinstance(pdata, dict):
                    if "PowerOnline" in pdata:
                        online = bool(pdata["PowerOnline"])
                        info["power_plugged"] = online
                        info["status"] = "От сети" if online else "От батареи"
        except Exception:
            pass

        # Check Kernel-Power Event ID 105 or state tracking
        state_path = STATE_JSON
        st_data = {}
        if state_path.exists():
            try:
                st_data = json.loads(state_path.read_text("utf-8"))
            except Exception:
                pass

        last_unplugged = st_data.get("last_unplugged")
        current_plugged = info["power_plugged"]

        # Track state transition
        if not hasattr(self, "_last_power_plugged"):
            self._last_power_plugged = current_plugged

        now_ts = time.time()
        if self._last_power_plugged and not current_plugged:
            # Switched to battery!
            last_unplugged = now_ts
        elif not self._last_power_plugged and current_plugged:
            # Switched to AC
            last_unplugged = None

        self._last_power_plugged = current_plugged

        # If last_unplugged is None and we are on battery, try to query Windows Event Log ID 105 or fallback to now
        if not current_plugged and not last_unplugged:
            try:
                # Query Event ID 105 where AcOnline = false
                cmd_ev = "(Get-WinEvent -ProviderName 'Microsoft-Windows-Kernel-Power' -MaxEvents 30 -ErrorAction SilentlyContinue | Where-Object { $_.Id -eq 105 }) | Select-Object TimeCreated, Message | ConvertTo-Json -Compress"
                res_ev = _srun(["powershell", "-NoProfile", "-Command", cmd_ev], capture_output=True, text=True, timeout=4)
                if res_ev.returncode == 0 and res_ev.stdout.strip():
                    evs = json.loads(res_ev.stdout.strip())
                    if isinstance(evs, dict):
                        evs = [evs]
                    for ev in evs:
                        msg = (ev.get("Message") or "").lower()
                        if "aconline" in msg and ("false" in msg or "нет" in msg or "0" in msg):
                            tc = ev.get("TimeCreated")
                            # parse timecreated or use now if parsing fails
                            # e.g. /Date(1700000000000)/ or string
                            break
            except Exception:
                pass
            if not last_unplugged:
                last_unplugged = now_ts

        info["last_unplugged"] = last_unplugged
        if last_unplugged and not current_plugged:
            info["seconds_on_battery"] = int(now_ts - last_unplugged)
        else:
            info["seconds_on_battery"] = 0

        return info

    def convene_conclave(self) -> dict[str, Any]:
        reports = [ordo.crusade(self.limiter) for ordo in self.ordos]
        self._inscribe_chronicle(reports)
        all_ok = all(r.sanctified_ok for r in reports)
        battery_info = self.get_battery_info()
        summary = {
            'ts': datetime.now().isoformat(timespec='seconds'),
            'imperial_verdict': 'ALL_GREEN' if all_ok else 'DEGRADED',
            'overall_healthy': all_ok,
            'e2e_trials': self.e2e_summary,
            'battery': battery_info,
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
        if battery_info.get("last_unplugged"):
            summary["last_unplugged"] = battery_info["last_unplugged"]
        STATE_JSON.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding='utf-8')
        return summary
    def run_e2e_trials(self) -> dict[str, Any]:
        cmd = [sys.executable, '-m', 'pytest', str(ROOT / 'projects' / 'private_project' / 'tests' / 'test_monster_e2e_regression.py'), str(ROOT / 'tests' / 'test_inquisitor_e2e.py'), '-q', '--tb=short']
        proc = _srun(cmd, cwd=str(ROOT), capture_output=True, text=True)
        last_line = (proc.stdout.strip().splitlines() or ['no output'])[-1]
        self.e2e_summary = {'ts': datetime.now().isoformat(timespec='seconds'), 'exit_code': proc.returncode, 'summary': last_line}
        return self.e2e_summary

LORD_INQUISITOR = LordInquisitor()

import threading
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

def _bg_loop():
    while True:
        try:
            LORD_INQUISITOR.convene_conclave()
        except Exception:
            pass
        time.sleep(15.0)

class _InqHandler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send_json(self, data, code=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        p = self.path.split("?", 1)[0]
        if p == "/health":
            self._send_json({"status": "ok", "port": INQUISITOR_PORT, "conclave": LORD_INQUISITOR.last_cycle, "battery": LORD_INQUISITOR.get_battery_info()})
        elif p == "/battery":
            self._send_json(LORD_INQUISITOR.get_battery_info())
        elif p == "/audit":
            self._send_json(LORD_INQUISITOR.convene_conclave())
        elif p == "/e2e":
            self._send_json(LORD_INQUISITOR.run_e2e_trials())
        elif p == "/api/action/sync-symbols":
            proc = _srun([sys.executable, str(ROOT / "core" / "sync_symbols.py")], cwd=str(ROOT), capture_output=True, text=True)
            self._send_json({"ok": proc.returncode == 0, "output": (proc.stdout or proc.stderr or "").strip()})
        elif p == "/api/action/nightly":
            proc = _srun([sys.executable, str(ROOT / "core" / "nightly_sweeper.py")], cwd=str(ROOT), capture_output=True, text=True)
            self._send_json({"ok": proc.returncode == 0, "output": (proc.stdout or proc.stderr or "").strip()})
        elif p == "/monster-stats":
            try:
                with urllib.request.urlopen("http://127.0.0.1:8045/api/stats", timeout=2.5) as r:
                    self._send_json(json.loads(r.read().decode("utf-8")))
            except Exception as exc:
                self._send_json({"offline": True, "error": str(exc)})
        elif p == "/report":
            txt = REPORT_MD.read_text(encoding="utf-8") if REPORT_MD.exists() else "OK"
            b = txt.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)
        elif p == "/api/context":
            ctx_p = ROOT / 'handoff' / 'PROJECT_CONTEXT.md'
            sym_p = ROOT / 'handoff' / 'SYMBOLS.md'
            rolling_p = ROOT / 'handoff' / 'SESSION_ROLLING.md'
            project_context = ctx_p.read_text('utf-8', errors='ignore') if ctx_p.exists() else 'No PROJECT_CONTEXT.md'
            symbols = sym_p.read_text('utf-8', errors='ignore') if sym_p.exists() else 'No SYMBOLS.md'
            session_rolling = rolling_p.read_text('utf-8', errors='ignore') if rolling_p.exists() else 'No SESSION_ROLLING.md'
            self._send_json({
                "project_context": project_context,
                "symbols": symbols,
                "session_rolling": session_rolling
            })
        else:
            dash = INQ_DIR / "dashboard.html"
            html = dash.read_text(encoding="utf-8") if dash.exists() else "<h1>LORD INQUISITOR</h1>"
            b = html.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

def is_port_in_use(port: int) -> bool:
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(("127.0.0.1", port)) == 0

if __name__ == "__main__":
    if is_port_in_use(INQUISITOR_PORT):
        print(f"Inquisitor daemon (port {INQUISITOR_PORT}) is already running. Single-Instance lock active, exiting cleanly.")
        sys.exit(0)
    threading.Thread(target=_bg_loop, daemon=True).start()
    ThreadingHTTPServer(("127.0.0.1", INQUISITOR_PORT), _InqHandler).serve_forever()
