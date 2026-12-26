"""Генератор новых проектов ВЕКТОРА: код, тесты и ленивый скилл.

Контракт: create_project(name, root=BASE_DIR) -> Path; main(argv=None) -> int.
Вход: имя `[a-z][a-z0-9_]*`; эффекты: projects/<name>/ и .opencode/skills/<name>-dev/.
"""

import argparse
import re
import shutil
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
PROJECTS_DIR = BASE_DIR / "projects"
SKILLS_DIR = BASE_DIR / ".opencode" / "skills"
NAME_RE = re.compile(r"^[a-z][a-z0-9_]*$", re.IGNORECASE)
# Windows: эти имена (в т.ч. с цифрой 1-9) нельзя использовать для файлов/папок.
RESERVED_WINDOWS_NAMES = (
    {"con", "prn", "aux", "nul", "clock$", "conin$", "conout$"}
    | {f"{prefix}{digit}" for prefix in ("com", "lpt") for digit in "123456789"}
)


def _write(path: Path, text: str) -> None:
    """Записать файл шаблона, создав недостающие каталоги."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def run_zero_phase_radar(query: str) -> str:
    """Нулевая фаза СЭР ВИЖН v2.0: поиск готовых open-source решений перед созданием проекта."""
    try:
        from core.github_radar import format_radar_markdown, search_github_solutions
        hits = search_github_solutions(query, limit=3)
        return format_radar_markdown(query, hits)
    except Exception:
        return ""

def create_project(name: str, root: Path = BASE_DIR) -> Path:
    """Создать projects/<name>/ и ленивый скилл; существующие не перезаписывать."""
    if not isinstance(name, str) or not name.strip() or not NAME_RE.fullmatch(name):
        raise ValueError(f"Некорректное имя проекта: {name!r} (нужно [a-z][a-z0-9_]*)")
    if name.lower() in RESERVED_WINDOWS_NAMES:
        raise ValueError(f"Зарезервированное имя Windows: {name!r}")

    root = Path(root)
    project_dir = root / "projects" / name
    skill_dir = root / ".opencode" / "skills" / f"{name}-dev"
    if (project_dir.exists() or project_dir.is_symlink()
            or skill_dir.exists() or skill_dir.is_symlink()):
        raise FileExistsError(f"Проект или скилл уже существует: {project_dir} / {skill_dir}")

    # Исключительное создание каталогов закрывает гонку «два вызова одновременно».
    project_dir.mkdir(parents=True, exist_ok=False)
    try:
        skill_dir.mkdir(parents=True, exist_ok=False)
        _scaffold_files(name, project_dir, skill_dir)
    except Exception:
        shutil.rmtree(skill_dir, ignore_errors=True)
        shutil.rmtree(project_dir, ignore_errors=True)
        raise
    return project_dir


def _scaffold_files(name: str, project_dir: Path, skill_dir: Path) -> None:
    """Записать шаблон проекта и скилла в уже созданные каталоги."""
    _write(
        project_dir / "src" / "__init__.py",
        f'"""Пакет {name}: код проекта, точка входа — src/main.py."""\n',
    )
    _write(
        project_dir / "src" / "main.py",
        f'''"""{name}: точка входа проекта.

Контракт: main(argv=None) -> int; вход — argv и .env через core.config.get/get_bool.
Эффекты: печать в stdout; тяжёлые импорты — лениво внутри функций.
Правила: тесты в tests/test_{name}.py, зависимости в requirements.txt.
"""

import sys

from core.config import get, get_bool


def main(argv: list[str] | None = None) -> int:
    """Запустить {name} и вернуть код завершения."""
    args = sys.argv[1:] if argv is None else list(argv)
    print(f"{name}: готов к работе; аргументы={{args}}")
    print("DEBUG:", get_bool("DEBUG"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
''',
    )
    _write(
        project_dir / "tests" / f"test_{name}.py",
        f'''"""Тесты проекта {name}: без сети и без чтения секретов."""

import unittest
from pathlib import Path


class TemplateTest(unittest.TestCase):
    """Smoke-проверка каркаса проекта."""

    def test_required_files_exist(self):
        """Обязательные файлы шаблона на месте."""
        root = Path(__file__).resolve().parents[1]
        for rel in ("src/__init__.py", "src/main.py", "requirements.txt",
                    "PROJECT_CONTEXT.md", "BACKLOG.md",
                    "tests/test_regression_e2e.py"):
            with self.subTest(rel=rel):
                self.assertTrue((root / rel).is_file())


if __name__ == "__main__":
    unittest.main()
''',
    )
    _write(
        project_dir / "tests" / "test_regression_e2e.py",
        f'''"""E2E и регресс проекта {name}: одна ошибка = один вечный тест.

