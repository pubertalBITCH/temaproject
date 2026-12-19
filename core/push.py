"""Кроссплатформенный пуш ВЕКТОРА: тесты → бейджи → карта → индекс → commit → push.

Контракт: main(argv=None) -> int; работает на Windows, Linux и macOS.
Вход: сообщение коммита аргументами (по умолчанию «Quick update»).
Эффекты: считает зелёные тесты, обновляет бейджи Tests в README, карту,
AST-индекс `handoff/SYMBOLS.md`, счётчик ТО витрины и пушит корень и projects/*/.git.
Git-команды идут под общей блокировкой с auto_backup (ожидание index.lock до 10 с).
Маркер бейджа отсутствует — файл не трогается.
"""
import hashlib
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from auto_backup import _git_operation

ROOT = Path(__file__).resolve().parent.parent
CORE_DIR = Path(__file__).resolve().parent
CREATE_NO_WINDOW = 0x08000000
GIT_TIMEOUT_SEC = 120  # сетевой таймаут, чтобы push не висел бесконечно

# Один и тот же маркер работает и в тексте, и в URL щита (Tests%3A%20132%20Passing).
TEST_BADGE = re.compile(
    r"(Tests(?:%3A|:)(?:%20|\s)*)(\d+)((?:%20|\s)Passing)", re.IGNORECASE)
MODULE_BADGE = re.compile(
    r"(MODULES(?:%3A|:)(?:%20|\s)*)(\d+)", re.IGNORECASE)
SYMBOL_BADGE = re.compile(
    r"(SYMBOLS(?:%3A|:)(?:%20|\s)*)(\d+)", re.IGNORECASE)
REPO_ABOUT_TAG = re.compile(
    r"<!--\s*repo-about:\s*(.*?)\s*\|\s*topics:\s*(.*?)\s*-->", re.IGNORECASE)
TEST_LINE = re.compile(r"^\[(OK|FAIL)\]\s+([^:]+):\s+Ran\s+(\d+)\s+tests", re.MULTILINE)
def _badge_targets() -> dict[Path, str | None]:
    """README-???? ??? ???????: ?????? = ?????, ??????? = ?? ????? ??????."""""
    targets: dict[Path, str | None] = {ROOT / "README.md": None}
    projects_dir = ROOT / "projects"
    if projects_dir.is_dir():
        for child in sorted(projects_dir.iterdir()):
            readme = child / "README.md"
            if child.is_dir() and readme.is_file():
                targets[readme] = child.name
    return targets


BADGE_TARGETS = _badge_targets()
HOT_CACHE_REL = "handoff/PROJECT_CONTEXT.md"
RED_CACHE_HINT = (
    "💡 Совет: Прошёл крупный --red пуш. Проверь, не пора ли обновить "
    "строчку статуса в горячем кэше (PROJECT_CONTEXT.md)."
)


def run(cmd: list[str], *, check: bool = True,
        timeout: int = GIT_TIMEOUT_SEC) -> subprocess.CompletedProcess:
    """Выполнить команду без шелла; на Windows — без мигающей консоли."""
    kwargs = {"cwd": ROOT, "timeout": timeout}
    if sys.platform == "win32":
        kwargs["creationflags"] = CREATE_NO_WINDOW
    guard = None
    if cmd and Path(str(cmd[0])).name.lower() in {"git", "git.exe"}:
        # Общая блокировка с auto_backup: ручной пуш и фоновый бэкап не
        # борются за .git/index.lock (ожидание до 10 секунд).
        guard = _git_operation(ROOT)
    try:
        if guard is None:
            result = subprocess.run(cmd, capture_output=True, text=True, **kwargs)
        else:
            with guard as ready:
                if not ready:
                    raise RuntimeError(
                        "Git занят другой синхронизацией (index.lock) — повторите позже")
                result = subprocess.run(cmd, capture_output=True, text=True, **kwargs)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"{cmd[0]} завершилось по таймауту ({timeout}с)") from exc
    if result.stdout:
        print(result.stdout, end="")
    if check and result.returncode:
        detail = (result.stderr or result.stdout).strip()
        raise RuntimeError(f"{' '.join(cmd)} завершилось с кодом {result.returncode}: {detail}")
    if result.stderr:
        print(result.stderr, end="")
    return result


