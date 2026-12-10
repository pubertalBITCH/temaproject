#!/usr/bin/env python3
"""
Умный Watchdog для автономной работы КОСМОДРОМ
Проверяет: socat 8443, зарубежный интернет, ресурсы системы, Docker
Запускается через cron каждые 3 минуты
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
ERROR_CODES_FILE = SAMPLE_PROJECT_DIR / "VPN_ERROR_CODES.md"
STATE_FILE = SAMPLE_PROJECT_DIR / ".watchdog_state.json"
LOG_FILE = SAMPLE_PROJECT_DIR / "watchdog.log"

# SOCAT конфигурация
SOCAT_PORT = 8443
FINLAND_SERVER = "104.128.143.13"
FINLAND_PORT = 443

# Пороги ресурсов
MEMORY_THRESHOLD = 0.9  # 90% использования
DISK_THRESHOLD_GB = 5   # Минимум 5GB свободного места
CPU_THRESHOLD = 0.8     # 80% нагрузки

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
    """Проверка работы iptables DNAT транзита на порту 8443"""
    try:
        # Проверяем iptables правила DNAT
        result = subprocess.run(
            ["iptables", "-t", "nat", "-L", "PREROUTING", "-n"],
            capture_output=True,
            text=True
        )
        
        # Ищем правило DNAT для порта 8443
        if f"dpt:{SOCAT_PORT} to:{FINLAND_SERVER}:{FINLAND_PORT}" not in result.stdout:
            return False, "VPN-101", "Правило iptables DNAT для порта 8443 не найдено"
        
        # Проверяем, что порт свободен (должен быть свободен для iptables)
        port_check = subprocess.run(
            ["ss", "-tlnp"],
            capture_output=True,
            text=True
        )
        
        if f":{SOCAT_PORT} " in port_check.stdout:
            # Порт занят процессом - это проблема для iptables
            return False, "VPN-101", f"Порт {SOCAT_PORT} занят процессом, должен быть свободен для iptables"
        
        # Проверяем доступность финского сервера
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(10)
        result = sock.connect_ex((FINLAND_SERVER, FINLAND_PORT))
        sock.close()
        
        if result != 0:
            return False, "VPN-201", f"Финский сервер {FINLAND_SERVER}:{FINLAND_PORT} недоступен"
        
        return True, None, None
    except Exception as e:
        return False, "VPN-101", f"Ошибка проверки транзита: {str(e)}"

def check_foreign_internet():
    """Проверка доступности зарубежного интернета через прокси"""
    try:
        # Простая проверка через curl с таймаутом
        cmd = f"timeout 10 curl -s --proxy http://127.0.0.1:{SOCAT_PORT} https://www.google.com"
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        
        if result.returncode == 0:
            return True, None, None
        else:
            return False, "VPN-201", f"Зарубежный интернет недоступен: {result.stderr[:100]}"
            
    except Exception as e:
        return False, "VPN-201", f"Ошибка проверки интернета: {str(e)}"

def check_system_resources():
    """Проверка системных ресурсов"""
    try:
        # Импортируем psutil только когда нужно
        import psutil
        
        # Проверка памяти
        memory = psutil.virtual_memory()
        if memory.percent > MEMORY_THRESHOLD * 100:
            return False, "SYS-301", f"Критическая нехватка памяти: {memory.percent:.1f}% использовано"
        
        # Проверка диска
        disk = psutil.disk_usage("/")
        free_gb = disk.free / (1024**3)
        if free_gb < DISK_THRESHOLD_GB:
            return False, "SYS-302", f"Критически мало места на диске: {free_gb:.1f}GB свободно"
        
        # Проверка CPU (средняя нагрузка за 5 минут)
        load_avg = os.getloadavg()
        cpu_count = psutil.cpu_count()
        load_percent = (load_avg[1] / cpu_count) * 100  # Средняя загрузка за 5 минут
        
        if load_percent > CPU_THRESHOLD * 100:
            return False, "SYS-303", f"Высокая нагрузка на CPU: {load_percent:.1f}%"
        
        return True, None, None
    except ImportError:
        # psutil не установлен - пропускаем проверку
        return True, None, None
    except Exception as e:
        return False, "SYS-301", f"Ошибка проверки ресурсов: {str(e)}"

def check_docker_container():
    """Проверка состояния Docker контейнера"""
    try:
        result = subprocess.run(
            ["docker", "ps", "--filter", "name=app-bot", "--format", "{{.Status}}"],
            capture_output=True,
            text=True
        )
        
        if result.returncode != 0:
            return False, "SYS-304", "Ошибка проверки Docker"
        
        status = result.stdout.strip()
        if not status:
            return False, "SYS-304", "Контейнер app-bot не найден"
        
        if "Up" not in status:
            return False, "SYS-304", f"Контейнер не запущен: {status}"
        
        # Проверка здоровья контейнера
        health_result = subprocess.run(
            ["docker", "inspect", "--format={{.State.Health.Status}}", "app-bot"],
            capture_output=True,
            text=True
        )
        
        if health_result.stdout.strip() != "healthy":
            return False, "SYS-304", f"Контейнер не здоров: {health_result.stdout.strip()}"
        
        return True, None, None
    except Exception as e:
        return False, "SYS-304", f"Ошибка проверки Docker: {str(e)}"

def restart_socat():
    """Восстановление iptables DNAT правил"""
    try:
        log_message("Восстановление iptables DNAT правил...")
        
        # Останавливаем все процессы, занимающие порт
        subprocess.run(["pkill", "-9", "socat"], capture_output=True)
        subprocess.run(["fuser", "-k", f"{SOCAT_PORT}/tcp"], capture_output=True)
        sleep(2)
        
        # Очищаем старые правила
        subprocess.run(["iptables", "-t", "nat", "-F", "PREROUTING"], capture_output=True)
        subprocess.run(["iptables", "-t", "nat", "-F", "POSTROUTING"], capture_output=True)
        
        # Восстанавливаем iptables правила
        subprocess.run([
            "iptables", "-t", "nat", "-A", "PREROUTING", 
            "-p", "tcp", "--dport", str(SOCAT_PORT), 
            "-j", "DNAT", "--to-destination", f"{FINLAND_SERVER}:{FINLAND_PORT}"
        ], check=True)
        
        subprocess.run([
            "iptables", "-t", "nat", "-A", "POSTROUTING", 
            "-p", "tcp", "-d", FINLAND_SERVER, "--dport", str(FINLAND_PORT), 
            "-j", "MASQUERADE"
        ], check=True)
        
        # Сохраняем правила
        subprocess.run(["iptables-save", ">", "/etc/iptables/rules.v4"], shell=True)
        
        sleep(2)
        return True
    except Exception as e:
        log_message(f"Ошибка восстановления iptables: {str(e)}")
        return False

def send_telegram_alert(error_code, description, action_taken, needs_intervention, details=""):
    """Отправка уведомления в Telegram"""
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
        
        # Отправляем через curl
        proxy_url = get_env_value("SAMPLE_PROJECT_PROXY")
        
        cmd = f"""curl -s -X POST \
        -H 'Content-Type: application/json' \
        -d '{{"chat_id": "{admin_id}", "text": "{message}", "parse_mode": "HTML"}}' \
        https://api.telegram.org/bot{bot_token}/sendMessage"""
        
        if proxy_url:
            cmd = f"https_proxy={proxy_url} http_proxy={proxy_url} " + cmd
        
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        
        if result.returncode == 0:
            log_message(f"Уведомление отправлено: {error_code}")
            return True
        else:
            log_message(f"Ошибка отправки уведомления: {result.stderr}")
            return False
            
    except Exception as e:
        log_message(f"Ошибка отправки Telegram уведомления: {str(e)}")
        return False

