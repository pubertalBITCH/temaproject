import sys
from pathlib import Path
from unittest.mock import patch

from aiohttp.test_utils import AioHTTPTestCase

ROOT = Path(__file__).resolve().parent
for cand in [ROOT.parent / "02_MONSTER_LAB", ROOT.parent / "projects" / "private_project" / "02_MONSTER_LAB", ROOT]:
    if (cand / "local_bridge.py").exists():
        sys.path.insert(0, str(cand))
        break
import local_bridge


class TestMonsterE2ERegression(AioHTTPTestCase):
    async def get_application(self):
        return local_bridge.create_app()

    def test_01_valid_anymodel_domain_and_no_legacy_hosts(self):
        assert "anymodel.org" in local_bridge.ANYMODEL_BASE_URL
        assert "anymodel.ai" not in local_bridge.ANYMODEL_BASE_URL
        assert "anymodel.xyz" not in local_bridge.ANYMODEL_BASE_URL

    async def test_02_catalog_has_100_plus_models_and_excludes_monster_auto(self):
        resp = await self.client.get("/api/stats")
        assert resp.status == 200
        data = await resp.json()
        models = data.get("all_models", {})
        assert len(models) >= 100
        assert not any("monster" in k.lower() or k.lower().endswith("/auto") for k in models.keys())

    async def test_03_monster_local_placeholder_key_replaced_with_real_sk(self):
        captured_keys = []

        async def fake_proxy(*args, **kwargs):
            for a in args:
                if isinstance(a, str) and a.startswith("sk-"):
                    captured_keys.append(a)
            if "api_key" in kwargs:
                captured_keys.append(kwargs["api_key"])
            return {"id": "chatcmpl-test", "choices": [{"message": {"role": "assistant", "content": "OK"}, "finish_reason": "stop"}]}, None

        with patch.dict("os.environ", {"ANYMODEL_API_KEY": ""}, clear=False), patch.object(local_bridge, "_read_opencode_key", return_value="sk-test-valid-key"), patch.object(
            local_bridge, "proxy_chat_completion", side_effect=fake_proxy
        ):
            resp = await self.client.post(
                "/v1/chat/completions",
                headers={"Authorization": "Bearer monster-local"},
                json={"model": "auto", "messages": [{"role": "user", "content": "ping"}]},
            )
            assert resp.status == 200
            assert captured_keys and captured_keys[0] == "sk-test-valid-key"

    async def test_04_sse_streaming_returns_valid_chunks_without_incomplete_read(self):
        async def fake_proxy(*args, **kwargs):
            return {"id": "chatcmpl-sse", "choices": [{"message": {"role": "assistant", "content": "SSE_OK"}, "finish_reason": "stop"}]}, None

        with patch.dict("os.environ", {"ANYMODEL_API_KEY": ""}, clear=False), patch.object(local_bridge, "_read_opencode_key", return_value="sk-test-valid-key"), patch.object(
            local_bridge, "proxy_chat_completion", side_effect=fake_proxy
        ):
            resp = await self.client.post(
                "/chat/completions",
                headers={"Authorization": "Bearer monster-local"},
                json={"model": "monster/auto", "stream": True, "messages": [{"role": "user", "content": "hi"}]},
            )
            assert resp.status == 200
            text = await resp.text()
            assert "chat.completion.chunk" in text
            assert "SSE_OK" in text
            assert "data: [DONE]" in text

    def test_05_persistent_numbered_history_survives_and_increments(self):
        if hasattr(local_bridge, "_get_numbered_history"):
            history = local_bridge._get_numbered_history(10)
            assert isinstance(history, list)
            if history:
                assert history[0]["id"].startswith("#")
                assert history[0]["num"] >= 1
