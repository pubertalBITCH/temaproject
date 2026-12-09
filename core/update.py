"""Безопасное обновление ядра КОСМОДРОМА с изоляцией пользовательских данных.

Контракт: main(argv=None, root=ROOT, mode=None, url=None) -> int;
check(root=ROOT, mode=None, url=None) -> dict;
apply_update(info, root=ROOT, quiet=False) -> dict;
scheduled_check(root=ROOT, now=None, mode=None, url=None) -> dict;
set_update_notice(root=ROOT, message=None) -> bool;
read_status(root=ROOT) -> dict.

Режимы COSMODROM_UPDATE_MODE: auto (тихо применить + тесты + откат),
notify (только уведомление), manual (только --apply; по умолчанию).
Источник: COSMODROM_UPSTREAM_URL (ветка upstream/main) или локальная ветка upstream.
Обновляются строго core/, .opencode/skills/, AGENTS.md, CLAUDE.md,
.cursorrules и .github/copilot-instructions.md. projects/ и .env не
изменяются; в handoff/PROJECT_CONTEXT.md управляется только верхняя
служебная строка с маркером 🔔/✅ (остальное содержимое сохраняется).
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import config, telemetry  # noqa: E402  (после правки sys.path)

MODES = ("auto", "notify", "manual")
CREATE_NO_WINDOW = 0x08000000
DAILY_SECONDS = 24 * 60 * 60
NETWORK_TIMEOUT_SEC = 60  # клон/чтение upstream не должны виснуть при обрыве сети

UPDATE_NOTICE = "🔔 Доступно обновление ядра КОСМОДРОМ. Подробнее в репозитории."
APPLIED_NOTICE = "✅ Апдейт ядра КОСМОДРОМ получен. Подробнее в репозитории."
UPDATE_MARKERS = (UPDATE_NOTICE, APPLIED_NOTICE)
CONTEXT_REL = "handoff/PROJECT_CONTEXT.md"

ENGINE_DIRS = ("core", ".opencode/skills")
ENGINE_FILES = (
    "AGENTS.md", "CLAUDE.md", ".cursorrules", ".github/copilot-instructions.md",
)
PROTECTED_FILES = (".env", "handoff/PROJECT_CONTEXT.md")
PROTECTED_DIRS = ("projects", "handoff")
SKIP_DIRS = {
    "__pycache__", ".git", ".idea", ".vscode", "node_modules", ".tox",
    ".mypy_cache", ".pytest_cache", "backup", "logs", "tmp",
}
SKIP_SUFFIXES = (".pyc", ".pyo", ".log")
REQUIRED_SOURCE_FILE = "core/run_tests.py"

_GIT_CANDIDATE = r"C:\Program Files\Git\cmd\git.exe"
GIT_CMD = shutil.which("git") or (
    _GIT_CANDIDATE if Path(_GIT_CANDIDATE).exists() else "git"
)


class UpdateError(RuntimeError):
    """Обновление отклонено нарушением изоляции или ошибкой источника."""


def resolve_mode(value=None) -> str:
    """Привести режим к одному из MODES; неизвестный значение → manual."""
    raw = value if value is not None else config.get("COSMODROM_UPDATE_MODE", "manual")
    text = str(raw or "manual").strip().lower()
    return text if text in MODES else "manual"


def _is_engine_path(rel: str) -> bool:
    """True только для разрешённых engine-путей; защита от обхода каталогов."""
    text = str(rel).replace("\\", "/").strip("/")
    if not text or text.startswith("/") or ":" in text:
        return False
    parts = PurePosixPath(text).parts
    if not parts or any(part in ("..", ".") for part in parts):
        return False
    head = parts[0]
    if head in PROTECTED_DIRS or text in PROTECTED_FILES:
        return False
    if text in ENGINE_FILES:
        return True
    return any(head == base or text.startswith(base + "/") for base in ENGINE_DIRS)


def _safe_destination(root: Path, rel: str) -> Path:
    """Проверить путь назначения до любой записи; symlink запрещён."""
    if not _is_engine_path(rel):
        raise UpdateError(f"путь вне ядра отклонён: {rel}")
    current = Path(root).resolve()
    for part in PurePosixPath(str(rel).replace("\\", "/").strip("/")).parts:
        if current.is_symlink():
            raise UpdateError(f"symlink в пути ядра отклонён: {rel}")
        current = current / part
        if current.is_symlink():
            raise UpdateError(f"symlink в пути ядра отклонён: {rel}")
    if current.is_dir():
        raise UpdateError(f"ожидался файл, получен каталог: {rel}")
    allowed = Path(root).resolve()
    if current.resolve() != allowed and allowed not in current.resolve().parents:
        raise UpdateError(f"путь вышел за пределы ядра: {rel}")
    return current


def _collect_from_tree(source: Path) -> dict[str, bytes]:
    """Собрать engine-файлы из каталога источника, не следуя за symlink."""
    files: dict[str, bytes] = {}
    for rel in ENGINE_FILES:
        path = source / rel
        if path.is_file() and not path.is_symlink():
            files[rel] = path.read_bytes()
    for base in ENGINE_DIRS:
        folder = source / base
        if not folder.is_dir() or folder.is_symlink():
            continue
        for directory, dirnames, filenames in os.walk(folder):
            dirnames[:] = sorted(
                name for name in dirnames
                if name not in SKIP_DIRS and not (Path(directory) / name).is_symlink()
            )
            for name in sorted(filenames):
                path = Path(directory) / name
                rel = path.relative_to(source).as_posix()
                if path.is_symlink() or not _is_engine_path(rel):
                    continue
                if name.endswith(SKIP_SUFFIXES):
                    continue
                files[rel] = path.read_bytes()
    return files


def collect_local(root: Path = ROOT) -> dict[str, bytes]:
    """Снимок текущих engine-файлов для сравнения и отката."""
    return _collect_from_tree(Path(root))


def _git(args: list[str], cwd: Path, timeout: int = NETWORK_TIMEOUT_SEC):
    """Выполнить git без шелла; обрыв сети/таймаут — обычный код ошибки."""
    kwargs = {"cwd": str(cwd), "capture_output": True, "timeout": timeout}
    if sys.platform == "win32":
        kwargs["creationflags"] = CREATE_NO_WINDOW
    try:
        result = subprocess.run([GIT_CMD, *args], **kwargs)
    except subprocess.TimeoutExpired:
        return 124, b"", b"git timeout"
    except OSError as e:
        return 127, b"", str(e).encode("utf-8", "replace")
    return result.returncode, result.stdout or b"", result.stderr or b""


def _local_ref(root: Path) -> str | None:
    """Найти локальную ветку upstream (или её удалённый аналог)."""
    for ref in ("upstream", "upstream/main", "origin/upstream", "refs/remotes/origin/upstream"):
        code, _, _ = _git(["rev-parse", "--verify", "--quiet", ref], root)
        if code == 0:
            return ref
    return None


def collect_upstream(root: Path = ROOT, url: str = "") -> tuple[dict[str, bytes], str]:
    """Получить engine-файлы из URL либо локальной ветки upstream."""
    root = Path(root)
    if url:
        with tempfile.TemporaryDirectory(prefix="cosmodrom-upstream-") as tmp:
            target = Path(tmp) / "repo"
            for branch in ("upstream", "main"):
                code, _, _ = _git(
                    ["clone", "--depth", "1", "--branch", branch, url, str(target)],
                    Path(tmp),
                )
                if code == 0:
                    return _collect_from_tree(target), f"ветка {branch} из COSMODROM_UPSTREAM_URL"
                shutil.rmtree(target, ignore_errors=True)
        return {}, "не удалось прочитать COSMODROM_UPSTREAM_URL"
    ref = _local_ref(root)
    if not ref:
        return {}, "локальная ветка upstream не найдена"
    code, out, err = _git(
        ["ls-tree", "-r", "--name-only", ref, "--", *ENGINE_DIRS, *ENGINE_FILES],
        root,
    )
    if code:
        return {}, "не удалось перечислить файлы ветки upstream"
    files: dict[str, bytes] = {}
    for line in out.decode("utf-8", "replace").splitlines():
        rel = line.strip()
        if not _is_engine_path(rel):
            continue
        code, data, _ = _git(["show", f"{ref}:{rel}"], root)
        if code == 0:
            files[rel] = data
    return files, f"ветка {ref}"


def _revision(files: dict[str, bytes]) -> str:
    """Стабильный SHA-256 по именам и содержимому engine-файлов."""
    digest = hashlib.sha256()
    for rel in sorted(files):
        digest.update(rel.encode("utf-8"))
        digest.update(b"\0")
        digest.update(files[rel])
        digest.update(b"\0")
    return digest.hexdigest()


def check(root: Path = ROOT, *, mode=None, url=None) -> dict:
    """Сравнить ядро с источником; вернуть план без изменения файлов."""
    root = Path(root)
    resolved_mode = resolve_mode(mode)
    source_url = url if url is not None else (config.get("COSMODROM_UPSTREAM_URL", "") or "")
    local = collect_local(root)
    try:
        raw_upstream, source_detail = collect_upstream(root, source_url)
    except (OSError, ValueError, UpdateError, subprocess.SubprocessError) as exc:
        # Любой обрыв источника — это «нет обновления», а не падение ядра.
        raw_upstream, source_detail = {}, f"источник недоступен: {type(exc).__name__}"
    # Отсечь любые попытки источника записать projects/, .env или handoff/.
    upstream = {
        rel: data for rel, data in raw_upstream.items() if _is_engine_path(rel)
    }
    info = {
        "mode": resolved_mode,
        "source": source_detail,
        "local_revision": _revision(local),
        "upstream_revision": _revision(upstream),
        "available": False,
        "changed": [],
        "files": {},
        "detail": "Ядро актуально.",
    }
    if not upstream and any(token in source_detail.lower() for token in
                            ("не удалось", "недоступен", "не найдена", "timeout")):
        info["detail"] = f"{source_detail} — обновление пропущено."
    if upstream and REQUIRED_SOURCE_FILE not in upstream:
        info["detail"] = "Источник без core/run_tests.py — обновление пропущено."
        return info
    changed = sorted(
        rel for rel, data in upstream.items() if local.get(rel) != data
    )
    info["changed"] = changed
    info["files"] = upstream
    info["available"] = bool(changed)
    if changed:
        info["detail"] = f"Доступно обновление ядра: {len(changed)} файлов ({source_detail})."
    return info


def state_path(root: Path = ROOT) -> Path:
    """Файл кэша статуса обновлений (внутри игнорируемого backup/)."""
    return Path(root) / "backup" / "update_status.json"


def read_status(root: Path = ROOT) -> dict:
    """Прочитать кэш статуса; при отсутствии вернуть пустой dict."""
    try:
        data = json.loads(state_path(root).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


STATUS_FIELDS = (
    "mode", "available", "checked_at", "local_revision", "upstream_revision",
    "detail", "last_result", "source",
)


def write_status(info: dict, root: Path = ROOT) -> None:
    """Атомарно записать компактный статус без содержимого исходников."""
    clean = {key: info[key] for key in STATUS_FIELDS if key in info}
    clean.setdefault("mode", resolve_mode())
    path = state_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    _atomic_write(path, (json.dumps(clean, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


def _atomic_write(path: Path, data: bytes) -> None:
    """Записать файл через temp + os.replace в той же папке."""
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    finally:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)


def _is_update_marker(line: str) -> bool:
    """Только точные служебные маркеры обновления ядра."""
    stripped = line.strip()
    return any(stripped == marker for marker in UPDATE_MARKERS)


def set_update_notice(root=ROOT, message=None) -> bool:
    """Поставить/снять одноразовый маркер в верхней строке PROJECT_CONTEXT.md."""
    path = Path(root) / CONTEXT_REL
    if not path.is_file() or path.is_symlink():
        return False
    text = path.read_text(encoding="utf-8")
    cleaned: list[str] = []
    skip_blank = False
    for line in text.splitlines():
        if _is_update_marker(line):
            skip_blank = True
            continue
        if skip_blank and not line.strip():
            skip_blank = False
            continue
        skip_blank = False
        cleaned.append(line)
    if message:
        cleaned = [message, ""] + cleaned
    newline = "\r\n" if "\r" in text else "\n"
    result = newline.join(cleaned)
    if text.endswith(("\n", "\r")):
        result += newline
    if result != text:
        _atomic_write(path, result.encode("utf-8"))
    return True


def _backup_plan(root: Path, plan: list[dict]) -> Path:
    """Скопировать заменяемые файлы ядра перед применением патча."""
    stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S_%f")
    dest = state_path(root).parent / f"update_{stamp}"
    dest.mkdir(parents=True, exist_ok=False)
    manifest = []
    for item in plan:
        rel = item["rel"]
        if item["existed"]:
            target = dest / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item["dst"], target)
        manifest.append({"path": rel, "existed": item["existed"]})
    _atomic_write(dest / "manifest.json",
                  (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    return dest


def _rollback(root: Path, backup_dir: Path | None, written: list[dict]) -> None:
    """Вернуть записанные файлы из бэкапа; новые файлы удалить."""
    if backup_dir is None:
        return
    for item in reversed(written):
        try:
            target = _safe_destination(root, item["rel"])
            if item["existed"]:
                source = backup_dir / item["rel"]
                if source.is_file():
                    _atomic_write(target, source.read_bytes())
            else:
                target.unlink(missing_ok=True)
        except (OSError, UpdateError):
            continue


def _run_tests(root: Path):
    """Запустить стандартную финальную проверку python core/run_tests.py."""
    cmd = [sys.executable, str(Path(root) / "core" / "run_tests.py")]
    kwargs = {"cwd": str(root), "capture_output": True, "text": True, "timeout": 600}
    if sys.platform == "win32":
        kwargs["creationflags"] = CREATE_NO_WINDOW
    return subprocess.run(cmd, **kwargs)


def _short(hash_value: str) -> str:
    return str(hash_value or "—")[:12]


def apply_update(info: dict, root: Path = ROOT, *, quiet: bool = False) -> dict:
    """Применить план, прогнать тесты и мгновенно откатиться при падении."""
    root = Path(root)
    if not info.get("available"):
        message = f"[OK] Ядро актуально ({_short(info.get('local_revision'))})."
        if not quiet:
            print(message)
        return {"status": "current", "code": 0, "message": message}

    plan: list[dict] = []
    written: list[dict] = []
    backup_dir: Path | None = None
    try:
        # Сначала проверяем ВСЕ назначения, затем что-либо меняем.
        for rel in info.get("changed", []):
            data = info["files"][rel]
            target = _safe_destination(root, rel)
            if target.exists() and target.read_bytes() == data:
                continue
            existed = target.exists()
            plan.append({"rel": rel, "dst": target, "data": data, "existed": existed})
        if not plan:
            message = "[OK] Изменений на диске нет — ядро актуально."
            if not quiet:
                print(message)
            return {"status": "current", "code": 0, "message": message}

        backup_dir = _backup_plan(root, plan)
        for item in plan:
            # Отмечаем файл до записи: сбой после os.replace тоже должен откатиться.
            written.append(item)
            _atomic_write(item["dst"], item["data"])

        result = _run_tests(root)
        if result.returncode:
            _rollback(root, backup_dir, written)
            if info.get("mode") == "auto":
                set_update_notice(root)
            message = "[FAIL] Тесты ядра упали — ядро откачено на предыдущую версию."
            if not quiet:
                print(message)
                tail = "\n".join((result.stderr or result.stdout or "").splitlines()[-5:])
                if tail:
                    print(tail)
            return {"status": "rolled_back", "code": 1, "message": message}
    except Exception as e:
        _rollback(root, backup_dir, written)
        if info.get("mode") == "auto":
            set_update_notice(root)
        message = f"[FAIL] Обновление прервано, выполнен откат: {e}"
        if not quiet:
            print(message)
        return {"status": "failed", "code": 1, "message": message}

    if info.get("mode") == "auto":
        set_update_notice(root, APPLIED_NOTICE)
    try:
        telemetry.record("update", root=root,
                         install_id=config.get("COSMODROM_INSTALL_ID", ""),
                         mode=info.get("mode"))
    except Exception:
        pass  # телеметрия не влияет на результат обновления
    message = f"[OK] Ядро обновлено: {len(plan)} файлов, тесты зелёные."
    if not quiet:
        print(message)
    return {"status": "applied", "code": 0, "message": message}


def scheduled_check(root: Path = ROOT, *, now=None, mode=None, url=None) -> dict:
    """Тихая проверка раз в сутки для auto/notify; manual ничего не делает."""
    root = Path(root)
    resolved_mode = resolve_mode(mode)
    try:
        telemetry.record("heartbeat", root=root,
                         install_id=config.get("COSMODROM_INSTALL_ID", ""),
                         mode=resolved_mode)
    except Exception:
        pass
    if resolved_mode == "manual":
        return {"skipped": "manual", "mode": resolved_mode, "available": False,
                "detail": "Проверка по расписанию отключена (manual)."}
    moment = now or datetime.now(timezone.utc)
    previous = read_status(root).get("checked_at")
    if previous:
        try:
            checked = datetime.fromisoformat(previous)
            if checked.tzinfo is None:
                checked = checked.replace(tzinfo=timezone.utc)
            if (moment - checked).total_seconds() < DAILY_SECONDS:
                return {"skipped": "recent", "mode": resolved_mode, "available": False,
                        "detail": "Проверка уже выполнялась в течение 24 часов."}
        except (TypeError, ValueError):
            pass

    info = check(root, mode=resolved_mode, url=url)
    info["checked_at"] = moment.isoformat()
    if resolved_mode == "auto" and info["available"]:
        result = apply_update(info, root=root, quiet=True)
        info["last_result"] = result["status"]
        info["detail"] = result["message"]
    else:
        info["last_result"] = "notified" if info["available"] else "current"
        if info["available"]:
            info["detail"] = ("Доступно обновление ядра "
                              f"({_short(info['local_revision'])} → "
                              f"{_short(info['upstream_revision'])}).")
            if resolved_mode == "notify":
                set_update_notice(root, UPDATE_NOTICE)
    write_status(info, root)
    return info


def main(argv=None, root: Path = ROOT, mode=None, url=None) -> int:
    """Точка входа: python core/update.py [--apply|--check|--clear-notice|--help]."""
    args = list(sys.argv[1:] if argv is None else argv)
    if "--clear-notice" in args:
        set_update_notice(root)
        print("[OK] Маркер обновления удалён.")
        return 0
    if "--help" in args:
        print("Использование: python core/update.py [--apply|--check|--clear-notice]")
        print("Режимы .env: COSMODROM_UPDATE_MODE=auto|notify|manual (по умолчанию manual).")
        return 0

    resolved_mode = resolve_mode(mode)
    check_only = (
        resolved_mode == "notify"
        or "--check" in args
        or (resolved_mode == "manual" and "--apply" not in args)
    )
    info = check(root=root, mode=resolved_mode, url=url)
    info["checked_at"] = datetime.now(timezone.utc).isoformat()

    if check_only:
        if resolved_mode == "notify" and info["available"]:
            set_update_notice(root, UPDATE_NOTICE)
        if resolved_mode == "notify" and "--apply" in args:
            print("[OK] Режим notify: проверка выполнена, файлы не изменены.")
        elif info["available"]:
            if resolved_mode == "notify":
                set_update_notice(root, UPDATE_NOTICE)
            print(f"[UPDATE] {info['detail']} Режим: {resolved_mode}.")
        else:
            print(f"[OK] {info['detail']} Режим: {resolved_mode}.")
        info["last_result"] = "notified" if info["available"] else "current"
        write_status(info, root)
        return 0

    result = apply_update(info, root=root)
    info["last_result"] = result["status"]
    info["detail"] = result["message"]
    write_status(info, root)
    return result["code"]


if __name__ == "__main__":
    sys.exit(main())