Правило: после каждого исправления добавляй отдельный test_* ниже,
чтобы найденная ошибка больше никогда не вернулась.
"""

import unittest
from pathlib import Path


class RegressionE2ETestCase(unittest.TestCase):
    """Базовый smoke: каркас проекта собран целиком."""

    def test_project_smoke(self):
        """Обязательные артефакты проекта на месте."""
        root = Path(__file__).resolve().parents[1]
        for rel in ("src/main.py", "PROJECT_CONTEXT.md", "BACKLOG.md"):
            with self.subTest(rel=rel):
                self.assertTrue((root / rel).is_file())

    # Шаблон вечного теста: скопируй и назови по багу.
    # def test_regression_<краткое_имя_бага>(self):
    #     """Баг: <что сломалось>. Ожидание: <что должно быть>."""
    #     ...


if __name__ == "__main__":
    unittest.main()
''',
    )
    _write(
        project_dir / "requirements.txt",
        f"# Зависимости проекта {name}; добавлять по мере необходимости.\n",
    )
    _write(
        project_dir / "BACKLOG.md",
        f'''# BACKLOG.md — {name}: вечная память идей

> Безлимитный список идей, черновиков и недоработок. В горячий кэш не грузится автоматически:
> перед новой идеей сверяйся с реестром фич в `PROJECT_CONTEXT.md` и с `handoff/SYMBOLS.md`.

## 📋 Очередь промптов (Шаги)
- [ ] Шаг 1 (🟢): описать задачу и критерии приёмки `#step1 #queue #green #task`
- [ ] Шаг 2 (🔴): архитектурная доработка и регресс-тесты `#step2 #queue #red #architecture`

## ⏳ Идеи
- [ ] Первая идея: опиши цель и ожидаемый результат. `#idea #feature #backlog #sample #template`

## 🟡 В работе
- (пусто)

## ✅ Готово
- [x] Каркас проекта создан генератором `core/new_project.py`.
''',
    )
    _write(
        project_dir / "PROJECT_CONTEXT.md",
        f'''# PROJECT_CONTEXT.md — ВЕКТОР ({name})

[ДИРЕКТИВА СЭР ВИЖН v2.0]: автономный конвейер без кастрации фич.
[ДИРЕКТИВА СВЕТОФОРА 80/20]: 80% 🟢 <=3 файлов (параллельно) / 20% 🔴 стыки и ядро.
[РЕВИЗИЯ ИДЕЙ]: Перед новой идеей проверь реестр фич, BACKLOG.md (с синонимами) и SYMBOLS.md — если скелет есть, продолжай от него. Новые записи в BACKLOG.md сохраняй с 4–5 тегами-синонимами.

> Контекст и детали проекта `{name}`. Карта — `handoff/REPO_MAP.md`, символы — `handoff/SYMBOLS.md`.

## 1. Репозиторий и запуск
- Код: `src/main.py` (`main(argv=None) -> int`), пакет `src/`.
- Тесты: `python -m unittest discover -s projects/{name}/tests`.

## 2. Реестр фич (маячок)
- ✅ Готово: каркас проекта и smoke-тесты.
- 🟡 В работе: —
- ⏳ Идеи: см. `BACKLOG.md` (безлимитный список, в кэш не грузится).

## 3. Правила
- Одна ошибка = один вечный тест в `tests/test_regression_e2e.py`.
- Секреты только в `.env`: не читать, не выводить, не коммитить.
''',
    )
    _write(
        skill_dir / "SKILL.md",
        f'''---
name: {name}-dev
description: Ленивый скилл для projects/{name}; загружать только при работе с этим проектом.
---

# Skill: {name}-dev

## Цель
Ленивый скилл: открывай его только при задаче в `projects/{name}/`.

## Быстрый старт
1. Сначала прочитай `handoff/REPO_MAP.md`.
2. Открой нужный модуль шапкой `limit=30`, а не целиком.
3. Тесты: `python -m unittest discover -s projects/{name}/tests`.
4. Зависимости добавляй в `projects/{name}/requirements.txt`.
5. Новые идеи — в `BACKLOG.md`; реестр фич — в `PROJECT_CONTEXT.md`.

## Контракт
- `src/main.py`: `main(argv=None) -> int`, эффекты — stdout.
- `src/__init__.py`: пакет проекта.
- `tests/test_{name}.py`: smoke-проверка наличия файлов.
- `tests/test_regression_e2e.py`: один исправленный баг = один вечный тест.
- `BACKLOG.md`: безлимитные идеи, не грузится в горячий кэш.

Не читай `handoff/CHANGELOG_ARCHIVE.md` без прямого запроса.
''',
    )


def main(argv: list[str] | None = None) -> int:
    """CLI: `python core/new_project.py <имя_проекта>`."""
    parser = argparse.ArgumentParser(description="Создать каркас проекта ВЕКТОРА")
    parser.add_argument("name", help="имя проекта, например my_tool")
    args = parser.parse_args(argv)
    try:
        project_dir = create_project(args.name)
    except (ValueError, FileExistsError) as exc:
        print(f"Ошибка: {exc}")
        return 1
    print(f"Создан проект: {project_dir}")
    print(f"Создан скилл: {SKILLS_DIR / (args.name + '-dev') / 'SKILL.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

