"""Сверхбыстрый AST-индексатор символов КОСМОДРОМА: одна строка на модуль.

Контракт: build_index(root=ROOT) -> str; generate_symbols(root=ROOT) -> Path;
main(root=None) -> Path. Разбирает исходники через `ast`, не импортируя модули
и не выполняя код. Выход — `handoff/SYMBOLS.md`: компактная строка
`зона:путь — назначение; Class(m1,m2); func(a,b)` с публичными символами.
Зоны: C=core, T=sample_project/src, D=downloads_cleaner. Только `ast` + `pathlib`;
мусор `.venv`, `__pycache__`, `tests` исключён.
"""
import ast
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
TARGET = ROOT / "handoff" / "SYMBOLS.md"
SKIP_PARTS = frozenset({".venv", "__pycache__", "tests"})
MAX_PURPOSE = 52


def _scan_targets() -> tuple[tuple[str, str], ...]:
    """??????????? ?????? ????. projects/* ? ????????? ???????????, ???????????? ?????."""
    return (("core", "*.py"),)


def _zone_labels() -> dict[str, tuple[str, str]]:
    return {"core": ("C", "core/*.py")}


SCAN_TARGETS = _scan_targets()
ZONE_LABELS = _zone_labels()


def _header() -> tuple[str, ...]:
    zone_parts = [f"{v[0]}={k}" for k, v in ZONE_LABELS.items()]
    return (
        "# SYMBOLS.md ? AST-?????????? ???? ????????? (`python core/repo_index.py`)",
        "??????: `????:???? ? ??????????; Class(m1,m2); func(a,b)`. ??? ????????? ????????.",
        f"????: {', '.join(zone_parts)}. ????????? .venv, __pycache__, tests.",
        "",
    )


_HEADER = _header()

def _is_public(name: str) -> bool:
    """Имя без ведущего подчёркивания — публичный символ."""
    return not name.startswith("_")


def _purpose(tree: ast.Module) -> str:
    """Первая непустая строка docstring модуля, сжатая в одну строку."""
    for raw in (ast.get_docstring(tree) or "").splitlines():
        line = " ".join(raw.split())
        if line:
            return line[:MAX_PURPOSE] + ("…" if len(line) > MAX_PURPOSE else "")
    return "без описания"


def _format_args(node: ast.arguments) -> str:
    """Имена аргументов функции: позиционные, *args, kw-only и **kwargs."""
    parts = [arg.arg for arg in list(node.posonlyargs) + list(node.args)]
    if node.posonlyargs and node.args:
        parts.insert(len(node.posonlyargs), "/")
    if node.vararg is not None:
        parts.append("*" + node.vararg.arg)
    elif node.kwonlyargs:
        parts.append("*")
    parts.extend(arg.arg for arg in node.kwonlyargs)
    if node.kwarg is not None:
        parts.append("**" + node.kwarg.arg)
    return ",".join(parts)


def _symbols(tree: ast.Module) -> list[str]:
    """Публичные классы с методами и функции верхнего уровня с аргументами."""
    found = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and _is_public(node.name):
            methods = [
                child.name for child in node.body
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))
                and _is_public(child.name)
            ]
            found.append(f"{node.name}({','.join(methods)})")
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and _is_public(node.name):
            found.append(f"{node.name}({_format_args(node.args)})")
    return found


def _iter_sources(root: pathlib.Path):
    """Файлы трёх зон сканирования в стабильном порядке, без мусора."""
    seen = set()
    for folder, pattern in SCAN_TARGETS:
        base = root / folder
        if not base.is_dir():
            continue
        for path in sorted(base.glob(pattern)):
            if not path.is_file() or path in seen:
                continue
            if any(part in SKIP_PARTS for part in path.relative_to(root).parts):
                continue
            seen.add(path)
            yield folder, path


def _short_path(path: pathlib.Path, root: pathlib.Path) -> str:
    """Путь с зонным префиксом и без .py: C:auto_backup, T:handlers/notes_handler."""
    for folder, (label, _) in ZONE_LABELS.items():
        if path.is_relative_to(root / folder):
            return f"{label}:{path.relative_to(root / folder).with_suffix('').as_posix()}"
    return path.relative_to(root).with_suffix("").as_posix()


def summarize_file(path: pathlib.Path, root: pathlib.Path | None = None) -> str:
    """Одна строка индекса для файла: зона:путь — назначение; символы."""
    path = pathlib.Path(path)
    root = pathlib.Path(root) if root is not None else ROOT
    short = _short_path(path, root)
    try:
        tree = ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
    except (OSError, SyntaxError, ValueError, UnicodeDecodeError):
        return f"- {short} — не разбирается AST"
    return "- " + ";".join([f"{short} — {_purpose(tree)}", *_symbols(tree)])


def build_index(root: pathlib.Path | None = None) -> str:
    """Собрать компактный Markdown-справочник по публичным символам проекта."""
    root = pathlib.Path(root) if root is not None else ROOT
    lines = list(_HEADER)
    current = None
    for folder, path in _iter_sources(root):
        if folder != current:
            label, pattern = ZONE_LABELS[folder]
            lines.append(f"## {label} — {pattern}")
            current = folder
        lines.append(summarize_file(path, root))
    return "\n".join(lines).rstrip() + "\n"


def generate_symbols(root: pathlib.Path | None = None) -> pathlib.Path:
    """Записать свежий индекс в `handoff/SYMBOLS.md` и вернуть путь к нему."""
    root = pathlib.Path(root) if root is not None else ROOT
    target = root / "handoff" / "SYMBOLS.md"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(build_index(root), encoding="utf-8")
    return target


def main(root: pathlib.Path | None = None) -> pathlib.Path:
    """Сгенерировать индекс и вывести краткую статистику; вернуть путь."""
    target = generate_symbols(root)
    text = target.read_text(encoding="utf-8")
    entries = sum(1 for line in text.splitlines() if line.startswith("- "))
    print(f"Индекс символов обновлён: {target.name}, записей: {entries}, байт: {len(text.encode('utf-8'))}")
    return target


if __name__ == "__main__":
    main()