def _get_git_diff_stats() -> tuple[int, int]:
    """Получить количество изменённых файлов и суммарное число изменённых строк (cached + unstaged)."""
    # Собери измененные файлы (diff cached + diff working tree)
    files_set = set()
    total_lines = 0
    for args in (["diff", "--name-only", "HEAD"], ["diff", "--name-only"], ["diff", "--cached", "--name-only"]):
        out = run(["git"] + args, check=False).stdout or ""
        for line in out.splitlines():
            if line.strip():
                files_set.add(line.strip())
    
    # Считаем суммарные строки измененных файлов через git diff --numstat
    for args in (["diff", "--numstat", "HEAD"], ["diff", "--numstat"], ["diff", "--cached", "--numstat"]):
        out = run(["git"] + args, check=False).stdout or ""
        for line in out.splitlines():
            parts = line.split(maxsplit=2)
            if len(parts) >= 2:
                added = parts[0] if parts[0] != "-" else "0"
                deleted = parts[1] if parts[1] != "-" else "0"
                try:
                    total_lines += int(added) + int(deleted)
                except ValueError:
                    pass
    return len(files_set), total_lines
def collect_test_counts() -> dict[str, int]:
    """Прогнать run_tests.py и вернуть число зелёных тестов по наборам."""
    kwargs = {"cwd": ROOT, "capture_output": True, "text": True, "timeout": 300}
    if sys.platform == "win32":
        kwargs["creationflags"] = CREATE_NO_WINDOW
    try:
        result = subprocess.run(
            [sys.executable, str(CORE_DIR / "run_tests.py")], **kwargs)
    except (OSError, subprocess.SubprocessError) as e:
        print(f"[WARN] Не удалось посчитать тесты: {e}", file=sys.stderr)
        return {}
    counts = {suite.strip(): int(count)
              for status, suite, count in TEST_LINE.findall(result.stdout or "")
              if status == "OK"}
    total = sum(counts.values())
    print(f"[TESTS] Зелёных тестов: {total}" +
          ("" if result.returncode == 0 else " (есть падения — пуш продолжается)"))
    return counts


def update_test_badges(counts: dict[str, int]) -> list[str]:
    """Обновить маркеры Tests: N Passing во всех найденных витринах."""
    total = sum(counts.values())
    changed = []
    for path, suite in BADGE_TARGETS.items():
        count = total if suite is None else counts.get(suite, 0)
        if count <= 0 or not path.is_file():
            continue
        # newline='' сохраняет исходные CRLF/LF витрины без шума в Git.
        with path.open("r", encoding="utf-8", newline="") as source:
            original = source.read()
        updated, hits = TEST_BADGE.subn(
            lambda m: f"{m.group(1)}{count}{m.group(3)}", original)
        if hits and updated != original:
            with path.open("w", encoding="utf-8", newline="") as target:
                target.write(updated)
            changed.append(f"{path.relative_to(ROOT).as_posix()}: {count}")
    if changed:
        print("Бейджи тестов обновлены: " + ", ".join(changed))
    return changed


def collect_symbol_counts(symbols_path: Path | None = None) -> dict[str, int]:
    """Посчитать модули и публичные символы из handoff/SYMBOLS.md."""
    path = Path(symbols_path) if symbols_path else ROOT / "handoff" / "SYMBOLS.md"
    if not path.is_file():
        return {}
    text = path.read_text(encoding="utf-8")
    modules = 0
    symbols = 0
    for line in text.splitlines():
        if not line.startswith("- "):
            continue
        modules += 1
        for segment in line[2:].split(";")[1:]:
            segment = segment.strip()
            if re.match(r"^([A-Za-z_]\w*)\((.*)\)$", segment):
                symbols += 1
    return {"modules": modules, "symbols": symbols}


