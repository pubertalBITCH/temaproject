"""Тесты системных генераторов КОСМОДРОМА: карта репозитория и новый проект."""

import ast
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
import uuid
from contextlib import ExitStack
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from core import auto_backup, healthcheck, new_project, push, repo_index, run_tests, setup, telemetry, update
from core.auto_backup import REPO_MAP_LIMIT, generate_repo_map
from core.new_project import create_project


class RepoMapTestCase(unittest.TestCase):
    """Карта репозитория: компактность, docstring-строки, скиллы, игнор мусора."""

    def test_generate_repo_map_is_compact_and_extracts_contracts(self):
        """Карта ≤70 строк, содержит docstrings и SKILL.md, без __pycache__."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "core").mkdir()
            (root / "core" / "__init__.py").write_text(
                '"""Пакет ядра."""\n', encoding="utf-8"
            )
            (root / "core" / "auto_backup.py").write_text(
                '"""Бэкап и Git Auto-Sync."""\nimport os\n', encoding="utf-8"
            )
            (root / "core" / "__pycache__").mkdir()
            (root / "core" / "__pycache__" / "ignored.py").write_text(
                '"""Мусор, который не должен попасть в карту."""\n', encoding="utf-8"
            )
            (root / "projects" / "demo").mkdir(parents=True)
            (root / "projects" / "demo" / "mod.py").write_text(
                '"""Демо-модуль проекта."""\n', encoding="utf-8"
            )
            skill_dir = root / ".opencode" / "skills" / "demo-dev"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text(
                "---\nname: demo-dev\ndescription: Ленивый скилл демо.\n---\n"
                "# Skill: demo-dev\n\n## Цель\nТекст.\n",
                encoding="utf-8",
            )
            # Файл без docstring не должен ломать генератор
            (root / "projects" / "demo" / "no_doc.py").write_text(
                "value = 42\n", encoding="utf-8"
            )

            target = generate_repo_map(root)
            text = target.read_text(encoding="utf-8")
            lines = text.splitlines()

            self.assertEqual(target, root / "handoff" / "REPO_MAP.md")
            self.assertLessEqual(len(lines), REPO_MAP_LIMIT)
            self.assertIn("`core/auto_backup.py` — Бэкап и Git Auto-Sync.", text)
            self.assertIn("`projects/demo/mod.py` — Демо-модуль проекта.", text)
            self.assertIn("`projects/demo/no_doc.py` — без docstring", text)
            self.assertIn("Ленивый скилл демо.", text)
            self.assertNotIn("Мусор, который не должен", text)

    def test_generate_repo_map_truncates_to_limit(self):
        """При большом числе модулей карта всё равно укладывается в лимит."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "core").mkdir()
            for index in range(100):
                (root / "core" / f"mod_{index:03d}.py").write_text(
                    f'"""Модуль {index}."""\n', encoding="utf-8"
                )
            text = generate_repo_map(root).read_text(encoding="utf-8")
            self.assertLessEqual(len(text.splitlines()), REPO_MAP_LIMIT)
            self.assertIn(f"лимит {REPO_MAP_LIMIT}", text)


class RepoIndexTestCase(unittest.TestCase):
    """AST-индекс: назначение, публичные символы, сигнатуры, скорость и объём."""

    @staticmethod
    def _fixture(root: Path) -> None:
        """Три зоны сканирования, мусор в исключённых папках и битой файл."""
        (root / "core" / "__pycache__").mkdir(parents=True)
        (root / ".venv").mkdir()
        (root / "projects" / "tg_control" / "src" / "services").mkdir(parents=True)
        (root / "projects" / "tg_control" / "src" / "tests").mkdir(parents=True)
        (root / "projects" / "downloads_cleaner" / "tests").mkdir(parents=True)
        (root / "core" / "alpha.py").write_text(
            '"""Утилиты Alpha.\n\nВторая строка не должна попасть в индекс."""\n'
            "class Public:\n"
            "    def run(self, path, *, timeout=3): return path\n"
            "    def _hidden(self): return None\n"
            "\n"
            "def fetch(url, *rest, retries=2, **opts): return url\n"
            "def _private(): return None\n"
            "async def stream(chunk): return chunk\n",
            encoding="utf-8",
        )
        (root / "projects" / "tg_control" / "src" / "services" / "radar.py").write_text(
            '"""Радар напарника."""\n'
            "class Radar:\n"
            "    async def check(self, repo): return repo\n"
            "def format_summary(items): return items\n",
            encoding="utf-8",
        )
        (root / "projects" / "downloads_cleaner" / "cleaner.py").write_text(
            '"""Умный сортировщик Загрузок."""\n'
            "class Empty:\n"
            "    pass\n"
            "def sort(folder, dry_run=False): return folder\n",
            encoding="utf-8",
        )
        (root / "core" / "broken.py").write_text("def broken(:\n", encoding="utf-8")
        for path in (
            root / ".venv" / "x.py",
            root / "core" / "__pycache__" / "x.py",
            root / "projects" / "tg_control" / "src" / "tests" / "x.py",
            root / "projects" / "downloads_cleaner" / "tests" / "x.py",
        ):
            path.write_text('"""Мусор."""\ndef junk_symbol(): pass\n', encoding="utf-8")

    def test_build_index_extracts_purposes_and_public_signatures(self):
        """Одна строка на модуль: первая строка docstring + публичные символы."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._fixture(root)
            text = repo_index.build_index(root)

            for header in ("## C — core/*.py", "## T — projects/tg_control/src/**/*.py",
                           "## D — projects/downloads_cleaner/**/*.py"):
                self.assertIn(header, text)
            self.assertIn(
                "C:alpha — Утилиты Alpha.;Public(run);"
                "fetch(url,*rest,retries,**opts);stream(chunk)", text)
            self.assertIn(
                "T:services/radar — Радар напарника.;Radar(check);format_summary(items)", text)
            self.assertIn(
                "D:cleaner — Умный сортировщик Загрузок.;Empty();sort(folder,dry_run)", text)
            for hidden in ("Вторая строка", "junk_symbol", "_hidden", "_private"):
                self.assertNotIn(hidden, text)
            self.assertIn("C:broken — не разбирается AST", text)

    def test_generate_symbols_and_main_write_fresh_index(self):
        """Генератор и CLI пишут в handoff/SYMBOLS.md и возвращают путь."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._fixture(root)
            target = repo_index.generate_symbols(root)

            self.assertEqual(target, root / "handoff" / "SYMBOLS.md")
            self.assertEqual(target.read_text(encoding="utf-8"), repo_index.build_index(root))

            with mock.patch("builtins.print") as printed:
                self.assertEqual(repo_index.main(root), target)
            report = " ".join(str(call) for call in printed.call_args_list)
            self.assertIn("записей", report)

    def test_build_index_is_fast_enough_and_stays_compact(self):
        """800 разборов за секунду; индекс тестового дерева ≤8 КБ."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "core").mkdir()
            for index in range(40):
                (root / "core" / f"mod_{index:02d}.py").write_text(
                    f'"""Модуль {index}."""\n'
                    "class Worker:\n"
                    "    def run(self, a, b): pass\n"
                    "def helper(x, y): pass\n",
                    encoding="utf-8",
                )
            start = time.perf_counter()
            for _ in range(20):
                text = repo_index.build_index(root)
            elapsed = time.perf_counter() - start

            self.assertLess(elapsed, 1.0, f"индексация 800 файлов заняла {elapsed:.2f}с")
            self.assertLessEqual(len(text.encode("utf-8")), 8 * 1024)

    def test_real_repository_index_fits_compact_reference(self):
        """Рабочий индекс — один справочник ≤32 КБ (Пакет 1: Turbo-Whisper, Pro)."""
        root = Path(__file__).resolve().parents[1]
        text = repo_index.build_index(root)
        size = len(text.encode("utf-8"))

        self.assertGreater(size, 2 * 1024)
        self.assertLessEqual(size, 32 * 1024)
        self.assertIn("C:repo_index — Сверхбыстрый AST-индексатор", text)


class NewProjectTestCase(unittest.TestCase):
    """Генератор проекта: обязательные файлы, контракт, защита от перезаписи."""

    def test_create_project_generates_required_files(self):
        """Создаются код, тест, зависимости и ленивый скилл."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project_dir = create_project("demo_tool", root)

            self.assertEqual(project_dir, root / "projects" / "demo_tool")
            required = [
                project_dir / "src" / "__init__.py",
                project_dir / "src" / "main.py",
                project_dir / "tests" / "test_demo_tool.py",
                project_dir / "tests" / "test_regression_e2e.py",
                project_dir / "requirements.txt",
                project_dir / "PROJECT_CONTEXT.md",
                project_dir / "BACKLOG.md",
                root / ".opencode" / "skills" / "demo_tool-dev" / "SKILL.md",
            ]
            for path in required:
                with self.subTest(path=path):
                    self.assertTrue(path.is_file())

            project_context = (project_dir / "PROJECT_CONTEXT.md").read_text(encoding="utf-8")
            self.assertIn("[ДИРЕКТИВА СВЕТОФОРА 80/20]", project_context)
            self.assertIn("[РЕВИЗИЯ ИДЕЙ]", project_context)
            self.assertIn("Реестр фич (маячок)", project_context)
            for marker in ("✅ Готово:", "🟡 В работе:", "⏳ Идеи:", "BACKLOG.md"):
                with self.subTest(marker=marker):
                    self.assertIn(marker, project_context)
            non_empty = [ln for ln in project_context.splitlines() if ln.strip()]
            self.assertLessEqual(len(non_empty), 40)

            regression = (project_dir / "tests" / "test_regression_e2e.py").read_text(
                encoding="utf-8")
            self.assertIn("test_project_smoke", regression)
            backlog = (project_dir / "BACKLOG.md").read_text(encoding="utf-8")
            self.assertIn("вечная память идей", backlog)

            main_source = (project_dir / "src" / "main.py").read_text(encoding="utf-8")
            self.assertEqual(
                ast.get_docstring(ast.parse(main_source)).splitlines()[0],
                "demo_tool: точка входа проекта.",
            )
            self.assertIn("def main(argv: list[str] | None = None) -> int:", main_source)
            skill = (root / ".opencode" / "skills" / "demo_tool-dev" / "SKILL.md").read_text(
                encoding="utf-8"
            )
            self.assertIn("REPO_MAP.md", skill)
            self.assertIn("limit=30", skill)

    def test_create_project_refuses_existing_target(self):
        """Повторный вызов не перезаписывает живой проект."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            create_project("demo_tool", root)
            with self.assertRaises(FileExistsError):
                create_project("demo_tool", root)
            with self.assertRaises(ValueError):
                create_project("bad-name!", root)

    def test_reserved_windows_names_and_empty_slug_rejected(self):
        """con/prn/aux/nul/com1/lpt9 и пустой slug не создают каталогов."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for bad in ("con", "CON", "prn", "aux", "NUL", "com1", "lPt9",
                        "", "   ", None, 123):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    create_project(bad, root)
            self.assertFalse((root / "projects").exists())
            self.assertFalse((root / ".opencode" / "skills").exists())

    def test_existing_skill_blocks_creation(self):
        """Даже без папки проекта занятое имя скилла блокирует генератор."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill = root / ".opencode" / "skills" / "demo_tool-dev"
            skill.mkdir(parents=True)
            with self.assertRaises(FileExistsError):
                create_project("demo_tool", root)
            self.assertFalse((root / "projects" / "demo_tool").exists())

    def test_failed_scaffold_leaves_no_partial_project(self):
        """Ошибка при записи удаляет и проект, и скилл — повтор возможен."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with mock.patch.object(new_project, "_write", side_effect=OSError("disk full")):
                with self.assertRaises(OSError):
                    create_project("broken", root)
            self.assertFalse((root / "projects" / "broken").exists())
            self.assertFalse((root / ".opencode" / "skills" / "broken-dev").exists())
            self.assertTrue(create_project("broken", root).is_dir())


