"""Автономный диспетчер параллельных потоков KOSMODROM (СЭР ВИЖН v2.0).

Проверяет File-Lock на отсутствие пересечений файлов между задачами,
создаёт изолированные git worktree под каждую 🟢 зелёную задачу и запускает
проверку тестами перед авто-мержем.
"""
from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKTREE_BASE = ROOT / "backup" / "worktrees"


@dataclass
class WorkCard:
    task_id: str
    title: str
    tier: str  # "green" | "red"
    files: list[str] = field(default_factory=list)
    test_cmd: str = ""
    channel: str = "OpenCode"


def validate_file_locks(cards: list[WorkCard]) -> tuple[bool, list[str]]:
    """Проверяет отсутствие пересечений файлов (File-Lock) в пачке параллельных задач."""
    seen: dict[str, str] = {}
    conflicts: list[str] = []
    for card in cards:
        if card.tier == "green" and len(card.files) > 3:
            conflicts.append(f"{card.task_id}: превышен лимит <=3 файлов ({len(card.files)})")
        for f in card.files:
            norm = f.replace("\\", "/").strip()
            if norm in seen:
                conflicts.append(f"Конфликт File-Lock на '{norm}' между {seen[norm]} и {card.task_id}")
            else:
                seen[norm] = card.task_id
    return (len(conflicts) == 0), conflicts


def prepare_worktrees(cards: list[WorkCard], root: Path = ROOT) -> list[dict[str, str]]:
    """Создаёт изолированные git worktree для параллельных 🟢 задач."""
    ok, conflicts = validate_file_locks(cards)
    if not ok:
        raise ValueError("File-Lock validation failed: " + "; ".join(conflicts))
    WORKTREE_BASE.mkdir(parents=True, exist_ok=True)
    created: list[dict[str, str]] = []
    for card in cards:
        if card.tier != "green":
            continue
        wt_dir = WORKTREE_BASE / card.task_id
        branch = f"swarm/{card.task_id}"
        if wt_dir.exists():
            subprocess.run(["git", "worktree", "remove", "--force", str(wt_dir)], cwd=str(root), capture_output=True)
        res = subprocess.run(
            ["git", "worktree", "add", "-B", branch, str(wt_dir)],
            cwd=str(root),
            capture_output=True,
            text=True,
        )
        created.append({
            "task_id": card.task_id,
            "branch": branch,
            "path": str(wt_dir),
            "ok": str(res.returncode == 0),
        })
    return created


from concurrent.futures import ThreadPoolExecutor, as_completed

def run_parallel_batch(cards: list[WorkCard], root: Path = ROOT, max_workers: int = 4, cleanup: bool = True) -> list[dict[str, str]]:
    """Запускает пачку 🟢 зелёных задач параллельно в изолированных git worktree с проверкой test_cmd."""
    created = prepare_worktrees(cards, root=root)
    card_map = {c.task_id: c for c in cards}
    results: list[dict[str, str]] = []

    def _exec_one(item: dict[str, str]) -> dict[str, str]:
        tid = item["task_id"]
        wt = Path(item["path"])
        card = card_map[tid]
        if item.get("ok") != "True":
            return {"task_id": tid, "passed": "False", "detail": "worktree_create_failed"}
        if not card.test_cmd:
            return {"task_id": tid, "passed": "True", "detail": "no_test_cmd"}
        proc = subprocess.run(card.test_cmd, shell=True, cwd=str(wt), capture_output=True, text=True)
        return {
            "task_id": tid,
            "passed": str(proc.returncode == 0),
            "detail": (proc.stdout or proc.stderr or "").strip()[-160:],
        }

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futs = [pool.submit(_exec_one, item) for item in created]
        for fut in as_completed(futs):
            results.append(fut.result())

    if cleanup:
        for item in created:
            wt = Path(item["path"])
            if wt.exists():
                subprocess.run(["git", "worktree", "remove", "--force", str(wt)], cwd=str(root), capture_output=True)
            subprocess.run(["git", "branch", "-D", item["branch"]], cwd=str(root), capture_output=True)
    return sorted(results, key=lambda r: r["task_id"])

def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: python core/orchestrator.py <plan.json>")
        return 1
    plan_path = Path(sys.argv[1])
    raw = json.loads(plan_path.read_text(encoding="utf-8"))
    cards = [WorkCard(**item) for item in raw]
    ok, conflicts = validate_file_locks(cards)
    if not ok:
        print("LOCK_CONFLICTS:", json.dumps(conflicts, ensure_ascii=False))
        return 2
    res = prepare_worktrees(cards)
    print("WORKTREES_READY:", json.dumps(res, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())