def load_state():
    """Загрузка состояния из файла"""
    try:
        if STATE_FILE.exists():
            with open(STATE_FILE, "r") as f:
                return json.load(f)
    except:
        pass
    return {"last_errors": {}, "restart_attempts": {}, "last_notification": {}}

def save_state(state):
    """Сохранение состояния в файле"""
    try:
        with open(STATE_FILE, "w") as f:
            json.dump(state, f, indent=2)
    except Exception as e:
        log_message(f"Ошибка сохранения состояния: {str(e)}")

def main():
    """Основная функция watchdog"""
    log_message("=== Запуск проверки автономности ===")
    
    # Загружаем состояние
    state = load_state()
    
    # Проверяем все системы
    checks = [
        ("socat", check_socat),
        ("foreign_internet", check_foreign_internet),
        ("system_resources", check_system_resources),
        ("docker", check_docker_container)
    ]
    
    all_ok = True
    errors = []
    
    for check_name, check_func in checks:
        success, error_code, description = check_func()
        
        if not success:
            all_ok = False
            errors.append((check_name, error_code, description))
            
            # Обработка ошибки
            action_taken = "Мониторинг зафиксировал проблему"
            needs_intervention = False
            
            # Автоматические действия для socat
            if check_name == "socat" and error_code == "VPN-101":
                restart_attempts = state.get("restart_attempts", {}).get("socat", 0)
                if restart_attempts < 2:  # Максимум 2 попытки
                    if restart_socat():
                        action_taken = "Автоматически перезапущен socat сервис"
                        state["restart_attempts"]["socat"] = restart_attempts + 1
                    else:
                        action_taken = "Не удалось перезапустить socat"
                        needs_intervention = True
                else:
                    action_taken = "Достигнут лимит перезапусков (2 попытки)"
                    needs_intervention = True
            
            # Проверяем, отправляли ли уже это уведомление
            last_notification = state.get("last_notification", {}).get(error_code)
            current_time = time.time()
            
            # Отправляем уведомление если:
            # 1. Никогда не отправляли
            # 2. Отправляли более часа назад
            # 3. Это критическая ошибка (нужно вмешательство)
            should_notify = (
                not last_notification or 
                (current_time - last_notification) > 3600 or  # 1 час
                needs_intervention
            )
            
            if should_notify:
                if send_telegram_alert(error_code, description, action_taken, needs_intervention):
                    state.setdefault("last_notification", {})[error_code] = current_time
            
            # Сохраняем ошибку
            state.setdefault("last_errors", {})[check_name] = {
                "error_code": error_code,
                "description": description,
                "timestamp": datetime.now().isoformat(),
                "needs_intervention": needs_intervention
            }
    
    # Если все ок - сбрасываем счетчики перезапусков
    if all_ok:
        state["restart_attempts"] = {}
        log_message("✓ Все системы работают нормально")
        
        # Отправляем восстановительное уведомление если были ошибки
        if state.get("last_errors"):
            send_telegram_alert(
                "SYS-RECOVERED",
                "Все системы восстановили нормальную работу",
                "Автоматический мониторинг подтверждает стабильность",
                False,
                "Автономность восстановлена после предыдущих сбоев"
            )
            state["last_errors"] = {}
    
    # Сохраняем состояние
    save_state(state)
    log_message("=== Проверка завершена ===")
    
    return all_ok

if __name__ == "__main__":
    try:
        exit_code = 0 if main() else 1
        sys.exit(exit_code)
    except Exception as e:
        print(f"Критическая ошибка watchdog: {e}")
        sys.exit(1)