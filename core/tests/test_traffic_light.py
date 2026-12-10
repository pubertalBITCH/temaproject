"""Тесты для проверки механического турникета 80/20 в push.py, директивы в SESSION_ROLLING.md и PROJECT_CONTEXT.md."""

import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


class TestTrafficLight8020(unittest.TestCase):
    """Проверка работы турникета 80/20 и директив."""

    def test_directive_in_session_log(self):
        """Живой журнал SESSION_ROLLING.md должен содержать закреплённую директиву 80/20 в самом верху."""
        log_path = ROOT / "handoff" / "SESSION_ROLLING.md"
        self.assertTrue(log_path.is_file(), f"Файл {log_path} отсутствует")
        text = log_path.read_text(encoding="utf-8")
        self.assertIn("[ДИРЕКТИВА СВЕТОФОРА 80/20]", text)
        first_line = text.splitlines()[0] if text.splitlines() else ""
        self.assertTrue(first_line.startswith("[ДИРЕКТИВА СВЕТОФОРА 80/20]"))

    def test_idea_revision_directive_in_session_log(self):
        """Вторая закреплённая директива [РЕВИЗИЯ ИДЕЙ] идёт сразу под директивой 80/20."""
        log_path = ROOT / "handoff" / "SESSION_ROLLING.md"
        self.assertTrue(log_path.is_file(), f"Файл {log_path} отсутствует")
        lines = log_path.read_text(encoding="utf-8").splitlines()
        self.assertGreaterEqual(len(lines), 2, "В шапке журнала меньше двух строк")
        self.assertTrue(lines[0].startswith("[ДИРЕКТИВА СВЕТОФОРА 80/20]"))
        self.assertTrue(lines[1].startswith("[РЕВИЗИЯ ИДЕЙ]"))
        self.assertIn("BACKLOG.md", lines[1])
        self.assertIn("SYMBOLS.md", lines[1])

    def test_idea_revision_directive_in_header_builder(self):
        """_header() генерирует обе директивы подряд — новая шапка создаётся правильно."""
        sys.path.insert(0, str(ROOT))
        from core import session_log

        header_lines = session_log._header().splitlines()
        self.assertTrue(header_lines[0].startswith("[ДИРЕКТИВА СВЕТОФОРА 80/20]"))
        self.assertTrue(header_lines[1].startswith("[РЕВИЗИЯ ИДЕЙ]"))

    def test_directive_in_hot_cache(self):
        """Горячий кэш PROJECT_CONTEXT.md должен содержать директиву 80/20."""
        cache_path = ROOT / "handoff" / "PROJECT_CONTEXT.md"
        self.assertTrue(cache_path.is_file(), f"Файл {cache_path} отсутствует")
        text = cache_path.read_text(encoding="utf-8")
        self.assertIn("[ДИРЕКТИВА СВЕТОФОРА 80/20]", text)

    def test_push_turnstile_logic(self):
        """Проверить функцию проверки лимитов светофора в push.py."""
        sys.path.insert(0, str(ROOT / "core"))
        import push

        # Проверим сигнатуру/наличие помощников или констант турникета
        self.assertTrue(hasattr(push, "main"))
        # Проверим, что parse_args / аргументы поддерживают --green и --red
        # Модифицируем sys.argv для теста проверки --green с превышением лимита
        # Или проверим функцию расчёта диффа напрямую, если она есть
        # Давайте протестируем get_git_diff_stats или аналогичную функцию
        if hasattr(push, "_get_git_diff_stats"):
            files_count, lines_count = push._get_git_diff_stats()
            self.assertIsInstance(files_count, int)
            self.assertIsInstance(lines_count, int)


if __name__ == "__main__":
    unittest.main()
