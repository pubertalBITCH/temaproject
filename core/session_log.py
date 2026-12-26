"""Кольцевой журнал сессий для эстафеты чатов (FIFO, 10 шагов).

Контракт: append_entry(...), read_entries/render_log, sanitize_text,
log_push_event(), main(argv=None) -> int.
Вход: компактные поля шага (project/prompt/result/files/status) или git-событие.
Выход: handoff/SESSION_ROLLING.md (свежие сверху, макс 10, ~6-8 КБ лимит).
Эффекты: атомарная запись журнала; читает .env через core.config только для
маскировки секретов (значения не печатает). Subprocess не используется.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LOG = ROOT / "handoff" / "SESSION_ROLLING.md"
START_MARK = "<!-- session-log:start -->"
END_MARK = "<!-- session-log:end -->"
MAX_ENTRIES = 10
MAX_BYTES = 8192
MAX_FIELD = 220
CREATE_NO_WINDOW = 0x08000000

_PRIVATE_MARKERS = (
    ("tg" + "_control", "private-project"),
    ("tg" + "-control", "private-project"),
    ("vek" + "tor", "private-project"),
    ("BOT" + "_CONTEXT", "PROJECT_CONTEXT"),
)

_SECRET_NAME_RE = re.compile(
    r"(TOKEN|KEY|SECRET|PASSWORD|PASSWD|PWD|PRIVATE|COOKIE|SESSION|AUTH|DSN|DATABASE_URL)",
    re.I,
)
_SECRET_VALUE_PATTERNS = [
    re.compile(r"\bAIza[0-9A-Za-z_\-]{20,}\b"),
    re.compile(r"\bsk-[A-Za-z0-9_\-]{16,}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b"),
    re.compile(r"\b(?:xox[baprs]-[A-Za-z0-9\-]{10,})\b"),
    re.compile(r"\b\d{7,12}:[A-Za-z0-9_\-]{20,}\b"),  # Telegram bot token shape
    re.compile(r"(?:Bearer\s+)[A-Za-z0-9._\-]{12,}", re.I),
    re.compile(r"(?:api[_-]?key|token|secret|password|passwd|pwd)\s*[:=]\s*[^\s,;\"']{6,}", re.I),
    re.compile(r"\b(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\b"), # IPv4
    re.compile(r"[A-Za-z]:\\Users\\[^\s\"\'\\]+", re.IGNORECASE), # C:\Users\...
]


@dataclass
class Entry:
    ts: str
    project: str
    prompt: str
    result: str
    files: str
    status: str

    @classmethod
    def from_text(cls, text: str) -> "Entry | None":
        data = {}
        for line in text.splitlines():
            line = line.strip()
            if line.startswith("- Время:"):
                data["ts"] = line.split(":", 1)[1].strip()
            elif line.startswith("- Проект:"):
                data["project"] = line.split(":", 1)[1].strip()
            elif line.startswith("- Запрос:"):
                data["prompt"] = line.split(":", 1)[1].strip()
            elif line.startswith("- Итог:"):
                data["result"] = line.split(":", 1)[1].strip()
            elif line.startswith("- Файлы:"):
                data["files"] = line.split(":", 1)[1].strip()
            elif line.startswith("- Статус:"):
                data["status"] = line.split(":", 1)[1].strip()
        if not data.get("ts") or not data.get("prompt"):
            return None
        return cls(
            ts=data.get("ts", ""),
            project=data.get("project", "core"),
            prompt=data.get("prompt", ""),
            result=data.get("result", ""),
            files=data.get("files", "-"),
            status=data.get("status", ""),
        )

    def to_markdown(self) -> str:
        return "\n".join([
            f"### {self.ts} | {self.project}",
            f"- Время: {self.ts}",
            f"- Проект: {self.project}",
            f"- Запрос: {self.prompt}",
            f"- Итог: {self.result}",
            f"- Файлы: {self.files}",
            f"- Статус: {self.status}",
            "",
        ])


def _clean_field(value: str, limit: int = MAX_FIELD) -> str:
    text = " ".join(str(value or "").replace("\r", " ").replace("\n", " ").split()).strip()
    if len(text) > limit:
        text = text[: max(0, limit - 3)].rstrip() + "..."
    return text or "-"


def _load_secret_values() -> list[str]:
    values = []
    # 1) .env via core.config (без печати значений)
    try:
        sys.path.insert(0, str(ROOT))
        from core import config as core_config  # type: ignore
        for name, value in os.environ.items():
            if _SECRET_NAME_RE.search(name) and isinstance(value, str):
                v = value.strip().strip('"').strip("'")
                if len(v) >= 6:
                    values.append(v)
        # also probe common names through config.get
        for name in ("TELEGRAM_BOT_TOKEN", "TG_BOT_TOKEN", "OPENAI_API_KEY", "GROQ_API_KEY",
                     "GEMINI_API_KEY", "GITHUB_TOKEN", "SSH_PASSWORD", "YANDEX_DISK_TOKEN",
                     "PROJECT_ENCRYPTION_KEY", "VIRUSTOTAL_API_KEY", "GOOGLE_SAFE_BROWSING_API_KEY"):
            v = core_config.get(name)
            if isinstance(v, str):
                v = v.strip().strip('"').strip("'")
                if len(v) >= 6:
                    values.append(v)
    except Exception:
        pass
    # 2) current env (already loaded) — names matching secret pattern
    for name, value in os.environ.items():
        if _SECRET_NAME_RE.search(name) and isinstance(value, str):
            v = value.strip().strip('"').strip("'")
            if len(v) >= 6:
                values.append(v)
    # unique, longest first to avoid partial overlaps
    uniq = sorted({v for v in values if v}, key=len, reverse=True)
    return uniq


def sanitize_text(text: str, *, extra_secrets: list[str] | None = None) -> str:
    """Маскирует секреты и приватные маркеры проектов (публичный журнал)."""
    result = str(text or "")
    for marker, replacement in _PRIVATE_MARKERS:
        result = re.sub(re.escape(marker), replacement, result, flags=re.I)
    for secret in _load_secret_values() + list(extra_secrets or []):
        if secret and secret in result:
            result = result.replace(secret, "***SECRET***")
    for pattern in _SECRET_VALUE_PATTERNS:
        result = pattern.sub(lambda m: "***SECRET***" if "=" not in m.group(0) and ":" not in m.group(0)[:8].lower() else re.sub(r"([:=]\s*).+", r"\1***SECRET***", m.group(0)), result)
    return result


def _header() -> str:
    return (
        "[ДИРЕКТИВА ОРКЕСТР -> ПОДСИСТЕМА СВЕТОФОР 80/20]:\n- [СТРАТЕГИЯ ОРКЕСТРА]: Фича сохраняет полную продуктовую ценность без кастрации. Оркестр распределяет работу по каналам (ORBITA 4.0 / OpenCode / Cline) и запускает 3-5 параллельных потоков только по непересекающимся файлам.\n- [ТАКТИКА СВЕТОФОРА 80/20]: Внутри эпика Оркестр нарезает исполнение на чистые шаги: 80% 🟢 зелёные (<=3 файлов, параллельно, автопочинка тестов до 3 попыток) и 20% 🔴 красные (ядро/стыки/VPS, последовательно с полным прогоном тестов). В каждом промпте указывать: «Файлов: X/3 (список) | Канал: OpenCode/Cline/ORBITA | 💡 Запуск: в чистой вкладке (+)».\n- [РЕВИЗИЯ ИДЕЙ]: Перед новой идеей проверь реестр фич, BACKLOG.md (с синонимами) и SYMBOLS.md — если скелет есть, развивай от него. Новые записи в BACKLOG.md сохраняй с 4-5 тегами-синонимами.\n- [СИГНАЛ ЗАВЕРШЕНИЯ ОРБИТЫ]: После получения финального вывода от ORBITA 4.0 начинать ответ строго с маркера ГОТОВОГОТОВО и давать краткую сводку по результату.\n\n# SESSION_ROLLING.md — живой журнал (FIFO 10)\n\n"
        "> Авто-журнал для эстафеты между чатами. Только последние 10 шагов: свежие сверху, старше 10 удаляются.\n"
        "> Перед копированием в внешний чат прогоняй через санитайзер (`python core/session_log.py sanitize --in handoff/SESSION_ROLLING.md --out <tmp>`), хоткей `Ctrl+Alt+J` делает это сам.\n\n"
        f"{START_MARK}\n"
    )


def read_entries(path: Path = DEFAULT_LOG) -> list[Entry]:
    path = Path(path)
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8", errors="replace")
    if START_MARK in text and END_MARK in text:
        body = text.split(START_MARK, 1)[1].split(END_MARK, 1)[0]
    else:
        body = text
    chunks = re.split(r"\n(?=### )", body.strip())
    entries = []
    for chunk in chunks:
        chunk = chunk.strip()
        if not chunk:
            continue
        entry = Entry.from_text(chunk)
        if entry:
            entries.append(entry)
    return entries


def render_log(entries: list[Entry]) -> str:
    items = list(entries[:MAX_ENTRIES])
    # Trim by size: drop oldest until under MAX_BYTES
    def build(items_list):
        body = "\n".join(e.to_markdown().rstrip() for e in items_list)
        if body:
            body += "\n"
        return _header() + (body if body else "_(пока пусто)_\n") + f"{END_MARK}\n"
    text = build(items)
    while items and len(text.encode("utf-8")) > MAX_BYTES:
        items.pop()  # remove oldest (end)
        text = build(items)
    # If still too big (single huge entry), hard-trim fields
    if len(text.encode("utf-8")) > MAX_BYTES and items:
        e = items[0]
        e.prompt = _clean_field(e.prompt, 120)
        e.result = _clean_field(e.result, 160)
        e.files = _clean_field(e.files, 120)
        e.status = _clean_field(e.status, 80)
        items = [e]
        text = build(items)
    return text


def write_log(entries: list[Entry], path: Path = DEFAULT_LOG) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = render_log(entries)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, path)
    return path


def append_entry(
    *,
    project: str,
    prompt: str,
    result: str,
    files: str = "-",
    status: str = "-",
    ts: str | None = None,
    path: Path = DEFAULT_LOG,
    sanitize: bool = True,
) -> Entry:
    ts_value = ts or datetime.now().strftime("%Y-%m-%d %H:%M")
    entry = Entry(
        ts=_clean_field(ts_value, 40),
        project=_clean_field(project, 40),
        prompt=_clean_field(prompt),
        result=_clean_field(result),
        files=_clean_field(files, 260),
        status=_clean_field(status, 160),
    )
    if sanitize:
        entry.project = _clean_field(sanitize_text(entry.project), 40)
        entry.prompt = _clean_field(sanitize_text(entry.prompt))
        entry.result = _clean_field(sanitize_text(entry.result))
        entry.files = _clean_field(sanitize_text(entry.files), 260)
        entry.status = _clean_field(sanitize_text(entry.status), 160)
    entries = read_entries(path)
    # dedupe identical consecutive head
    if entries and entries[0].prompt == entry.prompt and entries[0].result == entry.result and entries[0].status == entry.status:
        entries[0] = entry
    else:
        entries.insert(0, entry)
    write_log(entries, path)
    return entry


def _git_output(args: list[str], cwd: Path) -> str:
    kwargs = {"cwd": str(cwd), "capture_output": True, "text": True, "timeout": 10}
    if sys.platform == "win32":
        kwargs["creationflags"] = CREATE_NO_WINDOW
    try:
        proc = subprocess.run(["git"] + args, **kwargs)
    except Exception:
        return ""
    if proc.returncode != 0:
        return ""
    return (proc.stdout or "").strip()


def _extract_semantic_diff(root: Path) -> str:
    stat = _git_output(["show", "--shortstat", "--format=", "HEAD"], root)
    diff_raw = _git_output(["show", "-U0", "--format=", "HEAD", "--", "*.py", "*.ps1", "*.js"], root)
    syms: list[str] = []
    for line in diff_raw.splitlines():
        if line.startswith("+") and not line.startswith("+++"):
            m = re.match(r"^\+\s*(?:async\s+)?(def|class|function)\s+([A-Za-z0-9_]+)", line)
            if m:
                tag = f"{m.group(1)} {m.group(2)}"
                if tag not in syms:
                    syms.append(tag)
    parts: list[str] = []
    if syms:
        shown = ", ".join(syms[:5])
        if len(syms) > 5:
            shown += f" (+{len(syms) - 5})"
        parts.append(f"символы: {shown}")
    if stat:
        parts.append(stat.strip())
    return " | ".join(parts)


def _detect_project(files: list[str]) -> str:
    proj = set()
    for f in files:
        f = f.replace("\\", "/")
        m = re.match(r"^projects/([^/]+)/", f)
        if m:
            proj.add(m.group(1))
        elif f.startswith("02_MONSTER_LAB/"):
            proj.add("monster_lab")
        elif f.startswith("03_INQUISITOR/"):
            proj.add("inquisitor")
        elif f.startswith("ps_bridge/"):
            proj.add("orbita_bridge")
        elif f:
            proj.add("core")
    if not proj:
        return "core"
    if len(proj) == 1:
        return next(iter(proj))
    return "+".join(sorted(proj))


def log_push_event(*, root: Path = ROOT, message: str = "", status: str = "pushed", path: Path = DEFAULT_LOG) -> Entry | None:
    root = Path(root)
    short = _git_output(["rev-parse", "--short", "HEAD"], root) or "-"
    subject = _git_output(["log", "-1", "--pretty=%s"], root) or message or "push"
    files_raw = _git_output(["diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD"], root)
    files = [f.strip().replace("\\", "/") for f in files_raw.splitlines() if f.strip()]
    project = _detect_project(files)
    files_text = ", ".join(files[:6])
    if len(files) > 6:
        files_text += f" (+{len(files) - 6})"
    if not files_text:
        files_text = "-"
    sem = _extract_semantic_diff(root)
    is_generic = subject.lower() in {"quick update", "msg", "update", "wip", "push"}
    base_title = f"{project}: {files[0]}" if (is_generic and files) else subject
    result_body = f"{base_title} ({short})"
    if sem:
        result_body += f" — {sem}"
    prompt = _clean_field(f"push: {message or subject}", 180)
    result = _clean_field(result_body, 220)
    return append_entry(
        project=project,
        prompt=prompt,
        result=result,
        files=files_text,
        status=status,
        path=path,
        sanitize=True,
    )

def sanitize_file(src: Path, dst: Path | None = None) -> str:
    src = Path(src)
    text = src.read_text(encoding="utf-8", errors="replace")
    sanitized = sanitize_text(text)
    if dst:
        dst = Path(dst)
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(sanitized, encoding="utf-8", newline="\n")
    return sanitized


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Кольцевой журнал сессий (FIFO 10).")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_add = sub.add_parser("add", help="Добавить запись в журнал")
    p_add.add_argument("--project", default="core")
    p_add.add_argument("--prompt", required=True)
    p_add.add_argument("--result", required=True)
    p_add.add_argument("--files", default="-")
    p_add.add_argument("--status", default="-")
    p_add.add_argument("--ts", default=None)
    p_add.add_argument("--path", default=str(DEFAULT_LOG))

    p_push = sub.add_parser("log-push", help="Записать шаг пуша по git HEAD")
    p_push.add_argument("--root", default=str(ROOT))
    p_push.add_argument("--message", default="")
    p_push.add_argument("--status", default="pushed")
    p_push.add_argument("--path", default=str(DEFAULT_LOG))

    p_san = sub.add_parser("sanitize", help="Санитайзить файл (маскировка секретов)")
    p_san.add_argument("--in", dest="src", required=True)
    p_san.add_argument("--out", dest="dst", default="")

    p_show = sub.add_parser("show", help="Показать журнал")
    p_show.add_argument("--path", default=str(DEFAULT_LOG))

    args = parser.parse_args(argv)

    if args.cmd == "add":
        entry = append_entry(
            project=args.project,
            prompt=args.prompt,
            result=args.result,
            files=args.files,
            status=args.status,
            ts=args.ts,
            path=Path(args.path),
        )
        print(f"[OK] session log: {entry.ts} | {entry.project}")
        return 0
    if args.cmd == "log-push":
        entry = log_push_event(root=Path(args.root), message=args.message, status=args.status, path=Path(args.path))
        if entry:
            print(f"[OK] session log (push): {entry.ts} | {entry.project} | {entry.result}")
        else:
            print("[WARN] session log: запись не создана")
        return 0
    if args.cmd == "sanitize":
        dst = Path(args.dst) if args.dst else None
        text = sanitize_file(Path(args.src), dst)
        if not dst:
            # print to stdout for piping
            sys.stdout.write(text)
        else:
            print(f"[OK] sanitized: {dst}")
        return 0
    if args.cmd == "show":
        sys.stdout.write(Path(args.path).read_text(encoding="utf-8", errors="replace") if Path(args.path).exists() else "")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
