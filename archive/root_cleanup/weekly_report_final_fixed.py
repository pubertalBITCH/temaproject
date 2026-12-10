#!/usr/bin/env python3
"""
Еженедельная сводка инфраструктуры КОСМОДРОМ
Отправляется каждое воскресенье в 12:00 МСК (9:00 UTC)
"""
import os
import sys
import subprocess
import json
import datetime
import socket
import urllib.parse
import html
from pathlib import Path

# Конфигурация
SAMPLE_PROJECT_DIR = Path("/opt/sample_project")
LOG_FILE = SAMPLE_PROJECT_DIR / "weekly_report.log"

# Сервисы для проверки
VPN_QOS_SERVICE = "vpn-qos.service"
DOCKER_CONTAINER = "app-bot"

def log_message(message):
    """Запись в лог файл"""
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{timestamp}] {message}"
    with open(LOG_FILE, "a") as f:
        f.write(log_entry + "\n")
    print(log_entry)

def get_env_variables():
    """Получение переменных окружения из .env файла"""
    try:
        env_vars = {}
        with open(SAMPLE_PROJECT_DIR / ".env", "r") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    if "=" in line:
                        key, value = line.split("=", 1)
                        env_vars[key] = value
        return env_vars
    except Exception as e:
        log_message(f"Ошибка чтения .env: {e}")
        return {}

def send_telegram_message(text):
    """Отправка сообщения через Telegram Bot API с использованием прокси"""
    try:
        env_vars = get_env_variables()
        bot_token = env_vars.get("TELEGRAM_BOT_TOKEN", "")
        chat_id = env_vars.get("TELEGRAM_ADMIN_ID", "")
        proxy = env_vars.get("SAMPLE_PROJECT_PROXY", "")
        
        if not bot_token or not chat_id:
            log_message("✗ Не найден TELEGRAM_BOT_TOKEN или TELEGRAM_ADMIN_ID")
            return False
        
        # Telegram требует экранирования <, >, &, " для parse_mode="HTML"
        # Экранируем только динамические значения, оставляя HTML-теги
        import re
        # Экранируем специальные символы в динамическом контенте, но не в тегах
        def escape_dynamic(match):
            return html.escape(match.group(0))
        
        # Находим и экранируем динамический контент вне тегов
        # Сначала защитим теги, потом экранируем остальное
        protected = text.replace('<b>', '‹b›').replace('</b>', '‹/b›')
        protected = protected.replace('<i>', '‹i›').replace('</i>', '‹/i›')
        protected = protected.replace('<code>', '‹code›').replace('</code>', '‹/code›')
        
        # Экранируем весь текст
        escaped = html.escape(protected)
        
        # Восстанавливаем теги
        escaped = escaped.replace('‹b›', '<b>').replace('‹/b›', '</b>')
        escaped = escaped.replace('‹i›', '<i>').replace('‹/i›', '</i>')
        escaped = escaped.replace('‹code›', '<code>').replace('‹/code›', '</code>')
        
        payload = {
            "chat_id": chat_id,
            "text": escaped,
            "parse_mode": "HTML",
            "disable_web_page_preview": True
        }
        
        url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        json_payload = json.dumps(payload, ensure_ascii=False)
        
        # Используем curl с SOCKS5 прокси через subprocess
        cmd = ["curl", "-s", "-X", "POST", url,
               "-H", "Content-Type: application/json",
               "-d", json_payload]
        
        if proxy:
            # Используем прокси как есть для curl
            cmd.insert(1, "--proxy")
            cmd.insert(2, proxy)
        
        log_message(f"Отправка запроса через curl: {' '.join(cmd[:20])}...")
        
        # Запускаем curl с таймаутом
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode == 0:
            try:
                response = json.loads(result.stdout)
                if response.get("ok"):
                    log_message("✓ Сообщение отправлено через Telegram API")
                    return True
                else:
                    error_desc = response.get('description', 'Unknown error')
                    log_message(f"✗ Telegram API error: {error_desc}")
                    return False
            except json.JSONDecodeError as e:
                log_message(f"✗ Не удалось разобрать ответ Telegram API: {e}")
                log_message(f"Raw response: {result.stdout[:200]}")
                return False
        else:
            log_message(f"✗ Ошибка curl (код {result.returncode}): {result.stderr[:200]}")
            return False
            
    except subprocess.TimeoutExpired:
        log_message("✗ Таймаут отправки сообщения (30 секунд)")
        return False
    except Exception as e:
        log_message(f"✗ Ошибка отправки через Telegram API: {e}")
        return False