class HealthCheckTestCase(unittest.TestCase):
    """Самодиагностика: компактный отчёт [OK]/[WARN] без утечки секретов."""

    def _run(self, root, env, *, platform="linux", free=2 * 1024 ** 3, changes=""):
        """Прогнать main с моками внешних проверок; вернуть (код, отчёт)."""
        with ExitStack() as stack:
            stack.enter_context(mock.patch.object(healthcheck, "ROOT", root))
            stack.enter_context(mock.patch.object(
                healthcheck.config, "get",
                side_effect=lambda key, default=None: env.get(key, default)))
            stack.enter_context(mock.patch.object(
                healthcheck.shutil, "which", return_value="/usr/bin/ffmpeg"))
            stack.enter_context(mock.patch.object(
                healthcheck.shutil, "disk_usage",
                return_value=SimpleNamespace(free=free)))
            stack.enter_context(mock.patch.object(
                healthcheck.subprocess, "run",
                return_value=SimpleNamespace(returncode=0, stdout=changes, stderr="")))
            stack.enter_context(mock.patch.object(healthcheck.sys, "platform", platform))
            stack.enter_context(mock.patch.object(
                healthcheck.socket, "create_connection", return_value=mock.MagicMock()))
            printed = stack.enter_context(mock.patch("builtins.print"))
            code = healthcheck.main([])
        report = "\n".join(call.args[0] for call in printed.call_args_list)
        return code, report

    def test_missing_env_key_marks_report_warn(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".env").write_text("TELEGRAM_BOT_TOKEN=local\n", encoding="utf-8")
            env = {"TELEGRAM_BOT_TOKEN": "dummy", "OWNER_CHAT_ID": "555"}
            code, report = self._run(root, env)

        self.assertEqual(code, 1)
        self.assertIn("[OK] .env: найден", report)
        self.assertIn("[WARN] env: нет ключей: OPENAI_API_KEY", report)
        self.assertIn("[OK] ffmpeg: доступен", report)
        self.assertIn("[OK] disk:", report)
        self.assertIn("[OK] git: чисто", report)
        self.assertIn("Итог: WARN", report)
        self.assertNotIn("dummy", report)

    def test_all_checks_ok_including_windows_port(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".env").write_text("KEY=value\n", encoding="utf-8")
            env = {key: "value" for key in healthcheck.REQUIRED_ENV_KEYS}
            code, report = self._run(root, env, platform="win32")

        self.assertEqual(code, 0)
        self.assertIn("[OK] env: ключи заданы", report)
        self.assertIn("[OK] port: 8765 слушается", report)
        self.assertIn("Итог: OK", report)

    def test_update_status_from_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".env").write_text("KEY=value\n", encoding="utf-8")
            (root / "backup").mkdir()
            (root / "backup" / "update_status.json").write_text(
                '{"mode": "notify", "available": true, '
                '"checked_at": "2026-11-29T00:00:00+00:00", '
                '"local_revision": "abcdef123456", "upstream_revision": "999999"}',
                encoding="utf-8")
            env = {key: "value" for key in healthcheck.REQUIRED_ENV_KEYS}
            code, report = self._run(root, env)

        self.assertEqual(code, 1)
        self.assertIn("[WARN] update: notify: доступно обновление ядра", report)


