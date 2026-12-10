#!/usr/bin/env python3
"""
Watchdog для автономной работы КОСМОДРОМ
Проверяет восстановленный SOCKS5 прокси 104.128.143.13:10808
"""
import os
import sys
import time
import json
import subprocess
import socket
from datetime import datetime
from pathlib import Path

# Конфигурация
SAMPLE_PROJECT_DIR = Path("/opt/sample_project")
ENV_FILE = SAMPLE_PROJECT_DIR / ".env"
STATE_FILE = SAMPLE_PROJECT_DIR / ".watchdog_state.json"
LOG_FILE = SAMPLE_PROJECT_DIR / "watchdog.log"

# SOCKS5 прокси конфигурация (восстановленный)
SOCKS5_HOST = "104.128.143.13"
SOCKS5_PORT = 10808
SOCKS5_USER = "botproxy"
SOCKS5_PASS = "BotPass2026"

def log_message(message):
    """Запись в лог файл"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{timestamp}] {message}"
    with open(LOG_FILE, "a") as f:
        f.write(log_entry + "\n")
    print(log_entry)

def check_socks5_proxy():
    """Проверка доступности восстановленного SOCKS5 прокси в Финляндии"""
    try:
        # Проверяем доступность порта
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(10)
        result = sock.connect_ex((SOCKS5_HOST, SOCKS5_PORT))
        sock.close()
        
        if result != 0:
            return False, "VPN-201", f"Порт {SOCKS5_PORT} на {SOCKS5_HOST} недоступен"
        
        # Проверяем авторизацию через curl
        cmd = f"timeout 15 curl -s --socks5 {SOCKS5_HOST}:{SOCKS5_PORT} --proxy-user {SOCKS5_USER}:{SOCKS5_PASS} https://api.telegram.org"
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        
        if result.returncode == 0:
            return True, None, None
        else:
            return False, "VPN-202", f"Авторизация на SOCKS5 прокси не прошла: {result.stderr[:100]}"
            
    except Exception as e:
        return False, "VPN-201", f"Ошибка проверки SOCKS5 прокси: {str(e)}"

def check_local_bot_api():
    """Проверка доступности локального API бота"""
    try:
        cmd = "curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8765/notify --max-time 5"
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        
        if result.returncode == 0 and result.stdout.strip() == "200":
            return True, None, None
        else:
            return False, "BOT-001", f"Локальный API бота не отвечает: HTTP {result.stdout}"
    except Exception as e:
        return False, "BOT-001", f"Ошибка проверки локального API: {str(e)}"

def send_via_bot_local(error_code, description, action_taken, is_recovery=False):
    """Отправка уведомления через локальный API бота"""
    try:
        message_type = "Восстановление связи" if is_recovery else "Проблема автономности"
        
        message = f"""[{error_code}] КОСМОДРОМ: {message_type}

🔴 Что случилось: {description}
⚡ Что сделал скрипт: {action_taken}
👨‍💻 Нужно ли мое вмешательство: НЕТ

Детали: {'SOCKS5 прокси восстановлен и работает' if is_recovery else 'Автоматический мониторинг'}
Время: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"""
        
        import urllib.parse
        encoded_message = urllib.parse.quote(message)
        
        cmd = f"""curl -s -X POST \\
  -H 'Content-Type: application/json' \\
  -d '{{"message": "{encoded_message}", "is_alert": true}}' \\
  http://127.0.0.1:8765/notify"""
        
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        
        if result.returncode == 0:
            log_message(f"✓ Уведомление отправлено через локальный API бота: {error_code}")
            return True
        else:
            log_message(f"✗ Не удалось отправить через локальный API: {result.stderr[:100]}")
            return False
    except Exception as e:
        log_message(f"✗ Ошибка отправки через локальный API: {str(e)}")
        return False

def main():
    """Основная функция watchdog"""
    log_message("=== Проверка восстановленного SOCKS5 прокси ===")
    
    # Загружаем состояние
    state = {}
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r") as f:
                state = json.load(f)
        except:
            state = {"last_status": "unknown", "recovery_sent": False}
    
    # Проверяем восстановленный SOCKS5 прокси
    proxy_ok, proxy_error_code, proxy_description = check_socks5_proxy()
    
    if proxy_ok:
        log_message(f"✅ Восстановленный SOCKS5 прокси работает: {SOCKS5_HOST}:{SOCKS5_PORT}")
        
        # Если ранее была проблема и мы ещё не отправили уведомление о восстановлении
        if state.get("last_status") == "problem" and not state.get("recovery_sent", False):
            log_message("🎉 Прокси восстановлен, отправляю уведомление...")
            send_via_bot_local(
                "VPN-RECOVERED",
                f"SOCKS5 прокси {SOCKS5_HOST}:{SOCKS5_PORT} восстановлен и работает",
                "Проверка восстановленного прокси прошла успешно",
                is_recovery=True
            )
            state["recovery_sent"] = True
        
        # Проверяем локальный API бота
        bot_api_ok, bot_error_code, bot_description = check_local_bot_api()
        
        if bot_api_ok:
            log_message("✅ Локальный API бота работает")
        else:
            log_message(f"⚠️ Локальный API бота недоступен: {bot_description}")
            send_via_bot_local(
                bot_error_code,
                bot_description,
                "Проверка локального API бота"
            )
        
        state["last_status"] = "ok"
        
    else:
        log_message(f"❌ Проблема с SOCKS5 прокси: {proxy_description}")
        
        # Пробуем отправить уведомление через локальный API (если бот всё ещё работает)
        send_via_bot_local(
            proxy_error_code,
            proxy_description,
            "Проверка восстановленного SOCKS5 прокси"
        )
        
        state["last_status"] = "problem"
        state["recovery_sent"] = False
    
    # Сохраняем состояние
    state["last_check"] = datetime.now().isoformat()
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)
    
    log_message("=== Проверка завершена ===")
    return True

if __name__ == "__main__":
    try:
        exit_code = 0 if main() else 1
        sys.exit(exit_code)
    except Exception as e:
        print(f"Критическая ошибка watchdog: {e}")
        sys.exit(1)