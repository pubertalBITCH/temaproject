import os
from datetime import datetime

# Папка, в которой лежит этот скрипт
folder = os.path.dirname(os.path.abspath(__file__))

# Создаём папку backup (если ещё нет)
backup_folder = os.path.join(folder, "backup")
os.makedirs(backup_folder, exist_ok=True)

# Создаём файл report.txt и пишем в него текущую дату и время
report_path = os.path.join(backup_folder, "report.txt")
with open(report_path, "w", encoding="utf-8") as f:
    f.write(f"Отчет создан: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")

print("Автоматизация выполнена успешно! Файл создан")