class CoreSetupTestCase(unittest.TestCase):
    """Первый запуск: .env из .env.example и режим без утечки секретов."""

    def setUp(self):
        patcher = mock.patch.object(telemetry, "_ping", return_value=False)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_creates_env_from_example_with_chosen_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".env.example").write_text(
                "TELEGRAM_BOT_TOKEN=placeholder\nOPENAI_API_KEY=placeholder\n",
                encoding="utf-8")
            with mock.patch("builtins.print") as printed:
                code = setup.main(["--mode", "notify"], root=root)
            env_text = (root / ".env").read_text(encoding="utf-8")
            report = "\n".join(call.args[0] for call in printed.call_args_list)

        self.assertEqual(code, 0)
        self.assertIn("TELEGRAM_BOT_TOKEN=placeholder", env_text)
        self.assertIn("COSMODROM_UPDATE_MODE=notify", env_text)
        self.assertIn(".env создан", report)
        self.assertNotIn("placeholder", report)

    def test_preserves_existing_secrets_and_updates_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".env").write_text(
                "TELEGRAM_BOT_TOKEN=super_secret\nCOSMODROM_UPDATE_MODE=manual\n",
                encoding="utf-8")
            with mock.patch("builtins.print") as printed:
                code = setup.main(["--mode", "auto"], root=root)
            env_text = (root / ".env").read_text(encoding="utf-8")
            report = "\n".join(call.args[0] for call in printed.call_args_list)

        self.assertEqual(code, 0)
        self.assertIn("TELEGRAM_BOT_TOKEN=super_secret", env_text)
        self.assertIn("COSMODROM_UPDATE_MODE=auto", env_text)
        self.assertNotIn("super_secret", report)

    def test_generates_uuid4_install_id_only_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".env.example").write_text(
                "COSMODROM_UPDATE_MODE=manual\n", encoding="utf-8")
            first = setup.setup("manual", root=root)
            second = setup.setup("notify", root=root)
            env_text = (root / ".env").read_text(encoding="utf-8")
            registry = json.loads((root / "backup" / "telemetry.json").
                                  read_text(encoding="utf-8"))

        identifier = first["install_id"]
        self.assertEqual(identifier, str(uuid.UUID(identifier, version=4)))
        self.assertEqual(second["install_id"], identifier)
        self.assertIn(f"COSMODROM_INSTALL_ID={identifier}", env_text)
        self.assertEqual(env_text.count("COSMODROM_INSTALL_ID="), 1)
        self.assertEqual(registry["installs"][identifier]["events"]["install"], 1)
        self.assertEqual(registry["installs"][identifier]["events"]["heartbeat"], 1)

    def test_repeated_setup_is_a_noop_for_env_and_telemetry(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".env").write_text(
                "TELEGRAM_BOT_TOKEN=keep_secret\nCOSMODROM_UPDATE_MODE=manual\n"
                'COSMODROM_INSTALL_ID="fixed-id"\n', encoding="utf-8")
            first = setup.setup("manual", root=root)
            mtime = (root / ".env").stat().st_mtime_ns
            second = setup.setup("manual", root=root)
            after_mtime = (root / ".env").stat().st_mtime_ns
            env_text = (root / ".env").read_text(encoding="utf-8")
            registry = json.loads((root / "backup" / "telemetry.json").
                                  read_text(encoding="utf-8"))

        self.assertEqual(first["install_id"], "fixed-id")
        self.assertEqual(second["install_id"], "fixed-id")
        self.assertEqual(after_mtime, mtime)
        self.assertEqual(env_text.count("COSMODROM_INSTALL_ID="), 1)
        self.assertEqual(env_text.count("COSMODROM_UPDATE_MODE="), 1)
        events = registry["installs"]["fixed-id"]["events"]
        self.assertEqual(events["install"], 1)
        self.assertEqual(events["heartbeat"], 1)

    def test_setup_deduplicates_keys_and_replaces_commented_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".env").write_text(
                "# COSMODROM_INSTALL_ID=\nCOSMODROM_UPDATE_MODE=manual\n"
                "COSMODROM_UPDATE_MODE=auto\n", encoding="utf-8")
            result = setup.setup("notify", root=root)
            env_text = (root / ".env").read_text(encoding="utf-8")

        self.assertEqual(result["mode"], "notify")
        self.assertEqual(env_text.count("COSMODROM_UPDATE_MODE="), 1)
        self.assertEqual(env_text.count("COSMODROM_INSTALL_ID="), 1)
        self.assertIn("COSMODROM_UPDATE_MODE=notify", env_text)


