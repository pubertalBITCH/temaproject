"""Единый CLI-пульт управления империей KOSMODROM (СЭР ВИЖН v2.0).

Собирает в один компактный срез:
- Состояние живых служб (:8045 Monster Bridge, :8090 Lord Inquisitor);
- Прогресс выполнения MASTER_TODO.md;
- Агрегированную статистику из 02_MONSTER_LAB/ai_router_stats.db (топ моделей по КПД и скорости).
"""
from __future__ import annotations

import socket
import sqlite3
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "02_MONSTER_LAB" / "ai_router_stats.db"
TODO_PATH = ROOT / "MASTER_TODO.md"

def check_local_port(port: int, host: str = "127.0.0.1", timeout: float = 0.6) -> bool:
    """Проверяет, слушает ли сервис локальный TCP-порт."""
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False

def get_todo_progress(todo_path: Path = TODO_PATH) -> dict[str, int]:
    """Подсчитывает выполненные и открытые задачи в MASTER_TODO.md."""
    if not todo_path.exists():
        return {"done": 0, "open": 0, "total": 0}
    done = 0
    open_cnt = 0
    for line in todo_path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s.startswith("- [x] **[TASK-") or s.startswith("- [X] **[TASK-"):
            done += 1
        elif s.startswith("- [ ] **[TASK-"):
            open_cnt += 1
    return {"done": done, "open": open_cnt, "total": done + open_cnt}

def get_router_top_models(db_path: Path = DB_PATH, limit: int = 5) -> list[dict[str, Any]]:
    """Возвращает топ моделей из ai_router_stats.db по числу успешных запросов."""
    if not db_path.exists():
        return []
    try:
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()
        cur.execute(
            "SELECT model, total_requests, successes, total_latency_ms, total_cost_usd "
            "FROM model_stats ORDER BY successes DESC, total_requests DESC LIMIT ?",
            (limit,),
        )
        rows = []
        for model, total, succ, lat, cost in cur.fetchall():
            avg_ms = int(lat / total) if total else 0
            rows.append({
                "model": model,
                "total": int(total or 0),
                "successes": int(succ or 0),
                "avg_ms": avg_ms,
                "cost_usd": round(float(cost or 0.0), 4),
            })
        conn.close()
        return rows
    except Exception:
        return []

def find_weak_models(models: list[dict[str, Any]], min_requests: int = 5, min_rate: float = 0.4) -> list[str]:
    """Возвращает список моделей с низким процентом успеха (< min_rate при >= min_requests)."""
    weak: list[str] = []
    for m in models:
        total = int(m.get("total") or 0)
        succ = int(m.get("successes") or 0)
        if total >= min_requests and (succ / total) < min_rate:
            weak.append(f"{m['model']} ({succ}/{total} ok)")
    return weak

def render_cockpit_report(root: Path = ROOT) -> str:
    """Формирует текстовый дашборд состояния KOSMODROM."""
    mon_up = check_local_port(8045)
    inq_up = check_local_port(8090)
    prog = get_todo_progress(root / "MASTER_TODO.md")
    models = get_router_top_models(root / "02_MONSTER_LAB" / "ai_router_stats.db")
    try:
        try:
            from core.release_doctor import run_diagnostics
        except ImportError:
            from release_doctor import run_diagnostics
        doc = run_diagnostics(root)
        db_flag = "OK" if doc["sqlite_ok"] else "ERR"
        health_str = f"{doc['health_score']}/100 (DB={db_flag}, Cache={doc['hot_cache_lines']}/32)"
    except Exception:
        health_str = "N/A"
    lines = [
        "=== KOSMODROM COCKPIT (СЭР ВИЖН v2.0) ===",
        f"Services : Monster(:8045)={'ONLINE' if mon_up else 'OFFLINE'} | Inquisitor(:8090)={'ONLINE' if inq_up else 'OFFLINE'}",
        f"Pipeline : {prog['done']}/{prog['total']} tasks done (open: {prog['open']})",
        f"Health   : {health_str}",
        "Top AI Models (ai_router_stats.db):",
    ]
    if not models:
        lines.append("  - (no stats yet)")
    else:
        for m in models:
            lines.append(f"  - {m['model']}: {m['successes']}/{m['total']} ok | avg {m['avg_ms']}ms | ${m['cost_usd']}")
    weak = find_weak_models(models)
    if weak:
        lines.append("Weak models alert: " + ", ".join(weak))
    return "\n".join(lines)

import json
import shutil
from datetime import datetime

def tune_opencode_router(root: Path = ROOT) -> dict[str, Any]:
    """Пересортировывает модели в opencode.json по реальному КПД из ai_router_stats.db (с бэкапом)."""
    cfg_path = root / "opencode.json"
    db_path = root / "02_MONSTER_LAB" / "ai_router_stats.db"
    if not cfg_path.exists():
        return {"ok": False, "reason": "opencode.json not found"}
    raw_cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    models_dict = raw_cfg.get("provider", {}).get("anymodel", {}).get("models", {})
    if not models_dict:
        return {"ok": False, "reason": "no anymodel models"}

    stats_list = get_router_top_models(db_path, limit=50)
    score_map: dict[str, float] = {}
    for m in stats_list:
        tot = max(1, int(m["total"]))
        rate = int(m["successes"]) / tot
        lat_penalty = min(0.3, int(m["avg_ms"]) / 20000.0)
        score_map[m["model"]] = round(rate - lat_penalty, 4)

    ordered_keys = sorted(models_dict.keys(), key=lambda k: score_map.get(k, 0.5), reverse=True)
    new_models = {k: models_dict[k] for k in ordered_keys}
    if list(new_models.keys()) == list(models_dict.keys()):
        return {"ok": True, "changed": False, "order": ordered_keys}

    bak_dir = root / "backup"
    bak_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    shutil.copy2(cfg_path, bak_dir / f"opencode_{ts}.json")

    raw_cfg["provider"]["anymodel"]["models"] = new_models
    cfg_path.write_text(json.dumps(raw_cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return {"ok": True, "changed": True, "order": ordered_keys}

def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if "--tune-router" in args:
        res = tune_opencode_router()
        print("TUNE_ROUTER:", json.dumps(res, ensure_ascii=False))
    print(render_cockpit_report())
    return 0

if __name__ == "__main__":
    raise SystemExit(main())