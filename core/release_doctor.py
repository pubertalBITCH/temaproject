"""Единый диагност здоровья и целостности империи KOSMODROM (СЭР ВИЖН v2.0).

Проверяет:
1. Живые локальные службы (:8765 ORBITA, :8045 MONSTER_LAB, :8090 INQUISITOR);
2. Целостность SQLite-базы ai_router_stats.db (PRAGMA integrity_check);
3. Соблюдение лимита <= 32 непустых строк в горячем кэше handoff/PROJECT_CONTEXT.md;
4. Наличие базовых директив Светофора в кэше.
"""
from __future__ import annotations

import socket
import sqlite3
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent

def check_port(port: int, host: str = "127.0.0.1", timeout: float = 0.5) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False

def check_sqlite_integrity(db_path: Path) -> bool:
    if not db_path.exists():
        return True
    try:
        conn = sqlite3.connect(db_path)
        row = conn.execute("PRAGMA integrity_check").fetchone()
        conn.close()
        return bool(row and str(row[0]).lower() == "ok")
    except Exception:
        return False

def check_hot_cache_health(cache_path: Path) -> tuple[bool, int]:
    if not cache_path.exists():
        return False, 0
    lines = [ln for ln in cache_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    has_dir = any("[ДИРЕКТИВА СВЕТОФОРА 80/20]" in ln for ln in lines)
    return (len(lines) <= 32 and has_dir), len(lines)

def run_diagnostics(root: Path = ROOT) -> dict[str, Any]:
    ports = {p: check_port(p) for p in (8765, 8045, 8090)}
    db_ok = check_sqlite_integrity(root / "02_MONSTER_LAB" / "ai_router_stats.db")
    cache_ok, cache_lines = check_hot_cache_health(root / "handoff" / "PROJECT_CONTEXT.md")
    score = 0
    score += sum(20 for ok in ports.values() if ok)
    if db_ok:
        score += 20
    if cache_ok:
        score += 20
    return {
        "health_score": score,
        "ports": ports,
        "sqlite_ok": db_ok,
        "hot_cache_ok": cache_ok,
        "hot_cache_lines": cache_lines,
    }

def copy_orbita_userscript(root: Path = ROOT) -> bool:
    """Копирует актуальный ps_bridge/orbita.user.js в буфер обмена Windows (clip.exe)."""
    import subprocess
    js_path = root / "ps_bridge" / "orbita.user.js"
    if not js_path.exists():
        return False
    data = js_path.read_bytes()
    proc = subprocess.run(["clip"], input=data, capture_output=True)
    return proc.returncode == 0

def main(argv: list[str] | None = None) -> int:
    import sys
    args = argv if argv is not None else sys.argv[1:]
    if "--copy-orbita" in args:
        ok = copy_orbita_userscript()
        print(f"COPY_ORBITA_CLIPBOARD: {'OK' if ok else 'FAILED'}")
    res = run_diagnostics()
    print(f"RELEASE_DOCTOR_SCORE: {res['health_score']}/100 | ports={res['ports']} | db={res['sqlite_ok']} | cache={res['hot_cache_ok']} ({res['hot_cache_lines']} lines)")
    return 0 if res["health_score"] >= 80 else 1

if __name__ == "__main__":
    raise SystemExit(main())