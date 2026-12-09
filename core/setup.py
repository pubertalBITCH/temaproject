"""Первичная настройка КОСМОДРОМА: .env из .env.example и режим обновлений.

Контракт: main(argv=None, root=ROOT) -> int; setup(mode, root=ROOT) -> dict.
Поддерживает `python core/setup.py --mode auto|notify|manual`. При отсутствии
.env создаёт его из .env.example; существующие значения (в том числе секреты)
не перезаписываются — меняются только COSMODROM_UPDATE_MODE и, при первом
запуске, анонимный COSMODROM_INSTALL_ID (UUID4). Повторный запуск не меняет
.env без необходимости и пишет в телеметрию heartbeat вместо install.
"""

import argparse
import os
import sys
import tempfile
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import telemetry  # noqa: E402  (после правки sys.path)

MODES = ("auto", "notify", "manual")
MODE_KEY = "COSMODROM_UPDATE_MODE"
INSTALL_ID_KEY = "COSMODROM_INSTALL_ID"


def normalize_mode(value) -> str:
    """Вернуть валидный режим или поднять ValueError."""
    mode = str(value or "").strip().lower()
    if mode not in MODES:
        raise ValueError(f"ожидалось одно из {', '.join(MODES)}")
    return mode


def _find_env_value(content: str, key: str) -> str:
    """Вернуть значение ключа из текста .env, не выводя его наружу."""
    prefix = f"{key}="
    for line in content.splitlines():
        stripped = line.strip()
        if stripped.startswith(prefix):
            return stripped[len(prefix):].strip().strip("\"'")
    return ""


def _is_key_line(line: str, key: str) -> bool:
    """Узнать строку ключа, включая закомментированные варианты."""
    body = line.strip().lstrip("#").strip()
    return body == key or body.startswith(f"{key}=")


def _set_env_value(content: str, key: str, value: str) -> str:
    """Заменить ключ и убрать его дубли, остальные строки сохранить."""
    lines = content.splitlines()
    updated = False
    result = []
    for line in lines:
        if _is_key_line(line, key):
            if not updated:
                result.append(f"{key}={value}")
                updated = True
            continue  # повторы ключа больше не пишем в .env
        result.append(line)
    if not updated:
        result.append(f"{key}={value}")

    newline = "\r\n" if "\r" in content else "\n"
    result = newline.join(result)
    if content.endswith(("\n", "\r")):
        result += newline
    return result


def _set_mode(content: str, mode: str) -> str:
    """Заменить/добавить только COSMODROM_UPDATE_MODE."""
    return _set_env_value(content, MODE_KEY, mode)


def _write_env(path: Path, content: str) -> None:
    """Атомарно записать .env, не выводя его содержимое."""
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, tmp_name = tempfile.mkstemp(prefix=".env.", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    finally:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)


def setup(mode, root=ROOT) -> dict:
    """Создать .env при первом запуске и записать выбранный режим."""
    selected = normalize_mode(mode)
    root = Path(root)
    env_path = root / ".env"
    example = root / ".env.example"
    created = not env_path.exists()

    if created:
        if not example.is_file():
            raise FileNotFoundError(".env.example не найден — нечего копировать")
        content = example.read_text(encoding="utf-8")
    else:
        content = env_path.read_text(encoding="utf-8")

    original = content
    content = _set_mode(content, selected)
    install_id = _find_env_value(content, INSTALL_ID_KEY)
    if not install_id:
        install_id = str(uuid.uuid4())
        content = _set_env_value(content, INSTALL_ID_KEY, install_id)
    changed = content != original
    if changed:
        _write_env(env_path, content)

    # install — только при первом запуске/первой телеметрии; повтор — heartbeat.
    try:
        known = install_id in telemetry._load(root).get("installs", {})
        event = "heartbeat" if known else "install"
        telemetry.record(event, root=root, install_id=install_id, mode=selected)
    except Exception:
        pass  # телеметрия никогда не блокирует настройку
    return {"created": created, "mode": selected,
            "install_id": install_id, "path": env_path}


def main(argv=None, root=ROOT) -> int:
    """Точка входа: python core/setup.py --mode auto|notify|manual."""
    parser = argparse.ArgumentParser(description="Настройка режима обновлений ядра КОСМОДРОМА")
    parser.add_argument("--mode", choices=MODES, help="режим обновлений ядра")
    args = parser.parse_args(list(sys.argv[1:] if argv is None else argv))

    if not args.mode:
        parser.print_help()
        print("\nВыберите режим: --mode auto | notify | manual")
        return 1

    try:
        result = setup(args.mode, root=root)
    except (OSError, ValueError) as e:
        print(f"[FAIL] Настройка не выполнена: {e}")
        return 1

    action = "создан" if result["created"] else "обновлён"
    print(f"[OK] .env {action}: {MODE_KEY}={result['mode']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
