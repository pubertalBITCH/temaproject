#!/usr/bin/env python3
"""
Управленческий SaaS-дашборд для КОСМОДРОМ
Визуальные шкалы, компактность, SQLite-аналитика, честный бэкап
"""

import os
import sys
import json
import sqlite3
import subprocess
from datetime import datetime, timedelta
import psutil
import requests

# Конфигурация
TG_BOT_TOKEN = os.getenv("TG_BOT_TOKEN")
OWNER_CHAT_ID = os.getenv("OWNER_CHAT_ID")
SAMPLE_PROJECT_PATH = "/opt/sample_project"
BACKUP_DIR = "/opt/sample_project/backup"
DB_PATH = None

def find_main_db():
    """Найти основную БД бота"""
    possible_paths = [
        "/opt/sample_project/data/bot.db",
        "/opt/sample_project/bot.db", 
        "/opt/sample_project/data.db",
        "/opt/sample_project/src/data/bot.db"
    ]
    for path in possible_paths:
        if os.path.exists(path):
            return path
    return None

def get_scale_bar(value, max_value=100, length=5):
    """Создать мини-шкалу из символов"""
    filled = int((value / max_value) * length)
    return "▰" * filled + "▱" * (length - filled)

def format_size(bytes_size):
    """Форматировать размер в КБ"""
    return f"<code>{bytes_size / 1024:.1f} КБ</code>"

def format_datetime(dt_str):
    """Форматировать дату в ДД.ММ, ЧЧ:ММ МСК"""
    try:
        dt = datetime.fromisoformat(dt_str.replace('Z', '+00:00'))
        # UTC+3 для МСК
        dt_msk = dt + timedelta(hours=3)
        return dt_msk.strftime("<code>%d.%m, %H:%M МСК</code>")
    except:
        return "<code>неизвестно</code>"

