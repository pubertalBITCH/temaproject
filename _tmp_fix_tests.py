from pathlib import Path
import re

p = Path("tests/test_core_tooling.py")
t = p.read_text(encoding="utf-8")

# 1) RepoIndexTestCase.build_index test
m = re.search(r'    def test_build_index_extracts_purposes_and_public_signatures\(self\):.*?(?=\n    def test_generate_symbols_writes_file)', t, re.S)
assert m, 'not found'
new = r'''    def test_build_index_extracts_purposes_and_public_signatures(self):
        """One line per module: first docstring line + public symbols (core only)."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._fixture(root)
            text = repo_index.build_index(root)
            self.assertIn("## C — core/*.py", text)
            self.assertIn("- C:alpha —", text)
            self.assertIn("Public(run)", text)
            self.assertIn("fetch(url,*rest,retries,**opts)", text)
            self.assertIn("stream(chunk)", text)
            self.assertNotIn("_hidden", text)
            self.assertNotIn("_private", text)
            self.assertIn("- C:broken —", text)
            self.assertNotIn("ignored", text)
            self.assertNotIn("tests/x.py", text)
            # projects/* are separate repos, core index must not include them
            self.assertNotIn("services/radar", text)
            self.assertNotIn("downloads_cleaner", text)
'''
t = t[:m.start()] + new + t[m.end():]

# 2) generate_symbols_writes_file
m = re.search(r'    def test_generate_symbols_writes_file\(self\):.*?(?=\n\nclass )', t, re.S)
assert m, 'not found2'
new = r'''    def test_generate_symbols_writes_file(self):
        """generate_symbols() writes handoff/SYMBOLS.md and returns its path."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._fixture(root)
            target = repo_index.generate_symbols(root)
            self.assertEqual(target, root / "handoff" / "SYMBOLS.md")
            self.assertTrue(target.is_file())
            text = target.read_text(encoding="utf-8")
            self.assertIn("## C — core/*.py", text)
            self.assertNotIn("projects/sample_project", text)
'''
t = t[:m.start()] + new + t[m.end():]

# 3) RepoMap test - projects excluded
t = t.replace('self.assertIn("`projects/demo/mod.py` — Демо-модуль проекта.", text)',
              'self.assertNotIn("`projects/demo/mod.py`", text)  # projects/* excluded from core map')

# 4) RunTests main test - patch _discover_suites
m = re.search(r'    def test_main_runs_all_suites_and_prints_summary\(self\):.*?(?=\n    def test_failed_suite_returns_nonzero)', t, re.S)
assert m, 'not found3'
new = r'''    def test_main_runs_all_suites_and_prints_summary(self):
        """main() runs all suites and prints per-suite summary."""
        calls = []

        def fake_run(cmd, **kwargs):
            suite = cmd[cmd.index("-s") + 1]
            calls.append(suite)
            return self._proc(0, "Ran 4 tests in 0.01s\nOK")

        suites = (("core", "tests"), ("sample_project", "projects/sample_project/tests"),
                  ("downloads_cleaner", "projects/downloads_cleaner/tests"))
        with mock.patch.object(run_tests, "_discover_suites", return_value=suites), \
                mock.patch.object(run_tests.subprocess, "run", side_effect=fake_run), \
                mock.patch.object(sys, "platform", "linux"), \
                mock.patch("sys.stdout", new_callable=io.StringIO) as out:
            code = run_tests.main([])
        report = out.getvalue()
        self.assertEqual(code, 0)
        self.assertEqual(calls, ["tests", "projects/sample_project/tests",
                                 "projects/downloads_cleaner/tests"])
        self.assertIn("[OK] core: Ran 4 tests in 0.01s | OK", report)
        self.assertIn("[OK] sample_project: Ran 4 tests in 0.01s | OK", report)
        self.assertIn("[OK] downloads_cleaner: Ran 4 tests in 0.01s | OK", report)
        self.assertIn("3/3", report)
'''
t = t[:m.start()] + new + "\n" + t[m.end():]

# 5) failed suite test
m = re.search(r'    def test_failed_suite_returns_nonzero\(self\):.*?(?=\n    def test_oserror)', t, re.S)
assert m, 'not found4'
new = r'''    def test_failed_suite_returns_nonzero(self):
        """Any failed suite makes overall exit code non-zero."""

        def fake_run(cmd, **kwargs):
            suite = cmd[cmd.index("-s") + 1]
            if suite == "projects/downloads_cleaner/tests":
                return self._proc(1, "FAILED (failures=1)")
            return self._proc(0, "Ran 4 tests in 0.01s\nOK")

        suites = (("core", "tests"), ("downloads_cleaner", "projects/downloads_cleaner/tests"),
                  ("sample_project", "projects/sample_project/tests"))
        with mock.patch.object(run_tests, "_discover_suites", return_value=suites), \
                mock.patch.object(run_tests.subprocess, "run", side_effect=fake_run), \
                mock.patch.object(sys, "platform", "linux"), \
                mock.patch("sys.stdout", new_callable=io.StringIO) as out:
            code = run_tests.main([])
        report = out.getvalue()
        self.assertEqual(code, 1)
        self.assertIn("[FAIL] downloads_cleaner:", report)
        self.assertIn("[OK] sample_project:", report)
        self.assertIn("2/3", report)
'''
t = t[:m.start()] + new + "\n" + t[m.end():]

# 6) AHK referenced files - project paths may be absent in clean core checkout
m = re.search(r'    def test_referenced_python_and_scripts_exist\(self\):.*?(?=\n    def test_)', t, re.S)
assert m, 'not found5'
new = r'''    def test_referenced_python_and_scripts_exist(self):
        root, text = self._read()
        for name, rel in {
            "WATCHDOG_PY": "projects/my_project/src/watchdog.py",
            "START_VBS": "projects/my_project/start_bot.vbs",
            "HANDOFF_BAT": "core/push.bat",
        }.items():
            match = re.search(rf'^global {re.escape(name)} := (.+)$', text, re.MULTILINE)
            self.assertIsNotNone(match, name)
            self.assertEqual(self._resolve_ahk_path(match.group(1)), rel, name)
            # project paths may be absent in a clean core checkout; core scripts must exist
            if not rel.startswith("projects/"):
                self.assertTrue((root / rel).is_file(), name)
'''
t = t[:m.start()] + new + t[m.end():]

p.write_text(t, encoding="utf-8")
print("ok")