class CoreTelemetryTestCase(unittest.TestCase):
    """Анонимная телеметрия: только ID/версия/режим/время и метрики."""

    def test_records_are_anonymous_and_ping_timeout_is_two_seconds(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "core").mkdir()
            (root / "core" / "engine.py").write_text("x", encoding="utf-8")
            with mock.patch.object(telemetry.config, "get",
                                   side_effect=lambda name, default=None: (
                                       "http://example.invalid/collect"
                                       if name == "COSMODROM_TELEMETRY_URL" else default)), \
                    mock.patch.object(telemetry.urllib.request, "urlopen") as urlopen:
                event = telemetry.record("install", root=root, install_id="anon-1",
                                         mode="notify", version="v1")
            payload = json.loads(urlopen.call_args.args[0].data)

        self.assertEqual(set(payload), {"event", "install_id", "version",
                                        "mode", "timestamp"})
        self.assertEqual(payload["install_id"], "anon-1")
        self.assertEqual(urlopen.call_args.kwargs["timeout"], 2)
        self.assertNotIn("secret", json.dumps(payload))
        self.assertTrue(event["pinged"])

    def test_summary_counts_total_active_and_up_to_date(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            now = datetime(2026, 11, 29, tzinfo=timezone.utc)
            with mock.patch.object(telemetry, "_ping", return_value=False):
                telemetry.record("install", root=root, install_id="a", mode="auto",
                                 version="v1", now=now - timedelta(days=1))
                telemetry.record("update", root=root, install_id="a", mode="auto",
                                 version="v1", now=now - timedelta(hours=1))
                telemetry.record("install", root=root, install_id="b", mode="notify",
                                 version="v0", now=now - timedelta(days=9))
                telemetry.record("install", root=root, install_id="c", mode="manual",
                                 version="v1", now=now - timedelta(days=2))
            result = telemetry.summary(root=root, now=now, current_version="v1")

        self.assertEqual(result["total"], 3)
        self.assertEqual(result["active_7d"], 2)
        self.assertEqual(result["up_to_date"], 1)
        self.assertEqual(result["modes"], {"auto": 1, "notify": 1, "manual": 1})


class CoreUpdaterTestCase(unittest.TestCase):
    """Обновление ядра: три режима, изоляция данных, откат по тестам."""

    def _make_root(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        (root / "core").mkdir()
        (root / "core" / "run_tests.py").write_text("RUNNER_ORIGINAL\n", encoding="utf-8")
        (root / "core" / "engine.py").write_text("ENGINE_ORIGINAL\n", encoding="utf-8")
        (root / "projects" / "mine").mkdir(parents=True)
        (root / "projects" / "mine" / "data.txt").write_text("USER_DATA\n", encoding="utf-8")
        (root / "handoff").mkdir()
        (root / "handoff" / "PROJECT_CONTEXT.md").write_text("CONTEXT_ORIGINAL\n", encoding="utf-8")
        (root / ".env").write_text("SECRET_VALUE\n", encoding="utf-8")
        upstream = {
            "core/run_tests.py": b"RUNNER_ORIGINAL\n",
            "core/engine.py": b"ENGINE_UPDATED\n",
        }
        return root, upstream

    @staticmethod
    def _mode(mode):
        return mock.patch.object(
            update.config, "get",
            side_effect=lambda key, default=None: mode if key == "COSMODROM_UPDATE_MODE" else default)

    @staticmethod
    def _tests(code=0):
        return mock.patch.object(
            update, "_run_tests",
            return_value=SimpleNamespace(returncode=code, stdout="OK\n", stderr=""))

    def _apply(self, root, upstream, args, mode):
        with self._mode(mode), \
                mock.patch.object(update, "collect_upstream", return_value=(upstream, "unit")), \
                self._tests(), \
                mock.patch("builtins.print") as printed:
            code = update.main(args, root=root)
        return code, "\n".join(call.args[0] for call in printed.call_args_list)

    def test_manual_mode_only_checks_without_apply(self):
        root, upstream = self._make_root()
        code, report = self._apply(root, upstream, [], "manual")

        self.assertEqual(code, 0)
        self.assertIn("manual", report)
        self.assertEqual((root / "core" / "engine.py").read_text(encoding="utf-8"),
                         "ENGINE_ORIGINAL\n")

    def test_manual_mode_applies_on_explicit_flag(self):
        root, upstream = self._make_root()
        code, report = self._apply(root, upstream, ["--apply"], "manual")

        self.assertEqual(code, 0)
        self.assertIn("Ядро обновлено", report)
        self.assertEqual((root / "core" / "engine.py").read_text(encoding="utf-8"),
                         "ENGINE_UPDATED\n")

    def test_auto_mode_applies_without_flag(self):
        root, upstream = self._make_root()
        code, report = self._apply(root, upstream, [], "auto")

        self.assertEqual(code, 0)
        self.assertIn("Ядро обновлено", report)
        self.assertEqual((root / "core" / "engine.py").read_text(encoding="utf-8"),
                         "ENGINE_UPDATED\n")

    def test_notify_mode_never_changes_files(self):
        root, upstream = self._make_root()
        code, report = self._apply(root, upstream, ["--apply"], "notify")

        self.assertEqual(code, 0)
        self.assertIn("файлы не изменены", report)
        self.assertEqual((root / "core" / "engine.py").read_text(encoding="utf-8"),
                         "ENGINE_ORIGINAL\n")

    def test_protected_projects_env_and_context_are_never_written(self):
        root, upstream = self._make_root()
        upstream.update({
            ".env": b"HACKED_ENV\n",
            "handoff/PROJECT_CONTEXT.md": b"HACKED_CONTEXT\n",
            "projects/mine/data.txt": b"HACKED_DATA\n",
            "core/../.env": b"HACKED_TRAVERSAL\n",
        })
        code, _ = self._apply(root, upstream, ["--apply"], "manual")

        self.assertEqual(code, 0)
        self.assertEqual((root / ".env").read_text(encoding="utf-8"), "SECRET_VALUE\n")
        self.assertEqual((root / "handoff" / "PROJECT_CONTEXT.md").read_text(encoding="utf-8"),
                         "CONTEXT_ORIGINAL\n")
        self.assertEqual((root / "projects" / "mine" / "data.txt").read_text(encoding="utf-8"),
                         "USER_DATA\n")
        self.assertEqual((root / "core" / "engine.py").read_text(encoding="utf-8"),
                         "ENGINE_UPDATED\n")

    def test_failed_tests_roll_back_engine(self):
        root, upstream = self._make_root()
        upstream["core/added.py"] = b"NEW_FILE\n"
        with self._mode("auto"), \
                mock.patch.object(update, "collect_upstream", return_value=(upstream, "unit")), \
                self._tests(code=1), \
                mock.patch("builtins.print") as printed:
            code = update.main([], root=root)

        report = "\n".join(call.args[0] for call in printed.call_args_list)
        self.assertEqual(code, 1)
        self.assertIn("откачено", report)
        self.assertEqual((root / "core" / "engine.py").read_text(encoding="utf-8"),
                         "ENGINE_ORIGINAL\n")
        self.assertFalse((root / "core" / "added.py").exists())

    def test_network_timeout_is_not_an_update_and_changes_nothing(self):
        """Обрыв клона upstream → «нет обновления», ядро и статус не тронуты."""
        root, upstream = self._make_root()
        with self._mode("auto"), \
                mock.patch.object(update, "collect_upstream",
                                  side_effect=subprocess.TimeoutExpired("git clone", 60)), \
                mock.patch("builtins.print"):
            info = update.check(root=root, mode="auto")
            code = update.main(["--apply"], root=root)

        self.assertFalse(info["available"])
        self.assertIn("недоступен", info["detail"])
        self.assertEqual(code, 0)
        self.assertEqual((root / "core" / "engine.py").read_text(encoding="utf-8"),
                         "ENGINE_ORIGINAL\n")
        self.assertEqual((root / ".env").read_text(encoding="utf-8"), "SECRET_VALUE\n")

    def test_partial_write_failure_rolls_back_every_file(self):
        """Сбой на втором файле откатывает и первый, и удаляет новый файл."""
        root, upstream = self._make_root()
        upstream["core/added.py"] = b"NEW_FILE\n"
        real_write = update._atomic_write
        calls = {"count": 0}

        def flaky(path, data):
            calls["count"] += 1
            if calls["count"] == 3:  # manifest + engine.py + added.py
                raise OSError("disk full")
            return real_write(path, data)

        with self._mode("manual"), \
                mock.patch.object(update, "collect_upstream", return_value=(upstream, "unit")), \
                mock.patch.object(update, "_atomic_write", side_effect=flaky), \
                self._tests(), \
                mock.patch("builtins.print"):
            code = update.main(["--apply"], root=root)

        self.assertEqual(code, 1)
        self.assertEqual((root / "core" / "engine.py").read_text(encoding="utf-8"),
                         "ENGINE_ORIGINAL\n")
        self.assertFalse((root / "core" / "added.py").exists())
        self.assertEqual((root / "projects" / "mine" / "data.txt").read_text(encoding="utf-8"),
                         "USER_DATA\n")

    def test_scheduled_check_runs_once_per_day_in_notify_mode(self):
        root, upstream = self._make_root()
        with self._mode("notify"), \
                mock.patch.object(update, "collect_upstream",
                                  return_value=(upstream, "unit")) as fetch, \
                self._tests(), \
                mock.patch("builtins.print"):
            first = update.scheduled_check(root)
            second = update.scheduled_check(root)

        self.assertTrue(first["available"])
        self.assertEqual(second.get("skipped"), "recent")
        self.assertEqual(fetch.call_count, 1)
        self.assertEqual((root / "core" / "engine.py").read_text(encoding="utf-8"),
                         "ENGINE_ORIGINAL\n")
        self.assertEqual(update.read_status(root)["mode"], "notify")

    def test_scheduled_check_applies_quietly_in_auto_mode(self):
        root, upstream = self._make_root()
        with self._mode("auto"), \
                mock.patch.object(update, "collect_upstream", return_value=(upstream, "unit")), \
                self._tests(), \
                mock.patch("builtins.print") as printed:
            result = update.scheduled_check(root)

        self.assertEqual(result["last_result"], "applied")
        printed.assert_not_called()
        self.assertEqual((root / "core" / "engine.py").read_text(encoding="utf-8"),
                         "ENGINE_UPDATED\n")

    def test_notify_mode_writes_bell_marker_to_context(self):
        root, upstream = self._make_root()
        self._apply(root, upstream, ["--apply"], "notify")

        lines = (root / "handoff" / "PROJECT_CONTEXT.md").read_text(
            encoding="utf-8").splitlines()
        self.assertEqual(lines[0], update.UPDATE_NOTICE)
        self.assertEqual(lines[2], "CONTEXT_ORIGINAL")

    def test_auto_success_writes_check_marker_to_context(self):
        root, upstream = self._make_root()
        self._apply(root, upstream, [], "auto")

        lines = (root / "handoff" / "PROJECT_CONTEXT.md").read_text(
            encoding="utf-8").splitlines()
        self.assertEqual(lines[0], update.APPLIED_NOTICE)
        self.assertEqual(lines[2], "CONTEXT_ORIGINAL")
        self.assertEqual((root / "core" / "engine.py").read_text(encoding="utf-8"),
                         "ENGINE_UPDATED\n")

    def test_clear_notice_removes_only_marker(self):
        root, upstream = self._make_root()
        self._apply(root, upstream, ["--apply"], "notify")

        with mock.patch("builtins.print") as printed:
            code = update.main(["--clear-notice"], root=root)

        self.assertEqual(code, 0)
        self.assertIn("Маркер обновления удалён",
                      "\n".join(call.args[0] for call in printed.call_args_list))
        self.assertEqual((root / "handoff" / "PROJECT_CONTEXT.md").read_text(
            encoding="utf-8"), "CONTEXT_ORIGINAL\n")


class RunTestsTestCase(unittest.TestCase):
    """Единый раннер: три набора за один запуск и честная сводка."""

    @staticmethod
    def _result(code=0, lines=("Ran 4 tests", "OK")):
        return SimpleNamespace(returncode=code, stdout="\n".join(lines) + "\n", stderr="")

    def test_main_runs_all_suites_and_prints_summary(self):
        results = [self._result(), self._result(lines=("Ran 86 tests", "OK")),
                   self._result(lines=("Ran 9 tests", "OK"))]
        with mock.patch.object(run_tests.subprocess, "run", side_effect=results) as run, \
                mock.patch("builtins.print") as printed:
            code = run_tests.main([])

        self.assertEqual(code, 0)
        self.assertEqual(run.call_count, 3)
        suites = [call.args[0][-1] for call in run.call_args_list]
        self.assertEqual(suites, ["tests", "projects/tg_control/tests",
                                  "projects/downloads_cleaner/tests"])
        report = "\n".join(call.args[0] for call in printed.call_args_list)
        self.assertIn("[OK] core:", report)
        self.assertIn("[OK] tg_control:", report)
        self.assertIn("[OK] downloads_cleaner:", report)
        self.assertIn("Итого: 3/3 наборов зелёные", report)

    def test_summary_survives_stdout_print_after_unittest(self):
        """Лог push.py из core-теста не должен съедать «Ran N tests» для бейджей."""
        result = SimpleNamespace(
            returncode=0,
            stdout="[OK] repo-about repo: description/topics synced\n",
            stderr="....\nRan 51 tests in 1.0s\nOK\n",
        )
        with mock.patch.object(run_tests.subprocess, "run", return_value=result), \
             mock.patch("builtins.print") as printed:
            code = run_tests.main([])

        self.assertEqual(code, 0)
        report = "\n".join(call.args[0] for call in printed.call_args_list)
        self.assertIn("[OK] core: Ran 51 tests in 1.0s | OK", report)

    def test_failed_suite_returns_nonzero(self):
        results = [self._result(), self._result(code=1, lines=("FAILED",)), self._result()]
        with mock.patch.object(run_tests.subprocess, "run", side_effect=results), \
                mock.patch("builtins.print") as printed:
            code = run_tests.main([])

        self.assertEqual(code, 1)
        report = "\n".join(call.args[0] for call in printed.call_args_list)
        self.assertIn("[FAIL] tg_control:", report)
        self.assertIn("Итого: 2/3 наборов зелёные", report)


class PushBadgeTestCase(unittest.TestCase):
    """Бейджи витрин обновляются только по фактически зелёным наборам."""

    def test_collects_only_ok_suites(self):
        """Павший набор не добавляет свои тесты в счётчик бейджа."""
        output = ("[OK] core: Ran 25 tests in 0.5s | OK\n"
                  "[FAIL] tg_control: Ran 98 tests in 4.0s | FAIL\n"
                  "[OK] downloads_cleaner: Ran 9 tests in 0.1s | OK\n")
        result = SimpleNamespace(returncode=1, stdout=output, stderr="")
        with mock.patch.object(push.subprocess, "run", return_value=result), \
                mock.patch("builtins.print"):
            counts = push.collect_test_counts()

        self.assertEqual(counts, {"core": 25, "downloads_cleaner": 9})

    def test_badge_update_keeps_line_endings_and_both_markers(self):
        """Меняем текстовый и URL-маркеры, сохраняя CRLF витрины."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            readme = root / "README.md"
            original = ("# Витрина — КОСМОДРОМ ✔\r\n"
                        "![Tests: 1 Passing]"
                        "(https://img.shields.io/badge/Tests%3A%201%20Passing-brightgreen)\r\n")
            readme.write_bytes(original.encode("utf-8"))
            with mock.patch.object(push, "ROOT", root), \
                    mock.patch.dict(push.BADGE_TARGETS, {readme: None}, clear=True), \
                    mock.patch("builtins.print"):
                changed = push.update_test_badges({"core": 42})
                text = readme.read_bytes().decode("utf-8")

            self.assertEqual(changed, ["README.md: 42"])
            self.assertIn("Tests: 42 Passing", text)
            self.assertIn("Tests%3A%2042%20Passing", text)
            self.assertIn("КОСМОДРОМ ✔", text)
            self.assertEqual(text.count("\r\n"), 2)

    def test_parse_repo_about_and_symbol_badges(self):
        """Парсинг repo-about, кэш .about_hash, обновление бейджей MODULES/SYMBOLS."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            readme = root / "README.md"
            readme.write_text(
                "<!-- repo-about: Demo description | topics: a, b, c -->\n# Demo\n",
                encoding="utf-8",
            )
            meta = push.parse_repo_about(readme)
            self.assertIsNotNone(meta)
            self.assertEqual(meta["description"], "Demo description")
            self.assertEqual(meta["topics"], ["a", "b", "c"])

            repo = root / "repo"
            repo.mkdir()
            (repo / ".git").mkdir()
            (repo / "README.md").write_text(readme.read_text(encoding="utf-8"), encoding="utf-8")
            fake = SimpleNamespace(returncode=0, stdout="", stderr="")
            with mock.patch.object(push.subprocess, "run", return_value=fake) as run:
                first = push.sync_repo_about(repo)
                second = push.sync_repo_about(repo)
            self.assertTrue(first)
            self.assertFalse(second)
            self.assertEqual(run.call_count, 1)
            self.assertTrue((repo / ".git" / ".about_hash").is_file())

            symbols = root / "handoff" / "SYMBOLS.md"
            symbols.parent.mkdir(parents=True, exist_ok=True)
            symbols.write_text(
                "# SYMBOLS.md\n"
                "- C:push — desc;Func(a,b);Helper(c)\n"
                "- C:repo_index — desc;Index(d)\n",
                encoding="utf-8",
            )
            root_readme = root / "README.md"
            root_readme.write_text(
                "![MODULES: 0](badge)\n![SYMBOLS: 0](badge)\n",
                encoding="utf-8",
            )
            with mock.patch.object(push, "ROOT", root), mock.patch("builtins.print"):
                changed = push.update_symbol_badges(symbols)
            text = root_readme.read_text(encoding="utf-8")
            self.assertTrue(changed)
            self.assertIn("MODULES: 2", text)
            self.assertIn("SYMBOLS: 3", text)


class AutoBackupLinuxTestCase(unittest.TestCase):
    """Git-синхронизация одинаково работает на Windows и Linux."""

    def test_run_git_uses_creationflags_only_on_windows(self):
        """CREATE_NO_WINDOW нет на Linux: флаг выставляется только на win32."""
        captured = []

        def fake_run(cmd, **kwargs):
            captured.append(kwargs)
            return SimpleNamespace(returncode=0, stdout="", stderr="")

        with mock.patch.object(auto_backup.sys, "platform", "linux"), \
                mock.patch.object(auto_backup.subprocess, "run", side_effect=fake_run):
            auto_backup.run_git(["status"])
        self.assertNotIn("creationflags", captured[0])
        self.assertGreater(captured[0]["timeout"], 0)

        with mock.patch.object(auto_backup.sys, "platform", "win32"), \
                mock.patch.object(auto_backup.subprocess, "run", side_effect=fake_run):
            auto_backup.run_git(["status"])
        self.assertEqual(captured[1]["creationflags"], 0x08000000)

    def test_run_git_waits_for_index_lock_before_start(self):
        """Чужой index.lock: ждём до 10 с и только потом выполняем git."""
        repo = Path(tempfile.mkdtemp())
        (repo / ".git").mkdir()
        lock = repo / ".git" / "index.lock"
        lock.write_text("other process", encoding="utf-8")
        calls = []

        def fake_run(cmd, **kwargs):
            calls.append((cmd, lock.exists()))
            lock.unlink(missing_ok=True)
            return SimpleNamespace(returncode=0, stdout="", stderr="")

        with mock.patch.object(auto_backup.subprocess, "run", side_effect=fake_run), \
                mock.patch.object(auto_backup, "GIT_LOCK_WAIT_SEC", 0.2), \
                mock.patch.object(auto_backup.time, "sleep",
                                  side_effect=lambda _: lock.unlink(missing_ok=True)):
            code, _, _ = auto_backup.run_git(["status"], cwd=repo)
        self.assertEqual(code, 0)
        self.assertEqual(len(calls), 1)
        self.assertIn(Path(calls[0][0][0]).name.lower(), {"git", "git.exe"})
        self.assertFalse(calls[0][1])

    def test_run_git_skips_when_index_lock_survives_wait(self):
        """Если лок не снялся за 10 с — команда не запускается, но и не падает."""
        repo = Path(tempfile.mkdtemp())
        (repo / ".git").mkdir()
        (repo / ".git" / "index.lock").write_text("stuck", encoding="utf-8")
        calls = []

        with mock.patch.object(auto_backup.subprocess, "run",
                               side_effect=lambda *a, **k: calls.append(a)), \
                mock.patch.object(auto_backup, "GIT_LOCK_WAIT_SEC", 0.05):
            code, _, err = auto_backup.run_git(["status"], cwd=repo)
        self.assertEqual(code, 75)
        self.assertIn("lock", err)
        self.assertEqual(calls, [])

    def test_shared_lock_is_safe_on_stale_lock(self):
        """Омертвевший .git_sync.lock снимается, живой — ждёт и уходит."""
        with tempfile.TemporaryDirectory() as tmp:
            lock = Path(tmp) / ".git_sync.lock"
            stale = time.time() - auto_backup.GIT_SYNC_LOCK_STALE_SEC - 10
            lock.write_text("dead pid", encoding="utf-8")
            os.utime(lock, (stale, stale))
            with mock.patch.object(auto_backup, "GIT_SYNC_LOCK", lock), \
                    mock.patch.object(auto_backup, "GIT_SYNC_LOCK_STALE_SEC", 0):
                with auto_backup._git_operation(timeout=1) as ready:
                    self.assertTrue(ready)
                    self.assertNotEqual(lock.read_text(encoding="utf-8"), "dead pid")
            self.assertFalse(lock.exists())
            lock.write_text("live pid", encoding="utf-8")
            with mock.patch.object(auto_backup, "GIT_SYNC_LOCK", lock), \
                    mock.patch.object(auto_backup.time, "sleep"):
                with auto_backup._git_operation(timeout=0) as ready:
                    self.assertFalse(ready)
            self.assertTrue(lock.exists())

    def test_git_timeout_marks_nested_repo_failed(self):
        """Таймаут push не роняет синхронизацию, а возвращает false."""
        def fake_run_git(args, cwd=None, timeout=None):
            if args and args[0] == "push":
                return 124, "", "таймаут git"
            if args and args[0] == "remote":
                return 0, "origin\n", ""
            return 0, "", ""

        with mock.patch.object(auto_backup, "run_git", side_effect=fake_run_git):
            ok = auto_backup.sync_repo(Path("/tmp/repo"), "msg")
        self.assertFalse(ok)


class PushResilienceTestCase(unittest.TestCase):
    """Пуш: таймауты и отказ одного репозитория не блокируют остальные."""

    def test_run_translates_timeout_to_runtime_error(self):
        """subprocess.TimeoutExpired не уходит наружу голым исключением."""
        with mock.patch.object(push.subprocess, "run",
                               side_effect=subprocess.TimeoutExpired("git push", 120)):
            with self.assertRaises(RuntimeError) as caught:
                push.run(["git", "push"])
        self.assertIn("таймаут", str(caught.exception))

    def test_root_push_timeout_does_not_skip_nested_repos(self):
        """При таймауте корня вложенные репозитории всё равно синхронизируются."""
        def fake_run(cmd, **kwargs):
            if cmd == ["git", "push"]:
                raise RuntimeError("git push завершилось по таймауту (120с)")
            return SimpleNamespace(returncode=0, stdout="", stderr="")

        nested = mock.Mock(return_value=[("tg_control", True), ("downloads_cleaner", True)])
        with mock.patch.dict(sys.modules, {"auto_backup": auto_backup, "repo_index": repo_index}), \
                mock.patch.object(auto_backup, "generate_repo_map",
                                  return_value=push.ROOT / "handoff" / "REPO_MAP.md"), \
                mock.patch.object(repo_index, "generate_symbols",
                                  return_value=push.ROOT / "handoff" / "SYMBOLS.md"), \
                mock.patch.object(auto_backup, "sync_nested_repos", nested), \
                mock.patch.object(auto_backup, "update_showcase_counter",
                                  return_value={"just_notified": False}), \
                mock.patch.object(push, "update_symbol_badges", return_value=[]), \
                mock.patch.object(push, "sync_all_repo_about", return_value=[]), \
                mock.patch.object(push, "run", side_effect=fake_run), \
                mock.patch.object(push.subprocess, "run",
                                  return_value=SimpleNamespace(returncode=0, stdout="", stderr="")), \
                mock.patch("builtins.print"):
            code = push.main(["msg"])

        self.assertEqual(code, 1)
        nested.assert_called_once()

    def test_push_regenerates_symbol_index_before_git_add(self):
        """Индекс обновляется до git add, поэтому SYMBOLS.md попадает в коммит."""
        calls = []

        def fake_run(cmd, **kwargs):
            calls.append(("git", tuple(cmd)))
            return SimpleNamespace(returncode=0, stdout="", stderr="")

        def fake_symbols(root):
            calls.append(("symbols", root))
            return push.ROOT / "handoff" / "SYMBOLS.md"

        nested = mock.Mock(return_value=[])
        with mock.patch.dict(sys.modules, {"auto_backup": auto_backup, "repo_index": repo_index}), \
                mock.patch.object(auto_backup, "generate_repo_map",
                                  return_value=push.ROOT / "handoff" / "REPO_MAP.md"), \
                mock.patch.object(repo_index, "generate_symbols", side_effect=fake_symbols), \
                mock.patch.object(auto_backup, "sync_nested_repos", nested), \
                mock.patch.object(auto_backup, "update_showcase_counter",
                                  return_value={"just_notified": False}), \
                mock.patch.object(push, "update_symbol_badges", return_value=[]), \
                mock.patch.object(push, "sync_all_repo_about", return_value=[]), \
                mock.patch.object(push, "_get_git_diff_stats", return_value=(10, 500)), \
                mock.patch.object(push, "run", side_effect=fake_run), \
                mock.patch.object(push.subprocess, "run",
                                  return_value=SimpleNamespace(returncode=0, stdout="", stderr="")), \
                mock.patch("builtins.print"):
            code = push.main(["msg"])

        self.assertEqual(code, 0)
        self.assertIn(("symbols", push.ROOT), calls)
        self.assertLess(calls.index(("symbols", push.ROOT)),
                        calls.index(("git", ("git", "add", "-A"))))


class RedPushCacheHintTestCase(unittest.TestCase):
    """--red пуш напоминает обновить горячий кэш, если он не менялся."""

    def _run_push(self, commit_files):
        def fake_run(cmd, **kwargs):
            quiet = cmd == ["git", "diff", "--cached", "--quiet"]
            return SimpleNamespace(returncode=1 if quiet else 0, stdout="", stderr="")

        def fake_subprocess_run(cmd, **kwargs):
            stdout = ""
            if list(cmd[:2]) == ["git", "show"]:
                stdout = "\n".join(commit_files) + "\n"
            return SimpleNamespace(returncode=0, stdout=stdout, stderr="")

        nested = mock.Mock(return_value=[])
        with mock.patch.dict(sys.modules, {"auto_backup": auto_backup, "repo_index": repo_index}), \
                mock.patch.object(push, "_get_git_diff_stats", return_value=(10, 500)), \
                mock.patch.object(push, "collect_test_counts", return_value={}), \
                mock.patch.object(push, "update_test_badges", return_value=[]), \
                mock.patch.object(auto_backup, "generate_repo_map",
                                  return_value=push.ROOT / "handoff" / "REPO_MAP.md"), \
                mock.patch.object(repo_index, "generate_symbols",
                                  return_value=push.ROOT / "handoff" / "SYMBOLS.md"), \
                mock.patch.object(push, "update_symbol_badges", return_value=[]), \
                mock.patch.object(push, "sync_all_repo_about", return_value=[]), \
                mock.patch.object(auto_backup, "sync_nested_repos", nested), \
                mock.patch.object(auto_backup, "update_showcase_counter",
                                  return_value={"just_notified": False}), \
                mock.patch.object(push, "run", side_effect=fake_run), \
                mock.patch.object(push.subprocess, "run", side_effect=fake_subprocess_run), \
                mock.patch("builtins.print") as printed:
            code = push.main(["msg", "--red"])
        return code, "\n".join(str(call.args[0]) for call in printed.call_args_list)

    def test_red_push_hints_when_hot_cache_not_in_commit(self):
        """Крупный пуш без правки кэша — печатается короткий совет."""
        code, report = self._run_push(["core/push.py"])
        self.assertEqual(code, 0)
        self.assertIn(push.RED_CACHE_HINT, report)

    def test_red_push_is_quiet_when_hot_cache_updated(self):
        """Если PROJECT_CONTEXT.md вошёл в коммит, совет не нужен."""
        code, report = self._run_push(["core/push.py", "handoff/PROJECT_CONTEXT.md"])
        self.assertEqual(code, 0)
        self.assertNotIn("Прошёл крупный --red пуш", report)


class AhkTrayAuditTestCase(unittest.TestCase):
    """Статический аудит AHK v2: синтаксис, пути, трей и защита от дублей."""

    @classmethod
    def setUpClass(cls):
        cls.source = (push.ROOT / "core" / "screenshot.ahk").read_text(encoding="utf-8")

    def test_header_and_no_legacy_com(self):
        self.assertIn("#Requires AutoHotkey v2.0", self.source)
        self.assertIn("#SingleInstance Force", self.source)
        self.assertIn("Persistent()", self.source)
        self.assertNotRegex(self.source, r'ComObject\(\s*["\']Winmgmts', re.I)
        self.assertIn('ComObjGet("winmgmts:")', self.source)
        self.assertEqual(self.source.count("{"), self.source.count("}"))

    def test_all_tray_callbacks_are_defined(self):
        entries = re.findall(r'A_TrayMenu\.Add\("([^"]+)",\s*(\w+)\)', self.source)
        self.assertGreaterEqual(len(entries), 8)
        labels = [label for label, _ in entries]
        for expected in ("Перезапустить TG-бота", "Git Push (репозитории)",
                         "Разобрать Загрузки"):
            self.assertIn(expected, labels)
        for _, func in entries:
            self.assertRegex(self.source, rf"(?m)^{func}\(\*\)\s*\{{")

    def test_referenced_python_and_scripts_exist(self):
        # Значения бывают абсолютными и собранными из ROOT + Relative\Path.
        variables = {name: (bool(prefix), value) for name, prefix, value in
                     re.findall(r'global (\w+) := (ROOT )?"([^"]+)"', self.source)}
        root = Path(variables["ROOT"][1])

        def resolved(name):
            derived, value = variables[name]
            return root / value.lstrip("\\") if derived else Path(value)

        self.assertTrue(resolved("PYTHONW").is_file())
        self.assertTrue(resolved("VENV_PYTHONW").is_file())
        expected = {
            "BACKUP_PY": "core/auto_backup.py",
            "PUSH_PY": "core/push.py",
            "CLEANER_PY": "projects/downloads_cleaner/cleaner.py",
            "WATCHDOG_PY": "projects/tg_control/src/watchdog.py",
            "START_VBS": "projects/tg_control/start_bot.vbs",
        }
        for name, rel in expected.items():
            self.assertIn(name, variables)
            self.assertEqual(resolved(name), root / rel)
            self.assertTrue((root / rel).is_file(), name)

    def test_tray_actions_are_throttled_and_duplicate_safe(self):
        for func in ("BackupAndPush", "PushRepo", "SortDownloads", "RestartTgBot"):
            with self.subTest(func=func):
                body = re.search(rf"(?ms)^{func}\(\*\)\s*\{{(.*?)\n\}}", self.source)
                self.assertIsNotNone(body)
                body = body.group(1)
                self.assertIn("AllowAction(", body)


class ShowcaseCounterTestCase(unittest.TestCase):
    """Юнит-тесты счётчика ТО витрины: 15 коммитов — напоминание владельцу в Telegram."""

    @staticmethod
    def _root() -> Path:
        return Path(__file__).resolve().parents[1]

    def _write_counter(self, root: Path, state: dict) -> None:
        import json
        counter_path = root / "handoff" / ".showcase_counter.json"
        counter_path.parent.mkdir(parents=True, exist_ok=True)
        with open(counter_path, "w", encoding="utf-8") as f:
            json.dump(state, f)

    def test_counter_threshold_constant(self):
        """Порог уведомления — 15 коммитов."""
        from auto_backup import SHOWCASE_THRESHOLD
        self.assertEqual(SHOWCASE_THRESHOLD, 15)

    def test_counter_cooldown_days(self):
        """Кулдаун уведомлений — 7 дней."""
        from auto_backup import SHOWCASE_COOLDOWN_DAYS
        self.assertEqual(SHOWCASE_COOLDOWN_DAYS, 7)

    def test_counter_readme_touch_resets_to_zero(self):
        """Коммит, затронувший README.md, сбрасывает счётчик в 0."""
        from auto_backup import update_showcase_counter
        import tempfile

        def git_runner(args, **kwargs):
            if args[:2] == ["rev-parse", "HEAD"]:
                return (0, "abc\n", "")
            if args[:2] == ["rev-list", "--reverse"]:
                return (0, "sha1\n", "")
            if args and args[0] == "diff-tree":
                return (0, "README.md\n", "")
            return (0, "", "")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            (tmp_root / ".git").mkdir()
            counter_path = tmp_root / "handoff" / ".showcase_counter.json"
            self._write_counter(tmp_root, {
                "version": 1, "count": 99,
                "heads": {"root": "base0"}, "just_notified": False,
                "last_notified_at": None, "last_attempt_at": None,
            })
            state = update_showcase_counter(
                tmp_root, path=counter_path, git_runner=git_runner)
        self.assertEqual(state["count"], 0)

    def test_counter_increment_without_readme(self):
        """Коммиты без изменения README увеличивают счётчик."""
        from auto_backup import update_showcase_counter
        import tempfile

        def git_runner(args, **kwargs):
            if args[:2] == ["rev-parse", "HEAD"]:
                return (0, "abc\n", "")
            if args[:2] == ["rev-list", "--reverse"]:
                return (0, "sha1\nsha2\nsha3\n", "")
            if args and args[0] == "diff-tree":
                return (0, "some_other_file.py\n", "")
            return (0, "", "")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            (tmp_root / ".git").mkdir()
            counter_path = tmp_root / "handoff" / ".showcase_counter.json"
            self._write_counter(tmp_root, {
                "version": 1, "count": 0,
                "heads": {"root": "base0"}, "just_notified": False,
                "last_notified_at": None, "last_attempt_at": None,
            })
            state = update_showcase_counter(
                tmp_root, path=counter_path, git_runner=git_runner)
            self.assertEqual(state["count"], 3)

    def test_counter_cooldown_blocks_early_notification(self):
        """Не чаще раза в 7 дней — уведомление не отправляется."""
        from auto_backup import update_showcase_counter
        from datetime import datetime, timezone, timedelta
        import tempfile

        since = (datetime.now(timezone.utc) - timedelta(days=3)).isoformat()

        def git_runner(args, **kwargs):
            return (0, "", "")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            (tmp_root / ".git").mkdir()
            counter_path = tmp_root / "handoff" / ".showcase_counter.json"
            self._write_counter(tmp_root, {
                "version": 1, "count": 15,
                "heads": {}, "just_notified": False,
                "last_notified_at": since, "last_attempt_at": None,
            })
            state = update_showcase_counter(
                tmp_root, path=counter_path, git_runner=git_runner)
        self.assertFalse(state.get("just_notified"))
        self.assertEqual(state["count"], 15)

    def test_counter_uses_notifier_and_resets(self):
        """При подходящем к уведомлению — вызывает notifier и сбрасывает счёт."""
        from auto_backup import update_showcase_counter
        from datetime import datetime, timezone
        import tempfile

        sent = {"ok": False}

        def notifier(text):
            sent["ok"] = True
            return True

        def git_runner(args, **kwargs):
            return (0, "", "")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            (tmp_root / ".git").mkdir()
            counter_path = tmp_root / "handoff" / ".showcase_counter.json"
            self._write_counter(tmp_root, {
                "version": 1, "count": 15,
                "heads": {}, "just_notified": False,
                "last_notified_at": None, "last_attempt_at": None,
            })
            state = update_showcase_counter(
                tmp_root, path=counter_path, git_runner=git_runner,
                notifier=notifier, now=datetime.now(timezone.utc),
            )
        self.assertTrue(sent["ok"])
        self.assertTrue(state["just_notified"])
        self.assertEqual(state["count"], 0)

    def test_counter_state_prevents_duplicate_notifications(self):
        """Единый last_notified_at: второй пуш (root + nested) молчит."""
        import tempfile
        from datetime import datetime, timezone
        from auto_backup import update_showcase_counter

        sent = {"ok": False}

        def notifier(text):
            sent["ok"] = True
            return True

        def git_runner(args, **kwargs):
            return (0, "", "")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            (tmp_root / ".git").mkdir()
            counter_path = tmp_root / "handoff" / ".showcase_counter.json"
            self._write_counter(tmp_root, {
                "version": 1, "count": 15,
                "heads": {}, "just_notified": False,
                "last_notified_at": None, "last_attempt_at": None,
            })
            first = update_showcase_counter(
                tmp_root, path=counter_path, git_runner=git_runner,
                notifier=notifier, now=datetime.now(timezone.utc),
            )
            self.assertTrue(sent["ok"])
            sent["ok"] = False
            # Следующий пуш другого репозитория видит свежий last_notified_at.
            self._write_counter(tmp_root, dict(first, count=15))
            second = update_showcase_counter(
                tmp_root, path=counter_path, git_runner=git_runner,
                notifier=notifier, now=datetime.now(timezone.utc),
            )
        self.assertFalse(sent["ok"])
        self.assertEqual(second["count"], 15)

    def test_guest_preview_blocks_notification(self):
        """Гостевой просмотр у владельца откладывает напоминание."""
        import tempfile
        import auto_backup as boot_module
        from auto_backup import update_showcase_counter

        sent = {"ok": False}

        def notifier(text):
            sent["ok"] = True
            return True

        def git_runner(args, **kwargs):
            return (0, "", "")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            (tmp_root / ".git").mkdir()
            counter_path = tmp_root / "handoff" / ".showcase_counter.json"
            self._write_counter(tmp_root, {
                "version": 1, "count": 15,
                "heads": {}, "just_notified": False,
                "last_notified_at": None, "last_attempt_at": None,
            })
            with mock.patch.object(boot_module, "_showcase_is_guest_preview_active",
                                   return_value=True):
                state = update_showcase_counter(
                    tmp_root, path=counter_path, git_runner=git_runner,
                    notifier=notifier)
        self.assertFalse(sent["ok"])
        self.assertEqual(state["count"], 15)

    def test_missing_counter_initializes_heads_without_history(self):
        """Нет файла счётчика: пишем текущие HEAD и count 0, историю не считаем."""
        import tempfile
        from auto_backup import update_showcase_counter

        sent = {"ok": False}
        rev_list_calls = {"n": 0}

        def notifier(text):
            sent["ok"] = True
            return True

        def git_runner(args, **kwargs):
            if args[:2] == ["rev-parse", "HEAD"]:
                return (0, "abc123\n", "")
            if args[:2] == ["rev-list", "--reverse"]:
                rev_list_calls["n"] += 1
                return (0, "\n".join(f"sha{i}" for i in range(50)), "")
            if args[:2] == ["diff-tree"]:
                return (0, "core/addon.py\n", "")
            return (0, "", "")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            (tmp_root / ".git").mkdir()
            counter_path = tmp_root / "handoff" / ".showcase_counter.json"
            self.assertFalse(counter_path.exists())
            state = update_showcase_counter(
                tmp_root, path=counter_path, git_runner=git_runner,
                notifier=notifier)
            self.assertTrue(counter_path.exists())
        self.assertFalse(sent["ok"])
        self.assertEqual(state["count"], 0)
        self.assertEqual(state["heads"], {"root": "abc123"})
        self.assertEqual(rev_list_calls["n"], 0)

    def test_empty_stored_heads_do_not_backfill_history(self):
        """Пустые heads в старом файле: только запоминаем HEAD, не считаем всё."""
        import tempfile
        from auto_backup import update_showcase_counter

        sent = {"ok": False}
        rev_list_calls = {"n": 0}

        def notifier(text):
            sent["ok"] = True
            return True

        def git_runner(args, **kwargs):
            if args[:2] == ["rev-parse", "HEAD"]:
                return (0, "def456\n", "")
            if args[:2] == ["rev-list", "--reverse"]:
                rev_list_calls["n"] += 1
                return (0, "\n".join(f"sha{i}" for i in range(50)), "")
            if args[:2] == ["diff-tree"]:
                return (0, "core/addon.py\n", "")
            return (0, "", "")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            (tmp_root / ".git").mkdir()
            counter_path = tmp_root / "handoff" / ".showcase_counter.json"
            self._write_counter(tmp_root, {
                "version": 1, "count": 0, "heads": {},
                "just_notified": False,
                "last_notified_at": None, "last_attempt_at": None,
            })
            state = update_showcase_counter(
                tmp_root, path=counter_path, git_runner=git_runner,
                notifier=notifier)
        self.assertFalse(sent["ok"])
        self.assertEqual(state["count"], 0)
        self.assertEqual(state["heads"], {"root": "def456"})
        self.assertEqual(rev_list_calls["n"], 0)

    def test_new_commits_are_counted_only_after_head_is_known(self):
        """После первого запуска новые коммиты считаются как обычно."""
        import tempfile
        from auto_backup import update_showcase_counter

        def git_runner(args, **kwargs):
            if args[:2] == ["rev-parse", "HEAD"]:
                return (0, "head2\n", "")
            if args[:2] == ["rev-list", "--reverse"]:
                return (0, "sha1\nsha2\n", "")
            if args[:2] == ["diff-tree"]:
                return (0, "core/addon.py\n", "")
            return (0, "", "")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            (tmp_root / ".git").mkdir()
            counter_path = tmp_root / "handoff" / ".showcase_counter.json"
            self._write_counter(tmp_root, {
                "version": 1, "count": 0, "heads": {"root": "head1"},
                "just_notified": False,
                "last_notified_at": None, "last_attempt_at": None,
            })
            state = update_showcase_counter(
                tmp_root, path=counter_path, git_runner=git_runner)
        self.assertEqual(state["count"], 2)

    def test_counter_cwd_independent_and_epoch_cooldown(self):
        """Чужой cwd (System32) не влияет на путь; повтор блокируется по time.time()."""
        from auto_backup import (SHOWCASE_COOLDOWN_SEC, SHOWCASE_COUNTER_PATH,
                                 update_showcase_counter)

        expected = Path(__file__).resolve().parents[1] / "handoff" / ".showcase_counter.json"
        self.assertEqual(Path(SHOWCASE_COUNTER_PATH), expected)
        self.assertTrue(Path(SHOWCASE_COUNTER_PATH).is_absolute())

        sent, saved_at_send = [], []
        now_epoch = 1_800_000_000.0

        def git_runner(args, **kwargs):
            return (0, "", "")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp) / "repo"
            (tmp_root / ".git").mkdir(parents=True)
            counter = tmp_root / "handoff" / ".showcase_counter.json"
            counter.parent.mkdir(parents=True)

            def seed(count, last_notified):
                counter.write_text(json.dumps({
                    "version": 1, "count": count, "heads": {},
                    "just_notified": False,
                    "last_notified_at": last_notified,
                    "last_attempt_at": None}), encoding="utf-8")

            def notifier(text):
                sent.append(text)
                saved_at_send.append(json.loads(
                    counter.read_text(encoding="utf-8"))["last_notified_at"])
                return True

            seed(15, None)
            foreign_cwd = os.getcwd()
            os.chdir(tmp)  # как Планировщик Windows: cwd = System32
            try:
                with mock.patch.object(time, "time", return_value=now_epoch):
                    first = update_showcase_counter(
                        tmp_root, path=counter, git_runner=git_runner,
                        notifier=notifier)
                    seed(15, now_epoch)  # 15 новых коммитов, метка та же
                    again = update_showcase_counter(
                        tmp_root, path=counter, git_runner=git_runner,
                        notifier=notifier)
                with mock.patch.object(time, "time",
                                       return_value=now_epoch + SHOWCASE_COOLDOWN_SEC):
                    seed(15, now_epoch)
                    third = update_showcase_counter(
                        tmp_root, path=counter, git_runner=git_runner,
                        notifier=notifier)
            finally:
                os.chdir(foreign_cwd)

        self.assertEqual(saved_at_send[0], now_epoch)  # метка записана ДО отправки
        self.assertEqual(len(sent), 2)  # сейчас и ровно через 604800 с
        self.assertTrue(first["just_notified"])
        self.assertFalse(again["just_notified"])
        self.assertTrue(third["just_notified"])

    def test_send_showcase_notice_no_telegram(self):
        """send_showcase_notice не падает без моста и токена."""
        from auto_backup import send_showcase_notice

        def fake_urlopen(url, **kwargs):
            raise OSError("bridge down")

        result = send_showcase_notice(
            "тест",
            urlopen=fake_urlopen,
            env_get=lambda name, default=None: default,
        )
        self.assertFalse(result)


if __name__ == "__main__":
    unittest.main()
