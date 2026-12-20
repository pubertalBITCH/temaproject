import argparse
import json
from pathlib import Path

REG_PATH = Path(__file__).parent / "kosmodrom_services.json"

def register(name: str, match: str, cmd: str, port: int = 0) -> None:
    items = json.loads(REG_PATH.read_text(encoding="utf-8")) if REG_PATH.exists() else []
    items = [x for x in items if x.get("name") != name and x.get("match") != match]
    entry = {"name": name, "match": match, "cmd": cmd}
    if port:
        entry["port"] = port
    items.append(entry)
    REG_PATH.write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[???] ??????????????? ??????? ??????: {name} ({match})")

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--name", required=True)
    p.add_argument("--match", required=True)
    p.add_argument("--cmd", required=True)
    p.add_argument("--port", type=int, default=0)
    a = p.parse_args()
    register(a.name, a.match, a.cmd, a.port)
