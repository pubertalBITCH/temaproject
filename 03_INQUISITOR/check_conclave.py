import pathlib
p = pathlib.Path('C:/WORK/01_PROJECTS/KOSMODROM/03_INQUISITOR/inquisitor_daemon.py')
text = p.read_text(encoding='utf-8')
print("convene_conclave in text:", 'def convene_conclave' in text)
