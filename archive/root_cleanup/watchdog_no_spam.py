#!/usr/bin/env python3
"""
Watchdog для автономной работы КОСМОДРОМ - без спама SYS-OK
Отправляет уведомления только при сбоях или после восстановления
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
ALERT_LOG_FILE = SAMPLE_PROJECT_DIR / "pending_alerts.log"

# SOCAT конфигурация
SOCAT_PORT = 8443
FINLAND_SERVER = "104.128.143.13"
FINLAND_PORT = 443

def log_message(message):
    """Запись в лог файл"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{timestamp}] {message}"
    with open(LOG_FILE, "a") as f:
        f.write(log_entry + "\n")
    print(log_entry)

def get_env_value(key):
    """Получение значения из .env файла"""
    try:
        with open(ENV_FILE, "r") as f:
            for line in f:
                if line.strip() and not line.startswith("#"):
                    if "=" in line:
                        k, v = line.split("=", 1)
                        if k.strip() == key:
                            return v.strip()
    except:
        pass
    return None

def check_socat():
    """Проверка работы socat на порту 8443"""
    try:
        # Проверка процесса socat
        result = subprocess.run(
            ["pgrep", "-f", f"socat.*TCP-LISTEN:{SOCAT_PORT}.*{FINLAND_SERVER}:{FINLAND_PORT}"],
            capture_output=True,
            text=True
        )
        if result.returncode != 0:
            return False, "VPN-101", "Процесс socat на порту 8443 не найден"
        
        # Проверка открытого порта
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        result = sock.connect_ex(("127.0.0.1", SOCAT_PORT))
        sock.close()
        
        if result != 0:
            return False, "VPN-101", f"Порт {SOCAT_PORT} не отвечает"
        
        return True, None, None
    except Exception as e:
        return False, "VPN-101", f"Ошибка проверки socat: {str(e)}"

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

def restart_socat():
    """Перезапуск socat сервиса"""
    try:
        log_message("Перезапуск socat сервиса...")
        subprocess.run(["systemctl", "restart", "vless-socat.service"], check=True)
        time.sleep(3)
        
        # Проверяем, запустился ли
        if check_socat()[0]:
            log_message("✓ Socat успешно перезапущен")
            return True
        else:
            log_message("✗ Socat не запустился после перезапуска")
            return False
    except Exception as e:
        log_message(f"Ошибка перезапуска socat: {str(e)}")
        return False

def send_alert_via_local_api(error_code, description, action_taken, is_test=False):
    """Отправка уведомления через локальный API бота"""
    try:
        needs_intervention = "VPN-101-LIMIT" in error_code or "VPN-102" in error_code
        
        message = f"""[{error_code}] КОСМОДРОМ: {'Тест системы' if is_test else 'Проблема автономности'}

🔴 Что случилось: {description}
⚡ Что сделал скрипт: {action_taken}
👨‍💻 Нужно ли мое вмешательство: {'ДА' if needs_intervention else 'НЕТ'}

Детали: {'Тестовое сообщение системы автономности' if is_test else 'Автоматический мониторинг'}
Время: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"""
        
        # Отправляем через локальный API бота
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
    """Основная функция watchdog - отправляет уведомления только при проблемах"""
    log_message("=== Запуск проверки автономности ===")
    
    # Загружаем состояние
    state = {}
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r") as f:
                state = json.load(f)
        except:
            state = {"restart_attempts": {}, "last_status": "unknown", "last_problem": None}
    
    current_status = "ok"
    problems = []
    
    # 1. Проверяем socat (VPN)
    socat_ok, socat_error_code, socat_description = check_socat()
    
    if not socat_ok:
        current_status = "problem"
        problems.append(("VPN", socat_error_code, socat_description))
        
        # Пробуем восстановить
        restart_attempts = state.get("restart_attempts", {}).get("socat", 0)
        if restart_attempts < 2:
            log_message(f"🔄 Попытка восстановления VPN ({restart_attempts + 1}/2)")
            if restart_socat():
                state.setdefault("restart_attempts", {})["socat"] = restart_attempts + 1
                log_message("✅ VPN восстановлен")
                # Отправляем уведомление о восстановлении
                send_alert_via_local_api(
                    "VPN-RECOVERED", 
                    f"VPN был восстановлен автоматически: {socat_description}",
                    "Автоматический перезапуск socat"
                )
            else:
                state.setdefault("restart_attempts", {})["socat"] = restart_attempts + 1
                log_message("❌ Не удалось восстановить VPN")
                send_alert_via_local_api(
                    socat_error_code + "-FAILED",
                    f"{socat_description} - восстановление не удалось",
                    "Попытка автоматического восстановления VPN не удалась"
                )
        else:
            log_message("⛔ Достигнут лимит попыток восстановления VPN (2)")
            send_alert_via_local_api(
                socat_error_code + "-LIMIT",
                f"{socat_description} - лимит восстановлений исчерпан",
                "Требуется ручное вмешательство для восстановления VPN"
            )
    else:
        log_message("✅ VPN работает")
    
    # 2. Проверяем локальный API бота
    bot_api_ok, bot_error_code, bot_description = check_local_bot_api()
    
    if not bot_api_ok:
        current_status = "problem"
        problems.append(("BOT", bot_error_code, bot_description))
        log_message(f"⚠️ Локальный API бота недоступен: {bot_description}")
        
        # Отправляем уведомление о проблеме с ботом
        send_alert_via_local_api(
            bot_error_code,
            bot_description,
            "Проверка локального API бота"
        )
    else:
        log_message("✅ Локальный API бота работает")
    
    # Отправляем уведомление ТОЛЬКО если:
    # 1. Была проблема и статус изменился с "problem" на "ok" (восстановление)
    # 2. Или есть текущая проблема
    last_status = state.get("last_status", "unknown")
    
    if current_status == "problem":
        log_message(f"⚠️ Обнаружены проблемы: {len(problems)}")
        # Уведомления отправляются выше при каждой конкретной проблеме
    
    elif last_status == "problem" and current_status == "ok":
        log_message("🎉 Все проблемы устранены, система восстановлена")
        send_alert_via_local_api(
            "SYS-RECOVERED",
            "Все системы восстановили нормальную работу",
            "Автоматический мониторинг подтверждает стабильность",
            is_test=True
        )
    
    else:
        log_message("✓ Все системы работают нормально (уведомление не отправляем)")
    
    # Сохраняем состояние
    state["last_status"] = current_status
    state["last_check"] = datetime.now().isoformat()
    
    if problems:
        state["last_problem"] = problems[0][1]  # Сохраняем код первой проблемы
    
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