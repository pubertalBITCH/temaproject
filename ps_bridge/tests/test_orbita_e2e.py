import json
import time
import subprocess
import sys
from pathlib import Path
import httpx
import pytest

BRIDGE_URL = "http://127.0.0.1:8765"
BASE_DIR = Path(r"C:\WORK\01_PROJECTS\KOSMODROM\ps_bridge")
POLICY_PATH = BASE_DIR / "security_policy.json"


@pytest.fixture(scope="module")
def token():
    with open(POLICY_PATH, "r", encoding="utf-8-sig") as f:
        return json.load(f)["auth_token"]


@pytest.fixture(scope="module")
def client():
    return httpx.Client(base_url=BRIDGE_URL, timeout=10.0)


def test_no_token_401(client):
    r = client.post("/exec", json={"command": "echo test"})
    assert r.status_code in (401, 403)


def test_exec_sandbox_ok(client, token):
    r = client.post("/exec", json={"command": "echo hello"}, headers={"X-Bridge-Token": token})
    assert r.status_code == 200
    assert r.json()["ok"] is True
    assert "hello" in r.json()["stdout"]


def test_exec_kosmodrom_ok(client, token):
    client.post("/profile", json={"profile": "KOSMODROM"}, headers={"X-Bridge-Token": token})
    r = client.post("/exec", json={"command": "echo kosmodrom"}, headers={"X-Bridge-Token": token})
    assert r.status_code == 200
    assert r.json()["ok"] is True
    client.post("/profile", json={"profile": "Sandbox"}, headers={"X-Bridge-Token": token})


def test_block_dotdot(client, token):
    r = client.post("/exec", json={"command": "cd .."}, headers={"X-Bridge-Token": token})
    assert r.status_code == 200
    assert r.json()["exit_code"] == -1
    assert ".." in r.json()["stderr"]


def test_block_absolute_path(client, token):
    r = client.post("/exec", json={"command": "ls C:\\Windows"}, headers={"X-Bridge-Token": token})
    assert r.status_code == 200
    assert r.json()["exit_code"] == -1


def test_block_blacklist(client, token):
    r = client.post("/exec", json={"command": "reg delete HKLM"}, headers={"X-Bridge-Token": token})
    assert r.status_code == 200
    assert r.json()["exit_code"] == -1


def test_loop_breaker(client, token):
    cmd = "echo loop_test"
    r1 = client.post("/exec", json={"command": cmd}, headers={"X-Bridge-Token": token})
    assert r1.json()["ok"] is True
    r2 = client.post("/exec", json={"command": cmd}, headers={"X-Bridge-Token": token})
    assert r2.json()["exit_code"] == -1
    assert "БЛОКИРОВКА ПЕТЛИ" in r2.json()["stderr"]
    assert r2.json().get("stop_auto") is True


def test_auto_compress_long_output(client, token):
    cmd = "Write-Output ('x' * 4000)"
    r = client.post("/exec", json={"command": cmd}, headers={"X-Bridge-Token": token})
    assert r.status_code == 200
    out = r.json()["stdout"]
    assert len(out) < 4000
    assert "СЖАТО" in out or "Шаг выполнен" in out
