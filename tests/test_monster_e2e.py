import asyncio, os, sys
from pathlib import Path
from unittest.mock import MagicMock
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, os.path.join(str(ROOT), "02_MONSTER_LAB"))
import local_bridge as lb

def test_e2e_streaming_sse_no_econnreset():
    class R:
        status = 200
        async def read(self): return b"data: ok"
    class C:
        async def __aenter__(self): return R()
        async def __aexit__(self, *a): return False
    s = MagicMock(); s.post = lambda *a, **kw: C()
    raw, err = asyncio.run(lb.call_anymodel_asingle(s, "k", "am/free", [{"role":"user","content":"hi"}], stream=True))
    assert err is None and isinstance(raw, bytes)

def test_e2e_cascade_fallback_on_404():
    calls = []
    class R4: status = 404
    class R2:
        status = 200
        async def json(self): return {"choices":[{"message":{"content":"ok"}}],"usage":{}}
    class C:
        def __init__(self, st): self.st = st
        async def __aenter__(self): return R4() if self.st == 404 else R2()
        async def __aexit__(self, *a): return False
    s = MagicMock()
    s.post = lambda u, json=None, headers=None: (calls.append(json.get("model")), C(404 if len(calls)==1 else 200))[1]
    _, e1 = asyncio.run(lb.call_anymodel_asingle(s, "k", "m1", [{"role":"user","content":"hi"}], stream=False))
    assert e1 == "RATE_LIMIT"
    d2, e2 = asyncio.run(lb.call_anymodel_asingle(s, "k", "m2", [{"role":"user","content":"hi"}], stream=False))
    assert e2 is None and d2["choices"][0]["message"]["content"] == "ok"

def test_e2e_silent_vbs_launchers_exist():
    for r in ("02_MONSTER_LAB/start_monster_silent.vbs", "03_INQUISITOR/start_inquisitor_silent.vbs"):
        f = ROOT / r
        assert f.exists() and "0, false" in f.read_text("utf-8").lower()
