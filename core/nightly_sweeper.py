"""Ночной автономный патруль KOSMODROM (Nightly Sweeper).

Выполняет:
1. Пересборку AST-карты символов (handoff/SYMBOLS.md) и карты репозитория (REPO_MAP.md).
2. Прогон всех unittest-тестов ядра с фиксацией статуса в handoff/SESSION_ROLLING.md.
3. Резервное копирование баз данных (ai_router_stats.db, inquisitor_state.json).
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run_nightly() -> dict[str, str]:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    bak_dir = ROOT / "backup" / f"nightly_{ts}"
    bak_dir.mkdir(parents=True, exist_ok=True)

    # 1. Бэкап критичных баз и состояний
    for rel in ("02_MONSTER_LAB/ai_router_stats.db", "03_INQUISITOR/inquisitor_state.json", "handoff/DIRECTIVE.md"):
        src = ROOT / rel
        if src.exists():
            shutil.copy2(src, bak_dir / src.name)

    # 2. Обновление SYMBOLS.md и REPO_MAP.md
    subprocess.run([sys.executable, str(ROOT / "core" / "sync_symbols.py")], cwd=str(ROOT), capture_output=True)
    try:
        sys.path.insert(0, str(ROOT))
        from core.auto_backup import generate_repo_map
        generate_repo_map(ROOT)
    except Exception:
        pass

    # 3. Прогон unittest-тестов ядра
    test_proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", str(ROOT / "tests"), "-v"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
    )
    test_ok = test_proc.returncode == 0
    summary = f"Nightly Sweeper: tests={'PASS' if test_ok else 'FAIL'}, backup={bak_dir.name}"

    try:
        from core.session_log import append_entry
        append_entry(
            project="core",
            prompt="nightly_sweeper",
            result=summary,
            files="handoff/SYMBOLS.md, handoff/REPO_MAP.md",
            status="ok" if test_ok else "warn",
        )
    except Exception:
        pass

    return {"status": "ok" if test_ok else "warn", "summary": summary}


if __name__ == "__main__":
    print(run_nightly())