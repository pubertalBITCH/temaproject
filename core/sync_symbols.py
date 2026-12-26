import ast
from pathlib import Path
from datetime import datetime

ROOT = Path(r"C:\WORK\01_PROJECTS\KOSMODROM")
TARGET_DIRS = ["core", "02_MONSTER_LAB", "03_INQUISITOR"]
SKIP_PARTS = {".venv", "__pycache__", ".git", ".pytest_cache", "node_modules", "backup", "archive"}
OUT_FILE = ROOT / "handoff" / "SYMBOLS.md"

def parse_file(py_path: Path) -> list[str]:
    try:
        source = py_path.read_text(encoding="utf-8", errors="ignore")
        tree = ast.parse(source, filename=str(py_path))
    except Exception:
        return []
    lines = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            end = getattr(node, "end_lineno", node.lineno)
            lines.append(f"  - `class {node.name}` [L{node.lineno}-L{end}]")
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    args = [a.arg for a in item.args.args if a.arg != "self"]
                    iend = getattr(item, "end_lineno", item.lineno)
                    prefix = "async def" if isinstance(item, ast.AsyncFunctionDef) else "def"
                    lines.append(f"    - `{prefix} {item.name}({', '.join(args)})` [L{item.lineno}-L{iend}]")
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            args = [a.arg for a in node.args.args]
            end = getattr(node, "end_lineno", node.lineno)
            prefix = "async def" if isinstance(node, ast.AsyncFunctionDef) else "def"
            lines.append(f"  - `{prefix} {node.name}({', '.join(args)})` [L{node.lineno}-L{end}]")
    return lines

def main():
    out = [
        "# SYMBOLS.md — Авто-карта символов и диапазонов строк (AST)",
        f"> Обновлено: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | Генератор: `core/sync_symbols.py`",
        ""
    ]
    count = 0
    for d in TARGET_DIRS:
        base = ROOT / d
        if not base.exists():
            continue
        for py in sorted(base.rglob("*.py")):
            if any(part in SKIP_PARTS for part in py.parts):
                continue
            rels = py.relative_to(ROOT).as_posix()
            syms = parse_file(py)
            if syms:
                out.append(f"### `{rels}`")
                out.extend(syms)
                out.append("")
                count += 1
    import sys; sys.path.insert(0, str(ROOT)); from core.session_log import sanitize_text; OUT_FILE.write_text(sanitize_text("\n".join(out)), encoding="utf-8")
    print(f"SYMBOLS.md updated: {count} files indexed.")

if __name__ == "__main__":
    main()