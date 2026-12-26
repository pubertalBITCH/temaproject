import os, sys
try:
    import pytest
except ImportError:
    class _PytestShim:
        class mark:
            @staticmethod
            def anyio(fn): return fn
    pytest = _PytestShim()
from pathlib import Path
from unittest.mock import MagicMock, AsyncMock
from aiohttp.test_utils import TestClient, TestServer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, os.path.join(str(ROOT), "02_MONSTER_LAB"))
import local_bridge as lb

@pytest.mark.anyio
async def test_e2e_streaming_sse_no_econnreset(monkeypatch):
    class R:
        status = 200
        async def read(self):
            return b'data: {"id":"1","choices":[{"delta":{"content":"ok"}}]}\n\n'
    class C:
        async def __aenter__(self): return R()
        async def __aexit__(self, *a): return False
    sess = MagicMock()
    sess.post = lambda *a, **kw: C()
    sess.__aenter__ = AsyncMock(return_value=sess)
    sess.__aexit__ = AsyncMock(return_value=False)
    monkeypatch.setattr(lb, "ClientSession", lambda *a, **kw: sess)
    monkeypatch.setenv("ANYMODEL_API_KEY", "test-key")
    async with TestClient(TestServer(lb.create_app())) as cli:
        resp = await cli.post("/v1/chat/completions", json={"model": "am/free", "stream": True, "messages": [{"role": "user", "content": "hi"}]})
        body = await resp.text()
        assert resp.status == 200 and "[DONE]" in body

@pytest.mark.anyio
async def test_e2e_cascade_fallback_on_404(monkeypatch):
    calls = []
    class R4:
        status = 404
    class R2:
        status = 200
        async def json(self):
            return {"choices": [{"message": {"content": "ok"}}], "usage": {}}
    class C:
        def __init__(self, st): self.st = st
        async def __aenter__(self): return R4() if self.st == 404 else R2()
        async def __aexit__(self, *a): return False
    sess = MagicMock()
    sess.post = lambda u, json=None, headers=None: (calls.append(json.get("model")), C(404 if len(calls) == 1 else 200))[1]
    sess.__aenter__ = AsyncMock(return_value=sess)
    sess.__aexit__ = AsyncMock(return_value=False)
    monkeypatch.setattr(lb, "ClientSession", lambda *a, **kw: sess)
    monkeypatch.setenv("ANYMODEL_API_KEY", "test-key")
    async with TestClient(TestServer(lb.create_app())) as cli:
        resp = await cli.post("/v1/chat/completions", json={"model": "auto", "stream": False, "messages": [{"role": "user", "content": "hi"}]})
        data = await resp.json()
        assert resp.status == 200 and len(calls) >= 2 and data["choices"][0]["message"]["content"] == "ok"

def test_e2e_silent_vbs_launchers_exist():
    for r in ("02_MONSTER_LAB/start_monster_silent.vbs", "03_INQUISITOR/start_inquisitor_silent.vbs"):
        f = ROOT / r
        assert f.exists() and "0, false" in f.read_text("utf-8").lower()


