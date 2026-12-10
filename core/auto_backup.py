"""Умный бэкап КОСМОДРОМА: SHA-256, ротация, Git Auto-Sync и карта репозитория.

Контракт: main() -> None; generate_repo_map(root_dir=ROOT_DIR) -> Path;
iter_nested_repos(root_dir=ROOT_DIR) -> list[Path] (projects/*/.git);
sync_nested_repos(message, root_dir) -> list[tuple[str, bool]];
cleanup_stale_tg_users() -> None (чистка пустых папок пользователей бота);
check_core_updates() -> None (тихая проверка ядра раз в сутки в auto/notify);
update_showcase_counter(root_dir, ...) -> dict (ТО витрины: счётчик коммитов).
Git: общий лок backup/.git_sync.lock и ожидание .git/index.lock до 10 секунд.
Побочные эффекты: backup/, backup/.last_hash, backup/update_status.json,
handoff/REPO_MAP.md, handoff/.showcase_counter.json, Git commit/push.
"""

import ast
import contextlib
import hashlib
import json
import logging
import os
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path

# Корневая директория проекта (temaproject) — родительская папка core/
ROOT_DIR = Path(__file__).resolve().parent.parent

# Папка резервных копий
backup_root = ROOT_DIR / "backup"
backup_root.mkdir(parents=True, exist_ok=True)

# Папки, которые не нужно копировать (backup — чтобы не было рекурсии,
# остальное — системные/временные)
EXCLUDE_DIRS = {
    "backup", "__pycache__", ".git", ".venv", "venv",
    ".idea", ".vscode", "node_modules", ".tox", ".mypy_cache", ".pytest_cache"
}

# Карта репозитория: сканируем только живой код и скиллы, без мусорных папок
REPO_MAP_PATH = ROOT_DIR / "handoff" / "REPO_MAP.md"
REPO_MAP_LIMIT = 70
# projects/* are separate repos ignored by core .gitignore ? do not leak into public map
REPO_MAP_SCAN = ("core", ".opencode/skills")
REPO_MAP_SKIP = {
    "__pycache__", ".git", ".venv", "venv", "node_modules",
    ".tox", ".mypy_cache", ".pytest_cache", "backup"
}


def get_project_hash(root_dir: Path, exclude_dirs: set) -> str:
    """Хэш проекта: относительные пути + содержимое всех файлов."""
    hasher = hashlib.sha256()
    files = sorted(
        p for p in root_dir.rglob("*")
        if p.is_file() and not any(part in exclude_dirs for part in p.relative_to(root_dir).parts)
    )
    for file_path in files:
        rel_path = file_path.relative_to(root_dir).as_posix()
        hasher.update(rel_path.encode("utf-8"))
        hasher.update(file_path.read_bytes())
    return hasher.hexdigest()


def iter_project_files():
    """Файлы проекта для копирования (без исключённых папок)."""
    return [
        p for p in ROOT_DIR.rglob("*")
        if p.is_file() and not any(part in EXCLUDE_DIRS for part in p.relative_to(ROOT_DIR).parts)
    ]


def _first_docstring_line(path: Path) -> str:
    """Первая непустая строка модульного docstring или короткий fallback."""
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        doc = ast.get_docstring(tree) or ""
    except (OSError, UnicodeDecodeError, SyntaxError):
        return "не разобрано"
    for line in doc.splitlines():
        if line.strip():
            return line.strip()[:110]
    return "без docstring"


def _first_skill_line(path: Path) -> str:
    """Краткое описание SKILL.md: description из frontmatter или первый текст."""
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return "без описания"
    for line in lines:
        if line.strip().lower().startswith("description:"):
            return line.split(":", 1)[1].strip()[:110] or "без описания"
    for line in lines:
        text = line.strip()
        if text and not text.startswith("#") and text != "---":
            return text.lstrip("- ").strip()[:110]
    return "без описания"


