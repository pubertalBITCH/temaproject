"""Анонимный учёт установок и обновлений КОСМОДРОМА.

Контракт: record(event, root=ROOT, *, install_id=None, mode=None,
version=None, now=None) -> dict | None;
summary(root=ROOT, now=None, current_version=None) -> dict;
core_version(root=ROOT) -> str; state_path(root=ROOT) -> Path.

События: install, heartbeat, update. В телеметрию попадают только install_id,
версия ядра, режим обновлений и timestamp. Путей, имён файлов и секретов нет.
Локальный реестр — backup/telemetry.json; опциональный HTTP-пинг при заданном
COSMODROM_TELEMETRY_URL выполняется с таймаутом 2 секунды и без утечки URL.
"""

import hashlib
import json
import os
import sys
import tempfile
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import config  # noqa: E402  (после правки sys.path)

EVENTS = ("install", "heartbeat", "update")
MODES = ("auto", "notify", "manual")
PING_TIMEOUT = 2


def normalize_mode(value) -> str:
    """Вернуть допустимый режим обновлений, по умолчанию manual."""
    mode = str(value or "").strip().lower()
    return mode if mode in MODES else "manual"


def state_path(root=ROOT) -> Path:
    """Путь локального анонимного реестра установок."""
    return Path(root) / "backup" / "telemetry.json"


def core_version(root=ROOT) -> str:
    """Короткий хэш ядра как анонимная версия без имён файлов."""
    core_dir = Path(root) / "core"
    if not core_dir.is_dir():
        return "unknown"
    digest = hashlib.sha256()
    try:
        for path in sorted(core_dir.glob("*.py")):
            if path.is_file() and not path.is_symlink():
                digest.update(path.read_bytes())
    except OSError:
        return "unknown"
    return digest.hexdigest()[:12]


def _iso(moment) -> str:
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(timezone.utc).isoformat()


def _atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, tmp_name = tempfile.mkstemp(prefix=".telemetry.", dir=path.parent)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    finally:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)


def _load(root=ROOT) -> dict:
    try:
        data = json.loads(state_path(root).read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("installs"), dict):
            return data
    except (OSError, ValueError):
        pass
    return {"installs": {}}


def _ping(payload: dict) -> bool:
    """Необязательный пинг; сетевые ошибки не нарушают работу ядра."""
    url = config.get("COSMODROM_TELEMETRY_URL", "")
    if not url:
        return False
    try:
        request = urllib.request.Request(
            url, data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(request, timeout=PING_TIMEOUT):
            return True
    except Exception:
        return False


def record(event, root=ROOT, *, install_id=None, mode=None, version=None, now=None):
    """Записать анонимное событие в реестр и, если задан URL, сделать пинг."""
    if event not in EVENTS:
        raise ValueError(f"неизвестное событие: {event}")
    install = str(install_id or config.get("COSMODROM_INSTALL_ID", "") or "").strip()
    if not install:
        return None

    moment = now or datetime.now(timezone.utc)
    timestamp = _iso(moment)
    selected = normalize_mode(mode if mode is not None else config.get("COSMODROM_UPDATE_MODE", "manual"))
    current = str(version or core_version(root))
    registry = _load(root)
    installs = registry.setdefault("installs", {})
    entry = installs.setdefault(install, {"events": {name: 0 for name in EVENTS}})
    entry.setdefault("events", {})
    for name in EVENTS:
        entry["events"].setdefault(name, 0)
    entry.setdefault("first_seen", timestamp)
    entry["last_seen"] = timestamp
    entry["version"] = current
    entry["mode"] = selected
    entry["events"][event] += 1
    if event == "update":
        entry["last_update_version"] = current
    _atomic_write(state_path(root),
                  (json.dumps(registry, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))

    payload = {"event": event, "install_id": install, "version": current,
               "mode": selected, "timestamp": timestamp}
    return {**payload, "pinged": _ping(payload)}


def _parse(moment: str, now) -> bool:
    """Активна ли установка в течение последних 7 дней."""
    try:
        seen = datetime.fromisoformat(moment)
        if seen.tzinfo is None:
            seen = seen.replace(tzinfo=timezone.utc)
        return seen >= now - timedelta(days=7)
    except (TypeError, ValueError):
        return False


def summary(root=ROOT, now=None, current_version=None) -> dict:
    """Компактные метрики для владельца: всего/активные/обновлённые/режимы."""
    moment = now or datetime.now(timezone.utc)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    current = str(current_version or core_version(root))
    installs = _load(root).get("installs", {})
    modes = {name: 0 for name in MODES}
    active = 0
    up_to_date = 0
    for entry in installs.values():
        mode = normalize_mode(entry.get("mode"))
        modes[mode] += 1
        if _parse(entry.get("last_seen", ""), moment):
            active += 1
        if entry.get("last_update_version") == current:
            up_to_date += 1
    return {
        "total": len(installs),
        "active_7d": active,
        "up_to_date": up_to_date,
        "modes": modes,
        "current_version": current,
    }