def update_symbol_badges(symbols_path: Path | None = None) -> list[str]:
    """Обновить живые бейджи MODULES/SYMBOLS в корневом README.md."""
    counts = collect_symbol_counts(symbols_path)
    modules, symbols = counts.get("modules", 0), counts.get("symbols", 0)
    if modules <= 0 or symbols <= 0:
        return []
    readme = ROOT / "README.md"
    if not readme.is_file():
        return []
    with readme.open("r", encoding="utf-8", newline="") as source:
        original = source.read()
    updated, hits_m = MODULE_BADGE.subn(lambda m: f"{m.group(1)}{modules}", original)
    updated, hits_s = SYMBOL_BADGE.subn(lambda m: f"{m.group(1)}{symbols}", updated)
    if (hits_m or hits_s) and updated != original:
        with readme.open("w", encoding="utf-8", newline="") as target:
            target.write(updated)
        print(f"Бейджи символов обновлены: MODULES {modules}, SYMBOLS {symbols}")
        return [f"README.md: MODULES {modules}, SYMBOLS {symbols}"]
    return []


def parse_repo_about(readme_path: Path) -> dict[str, str | list[str]] | None:
    """Извлечь описание и topics из <!-- repo-about: ... | topics: ... -->."""
    path = Path(readme_path)
    if not path.is_file():
        return None
    with path.open("r", encoding="utf-8") as source:
        head = "".join(source.readline() for _ in range(5))
    match = REPO_ABOUT_TAG.search(head)
    if not match:
        return None
    description = " ".join(match.group(1).split()).strip()
    topics = [item.strip().lower() for item in match.group(2).split(",") if item.strip()]
    if not description:
        return None
    return {"description": description, "topics": topics}


def sync_repo_about(repo_dir: Path) -> bool:
    """Синхронизировать GitHub About/Topics по мета-тегу README.md."""
    repo = Path(repo_dir)
    readme = repo / "README.md"
    meta = parse_repo_about(readme)
    if not meta:
        return False
    tag_line = REPO_ABOUT_TAG.search(readme.read_text(encoding="utf-8"))
    tag = tag_line.group(0) if tag_line else ""
    digest = hashlib.sha256(tag.encode("utf-8")).hexdigest()
    cache = repo / ".git" / ".about_hash"
    try:
        if cache.is_file() and cache.read_text(encoding="utf-8").strip() == digest:
            return False
    except OSError:
        pass
    cmd = ["gh", "repo", "edit", "--description", str(meta["description"])]
    for topic in meta["topics"]:
        cmd.extend(["--add-topic", topic])
    try:
        kwargs = {"cwd": str(repo), "capture_output": True, "text": True, "timeout": 15}
        if sys.platform == "win32":
            kwargs["creationflags"] = CREATE_NO_WINDOW
        result = subprocess.run(cmd, **kwargs)
    except (OSError, subprocess.SubprocessError) as exc:
        print(f"[WARN] repo-about {repo.name}: {exc}", file=sys.stderr)
        return False
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        print(f"[WARN] repo-about {repo.name}: {detail}", file=sys.stderr)
        return False
    try:
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(digest, encoding="utf-8")
    except OSError:
        pass
    print(f"[OK] repo-about {repo.name}: description/topics synced")
    return True


def sync_all_repo_about() -> list[str]:
    """Синхронизировать About/Topics для корня и вложенных projects/*."""
    repos = [ROOT]
    projects = ROOT / "projects"
    if projects.is_dir():
        repos.extend(sorted(p for p in projects.iterdir() if (p / ".git").exists()))
    synced = []
    for repo in repos:
        if sync_repo_about(repo):
            synced.append(repo.name)
    return synced


