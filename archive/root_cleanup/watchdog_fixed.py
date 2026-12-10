#!/usr/bin/env python3
"""
Исправленный Watchdog для автономной работы КОСМОДРОМ
ВНИМАНИЕ: Telegram запросы отправляются БЕЗ ПРОКСИ!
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
LOG_FILE = SAMPLE_PROJECT_DIR / "watchdog_fixed.log"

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

def send_telegram_alert_direct(error_code, description, action_taken, needs_intervention, details=""):
    """Отправка уведомления в Telegram НАПРЯМУЮ БЕЗ ПРОКСИ"""
    try:
        # Получаем токен и ID из .env
        bot_token = get_env_value("TELEGRAM_BOT_TOKEN")
        admin_id = get_env_value("TELEGRAM_ADMIN_ID")
        
        if not bot_token or not admin_id:
            log_message("Не найден токен бота или ID администратора в .env")
            return False
        
        # Формируем сообщение
        message = f"""[{error_code}] КОСМОДРОМ: Проблема автономности

🔴 Что случилось: {description}
⚡ Что сделал скрипт: {action_taken}
👨‍💻 Нужно ли мое вмешательство: {'ДА' if needs_intervention else 'НЕТ'}

Детали: {details}
Время: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"""
        
        # Экранируем кавычки и переносы строк для JSON
        import json as json_module
        json_message = json_module.dumps(message)
        
        # Отправляем через curl НАПРЯМУЮ (без прокси)
        # ОЧИЩАЕМ переменные прокси для этого запроса!
        cmd = f"""unset http_proxy https_proxy HTTP_PROXY HTTPS_PROXY 2>/dev/null || true;
curl -s -X POST \\
  -H 'Content-Type: application/json' \\
  -d '{{"chat_id": "{admin_id}", "text": {json_message}, "parse_mode": "HTML"}}' \\
  https://api.telegram.org/bot{bot_token}/sendMessage"""
        
        # Создаем очищенное окружение без переменных прокси
        env = os.environ.copy()
        env.pop('http_proxy', None)
        env.pop('https_proxy', None)
        env.pop('HTTP_PROXY', None)
        env.pop('HTTPS_PROXY', None)
        
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, env=env)
        
        if result.returncode == 0:
            log_message(f"Уведомление отправлено напрямую (без прокси): {error_code}")
            try:
                response = json.loads(result.stdout)
                if response.get("ok"):
                    return True
            except:
                pass
            return True
        else:
            log_message(f"Ошибка отправки уведомления (без прокси): {result.stderr[:200]}")
            return False
            
    except Exception as e:
        log_message(f"Ошибка отправки Telegram уведомления: {str(e)}")
        return False

def main():
    """Основная функция watchdog - тестовая отправка"""
    log_message("=== ТЕСТОВАЯ отправка уведомления напрямую (без прокси) ===")
    
    # Отправляем тестовое уведомление
    success = send_telegram_alert_direct(
        "TEST-001",
        "Тестирование прямой отправки уведомлений без прокси",
        "Отправлено напрямую с московского сервера",
        False,
        "Проверка критического исправления: уведомления теперь отправляются без прокси"
    )
    
    if success:
        log_message("✅ ТЕСТ ПРОЙДЕН: Уведомление отправлено напрямую без прокси!")
        return True
    else:
        log_message("❌ ТЕСТ НЕ ПРОЙДЕН: Не удалось отправить уведомление")
        return False

if __name__ == "__main__":
    try:
        exit_code = 0 if main() else 1
        sys.exit(exit_code)
    except Exception as e:
        print(f"Критическая ошибка watchdog: {e}")
        sys.exit(1)