def generate_repo_map(root_dir: Path = ROOT_DIR) -> Path:
    """Собирает карту core/projects/skills в handoff/REPO_MAP.md (≤70 строк)."""
    root_dir = Path(root_dir)
    target = root_dir / "handoff" / "REPO_MAP.md"
    header = [
        "# REPO_MAP.md — компактная карта КОСМОДРОМА",
        "",
        "Автообновление: `python core/auto_backup.py --repo-map` или при каждом бэкапе.",
        "Формат: `путь` — первая строка docstring; открывай модуль шапкой `limit=30`.",
        "",
    ]
    body = []
    found = 0
    for folder in REPO_MAP_SCAN:
        base = root_dir / folder
        if not base.is_dir():
            continue
        entries = []
        for path in sorted(base.rglob("*")):
            if not path.is_file():
                continue
            rel_parts = path.relative_to(base).parts
            if any(part in REPO_MAP_SKIP for part in rel_parts):
                continue
            if path.suffix == ".py":
                entries.append((path.relative_to(root_dir).as_posix(), _first_docstring_line(path)))
            elif path.name == "SKILL.md":
                entries.append((f"{folder}/skill:{path.parent.name}", _first_skill_line(path)))
        if entries:
            body.append(f"## {folder}/")
            body.extend(f"- `{rel}` — {desc}" for rel, desc in entries)
            found += len(entries)

    max_body = REPO_MAP_LIMIT - len(header) - 2  # запас на строку «сокращено»
    omitted = max(0, len(body) - max_body)
    lines = header + (body[:max_body] if omitted else body)
    if omitted:
        lines.append(f"… ещё {omitted} строк; лимит {REPO_MAP_LIMIT}.")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    logger.info(f"Карта репозитория обновлена: {target.name}, записей: {found}, строк: {len(lines)}")
    return target


