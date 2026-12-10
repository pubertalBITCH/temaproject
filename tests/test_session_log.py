"""Тесты кольцевого журнала сессий core/session_log.py."""
from __future__ import annotations

import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from core import session_log


class SessionLogTestCase(unittest.TestCase):
    def _log_path(self, tmp: str) -> Path:
        return Path(tmp) / "handoff" / "SESSION_ROLLING.md"

    def test_append_and_fifo_rotation_keeps_last_10(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = self._log_path(tmp)
            for i in range(11):
                session_log.append_entry(
                    project="core",
                    prompt=f"step {i}",
                    result=f"result {i}",
                    files=f"f{i}.py",
                    status="ok",
                    ts=f"2026-05-13 10:{i:02d}",
                    path=log,
                    sanitize=False,
                )
            entries = session_log.read_entries(log)
            self.assertEqual(len(entries), 10)
            # newest on top
            self.assertEqual(entries[0].prompt, "step 10")
            self.assertEqual(entries[-1].prompt, "step 1")
            # first entry was evicted
            prompts = [e.prompt for e in entries]
            self.assertNotIn("step 0", prompts)

    def test_size_limit_trims_old_entries(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = self._log_path(tmp)
            # make entries large but valid
            big = "X" * 180
            for i in range(10):
                session_log.append_entry(
                    project="sample_project",
                    prompt=f"p{i} {big}",
                    result=f"r{i} {big}",
                    files=", ".join([f"projects/sample_project/src/file_{i}_{j}.py" for j in range(4)]),
                    status="tests=ok commit=abc1234",
                    ts=f"2026-05-13 12:{i:02d}",
                    path=log,
                    sanitize=False,
                )
            data = log.read_bytes()
            self.assertLessEqual(len(data), session_log.MAX_BYTES)
            entries = session_log.read_entries(log)
            self.assertGreaterEqual(len(entries), 1)
            self.assertLessEqual(len(entries), 10)
            # newest must survive
            self.assertIn("p9", entries[0].prompt)

    def test_sanitize_masks_env_secrets_and_patterns(self):
        fake_token = "123456789:ABCDEFghijklMNOPQR_stuvwxYZ123456"
        fake_key = "AIzaSyA1234567890abcdefghijklmnopqrs"
        fake_gh = "ghp_1234567890abcdefghijklmnopqrstuvwxyz"
        text = (
            f"token={fake_token} key={fake_key} gh={fake_gh} "
            "password: supersecret123 api_key=leaked-value-999"
        )
        with mock.patch.dict(os.environ, {
            "TELEGRAM_BOT_TOKEN": fake_token,
            "SOME_API_KEY": "leaked-value-999",
        }, clear=False):
            out = session_log.sanitize_text(text)
        self.assertNotIn(fake_token, out)
        self.assertNotIn(fake_key, out)
        self.assertNotIn(fake_gh, out)
        self.assertNotIn("supersecret123", out)
        self.assertNotIn("leaked-value-999", out)
        self.assertIn("***SECRET***", out)

    def test_utf8_roundtrip_and_cli_add(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = self._log_path(tmp)
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = session_log.main([
                    "add",
                    "--project", "sample_project",
                    "--prompt", "Починить кириллицу и emoji 🚀",
                    "--result", "Ок — запись добавлена",
                    "--files", "projects/sample_project/src/bot.py",
                    "--status", "tests=point ok; commit=local",
                    "--ts", "2026-05-13 15:30",
                    "--path", str(log),
                ])
            self.assertEqual(rc, 0)
            raw = log.read_bytes()
            # must be valid utf-8
            text = raw.decode("utf-8")
            self.assertIn("кириллицу", text)
            self.assertIn("🚀", text)
            self.assertIn("### 2026-05-13 15:30 | sample_project", text)
            entries = session_log.read_entries(log)
            self.assertEqual(len(entries), 1)
            self.assertEqual(entries[0].project, "sample_project")
            self.assertEqual(entries[0].status, "tests=point ok; commit=local")

    def test_log_push_event_uses_git_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            log = root / "handoff" / "SESSION_ROLLING.md"
            # mock git outputs: short hash, subject, changed files
            outputs = {
                ("rev-parse", "--short", "HEAD"): "abc1234",
                ("log", "-1", "--pretty=%s"): "Fix rolling log",
                ("diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD"): "core/session_log.py\nhandoff/SESSION_ROLLING.md\n",
            }

            def fake_git(args, cwd):
                return outputs.get(tuple(args), "")

            with mock.patch.object(session_log, "_git_output", side_effect=fake_git):
                entry = session_log.log_push_event(root=root, message="Fix rolling log", status="pushed", path=log)
            self.assertIsNotNone(entry)
            entries = session_log.read_entries(log)
            self.assertEqual(len(entries), 1)
            self.assertEqual(entries[0].project, "core")
            self.assertIn("abc1234", entries[0].result)
            self.assertIn("core/session_log.py", entries[0].files)
            self.assertEqual(entries[0].status, "pushed")

    def test_sanitize_file_writes_masked_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.md"
            dst = Path(tmp) / "out.md"
            secret = "ghp_abcdefghijklmnopqrstuvwxyz123456"
            src.write_text(f"hello {secret}\n", encoding="utf-8")
            out = session_log.sanitize_file(src, dst)
            self.assertNotIn(secret, out)
            self.assertIn("***SECRET***", dst.read_text(encoding="utf-8"))
            # source untouched
            self.assertIn(secret, src.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
