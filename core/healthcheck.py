"""Лёгкая самодиагностика экосистемы КОСМОДРОМА: env, ffmpeg, диск, Git, порт, ядро.

Контракт: main(argv=None) -> int (0 — всё [OK], 1 — есть [WARN]);
checks(root=ROOT) -> list[(status, name, detail)]; format_report(items) -> str.
Проверяет только наличие .env и имён ключей — значения секретов не читаются
и не выводятся. Статус обновлений берётся из кэша backup/update_status.json
без обращения к сети. Порт 127.0.0.1:8765 проверяется только на Windows.
"""

import shutil
import socket
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import config, update  # noqa: E402  (после правки sys.path)

MIN_FREE_BYTES = 1024 ** 3
REQUIRED_ENV_KEYS = ("TELEGRAM_BOT_TOKEN", "OPENAI_API_KEY", "OWNER_CHAT_ID")
OWNER_KEY_FALLBACKS = (
    "OWNER_CHAT_ID", "TG_CONTROL_OWNER_CHAT_ID", "CHAT_ID", "TG_CHAT_ID",
    "TELEGRAM_ADMIN_ID", "TG_ADMIN_ID",
)
HOST = "127.0.0.1"
PORT = 8765
CREATE_NO_WINDOW = 0x08000000


def check_env_file(root=ROOT) -> tuple[str, str, str]:
    """Наличие .env в корне проекта."""
    if (Path(root) / ".env").is_file():
        return ("OK", ".env", "найден")
    return ("WARN", ".env", "отсутствует")


def check_env_keys() -> tuple[str, str, str]:
    """Наличие ключевых переменных; значения никогда не печатаются."""
    missing = []
    for key in REQUIRED_ENV_KEYS:
        # Владелец может быть задан через любой из совместимых ключей config.py.
        candidates = OWNER_KEY_FALLBACKS if key == "OWNER_CHAT_ID" else (key,)
        if not any(config.get(name) for name in candidates):
            missing.append(key)
    if missing:
        return ("WARN", "env", "нет ключей: " + ", ".join(missing))
    return ("OK", "env", "ключи заданы")


def check_ffmpeg() -> tuple[str, str, str]:
    """Доступность ffmpeg в PATH."""
    if shutil.which("ffmpeg"):
        return ("OK", "ffmpeg", "доступен")
    return ("WARN", "ffmpeg", "не найден в PATH")


def check_disk(root=ROOT) -> tuple[str, str, str]:
    """Свободное место на диске проекта: строго больше 1 ГБ."""
    try:
        free = shutil.disk_usage(str(root)).free
    except OSError as e:
        return ("WARN", "disk", f"ошибка проверки: {e}")
    if free <= MIN_FREE_BYTES:
        return ("WARN", "disk", f"мало места: {free / 2**30:.1f} ГБ")
    return ("OK", "disk", f"свободно {free / 2**30:.1f} ГБ")


def check_git(root=ROOT) -> tuple[str, str, str]:
    """Чистота рабочего дерева через git status --porcelain."""
    kwargs = {"cwd": str(root), "capture_output": True, "text": True}
    if sys.platform == "win32":
        kwargs["creationflags"] = CREATE_NO_WINDOW
    try:
        proc = subprocess.run(["git", "status", "--porcelain"], **kwargs)
    except (OSError, subprocess.SubprocessError) as e:
        return ("WARN", "git", f"ошибка проверки: {e}")
    if proc.returncode:
        return ("WARN", "git", "git status завершился с ошибкой")
    changes = [line for line in (proc.stdout or "").splitlines() if line.strip()]
    if changes:
        return ("WARN", "git", f"{len(changes)} незафиксированных изменений")
    return ("OK", "git", "чисто")


def check_port() -> tuple[str, str, str]:
    """Активность моста бота; проверка имеет смысл только на Windows."""
    if sys.platform != "win32":
        return ("OK", "port", "проверка только на Windows")
    try:
        with socket.create_connection((HOST, PORT), timeout=0.3):
            pass
    except OSError:
        return ("WARN", "port", f"{PORT} не отвечает")
    return ("OK", "port", f"{PORT} слушается")


def check_update(root=ROOT) -> tuple[str, str, str]:
    """Статус версии ядра из локального кэша; сеть не используется."""
    status = update.read_status(root)
    mode = status.get("mode") or update.resolve_mode()
    if status.get("last_result") in ("rolled_back", "failed"):
        return ("WARN", "update", f"{mode}: последнее обновление откачено")
    if status.get("available"):
        return ("WARN", "update", f"{mode}: доступно обновление ядра")
    if status.get("checked_at"):
        return ("OK", "update", f"{mode}: актуально ({str(status.get('local_revision', '—'))[:12]})")
    return ("OK", "update", f"{mode}: проверка не выполнялась")


def checks(root=ROOT) -> list[tuple[str, str, str]]:
    """Все проверки в фиксированном компактном порядке."""
    return [
        check_env_file(root),
        check_env_keys(),
        check_ffmpeg(),
        check_disk(root),
        check_git(root),
        check_port(),
        check_update(root),
    ]


def format_report(items: list[tuple[str, str, str]]) -> str:
    """Собрать компактный отчёт со статусом [OK]/[WARN] на каждую строку."""
    lines = [f"[{status}] {name}: {detail}" for status, name, detail in items]
    result = "OK" if all(status == "OK" for status, _, _ in items) else "WARN"
    lines.append(f"Итог: {result}")
    return "\n".join(lines)


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if "--help" in args:
        print("Использование: python core/healthcheck.py")
        return 0
    report = checks(ROOT)
    print(format_report(report))
    return 0 if all(status == "OK" for status, _, _ in report) else 1


if __name__ == "__main__":
    sys.exit(main())