def _last_commit_files() -> set[str]:
    """Файлы последнего коммита HEAD — нужен только совет про горячий кэш."""
    kwargs = {"cwd": ROOT, "capture_output": True, "text": True, "timeout": 15}
    if sys.platform == "win32":
        kwargs["creationflags"] = CREATE_NO_WINDOW
    try:
        result = subprocess.run(
            ["git", "show", "--pretty=format:", "--name-only", "HEAD"], **kwargs)
    except (OSError, subprocess.SubprocessError):
        return set()
    if result.returncode:
        return set()
    return {line.strip() for line in (result.stdout or "").splitlines() if line.strip()}


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    deploy_flag = "--deploy" in args
    if deploy_flag:
        args.remove("--deploy")

    green_flag = "--green" in args
    if green_flag:
        args.remove("--green")

    red_flag = "--red" in args
    if red_flag:
        args.remove("--red")

    # Турникет 80/20: определение калибра и лимитов (≤3 файлов и ≤120 строк)
    files_count, lines_count = _get_git_diff_stats()
    is_green_payload = files_count <= 3 and lines_count <= 120

    if green_flag and not is_green_payload:
        print(f"[TURNSTILE FAIL] Превышен лимит 🟢 Зелёного режима (80/20): {files_count} файлов (макс 3), {lines_count} строк (макс 120).", file=sys.stderr)
        print("Запустите с флагом --red для полного прогона тестов и обновления индексов.", file=sys.stderr)
        return 1

    # Решаем, пропускать ли тяжелые тесты и карты
    # Если явно указан --green (и лимиты соблюдены) ИЛИ при авто-определении калибра (green без явного red)
    force_red = red_flag or not (green_flag or is_green_payload)

    message = " ".join(args).strip() or "Quick update"

    sys.path.insert(0, str(CORE_DIR))
    from auto_backup import (  # локальный импорт: только при пуше
        generate_repo_map, sync_nested_repos, update_showcase_counter)
    from repo_index import generate_symbols  # индекс символов обновляется только при пуше

    if force_red:
        print("[TURNSTILE 🔴 RED CORRIDOR] Запуск полного прогона тестов, карты и AST-индекса...")
        update_test_badges(collect_test_counts())
        target = generate_repo_map(ROOT)
        print(f"Карта обновлена: {target.relative_to(ROOT).as_posix()}")
        symbols = generate_symbols(ROOT)
        print(f"Индекс символов обновлён: {symbols.relative_to(ROOT).as_posix()}")
        update_symbol_badges(symbols)
        sync_all_repo_about()
    else:
        print(f"[TURNSTILE 🟢 GREEN CORRIDOR] Быстрый пуш без тяжелой пересборки ({files_count} файлов, {lines_count} строк)...")

    run(["git", "add", "-A"])
    committed = False
    if run(["git", "diff", "--cached", "--quiet"], check=False).returncode == 0:
        print("Изменений нет — коммит пропущен.")
    else:
        run(["git", "commit", "-m", message])
        committed = True
    try:
        run(["git", "push"])
        print("Готово: корневой репозиторий отправлен в origin.")
    except RuntimeError as exc:
        # Таймаут/сетевой сбой корня не должен блокировать вложенные репозитории.
        print(f"[FAIL] корневой push: {exc}", file=sys.stderr)
        failures = ["root"]
    else:
        failures = []
    for name, ok in sync_nested_repos(message, root_dir=ROOT):
        print(f"{'[OK]' if ok else '[FAIL]'} {name}: вложенный репозиторий проверен")
        if not ok:
            failures.append(name)
    try:
        state = update_showcase_counter(ROOT)
        if state.get("just_notified"):
            print("ТО витрины: напоминание владельцу отправлено в Telegram.")
    except Exception as exc:  # счётчик не должен ронять успешный пуш
        print(f"[WARN] ТО витрины: счётчик коммитов недоступен: {exc}", file=sys.stderr)
    # Автозапись шага в кольцевой журнал сессии (FIFO 10) — после успешного пуша.
    try:
        try:
            from session_log import log_push_event
        except ImportError:
            from core.session_log import log_push_event
        status = "pushed"
        if not committed:
            status = "pushed (no new commit)"
        log_push_event(root=ROOT, message=message, status=status)
    except Exception as exc:
        print(f"[WARN] session log: {exc}", file=sys.stderr)

    if failures:
        print(f"Внимание: не синхронизированы: {', '.join(failures)}", file=sys.stderr)
        return 1

    if force_red and committed and HOT_CACHE_REL not in _last_commit_files():
        print(RED_CACHE_HINT)

    if deploy_flag:
        print("\n--- Запуск деплоя (--deploy) ---")
        try:
            import deploy
        except ImportError:
            from core import deploy
        success = deploy.deploy()
        if not success:
            print("[FAIL] Деплой завершился с ошибкой.", file=sys.stderr)
            return 1

    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (RuntimeError, OSError) as exc:
        print(f"Пуш не удался: {exc}", file=sys.stderr)
        sys.exit(1)

import subprocess, sys
subprocess.run([sys.executable, 'core/sync_directives.py'], check=False)
