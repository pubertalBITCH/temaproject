"""Тест-страж: горячий кэш PROJECT_CONTEXT.md не превышает 32 непустые строки."""

import unittest
from pathlib import Path


class HotCacheLineLimitTestCase(unittest.TestCase):
    """Следит за компактностью горячего кэша проекта."""

    HOT_CACHE = Path(__file__).parent.parent / "handoff" / "PROJECT_CONTEXT.md"
    LIMIT = 32

    def test_hot_cache_does_not_exceed_line_limit(self):
        """Файл существует и содержит не более 32 непустых строк."""
        self.assertTrue(self.HOT_CACHE.exists(), f"Файл не найден: {self.HOT_CACHE}")
        non_empty = [ln for ln in self.HOT_CACHE.read_text(encoding="utf-8").splitlines() if ln.strip()]
        count = len(non_empty)
        self.assertLessEqual(
            count,
            self.LIMIT,
            f"Hot cache exceeds 32 non-empty lines limit (current: {count})",
        )


class HotCacheDirectivesTestCase(unittest.TestCase):
    """Шапка-директива кэша обязательна: случайно удалить её нельзя."""

    HOT_CACHE = Path(__file__).parent.parent / "handoff" / "PROJECT_CONTEXT.md"
    DIRECTIVES = (
        "[ДИРЕКТИВА СВЕТОФОРА 80/20]",
        "[РЕВИЗИЯ ИДЕЙ]",
    )

    def test_required_directives_are_present(self):
        """Обе директивы есть отдельными непустыми строками шапки."""
        self.assertTrue(self.HOT_CACHE.exists(), f"Файл не найден: {self.HOT_CACHE}")
        lines = [line.strip() for line in self.HOT_CACHE.read_text(encoding="utf-8").splitlines()]
        for marker in self.DIRECTIVES:
            with self.subTest(marker=marker):
                self.assertTrue(
                    any(line.startswith(marker) for line in lines),
                    f"Удалена обязательная директива горячего кэша: {marker}",
                )


if __name__ == "__main__":
    unittest.main()
