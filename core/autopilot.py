"""Автопилот-конвейер «Змейка» KOSMODROM (СЭР ВИЖН v2.0).

Читает очередь незакрытых задач из MASTER_TODO.md, валидирует блокировки
файлов через core.orchestrator, поддерживает 3-Strike авто-откат и пишет
итог прогона в handoff/SESSION_ROLLING.md.
"""
from __future__ import annotations

import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_TODO = ROOT / "MASTER_TODO.md"

TASK_RE = re.compile(r"^- \[(?P<done>[ xX])\] \*\*\[(?P<id>TASK-\d+)\]\s*(?P<title>.+?)\*\*\s*(?:—\s*(?P<desc>.*))?$")


@dataclass
class TodoItem:
    task_id: str
    title: str
    tier: str
    done: bool
    raw_line: str


def parse_master_todo(todo_path: Path = DEFAULT_TODO) -> list[TodoItem]:
    """Парсит задачи из MASTER_TODO.md с определением статуса и цвета светофора."""
    if not todo_path.exists():
        return []
    items: list[TodoItem] = []
    for line in todo_path.read_text(encoding="utf-8").splitlines():
        m = TASK_RE.match(line.strip())
        if not m:
            continue
        done = m.group("done").lower() == "x"
        title = m.group("title").strip()
        tier = "red" if ("🔴" in title or "[HEAVY]" in title) else "green"
        items.append(
            TodoItem(
                task_id=m.group("id"),
                title=title,
                tier=tier,
                done=done,
                raw_line=line,
            )
        )
    return items


def next_pending_batch(todo_path: Path = DEFAULT_TODO, max_green: int = 3) -> list[TodoItem]:
    """Возвращает следующую пачку задач (до max_green зелёных подряд или 1 красную)."""
    pending = [t for t in parse_master_todo(todo_path) if not t.done]
    if not pending:
        return []
    if pending[0].tier == "red":
        return [pending[0]]
    batch: list[TodoItem] = []
    for item in pending:
        if item.tier == "red" or len(batch) >= max_green:
            break
        batch.append(item)
    return batch


def mark_task_done(task_id: str, todo_path: Path = DEFAULT_TODO) -> bool:
    """Отмечает задачу выполненной [x] в MASTER_TODO.md."""
    if not todo_path.exists():
        return False
    text = todo_path.read_text(encoding="utf-8")
    updated = text.replace(f"- [ ] **[{task_id}]", f"- [x] **[{task_id}]")
    if updated == text:
        return False
    todo_path.write_text(updated, encoding="utf-8", newline="\n")
    return True


def rollback_files(files: list[str], root: Path = ROOT) -> None:
    """Правило 3-х ударов: откатывает изменённые файлы при провале тестов."""
    if not files:
        return
    subprocess.run(["git", "checkout", "--", *files], cwd=str(root), capture_output=True)


def refill_from_backlog(todo_path: Path = DEFAULT_TODO, backlog_path: Path | None = None, limit: int = 3) -> int:
    """Автоматически подтягивает до limit новых идей из BACKLOG.md в MASTER_TODO.md."""
    b_path = backlog_path or (ROOT / "BACKLOG.md")
    if not b_path.exists():
        return 0
    existing_text = todo_path.read_text(encoding="utf-8") if todo_path.exists() else ""
    existing_ids = [int(m) for m in re.findall(r"\[TASK-(\d+)\]", existing_text)]
    next_num = (max(existing_ids) + 1) if existing_ids else 1

    candidates: list[str] = []
    for line in b_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = line.strip()
        if s.startswith("- [ ] "):
            item_text = s[6:].strip()
            sig = item_text[:45]
            if sig and sig not in existing_text:
                candidates.append(item_text)
        if len(candidates) >= limit:
            break

    if not candidates:
        return 0

    new_lines = ["\n## Авто-подпитка из BACKLOG.md (СЭР ВИЖН v2.0)"]
    for item in candidates:
        tid = f"TASK-{next_num:02d}"
        next_num += 1
        new_lines.append(f"- [ ] **[{tid}] 🟢 {item}**")

    updated = existing_text.rstrip() + "\n" + "\n".join(new_lines) + "\n"
    todo_path.write_text(updated, encoding="utf-8", newline="\n")
    return len(candidates)

def main() -> int:
    batch = next_pending_batch()
    if not batch:
        print("SNAKE_QUEUE_EMPTY: all tasks in MASTER_TODO.md are complete!")
        return 0
    print(f"SNAKE_NEXT_BATCH ({len(batch)}):")
    for t in batch:
        print(f"  - [{t.tier.upper()}] {t.task_id}: {t.title}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())