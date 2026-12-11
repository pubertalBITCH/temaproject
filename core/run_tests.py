"""Единый быстрый раннер всех тестов КОСМОДРОМА.

Контракт: main(argv=None) -> int (0 — все наборы зелёные, 1 — есть падения);
run_suite(name, rel_path) -> bool. Запускает unittest discover для core,
projects/<project>/tests и projects/downloads_cleaner/tests одним вызовом.
Кроссплатформенный: без шелла, на Windows — без мигающей консоли.
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CREATE_NO_WINDOW = 0x08000000


def _discover_suites() -> tuple[tuple[str, str], ...]:
    """?????????? core + ??? projects/*/tests, ??????????????? ?? ?????."""
    suites: list[tuple[str, str]] = [("core", "tests")]
    projects_dir = ROOT / "projects"
    if projects_dir.is_dir():
        for child in sorted(projects_dir.iterdir()):
            tests_dir = child / "tests"
            if child.is_dir() and tests_dir.is_dir():
                suites.append((child.name, f"projects/{child.name}/tests"))
    return tuple(suites)


SUITES = _discover_suites()


def _summary(proc: subprocess.CompletedProcess) -> str:
    """Достать «Ran N tests | OK» даже если тест напечатал в stdout после сводки."""
    lines = [line.strip() for line in (proc.stderr or "").splitlines() if line.strip()]
    if not any(line.startswith("Ran ") for line in lines):
        lines = [line.strip() for line in (proc.stdout or "").splitlines() if line.strip()]
    ran = next((i for i, line in enumerate(lines) if line.startswith("Ran ")), None)
    if ran is not None:
        return " | ".join(lines[ran:ran + 2])
    return " | ".join(lines[-2:]) or "без вывода"


def run_suite(name: str, rel_path: str) -> bool:
    """Прогнать один набор тестов; вернуть True при успехе."""
    cmd = [sys.executable, "-m", "unittest", "discover", "-s", rel_path]
    kwargs = {"cwd": ROOT, "capture_output": True, "text": True}
    if sys.platform == "win32":
        kwargs["creationflags"] = CREATE_NO_WINDOW
    try:
        proc = subprocess.run(cmd, **kwargs)
    except (OSError, subprocess.SubprocessError) as e:
        print(f"[FAIL] {name}: не удалось запустить — {e}")
        return False

    ok = proc.returncode == 0
    label = "OK" if ok else "FAIL"
    summary = _summary(proc)
    print(f"[{label}] {name}: {summary}")
    if not ok:
        if proc.stdout:
            print(proc.stdout, end="" if proc.stdout.endswith("\n") else "\n")
        if proc.stderr:
            print(proc.stderr, end="" if proc.stderr.endswith("\n") else "\n")
    return ok


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if "--help" in args:
        print("Использование: python core/run_tests.py")
        return 0
    suites = _discover_suites()
    passed = sum(run_suite(name, path) for name, path in suites)
    print(f"Итого: {passed}/{len(suites)} наборов зелёные")
    return 0 if passed == len(suites) else 1


if __name__ == "__main__":
    sys.exit(main())