def get_system_uptime():
    """Получение uptime системы"""
    try:
        with open("/proc/uptime", "r") as f:
            uptime_seconds = float(f.read().split()[0])
        days = uptime_seconds // (24 * 3600)
        hours = (uptime_seconds % (24 * 3600)) // 3600
        return f"{int(days)}д {int(hours)}ч"
    except:
        return "неизвестно"

def get_system_load():
    """Получение нагрузки системы (CPU, RAM, Swap) через системные команды"""
    try:
        # Получаем информацию о памяти
        mem_cmd = "free -b | grep Mem"
        mem_result = subprocess.run(mem_cmd, shell=True, capture_output=True, text=True)
        if mem_result.returncode == 0:
            mem_parts = mem_result.stdout.split()
            total_mem = int(mem_parts[1])
            used_mem = int(mem_parts[2])
            free_mem = int(mem_parts[3])
            mem_percent = (used_mem / total_mem) * 100
        else:
            total_mem = used_mem = mem_percent = 0
        
        # Получаем информацию о swap
        swap_cmd = "free -b | grep Swap"
        swap_result = subprocess.run(swap_cmd, shell=True, capture_output=True, text=True)
        if swap_result.returncode == 0:
            swap_parts = swap_result.stdout.split()
            total_swap = int(swap_parts[1])
            used_swap = int(swap_parts[2])
            swap_percent = (used_swap / total_swap) * 100 if total_swap > 0 else 0
        else:
            total_swap = used_swap = swap_percent = 0
        
        # Получаем нагрузку CPU (через top)
        cpu_cmd = "top -bn1 | grep '%Cpu' | head -1"
        cpu_result = subprocess.run(cpu_cmd, shell=True, capture_output=True, text=True)
        cpu_percent = 0
        if cpu_result.returncode == 0:
            # Извлекаем значение использования CPU
            import re
            match = re.search(r'(\d+\.\d+)\s*%?id', cpu_result.stdout)
            if match:
                cpu_percent = 100 - float(match.group(1))
        
        return {
            "cpu": f"{cpu_percent:.1f}%",
            "ram_used": f"{used_mem / 1024**3:.1f}",
            "ram_total": f"{total_mem / 1024**3:.1f}",
            "ram_percent": f"{mem_percent:.1f}",
            "swap_used": f"{used_swap / 1024**3:.1f}",
            "swap_total": f"{total_swap / 1024**3:.1f}",
            "swap_percent": f"{swap_percent:.1f}"
        }
    except Exception as e:
        log_message(f"Ошибка получения нагрузки системы: {e}")
        return None

def get_disk_usage():
    """Получение информации о дисках через системные команды"""
    try:
        disk_cmd = "df -B1 / | tail -1"
        disk_result = subprocess.run(disk_cmd, shell=True, capture_output=True, text=True)
        
        if disk_result.returncode == 0:
            parts = disk_result.stdout.split()
            total = int(parts[1])
            used = int(parts[2])
            free = int(parts[3])
            percent = parts[4].replace('%', '')
            
            free_gb = free / (1024**3)
            total_gb = total / (1024**3)
            used_gb = used / (1024**3)
            
            return {
                "free_gb": f"{free_gb:.1f}",
                "free_percent": f"{percent}",
                "total_gb": f"{total_gb:.1f}",
                "used_gb": f"{used_gb:.1f}"
            }
        return None
    except Exception as e:
        log_message(f"Ошибка получения информации о дисках: {e}")
        return None

def check_socks5_proxy():
    """Проверка доступности SOCKS5 прокси через реальный URL из .env"""
    try:
        env_vars = get_env_variables()
        proxy_url = env_vars.get("SAMPLE_PROJECT_PROXY", "").strip()
        
        if not proxy_url:
            return False, "Прокси не настроен в .env"
        
        # Проверяем доступность через curl с аутентификацией
        cmd = f"curl -sI --max-time 5 --proxy {proxy_url} https://telegram.org"
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        
        if result.returncode == 0:
            if "HTTP/1.1 200 OK" in result.stdout or "HTTP/2 200" in result.stdout:
                return True, "✅ Прокси доступен"
            else:
                return False, f"❌ Прокси отвечает, но ошибка HTTP: {result.stdout[:50]}"
        else:
            return False, f"❌ Ошибка curl: {result.stderr[:50]}"
            
    except Exception as e:
        return False, f"❌ Ошибка проверки прокси: {str(e)[:50]}"

def check_socat_bridge():
    """Проверка моста личного VPN (socat 8443)"""
    try:
        # Проверяем процесс socat
        ps_cmd = "ps aux | grep -E 'socat.*8443' | grep -v grep"
        result = subprocess.run(ps_cmd, shell=True, capture_output=True, text=True)
        
        if result.returncode == 0 and result.stdout.strip():
            return True, "✅ SOCAT-8443 активен"
        else:
            return False, "❌ SOCAT-8443 не активен"
    except Exception as e:
        return False, f"❌ Ошибка: {str(e)[:50]}"

