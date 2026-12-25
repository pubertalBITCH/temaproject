import sys, os
if sys.stdout is None:
    sys.stdout = open(os.path.join(os.path.dirname(__file__), "bridge_runtime.log"), "a", encoding="utf-8", buffering=1)
if sys.stderr is None:
    sys.stderr = sys.stdout
import ctypes
import json
import re
import subprocess
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

import uvicorn
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

_last_command = None

BASE_DIR = Path(r"C:\WORK\01_PROJECTS\KOSMODROM\ps_bridge")
POLICY_PATH = BASE_DIR / "security_policy.json"
STATE_PATH = BASE_DIR / "runtime_state.json"
LOG_PATH = BASE_DIR / "audit.log"

def load_policy() -> dict:
    with open(POLICY_PATH, "r", encoding="utf-8-sig") as f:
        policy = json.load(f)
    if STATE_PATH.exists():
        try:
            with open(STATE_PATH, "r", encoding="utf-8") as sf:
                state = json.load(sf)
                if state.get("active_profile") in policy.get("profiles", {}):
                    policy["active_profile"] = state["active_profile"]
        except Exception:
            pass
    return policy

def save_active_profile(profile_name: str):
    with open(STATE_PATH, "w", encoding="utf-8") as sf:
        json.dump({"active_profile": profile_name}, sf, ensure_ascii=False)

def get_allowed_root(policy: dict) -> Path:
    prof = policy.get("active_profile", "Sandbox")
    raw = policy.get("profiles", {}).get(prof) or str(BASE_DIR / "sandbox")
    return Path(raw).resolve()

def log_event(source: str, profile: str, cmd: str, status: str, output: str):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_file = LOG_PATH
    if log_file.exists() and log_file.stat().st_size > 5 * 1024 * 1024:
        try:
            content = log_file.read_text(encoding="utf-8", errors="ignore")
            if len(content) > 2 * 1024 * 1024:
                content = content[-2 * 1024 * 1024:]
                idx = content.find("\n")
                if idx != -1:
                    content = content[idx+1:]
            log_file.write_text(content, encoding="utf-8")
        except Exception:
            pass
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(f"[{ts}] [{source}] [{profile}] [{status}]\nCMD: {cmd}\nOUT: {output[:3000]}\n{'-'*60}\n")

def validate_command(cmd: str, policy: dict, allowed_root: Path) -> tuple[bool, str]:
    cmd_lower = cmd.lower()
    for pattern in policy.get("blocked_patterns", []):
        if pattern.lower() in cmd_lower:
            return False, f"БЛОКИРОВКА БЕЗОПАСНОСТИ: запрещённый паттерн '{pattern}'"
    if ".." in cmd:
        return False, "БЛОКИРОВКА БЕЗОПАСНОСТИ: переход вверх ('..') запрещён"

    drive_paths = re.findall(r'[a-zA-Z]:\\[^\s"\'`|;><]+', cmd)
    for raw_p in drive_paths:
        try:
            resolved = Path(raw_p).resolve()
            if resolved != allowed_root and allowed_root not in resolved.parents:
                return False, f"БЛОКИРОВКА БЕЗОПАСНОСТИ: путь '{raw_p}' вне активной зоны '{allowed_root}'"
        except Exception:
            return False, f"БЛОКИРОВКА БЕЗОПАСНОСТИ: некорректный путь '{raw_p}'"
    return True, "OK"