# Логирование в backup/backup.log (размер 500 КБ, 1 резервный файл)
logger = logging.getLogger("auto_backup")
logger.setLevel(logging.INFO)
fmt = logging.Formatter("[%(asctime)s] %(levelname)s: %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
fmt.default_msec_format = None
handler = RotatingFileHandler(backup_root / "backup.log", maxBytes=500 * 1024, backupCount=1)
handler.setFormatter(fmt)
logger.addHandler(handler)

GIT_CMD = shutil.which("git") or (
    r"C:\Program Files\Git\cmd\git.exe" if sys.platform == "win32" else "git"
)
CREATE_NO_WINDOW = 0x08000000
GIT_TIMEOUT_SEC = 90  # сетевые push/fetch не должны вешать бэкап и пуш бесконечно
GIT_LOCK_WAIT_SEC = 10.0    # ждём чужой git до 10 с, потом пропускаем операцию
GIT_LOCK_POLL_SEC = 0.1
GIT_SYNC_LOCK = backup_root / ".git_sync.lock"
GIT_SYNC_LOCK_STALE_SEC = 300  # защита от омертвевшего lock после жёсткого ребута

# ТО витрины: компактный счётчик коммитов без README.md (файл в .gitignore).
# Путь строится от самого файла, а не от cwd Планировщика (System32).
SHOWCASE_COUNTER_PATH = (Path(__file__).resolve().parent.parent
                         / "handoff" / ".showcase_counter.json")
SHOWCASE_THRESHOLD = 15
SHOWCASE_COOLDOWN_DAYS = 7
SHOWCASE_COOLDOWN_SEC = 604800  # 7 дней в секундах — жёсткая блокировка повтора
SHOWCASE_RETRY_HOURS = 1
SHOWCASE_BRIDGE_URL = "http://127.0.0.1:8765/notify"
SHOWCASE_REMINDER = (
    "🛠 КОСМОДРОМ: накопилось 15 обновлений — пора провести плановое «ТО витрины».\n"
    "Скопируй и отправь ИИ-помощнику фразу:\n"
    "Проведи плановое ТО витрины для всех 3 репозиториев по регламенту AGENTS.md"
)


def _wait_index_lock(cwd=ROOT_DIR, timeout: float = GIT_LOCK_WAIT_SEC) -> bool:
    """True, когда ``<repo>/.git/index.lock`` свободен (до 10 с ожидания)."""
    repo = Path(cwd)
    git_dir = repo / ".git"
    if git_dir.is_file():  # worktree/submodule: '.git' — указатель на gitdir
        try:
            pointer = git_dir.read_text(encoding="utf-8").strip()
        except OSError:
            return True
        if pointer.startswith("gitdir:"):
            candidate = Path(pointer.split(":", 1)[1].strip())
            git_dir = candidate if candidate.is_absolute() else (repo / candidate)
    lock = git_dir / "index.lock" if git_dir.is_dir() else None
    if lock is None:
        return True
    deadline = time.monotonic() + max(0.0, float(timeout))
    while True:
        try:
            if not lock.exists():
                return True
        except OSError:
            return True
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return False
        time.sleep(min(GIT_LOCK_POLL_SEC, remaining))


@contextlib.contextmanager
def _git_operation(cwd=ROOT_DIR, timeout: float = GIT_LOCK_WAIT_SEC):
    """Сериализовать push/auto_backup и дождаться освобождения index.lock.

    Возвращает ``False`` через ``yield``, если лок занят дольше 10 секунд:
    вызывающий должен пропустить git-команду, а не падать с fatal-ошибкой.
    """
    acquired = False
    deadline = time.monotonic() + max(0.0, float(timeout))
    try:
        GIT_SYNC_LOCK.parent.mkdir(parents=True, exist_ok=True)
        while True:
            try:
                fd = os.open(GIT_SYNC_LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                with os.fdopen(fd, "w", encoding="utf-8") as handle:
                    handle.write(str(os.getpid()))
                acquired = True
                break
            except FileExistsError:
                try:
                    stale = time.time() - GIT_SYNC_LOCK.stat().st_mtime > GIT_SYNC_LOCK_STALE_SEC
                except OSError:
                    stale = False
                if stale:
                    try:
                        GIT_SYNC_LOCK.unlink()
                    except OSError:
                        pass
                    continue
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    break
                time.sleep(min(GIT_LOCK_POLL_SEC, remaining))
            except OSError:
                break  # общий лок недоступен — не блокируем работу ядра
    except OSError:
        pass
    try:
        if not acquired:
            yield False
        else:
            yield _wait_index_lock(cwd, timeout=max(0.0, deadline - time.monotonic()))
    finally:
        if acquired:
            try:
                GIT_SYNC_LOCK.unlink()
            except OSError:
                pass


def run_git(args, cwd=ROOT_DIR, timeout: int = GIT_TIMEOUT_SEC):
    """Выполняет git-команду без окна терминала; таймаут — провал, не исключение."""
    kwargs = {
        "cwd": str(cwd),
        "capture_output": True,
        "text": True,
        "check": False,
        "timeout": timeout,
    }
    if sys.platform == "win32":
        kwargs["creationflags"] = CREATE_NO_WINDOW
    with _git_operation(Path(cwd), timeout=GIT_LOCK_WAIT_SEC) as ready:
        if not ready:
            logger.error(f"Git занят другой синхронизацией: {' '.join(args)}")
            return 75, "", "git lock: index.lock или параллельная синхронизация"
        try:
            result = subprocess.run([GIT_CMD] + args, **kwargs)
        except subprocess.TimeoutExpired:
            logger.error(f"Git таймаут ({timeout}с): {' '.join(args)}")
            return 124, "", f"таймаут git: {' '.join(args)}"
        except OSError as e:
            logger.error(f"Git недоступен: {e}")
            return 127, "", str(e)
        return result.returncode, result.stdout, result.stderr


def iter_nested_repos(root_dir=ROOT_DIR) -> list[Path]:
    """Все вложенные Git-репозитории projects/* с собственным .git."""
    root_dir = Path(root_dir)
    projects = root_dir / "projects"
    if not projects.is_dir():
        return []
    return sorted(
        (marker.parent for marker in projects.glob("*/.git")
         if marker.is_dir() and not marker.is_symlink()),
        key=lambda path: path.as_posix(),
    )


def _showcase_env(name: str, default=None):
    """Прочитать .env через core.config без жёсткой зависимости от способа импорта."""
    try:
        from core import config
    except ImportError:
        try:
            import config  # type: ignore[no-redef]
        except ImportError:
            return default
    return config.get(name, default)


def _showcase_now(now=None) -> datetime:
    moment = now if isinstance(now, datetime) else datetime.now(timezone.utc)
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


def _showcase_elapsed(value, *, now=None, days=0, hours=0) -> bool:
    """Прошло ли достаточно времени с ISO- metки (битая/отсутствующая = да)."""
    try:
        moment = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return True
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return _showcase_now(now) - moment >= timedelta(days=days, hours=hours)


def _showcase_epoch(value) -> float | None:
    """Метка `last_notified_at` → epoch-секунды; старые ISO-строки тоже читаются."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value) if value > 0 else None
    try:
        moment = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.timestamp()


def _read_showcase_state(path: Path) -> dict:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, TypeError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _write_showcase_state(path: Path, state: dict) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, sort_keys=True), encoding="utf-8")
    os.replace(tmp, path)


def _showcase_repos(root_dir=ROOT_DIR) -> list[tuple[str, Path]]:
    """Корень и все вложенные Git-репозитории с устойчивыми ключами."""
    root = Path(root_dir)
    repos = [("root", root)]
    repos.extend((f"projects/{repo.name}", repo) for repo in iter_nested_repos(root))
    return [(key, repo) for key, repo in repos if (repo / ".git").exists()]


def _showcase_heads(repos, git_runner) -> dict[str, str]:
    heads = {}
    for key, repo in repos:
        rc, out, _ = git_runner(["rev-parse", "HEAD"], cwd=repo)
        if rc == 0 and out.strip():
            heads[key] = out.strip().splitlines()[0]
    return heads


def _showcase_new_commits(repo: Path, since: str | None, git_runner) -> list[str]:
    args = ["rev-list", "--reverse", "HEAD"] + ([f"^{since}"] if since else [])
    rc, out, _ = git_runner(args, cwd=repo)
    if rc != 0:
        return []
    return [line.strip() for line in out.splitlines() if line.strip()]


def _showcase_touches_readme(repo: Path, sha: str, git_runner) -> bool:
    rc, out, _ = git_runner(
        ["diff-tree", "--no-commit-id", "--name-only", "-r", sha], cwd=repo)
    if rc != 0:
        return False
    return any(Path(line.strip()).name.lower() == "readme.md"
               for line in out.splitlines() if line.strip())


def send_showcase_notice(text: str, *, urlopen=None, env_get=None) -> bool:
    """Сначала локальный мост бота, затем Bot API; секреты не логируются."""
    opener = urlopen or urllib.request.urlopen
    read_env = env_get or _showcase_env
    try:
        url = f"{SHOWCASE_BRIDGE_URL}?{urllib.parse.urlencode({'text': text})}"
        with opener(url, timeout=2) as response:
            if 200 <= getattr(response, "status", 200) < 300:
                return True
    except Exception:
        pass
    token, chat_id = read_env("TELEGRAM_BOT_TOKEN"), read_env("OWNER_CHAT_ID")
    if not token or not chat_id:
        return False
    try:
        payload = json.dumps({"chat_id": str(chat_id), "text": text,
                              "disable_web_page_preview": True}).encode("utf-8")
        request = urllib.request.Request(
            f"https://api.telegram.org/bot{token}/sendMessage", data=payload,
            headers={"Content-Type": "application/json"})
        with opener(request, timeout=5) as response:
            return 200 <= getattr(response, "status", 200) < 300
    except Exception:
        return False


def _showcase_is_guest_preview_active(user_id: int | None) -> bool:
    """Проверить, активен ли гостевой просмотр у владельца (по ui_state.json продукта)."""
    if user_id is None:
        return False
    projects_root = Path(ROOT_DIR) / "projects"
    if not projects_root.is_dir():
        return False
    candidates = []
    for product in sorted(projects_root.iterdir()):
        if not product.is_dir():
            continue
        candidates.append(product / "notes" / "users" / str(user_id) / "ui_state.json")
        candidates.append(product / "notes" / "ui_state.json")
    for path in candidates:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(data, dict) and data.get("guest_preview") is True:
            return True
    return False


def _showcase_get_owner_id() -> int | None:
    """Получить ID владельца из .env через общую функцию env-чтения."""
    return _showcase_env("OWNER_CHAT_ID")


def update_showcase_counter(root_dir=ROOT_DIR, *, path=SHOWCASE_COUNTER_PATH,
                            git_runner=None, notifier=None, now=None) -> dict:
    """Считать новые коммиты; README сбрасывает счёт, 15+ и 7 дней — напоминание.

    Сканируются только коммиты после сохранённых HEAD всех трёх репозиториев,
    поэтому учитываются и коммиты, сделанные вручную между пушами. Первый вызов
    просто запоминает текущие HEAD. Ошибки Git/сети не роняют пуш и бэкап.

    anti-spam: проверяет guest_preview по unified owner_id из .env — при
    активном guest_preview уведомление откладывается. Использует единое
    last_notified_at состояние, чтобы push.py для root + nested repos
    никогда не отправлял дубли.
    """
    owner_user_id = _showcase_get_owner_id()
    runner = git_runner or run_git
    repos = _showcase_repos(root_dir)
    state = _read_showcase_state(path)
    try:
        heads = _showcase_heads(repos, runner)
    except Exception:
        heads = {}  # Git недоступен — сохраняем счёт без обновления HEAD
    count = state.get("count")
    if not isinstance(count, int) or isinstance(count, bool) or count < 0:
        state = {"version": 1, "count": 0, "last_notified_at": None,
                 "last_attempt_at": None, "heads": heads, "just_notified": False}
        _write_showcase_state(path, state)
        return state

    stored = state.get("heads") if isinstance(state.get("heads"), dict) else {}
    for key, repo in repos:
        if key not in heads:
            continue  # репозиторий пропал — не считаем всю историю заново
        since = stored.get(key)
        if not since:
            # Первый запуск для этого репозитория: только запоминаем HEAD,
            # старую историю не считаем (иначе спам уведомлений на старте).
            continue
        for sha in _showcase_new_commits(repo, since, runner):
            if _showcase_touches_readme(repo, sha, runner):
                count = 0
            else:
                count += 1

    state.update({"version": 1, "count": count, "heads": heads, "just_notified": False})

    # anti-spam: guest_preview у владельца откладывает уведомление.
    guest_preview_blocked = _showcase_is_guest_preview_active(owner_user_id)
    now_epoch = time.time() if now is None else _showcase_now(now).timestamp()
    last_notified = _showcase_epoch(state.get("last_notified_at"))
    # Жёсткая блокировка: повтор не раньше чем через 7 дней (604800 с).
    cooldown = (last_notified is None
                or (now_epoch - last_notified) >= SHOWCASE_COOLDOWN_SEC)
    if guest_preview_blocked:
        cooldown = False
    retry = _showcase_elapsed(state.get("last_attempt_at"), now=now,
                              hours=SHOWCASE_RETRY_HOURS)
    ready = count >= SHOWCASE_THRESHOLD
    if ready and cooldown and retry:
        # Метку пишем атомарно (tmp + os.replace) ДО отправки: даже сбой сети
        # или падение процесса не приведут к повторному спаму в течение 7 дней.
        state["last_notified_at"] = now_epoch
        state["last_attempt_at"] = _showcase_now(now).isoformat()
        _write_showcase_state(path, state)
        delivered = (notifier(SHOWCASE_REMINDER) if notifier
                     else send_showcase_notice(SHOWCASE_REMINDER))
        if delivered:
            state.update({"count": 0, "just_notified": True})
    _write_showcase_state(path, state)
    return state


def sync_repo(repo: Path, message: str) -> bool:
    """В репозитории: add -A → commit (если есть изменения) → push -u origin HEAD."""
    repo = Path(repo)
    label = repo.name
    try:
        rc, out, err = run_git(["status", "--porcelain"], cwd=repo)
        if rc != 0:
            logger.error(f"[{label}] Git status: {err.strip() or out.strip()}")
            return False
        run_git(["add", "-A"], cwd=repo)

        rc, _, _ = run_git(["diff", "--cached", "--quiet"], cwd=repo)
        if rc == 0:
            logger.info(f"[{label}] изменений нет, коммит пропущен")
        else:
            rc, out, err = run_git(["commit", "-m", message], cwd=repo)
            if rc != 0:
                logger.error(f"[{label}] Git commit: {err.strip() or out.strip()}")
                return False
            logger.info(f"[{label}] коммит создан: {message}")

        rc, remotes, _ = run_git(["remote"], cwd=repo)
        if rc != 0 or "origin" not in remotes.split():
            logger.warning(f"[{label}] origin не задан — push пропущен")
            return True
        rc, out, err = run_git(["push", "-u", "origin", "HEAD"], cwd=repo)
        if rc != 0:
            logger.error(f"[{label}] Git push: {err.strip() or out.strip()}")
            return False
        logger.info(f"[{label}] изменения отправлены в origin")
        return True
    except Exception as e:
        logger.error(f"[{label}] ошибка синхронизации: {e}")
        return False


def sync_nested_repos(message: str | None = None,
                      root_dir: Path = ROOT_DIR) -> list[tuple[str, bool]]:
    """Синхронизировать каждый репозиторий projects/*; вернуть статусы."""
    commit_msg = message or ("Auto-backup: " + datetime.now().strftime("%Y-%m-%d %H:%M"))
    results = []
    for repo in iter_nested_repos(root_dir):
        results.append((repo.name, sync_repo(repo, commit_msg)))
    return results


def cleanup_old_backups():
    """Оставляет последние 20 копий; старые удаляет с логированием."""
    entries = sorted(
        (d for d in backup_root.iterdir() if d.is_dir() and d.name.startswith("backup_")),
        key=lambda d: d.name,
    )
    for old in entries[:-20]:
        shutil.rmtree(old, ignore_errors=True)
        logger.info(f"Удаление старого бэкапа: {old.name}")


def git_sync():
    """Синхронизировать корень и каждый вложенный репозиторий products/*."""
    commit_msg = "Auto-backup: " + datetime.now().strftime("%Y-%m-%d %H:%M")
    try:
        rc, out, err = run_git(["status", "--porcelain"])
        if rc != 0:
            logger.error(f"Git sync: ошибка проверки статуса git ({err.strip() or out.strip()})")
        elif not out.strip():
            logger.info("Git sync: нет изменений для коммита")
        else:
            rc, out, err = run_git(["add", "-A"])
            if rc != 0:
                logger.error(f"Git sync: ошибка git add ({err.strip() or out.strip()})")
            else:
                logger.info("Git sync: файлы добавлены в git.")
                rc, out, err = run_git(["commit", "-m", commit_msg])
                if rc != 0:
                    logger.error(f"Git sync: ошибка git commit ({err.strip() or out.strip()})")
                else:
                    logger.info(f"Git sync: коммит создан: {commit_msg}")
                    rc, out, err = run_git(["push"])
                    if rc != 0:
                        logger.error(f"Git sync: ошибка git push ({err.strip() or out.strip()})")
                    else:
                        logger.info("Git sync: изменения успешно отправлены на GitHub.")
        state = update_showcase_counter()
        if state.get("just_notified"):
            logger.info("ТО витрины: напоминание владельцу отправлено")
    except Exception as e:
        logger.error(f"Git sync: ошибка: {e}")


def cleanup_stale_project_users():
    """??????? ?????? ?????????? ????? ????????????? ???????? ????? ???????."""""
    projects_root = ROOT_DIR / "projects"
    if not projects_root.is_dir():
        return
    for product in sorted(projects_root.iterdir()):
        if not product.is_dir():
            continue
        if str(product) not in sys.path:
            sys.path.insert(0, str(product))
        try:
            from src import config as pconfig, notes as pnotes  # type: ignore
            users_dir = getattr(pconfig, "USERS_DIR", None)
            cleanup = getattr(pnotes, "cleanup_stale_users", None)
            if users_dir and callable(cleanup):
                removed = cleanup(users_dir)
                if removed:
                    logger.info(f"??????????? ????????????? ({product.name}): ??????? ?????: {len(removed)}")
        except Exception:
            # ?????? ????? ?? ????? notes/config ? ??? ????????? ??? ?????????????? ????
            continue


# Backward-compatible alias
cleanup_stale_tg_users = cleanup_stale_project_users


def check_core_updates():
    """Тихая проверка/применение обновлений ядра раз в сутки (auto/notify)."""
    try:
        from core import update
        result = update.scheduled_check(ROOT_DIR)
        if result.get("skipped"):
            return
        state = result.get("last_result")
        if state == "applied":
            logger.info(f"Обновление ядра: применено ({result.get('detail', '')})")
        elif state in ("rolled_back", "failed"):
            logger.error(f"Обновление ядра: откат ({result.get('detail', '')})")
        elif result.get("available"):
            logger.info(f"Обновление ядра: доступно ({result.get('detail', '')})")
    except Exception as e:
        logger.error(f"Проверка обновлений ядра: ошибка: {e}")


def main():
    try:
        cleanup_stale_tg_users()
        check_core_updates()

        # Карта обновляется до расчёта хэша: её изменение попадёт в бэкап и Git
        try:
            generate_repo_map()
        except Exception as e:
            logger.error(f"Карта репозитория: ошибка генерации: {e}")

        # Вложенные репозитории проверяются при каждом запуске, даже без бэкапа ядра.
        for name, ok in sync_nested_repos():
            if ok:
                logger.info(f"Мульти-репо: {name} проверен")
            else:
                logger.error(f"Мульти-репо: {name} не синхронизирован")
        try:
            update_showcase_counter()
        except Exception as e:
            logger.error(f"ТО витрины: ошибка счётчика: {e}")

        current_hash = get_project_hash(ROOT_DIR, EXCLUDE_DIRS)
        last_hash_file = backup_root / ".last_hash"
        saved_hash = last_hash_file.read_text(encoding="utf-8").strip() if last_hash_file.exists() else None

        if saved_hash == current_hash:
            logger.info("Пропуск бэкапа: изменений нет.")
            return

        # Хэш изменился (или .last_hash ещё не был) — создаём бэкап
        dest = backup_root / ("backup_" + datetime.now().strftime("%Y-%m-%d_%H-%M"))
        dest.mkdir(parents=True, exist_ok=True)
        copied = 0
        for src in sorted(iter_project_files()):
            dst = dest / src.relative_to(ROOT_DIR)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            copied += 1
        logger.info(f"Создание бэкапа: {dest.name}, файлов: {copied}.")

        # Сохраняем новый хэш и выполняем ротацию
        last_hash_file.write_text(current_hash, encoding="utf-8")
        cleanup_old_backups()

        # Git Auto-Sync: отправляем изменения в приватный репозиторий на GitHub
        git_sync()
    except Exception as e:
        logger.error(f"Ошибка: {e}")
        sys.exit(1)


if __name__ == "__main__":
    if "--repo-map" in sys.argv[1:]:
        generate_repo_map()
    elif "--help" in sys.argv[1:]:
        print("Использование: python core/auto_backup.py [--repo-map|--help]")
    else:
        main()
