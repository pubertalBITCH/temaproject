import ast, pathlib
p = pathlib.Path('C:/WORK/01_PROJECTS/KOSMODROM/03_INQUISITOR/inquisitor_daemon.py')
try:
    ast.parse(p.read_text(encoding='utf-8'))
    print("PYTHON AST CHECK: OK")
except Exception as e:
    print("PYTHON AST CHECK ERROR:", e)
