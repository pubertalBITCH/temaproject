#!/usr/bin/env python3
"""
Исправленный Watchdog для автономной работы КОСМОДРОМ
Архитектурное решение: если прокси не работает, записываем в лог и восстанавливаем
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

def check_telegram_via_proxy():
    """Проверка доступности Telegram API через прокси"""
    try:
        bot_token = get_env_value("TELEGRAM_BOT_TOKEN")
        if not bot_token:
            return False, "CONFIG-001", "Токен бота не найден в .env"
        
        proxy_url = get_env_value("SAMPLE_PROJECT_PROXY")
        if not proxy_url:
            return False, "CONFIG-002", "Прокси не настроен в SAMPLE_PROJECT_PROXY"
        
        # Пробуем получить информацию о боте через прокси
        cmd = f"timeout 10 curl -s --proxy {proxy_url} https://api.telegram.org/bot{bot_token}/getMe"
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        
        if result.returncode == 0:
            return True, None, None
        else:
            return False, "TELEGRAM-001", f"Telegram API недоступен через прокси: {result.stderr[:100]}"
            
    except Exception as e:
        return False, "TELEGRAM-001", f"Ошибка проверки Telegram: {str(e)}"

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

def send_via_bot_local(error_code, description):
    """Отправка уведомления через локальный API бота (порт 8765)"""
    try:
        message = f"""[{error_code}] КОСМОДРОМ: Проблема автономности

🔴 Что случилось: {description}
⚡ Что сделал скрипт: Записал в лог pending_alerts.log
👨‍💻 Нужно ли мое вмешательство: ПРОВЕРИТЬ ЛОГ

Детали: Прокси недоступен, уведомление будет отправлено при восстановлении
Время: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"""
        
        # Пробуем отправить через локальный API бота
        cmd = f"curl -s -X POST -H 'Content-Type: application/json' -d '{{\"message\": \"{message}\"}}' http://127.0.0.1:8765/notify"
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        
        if result.returncode == 0:
            log_message(f"Уведомление отправлено через локальный API бота: {error_code}")
            return True
        else:
            # Если локальный API не доступен, записываем в файл pending alerts
            log_message(f"Локальный API бота недоступен, записываем в pending_alerts.log")
            return False
    except Exception as e:
        log_message(f"Ошибка отправки через локальный API: {str(e)}")
        return False

def log_pending_alert(error_code, description, action_taken):
    """Запись отложенного уведомления в лог"""
    try:
        alert_entry = {
            "timestamp": datetime.now().isoformat(),
            "error_code": error_code,
            "description": description,
            "action_taken": action_taken,
            "delivered": False
        }
        
        with open(ALERT_LOG_FILE, "a") as f:
            f.write(json.dumps(alert_entry, ensure_ascii=False) + "\n")
        
        log_message(f"Записано отложенное уведомление: {error_code}")
        return True
    except Exception as e:
        log_message(f"Ошибка записи отложенного уведомления: {str(e)}")
        return False

def send_pending_alerts():
    """Отправка накопленных отложенных уведомлений при восстановлении связи"""
    try:
        if not os.path.exists(ALERT_LOG_FILE):
            return True
        
        with open(ALERT_LOG_FILE, "r") as f:
            alerts = [json.loads(line) for line in f if line.strip()]
        
        pending_alerts = [a for a in alerts if not a.get("delivered", False)]
        
        if not pending_alerts:
            return True
        
        log_message(f"Найдено {len(pending_alerts)} отложенных уведомлений для отправки")
        
        # Пробуем отправить через локальный API бота
        for alert in pending_alerts[:5]:  # Отправляем максимум 5
            send_via_bot_local(
                alert["error_code"] + "-RECOVERED",
                f"Восстановление после: {alert['description']}",
            )
        
        # Помечаем как отправленные
        for alert in alerts:
            alert["delivered"] = True
        
        with open(ALERT_LOG_FILE, "w") as f:
            for alert in alerts:
                f.write(json.dumps(alert, ensure_ascii=False) + "\n")
        
        log_message("Отложенные уведомления обработаны")
        return True
    except Exception as e:
        log_message(f"Ошибка обработки отложенных уведомлений: {str(e)}")
        return False

def main():
    """Основная функция watchdog"""
    log_message("=== Запуск проверки автономности ===")
    
    # Загружаем состояние
    state = {}
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r") as f:
                state = json.load(f)
        except:
            state = {"restart_attempts": {}}
    
    # 1. Проверяем socat
    socat_ok, socat_error_code, socat_description = check_socat()
    
    if not socat_ok:
        log_message(f"❌ Ошибка socat: {socat_description}")
        
        # Пробуем восстановить
        restart_attempts = state.get("restart_attempts", {}).get("socat", 0)
        if restart_attempts < 2:
            log_message(f"Попытка восстановления socat ({restart_attempts + 1}/2)")
            if restart_socat():
                state.setdefault("restart_attempts", {})["socat"] = restart_attempts + 1
                log_message("✓ Socat восстановлен")
                
                # После восстановления проверяем Telegram
                telegram_ok, telegram_error_code, telegram_description = check_telegram_via_proxy()
                if telegram_ok:
                    log_message("✓ Telegram доступен через восстановленный прокси")
                    send_pending_alerts()
                else:
                    log_message(f"✗ Telegram всё ещё недоступен: {telegram_description}")
                    log_pending_alert("VPN-RECOVER-PARTIAL", f"Socat восстановлен, но Telegram всё ещё недоступен", "Автоматический перезапуск socat")
            else:
                state.setdefault("restart_attempts", {})["socat"] = restart_attempts + 1
                log_message("✗ Не удалось восстановить socat")
                log_pending_alert(socat_error_code, socat_description, "Попытка автоматического восстановления не удалась")
        else:
            log_message("✗ Достигнут лимит попыток восстановления socat (2)")
            log_pending_alert(socat_error_code + "-LIMIT", f"{socat_description} (лимит восстановлений)", "Требуется ручное вмешательство")
    else:
        log_message("✓ Socat работает")
        
        # 2. Если socat работает, проверяем Telegram
        telegram_ok, telegram_error_code, telegram_description = check_telegram_via_proxy()
        
        if telegram_ok:
            log_message("✓ Telegram доступен через прокси")
            # Отправляем накопленные уведомления если есть
            send_pending_alerts()
            
            # Отправляем тестовое уведомление что всё работает
            send_via_bot_local(
                "TEST-003",
                "Тестирование работы системы автономности",
            )
        else:
            log_message(f"❌ Telegram недоступен: {telegram_description}")
            log_pending_alert(telegram_error_code, telegram_description, "Проверка связи с Telegram API")
    
    # Сохраняем состояние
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