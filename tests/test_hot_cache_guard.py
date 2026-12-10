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


class HotCacheNoPrivateProjectsTestCase(unittest.TestCase):
    """Публичный горячий кэш не должен упоминать закрытые приватные проекты."""

    HOT_CACHE = Path(__file__).parent.parent / "handoff" / "PROJECT_CONTEXT.md"
    PRIVATE_MARKERS = ("tg" + "_control", "tg" + "-control", "vek" + "tor", "BOT" + "_CONTEXT")

    def test_hot_cache_does_not_mention_private_projects(self):
        """В публичном handoff/PROJECT_CONTEXT.md нет названий приватных проектов."""
        self.assertTrue(self.HOT_CACHE.exists(), f"Файл не найден: {self.HOT_CACHE}")
        text = self.HOT_CACHE.read_text(encoding="utf-8").lower()
        for marker in self.PRIVATE_MARKERS:
            with self.subTest(marker=marker):
                self.assertNotIn(
                    marker.lower(),
                    text,
                    f"Приватный проект упомянут в публичном hot cache: {marker}",
                )



class TrackedRepoPrivacyGuardTestCase(unittest.TestCase):
    """???? ????????????? ??????????? ?????? ???? ???????? ?? ????????? ????????."""

    ROOT = Path(__file__).parent.parent
    PRIVATE_MARKERS = ("tg" + "_control", "tg" + "-control", "vek" + "tor", "BOT" + "_CONTEXT")
    # ???? ???? ??? ???????? ??????? ??? ??????-????????, ??????? ????????? ???.
    SELF_REL = "tests/test_hot_cache_guard.py"

    def _tracked_files(self) -> list[str]:
        import subprocess, sys
        kwargs = {"cwd": self.ROOT, "capture_output": True, "text": True}
        if sys.platform == "win32":
            kwargs["creationflags"] = 0x08000000
        res = subprocess.run(["git", "ls-files"], **kwargs)
        self.assertEqual(res.returncode, 0, f"git ls-files failed: {res.stderr}")
        return [line.strip().replace("\\", "/") for line in res.stdout.splitlines() if line.strip()]

    def test_tracked_repo_has_no_private_markers(self):
        """?? ???? ????????????? ???? ?? ?????? ????????? ????????? ???????."""
        offenders: list[str] = []
        for rel in self._tracked_files():
            if rel == self.SELF_REL:
                continue
            path = self.ROOT / rel
            try:
                text = path.read_text(encoding="utf-8", errors="ignore").lower()
            except OSError:
                continue
            for marker in self.PRIVATE_MARKERS:
                if marker.lower() in text:
                    offenders.append(f"{rel} -> {marker}")
        self.assertFalse(offenders, "??????? ????????? ??????? ? ????????????? ??????:\n" + "\n".join(offenders))

if __name__ == "__main__":
    unittest.main()