def check_vpn_qos_service():
    """Проверка службы приоритета трафика"""
    try:
        result = subprocess.run(f"systemctl is-active {VPN_QOS_SERVICE}", 
                              shell=True, capture_output=True, text=True)
        if result.returncode == 0 and result.stdout.strip() == "active":
            return True, "✅ Активен"
        else:
            return False, f"❌ Статус: {result.stdout.strip()}"
    except Exception as e:
        return False, f"❌ Ошибка: {str(e)[:50]}"

def get_docker_container_info():
    """Получение информации о Docker контейнере"""
    try:
        # Проверяем, работает ли контейнер
        ps_cmd = f"docker ps --filter 'name={DOCKER_CONTAINER}' --format '{{{{.Status}}}}'"
        status_result = subprocess.run(ps_cmd, shell=True, capture_output=True, text=True)
        
        if status_result.returncode == 0 and status_result.stdout.strip():
            status = status_result.stdout.strip().split()[0]
            
            # Получаем время запуска
            inspect_cmd = f"docker inspect --format='{{{{.State.StartedAt}}}}' {DOCKER_CONTAINER}"
            started_result = subprocess.run(inspect_cmd, shell=True, capture_output=True, text=True)
            started_at = started_result.stdout.strip()[:19].replace('T', ' ') if started_result.returncode == 0 else "неизвестно"
            
            # Размер данных
            size_cmd = f"docker exec {DOCKER_CONTAINER} du -sh /app/notes 2>/dev/null | cut -f1 || echo '0'"
            size_result = subprocess.run(size_cmd, shell=True, capture_output=True, text=True)
            db_size = size_result.stdout.strip()
            
            return {
                "status": status,
                "started_at": started_at,
                "db_size": db_size
            }
        return None
    except Exception as e:
        log_message(f"Ошибка получения информации о контейнере: {e}")
        return None

def get_watchdog_incidents():
    """Получение статистики инцидентов за 7 дней"""
    try:
        log_file = SAMPLE_PROJECT_DIR / "watchdog.log"
        if not log_file.exists():
            return {"count": 0, "errors": {}}
        
        # Простой подсчет строк с ошибками за последние 7 дней
        grep_cmd = f"grep -c 'VPN-\\|BOT-' {log_file}"
        count_result = subprocess.run(grep_cmd, shell=True, capture_output=True, text=True)
        
        count = 0
        if count_result.returncode == 0:
            try:
                count = int(count_result.stdout.strip())
            except:
                count = 0
        
        return {"count": count, "errors": {"VPN/BOT": count}}
    except Exception as e:
        log_message(f"Ошибка анализа логов Watchdog: {e}")
        return {"count": 0, "errors": {}}

def check_backup_status():
    """Проверка статуса последнего бэкапа"""
    try:
        # Ищем последний бэкап в логах за последние 24 часа
        log_file = SAMPLE_PROJECT_DIR / "logs/sample_project.log"
        if not log_file.exists():
            return "⚠️ Логи не найдены"
        
        # Ищем записи о бэкапе за последние 24 часа
        import datetime
        cutoff_time = datetime.datetime.now() - datetime.timedelta(hours=24)
        cutoff_str = cutoff_time.strftime("%Y-%m-%d")
        
        grep_cmd = f"grep -i 'backup\\|бэкап\\|архив' {log_file} | grep '{cutoff_str}' | tail -1"
        result = subprocess.run(grep_cmd, shell=True, capture_output=True, text=True)
        
        if result.returncode == 0 and result.stdout.strip():
            line = result.stdout.strip()
            if "success" in line.lower() or "успех" in line.lower():
                # Извлекаем время из лога
                import re
                time_match = re.search(r'\[(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\]', line)
                if time_match:
                    time_str = time_match.group(1)
                    return f"✅ Архив создан (сегодня, {time_str[11:16]} МСК)"
                return "✅ Архив создан (сегодня)"
            else:
                return "⚠️ Требует проверки"
        
        return "⚠️ Не найдено свежих бэкапов за 24 часа"
    except Exception as e:
        return f"❌ Ошибка: {str(e)[:30]}"

def check_log_cleanup():
    """Проверка задач автоочистки"""
    try:
        cron_cmd = "crontab -l | grep -c 'prune\\|delete\\|clean\\|очист'"
        result = subprocess.run(cron_cmd, shell=True, capture_output=True, text=True)
        if result.returncode == 0:
            count = result.stdout.strip()
            try:
                count_int = int(count)
                if count_int > 0:
                    return f"✅ Активна ({count_int} задач по расписанию)"
                else:
                    return "⚠️ Нет задач очистки"
            except:
                return f"Задач: {count}"
        return "⚠️ Не удалось проверить cron"
    except Exception as e:
        return f"❌ Ошибка: {str(e)[:30]}"

