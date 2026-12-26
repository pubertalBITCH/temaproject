import json, os, sys
from pathlib import Path
from unittest.mock import patch, MagicMock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, os.path.join(str(ROOT), "03_INQUISITOR"))
import inquisitor_daemon as inq

def test_01_hierarchy_and_extensibility():
    lord = inq.LordInquisitor()
    assert [o.ordo_name for o in lord.ordos] == ["OrdoOrbita", "OrdoMonstrum", "OrdoMechanicus", "Ordoprivate-bot"]
    class OrdoFutureNode(inq.BaseOrdo):
        ordo_name = "OrdoFutureNode"
        domain_name = "NEW_SERVICE"
    lord.register_ordo(OrdoFutureNode())
    assert "OrdoFutureNode" in lord.convene_conclave()["ordos"]

def test_02_mechanicus_heals_bom_and_tail(tmp_path, monkeypatch):
    monkeypatch.setattr(inq, "ROOT", tmp_path)
    os.makedirs(os.path.join(str(tmp_path), "02_MONSTER_LAB"))
    cfg = Path(os.path.join(str(tmp_path), "opencode.json"))
    cfg.write_text(json.dumps({"provider": {"anymodel": {"options": {"apiKey": "sk-wh40k-777"}}}}) + " EXTRA", encoding="utf-8-sig")
    v = inq.OrdoMechanicus()._sentinel_opencode_scrolls()
    assert v.purified and "Purified BOM/tail" in v.sanctified

def test_03_monstrum_syncs_mirrors(tmp_path, monkeypatch):
    monkeypatch.setattr(inq, "ROOT", tmp_path)
    d1 = os.path.join(str(tmp_path), "02_MONSTER_LAB")
    d2 = os.path.join(str(tmp_path), "projects", "private_project", "02_MONSTER_LAB")
    os.makedirs(d1); os.makedirs(d2)
    Path(os.path.join(d1, "local_bridge.py")).write_text("# V2", encoding="utf-8")
    p2 = Path(os.path.join(d2, "local_bridge.py")); p2.write_text("# V1", encoding="utf-8")
    assert inq.OrdoMonstrum()._sentinel_monster_mirrors().sanctified
    assert p2.read_text(encoding="utf-8") == "# V2"

def test_04_private-bot_purges_non_latin1_ua(tmp_path, monkeypatch):
    monkeypatch.setattr(inq, "ROOT", tmp_path)
    s = os.path.join(str(tmp_path), "projects", "private_project", "src")
    os.makedirs(s)
    f = Path(os.path.join(s, "a.py")); f.write_text('{"User-Agent": "Mozilla/5.0 (ВЕКТОР)"}', encoding="utf-8")
    assert inq.Ordoprivate-bot()._sentinel_latin1_headers().sanctified
    assert "ВЕКТОР" not in f.read_text(encoding="utf-8")

def test_05_exterminatus_limiter():
    lim = inq.ExterminatusLimiter(max_purges=2, window_sec=300)
    assert lim.authorize_purge("X") and lim.authorize_purge("X") and not lim.authorize_purge("X")

def test_06_vps_guard_restarts_down_container(tmp_path, monkeypatch):
    monkeypatch.setattr(inq, "ROOT", tmp_path)
    Path(os.path.join(str(tmp_path), ".env")).write_text("DEPLOY_HOST=10.0.0.1\nDEPLOY_CONTAINER=private_project\n", encoding="utf-8")
    lim = inq.ExterminatusLimiter()
    fake_resp = MagicMock(returncode=1, stdout="false", stderr="")
    with patch.object(inq.subprocess, "run", return_value=fake_resp) as mock_run:
        v = inq.Ordoprivate-bot()._sentinel_vps_guard(limiter=lim)
        assert v.purified and "Restarted private_project on 10.0.0.1" in v.sanctified
        assert mock_run.call_count == 2

def test_07_memory_watchdog_threshold(tmp_path, monkeypatch):
    monkeypatch.setattr(inq, "ROOT", tmp_path)
    lim = inq.ExterminatusLimiter()
    fake_json = json.dumps([{"ProcessId": 12345, "WorkingSetSize": 500 * 1024 * 1024, "CommandLine": "python.exe local_bridge.py"}])
    fake_res = MagicMock(returncode=0, stdout=fake_json)
    with patch.object(inq, "_srun", return_value=fake_res):
        with patch.object(inq.subprocess, "run", return_value=MagicMock(returncode=0)):
            v = inq.OrdoMechanicus()._sentinel_memory_watchdog(limiter=lim)
            assert v.purified

def test_08_single_instance_lock():
    assert hasattr(inq, "_exterminatus_port")
