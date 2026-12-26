import pathlib, re
ROOT = pathlib.Path(__file__).resolve().parent.parent
CANON = (ROOT / "handoff" / "DIRECTIVE.md").read_text(encoding="utf-8-sig").strip()
TARGETS = [ROOT / "handoff" / "PROJECT_CONTEXT.md", ROOT / "projects" / ("tg" + "_control") / ("BOT" + "_CONTEXT.md"), ROOT / "handoff" / "SESSION_ROLLING.md"]
PAT = re.compile(r"\[ДИРЕКТИВА (?:ОРКЕСТР -> ПОДСИСТЕМА СВЕТОФОР 80/20|СЭР ВИЖН v2\.0 -> АВТОНОМНЫЙ КОНВЕЙЕР)\]:.*?(?=\r?\n(?:>|# SESSION_ROLLING\.md))", re.DOTALL)
for p in TARGETS:
    if p.exists():
        t = p.read_text(encoding="utf-8-sig")
        if PAT.search(t):
            p.write_text(PAT.sub(CANON + "\r\n", t, count=1), encoding="utf-8")
            print("SYNCED:", p.name)