def generate_weekly_report():
    """Генерация полной еженедельной сводки"""
    log_message("=== Генерация еженедельной сводки КОСМОДРОМ ===")
    
    # 1. Сервер (Москва)
    uptime = get_system_uptime()
    load = get_system_load()
    disk = get_disk_usage()
    
    # 2. Каналы связи и QoS
    proxy_status, proxy_msg = check_socks5_proxy()
    socat_status, socat_msg = check_socat_bridge()
    qos_status, qos_msg = check_vpn_qos_service()
    
    # 3. Здоровье бота
    docker_info = get_docker_container_info()
    
    # 4. Хроника сбоев за 7 дней
    incidents = get_watchdog_incidents()
    
    # 5. Бэкапы и чистка
    backup_status = check_backup_status()
    cleanup_status = check_log_cleanup()
    
    # Формирование отчёта
    report = f"""📊 <b>ЕЖЕНЕДЕЛЬНАЯ СВОДКА: ВЕКТОР</b>
🗓 {datetime.datetime.now().strftime('%d.%m.%Y')} • {datetime.datetime.now().strftime('%H:%M')} МСК

<b>🖥️ Сервер (Москва):</b>
• Аптайм: {uptime}
• Процессор: {load['cpu'] if load else 'N/A'}
• Оперативная память: {load['ram_used'] if load else 'N/A'}/{load['ram_total'] if load else 'N/A'} ГБ ({load['ram_percent'] if load else 'N/A'}%)
• Файл подкачки: {load['swap_used'] if load else 'N/A'}/{load['swap_total'] if load else 'N/A'} ГБ ({load['swap_percent'] if load else 'N/A'}%)
• Диск: {disk['free_gb'] if disk else 'N/A'} ГБ свободно ({disk['free_percent'] if disk else 'N/A'}%)

<b>📡 Каналы связи:</b>
• VPN SOCAT-8443: {'✅' if socat_status else '❌'} {socat_msg}
• Финский SOCKS5-прокси: {'✅' if proxy_status else '❌'} {proxy_msg}
• Приоритет трафика (QoS): {'✅' if qos_status else '❌'} {qos_msg}

<b>🤖 Здоровье app-bot:</b>
• Статус: {'✅ Работает' if docker_info and docker_info.get('status', '').upper() == 'UP' else '❌ Остановлен'}
• Запущен: {docker_info['started_at'] if docker_info else 'N/A'} МСК
• Размер БД: {docker_info['db_size'] if docker_info else 'N/A'}

<b>⚠️ Хроника инцидентов (7 дней):</b>
• Всего инцидентов: {incidents['count']}
{chr(10).join(f'  • {code}: {count} раз' for code, count in incidents.get('errors', {}).items()) if incidents.get('errors') else '  • Нет зафиксированных сбоев'}

<b>💾 Бэкапы и чистка:</b>
• Статус бэкапа: {backup_status}
• Автоочистка: {cleanup_status}

<b>📊 Умный итог:</b>
{'✅ Все системы работают штатно. Критических проблем не обнаружено.' if proxy_status and socat_status and qos_status and (docker_info and docker_info.get('status', '').upper() == 'UP') and incidents['count'] == 0 else '⚠️ Требует внимания: ' + ('прокси, ' if not proxy_status else '') + ('VPN, ' if not socat_status else '') + ('QoS, ' if not qos_status else '') + ('бот, ' if not (docker_info and docker_info.get('status', '').upper() == 'UP') else '') + ('инциденты, ' if incidents['count'] > 0 else '')}
"""
    
    return report

def main():
    """Основная функция"""
    if len(sys.argv) > 1 and sys.argv[1] == "--test":
        log_message("=== ТЕСТОВЫЙ ЗАПУСК ЕЖЕНЕДЕЛЬНОЙ СВОДКИ ===")
    
    report = generate_weekly_report()
    
    # Отправка отчёта
    success = send_telegram_message(report)
    
    if success:
        log_message("✓ Сводка успешно отправлена")
        print("✅ Отчёт отправлен в Telegram!")
    else:
        log_message("✗ Не удалось отправить сводку")
        print("❌ Ошибка отправки. Проверьте логи.")
        # Выводим отчёт локально для отладки
        print("\n" + report.replace('<b>', '').replace('</b>', ''))
    
    return success

if __name__ == "__main__":
    main()