def truncate_output(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    half = limit // 2
    cut = len(text) - limit
    return f"{text[:half]}\n\n... [СЖАТО {cut} СИМВОЛОВ ДЛЯ ЧАТА | ПОЛНЫЙ ВЫВОД В audit.log] ...\n\n{text[-half:]}"

app = FastAPI(title="KOSMODROM ORBITA 4.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["POST", "GET", "OPTIONS"],
    allow_headers=["*"],
)

class ExecRequest(BaseModel):
    command: str

class ProfileRequest(BaseModel):
    profile: str

@app.get("/health")
def health():
    policy = load_policy()
    prof = policy.get("active_profile", "Sandbox")
    return {
        "status": "online",
        "version": "4.0",
        "active_profile": prof,
        "profiles": list(policy.get("profiles", {}).keys()),
        "root": str(get_allowed_root(policy)),
    }

@app.post("/profile")
def set_profile(req: ProfileRequest, x_bridge_token: Optional[str] = Header(None)):
    policy = load_policy()
    if x_bridge_token != policy.get("auth_token"):
        raise HTTPException(status_code=403, detail="Invalid token")
    if req.profile not in policy.get("profiles", {}):
        raise HTTPException(status_code=400, detail="Unknown profile")
    save_active_profile(req.profile)
    return {"ok": True, "active_profile": req.profile, "root": str(get_allowed_root(load_policy()))}

@app.get("/submit")
def submit_msg():
    time.sleep(0.25)
    ctypes.windll.user32.keybd_event(0x11, 0, 0, 0)
    ctypes.windll.user32.keybd_event(0x0D, 0, 0, 0)
    time.sleep(0.05)
    ctypes.windll.user32.keybd_event(0x0D, 0, 2, 0)
    ctypes.windll.user32.keybd_event(0x11, 0, 2, 0)
    return {"ok": True}

@app.post("/exec")
def api_exec(req: ExecRequest, x_bridge_token: Optional[str] = Header(None)):
    policy = load_policy()
    if x_bridge_token != policy.get("auth_token"):
        raise HTTPException(status_code=403, detail="Invalid token")

    prof = policy.get("active_profile", "Sandbox")
    allowed_root = get_allowed_root(policy)
    allowed_root.mkdir(parents=True, exist_ok=True)

    global _last_command
    if _last_command == req.command:
        msg = "БЛОКИРОВКА ПЕТЛИ: повтор идентичной команды"
        log_event("ORBITA_WEB", prof, req.command, "LOOP_BLOCK", msg)
        return {"ok": False, "exit_code": -1, "stdout": "", "stderr": msg, "stop_auto": True}
    _last_command = req.command

    ok, reason = validate_command(req.command, policy, allowed_root)
    if not ok:
        log_event("ORBITA_WEB", prof, req.command, "BLOCKED", reason)
        return {"ok": False, "exit_code": -1, "stdout": "", "stderr": reason}

    wrapped = (
        f"[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; "
        f"Set-Location -LiteralPath '{allowed_root}'; "
        f"{req.command}"
    )

    try:
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", wrapped],
            cwd=str(allowed_root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace", creationflags=0x08000000,
            timeout=policy.get("command_timeout_sec", 30),
        )
        limit = policy.get("max_stdout_chars", 3500)
        full_out = proc.stdout.strip()
        full_err = proc.stderr.strip()
        log_event("ORBITA_WEB", prof, req.command, f"EXIT_{proc.returncode}", full_out or full_err)
        stdout_final = truncate_output(full_out, limit)
        if proc.returncode == 0:
            stdout_final += "\nШаг выполнен. Если цель ТЗ достигнута — дай финальный отчёт БЕЗ #PS_EXEC."
        return {
            "ok": proc.returncode == 0,
            "exit_code": proc.returncode,
            "stdout": stdout_final,
            "stderr": truncate_output(full_err, limit),
        }
    except subprocess.TimeoutExpired as e:
        if e.pid:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(e.pid)], capture_output=True, creationflags=0x08000000)
        msg = f"Таймаут выполнения ({policy.get('command_timeout_sec', 30)} сек)."
        log_event("ORBITA_WEB", prof, req.command, "TIMEOUT", msg)
        return {"ok": False, "exit_code": -3, "stdout": "", "stderr": msg}

def is_port_in_use(port: int) -> bool:
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(("127.0.0.1", port)) == 0

if __name__ == "__main__":
    if is_port_in_use(8765):
        print("Orbita bridge (port 8765) is already running. Single-Instance lock active, exiting cleanly.")
        sys.exit(0)
    uvicorn.run(app, host="127.0.0.1", port=8765, access_log=False)