def check_network():
    """Проверить сетевые узлы"""
    checks = {
        "VPN": False,
        "Финский шлюз": False,
        "QoS": False
    }
    details = []
    
    # Проверка VPN (типичный адрес OpenVPN)
    try:
        result = subprocess.run(["ping", "-n", "1", "-w", "2000", "10.8.0.1"], 
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, 
                              shell=True, timeout=3)
        checks["VPN"] = result.returncode == 0
        details.append(f"VPN: {'✅' if checks['VPN'] else '❌'}")
    except:
        details.append("VPN: ⏸ проверка не удалась")
    
    # Проверка финского шлюза (основной сервер)
    try:
        result = subprocess.run(["curl", "-s", "-f", "--connect-timeout", "5", 
                               "http://194.53.53.98:8765/health"], 
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        checks["Финский шлюз"] = result.returncode == 0
        details.append(f"Шлюз: {'✅' if checks['Финский шлюз'] else '❌'}")
    except:
        # Альтернативная проверка через ping
        try:
            result = subprocess.run(["ping", "-n", "2", "-w", "3000", "194.53.53.98"], 
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, 
                                  shell=True, timeout=4)
            checks["Финский шлюз"] = result.returncode == 0
            details.append(f"Шлюз: {'✅' if checks['Финский шлюз'] else '❌'} (ping)")
        except:
            details.append("Шлюз: ⏸ проверка не удалась")
    
    # Проверка QoS (задержка до Google DNS)
    try:
        result = subprocess.run(["ping", "-n", "3", "-w", "3000", "8.8.8.8"], 
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, 
                              shell=True, timeout=5)
        output = result.stdout.decode('utf-8', errors='ignore')
        checks["QoS"] = result.returncode == 0 and "time=" in output
        
        if checks["QoS"]:
            # Извлекаем среднюю задержку
            import re
            times = re.findall(r"time=(\d+)ms", output)
            if times:
                avg_latency = sum(map(int, times)) / len(times)
                details.append(f"QoS: ✅ <code>{avg_latency:.0f} мс</code>")
            else:
                details.append("QoS: ✅")
        else:
            details.append("QoS: ❌")
    except:
        details.append("QoS: ⏸ проверка не удалась")
    
    all_good = all(checks.values())
    if all_good:
        return "├ Сеть (VPN / Финский шлюз / QoS): ✅ В норме"
    else:
        # Собираем только проблемные узлы
        problematic = []
        for check_name, status in checks.items():
            if not status:
                problematic.append(check_name)
        
        if problematic:
            return f"├ Сеть (VPN / Финский шлюз / QoS): ⚠️ Проблемы: {', '.join(problematic)}\n" + \
                   "\n".join([f"│   {detail}" for detail in details])
        else:
            return "├ Сеть (VPN / Финский шлюз / QoS): ✅ В норме"

def get_system_metrics():
    """Собрать системные метрики"""
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage('/')
    
    metrics = {
        "cpu_percent": psutil.cpu_percent(interval=1),
        "ram_percent": mem.percent,
        "ram_scale": get_scale_bar(mem.percent),
        "disk_percent": disk.percent,
        "disk_scale": get_scale_bar(disk.percent),
        "swap_percent": psutil.swap_memory().percent if hasattr(psutil, 'swap_memory') else 0
    }
    return metrics

def get_db_stats():
    """Получить статистику из SQLite БД"""
    global DB_PATH
    if not DB_PATH:
        DB_PATH = find_main_db()
    
    stats = {
        "total_users": 0,
        "new_last_7d": 0,
        "active_last_7d": 0,
        "available": False,
        "db_name": "не найдена"
    }
    
    if not DB_PATH:
        return stats
    
    try:
        # Открываем БД в режиме read-only
        conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
        cursor = conn.cursor()
        stats["db_name"] = os.path.basename(DB_PATH)
        
        # Проверяем доступные таблицы
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [row[0] for row in cursor.fetchall()]
        
        # Ищем таблицу пользователей (common patterns для Telegram ботов)
        user_tables = []
        for table in tables:
            table_lower = table.lower()
            if any(keyword in table_lower for keyword in ['user', 'chat', 'subscriber', 'member']):
                user_tables.append(table)
        
        if not user_tables:
            # Попробуем первую таблицу как запасной вариант
            if tables:
                user_tables = [tables[0]]
        
        if user_tables:
            user_table = user_tables[0]
            
            # Получаем структуру таблицы
            cursor.execute(f"PRAGMA table_info({user_table})")
            columns = cursor.fetchall()
            column_names = [col[1] for col in columns]
            
            # Пробуем получить общее количество записей
            try:
                cursor.execute(f"SELECT COUNT(*) FROM {user_table}")
                stats["total_users"] = cursor.fetchone()[0]
            except Exception as e:
                print(f"Ошибка подсчета записей: {e}", file=sys.stderr)
            
            # Ищем колонку с датой/временем
            date_candidates = []
            for col_name in column_names:
                col_lower = col_name.lower()
                if any(keyword in col_lower for keyword in ['date', 'time', 'created', 'joined', 'added', 'registered', 'timestamp']):
                    date_candidates.append(col_name)
            
            week_ago = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d %H:%M:%S')
            
            if date_candidates:
                date_col = date_candidates[0]
                try:
                    # Проверяем, содержит ли колонка даты
                    cursor.execute(f"SELECT {date_col} FROM {user_table} LIMIT 1")
                    sample = cursor.fetchone()
                    if sample and sample[0]:
                        cursor.execute(f"SELECT COUNT(*) FROM {user_table} WHERE {date_col} >= ?", 
                                     (week_ago,))
                        stats["new_last_7d"] = cursor.fetchone()[0]
                except Exception as e:
                    print(f"Ошибка анализа новых пользователей: {e}", file=sys.stderr)
            
            # Ищем колонку последней активности
            activity_candidates = []
            for col_name in column_names:
                col_lower = col_name.lower()
                if any(keyword in col_lower for keyword in ['last_seen', 'last_active', 'updated', 'modified', 'activity']):
                    activity_candidates.append(col_name)
            
            if activity_candidates:
                activity_col = activity_candidates[0]
                try:
                    cursor.execute(f"SELECT COUNT(*) FROM {user_table} WHERE {activity_col} >= ?", 
                                 (week_ago,))
                    stats["active_last_7d"] = cursor.fetchone()[0]
                except Exception as e:
                    print(f"Ошибка анализа активных пользователей: {e}", file=sys.stderr)
            
            stats["available"] = True
        
        conn.close()
        
    except Exception as e:
        print(f"Ошибка при чтении БД {DB_PATH}: {e}", file=sys.stderr)
    
    return stats

def check_backup():
    """Проверить свежесть бэкапа"""
    verdict = "✅"
    details = []
    
    if not os.path.exists(BACKUP_DIR):
        return "⚠️", ["Каталог бэкапа не найден"]
    
    backup_files = []
    for f in os.listdir(BACKUP_DIR):
        if f.endswith('.zip') or f.endswith('.tar.gz') or f.endswith('.db'):
            backup_files.append(f)
    
    if not backup_files:
        return "⚠️", ["Файлы бэкапа не найдены"]
    
    # Ищем самый свежий бэкап
    latest_backup = None
    latest_time = None
    
    for backup_file in backup_files:
        try:
            file_path = os.path.join(BACKUP_DIR, backup_file)
            mtime = os.path.getmtime(file_path)
            file_time = datetime.fromtimestamp(mtime)
            
            if latest_time is None or file_time > latest_time:
                latest_time = file_time
                latest_backup = backup_file
        except:
            continue
    
    if latest_time:
        hours_ago = (datetime.now() - latest_time).total_seconds() / 3600
        
        if hours_ago <= 26:
            details.append(f"├ Свежий архив: <code>{latest_backup}</code>")
            details.append(f"└ Возраст: <code>{hours_ago:.1f} ч</code>")
        else:
            verdict = "⚠️"
            details.append(f"├ Старый архив: <code>{latest_backup}</code>")
            details.append(f"└ Возраст: <code>{hours_ago:.1f} ч</code> (порог 26 ч)")
    else:
        verdict = "⚠️"
        details.append("Не удалось определить время бэкапа")
    
    return verdict, details

def build_report():
    """Построить полный отчет"""
    report_lines = []
    
    # Заголовок
    now = datetime.now().strftime("%d.%m.%Y %H:%M МСК")
    report_lines.append(f"📊 <b>Управленческий дашборд КОСМОДРОМ</b>")
    report_lines.append(f"└ Дата отчёта: <code>{now}</code>")
    report_lines.append("")
    
    # Системные метрики
    metrics = get_system_metrics()
    report_lines.append("🖥️ <b>Системные метрики</b>")
    report_lines.append(f"├ CPU: <code>{metrics['cpu_percent']}%</code>")
    report_lines.append(f"├ RAM: {metrics['ram_scale']} <code>{metrics['ram_percent']:.1f}%</code>")
    report_lines.append(f"├ Диск: {metrics['disk_scale']} <code>{metrics['disk_percent']:.1f}%</code>")
    
    # Показываем Swap только если > 0%
    if metrics['swap_percent'] > 0:
        report_lines.append(f"└ Swap: <code>{metrics['swap_percent']:.1f}%</code>")
    else:
        # Если Swap 0%, просто заканчиваем блок
        report_lines[-1] = report_lines[-1].replace('├', '└')
    
    report_lines.append("")
    
    # Сеть
    report_lines.append(check_network())
    report_lines.append("")
    
    # Продукт и аудитория
    db_stats = get_db_stats()
    if db_stats["available"]:
        report_lines.append("👥 <b>Продукт и аудитория</b>")
        report_lines.append(f"├ Всего пользователей: <code>{db_stats['total_users']}</code>")
        report_lines.append(f"├ Новых за 7 дней: <code>{db_stats['new_last_7d']}</code>")
        report_lines.append(f"└ Активных за 7 дней: <code>{db_stats['active_last_7d']}</code>")
        report_lines.append("")
    else:
        report_lines.append("👥 <b>Продукт и аудитория</b>")
        report_lines.append("└ БД недоступна для анализа")
        report_lines.append("")
    
    # Бэкап
    backup_verdict, backup_details = check_backup()
    report_lines.append("💾 <b>Честный бэкап</b>")
    report_lines.extend(backup_details)
    report_lines.append("")
    
    # Вердикт
    report_lines.append(f"<b>💡 Вердикт:</b> {backup_verdict} Все проверки завершены")
    
    return "\n".join(report_lines)

def send_to_telegram(message):
    """Отправить сообщение в Telegram"""
    if not TG_BOT_TOKEN or not OWNER_CHAT_ID:
        print("TG_BOT_TOKEN или OWNER_CHAT_ID не установлены", file=sys.stderr)
        return False
    
    url = f"https://api.telegram.org/bot{TG_BOT_TOKEN}/sendMessage"
    
    # Создаем клавиатуру с кнопкой скрытия
    keyboard = {
        "inline_keyboard": [
            [{"text": "👌 Скрыть", "callback_data": "hide_msg"}]
        ]
    }
    
    payload = {
        "chat_id": OWNER_CHAT_ID,
        "text": message,
        "parse_mode": "HTML",
        "reply_markup": json.dumps(keyboard),
        "disable_web_page_preview": True
    }
    
    try:
        response = requests.post(url, json=payload, timeout=10)
        if response.status_code == 200:
            print("Отчет успешно отправлен в Telegram")
            return True
        else:
            print(f"Ошибка Telegram API: {response.status_code} - {response.text}", 
                  file=sys.stderr)
            return False
    except Exception as e:
        print(f"Ошибка при отправке в Telegram: {e}", file=sys.stderr)
        return False

def main():
    """Основная функция"""
    print("Сбор данных для управленческого дашборда...")
    
    report = build_report()
    print("\n" + report.replace('<code>', '').replace('</code>', '') + "\n")
    
    # Отправка в Telegram
    if TG_BOT_TOKEN and OWNER_CHAT_ID:
        print("Отправка отчета в Telegram...")
        success = send_to_telegram(report)
        if success:
            print("✅ Отчет отправлен успешно")
        else:
            print("❌ Не удалось отправить отчет")
    else:
        print("⚠️ TG_BOT_TOKEN или OWNER_CHAT_ID не установлены, отправка пропущена")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())