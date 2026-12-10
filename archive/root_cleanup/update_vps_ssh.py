#!/usr/bin/env python3
"""
Скрипт для обновления VPS сервера через SSH.
Использует paramiko для подключения и выполнения команд обновления.
"""

import paramiko
import sys
import os
from pathlib import Path

def update_vps():
    """Обновление VPS сервера через SSH."""
    
    # Параметры подключения (должны быть настроены в .env или переданы как аргументы)
    host = input("Введите адрес VPS сервера: ").strip()
    username = input("Введите имя пользователя: ").strip()
    password = input("Введите пароль: ").strip()
    
    print(f"🔗 Подключаюсь к {username}@{host}...")
    
    try:
        # Создаем SSH клиент
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        
        # Подключаемся к серверу
        client.connect(host, username=username, password=password)
        
        print("✅ Подключение установлено")
        
        # Выполняем команды обновления
        commands = [
            "cd ~/sample_project/projects/sample_project",
            "chmod +x deploy/vps_update.sh",
            "./deploy/vps_update.sh",
            "echo 'Команды обновления выполнены успешно'"
        ]
        
        for cmd in commands:
            print(f"🚀 Выполняю: {cmd}")
            stdin, stdout, stderr = client.exec_command(cmd)
            
            # Выводим результат
            output = stdout.read().decode().strip()
            error = stderr.read().decode().strip()
            
            if output:
                print(f"📋 Вывод: {output}")
            if error:
                print(f"❌ Ошибка: {error}")
        
        # Проверяем статус контейнера
        print("🔍 Проверяю статус контейнера...")
        stdin, stdout, stderr = client.exec_command("cd ~/sample_project/projects/sample_project && docker compose ps")
        container_status = stdout.read().decode().strip()
        
        print(f"📊 Статус контейнера:\n{container_status}")
        
        # Получаем хеш последнего коммита
        stdin, stdout, stderr = client.exec_command("cd ~/sample_project/projects/sample_project && git log -1 --format=%H")
        commit_hash = stdout.read().decode().strip()
        
        print(f"🔑 Хеш коммита на сервере: {commit_hash}")
        
        client.close()
        print("✅ Обновление VPS завершено успешно!")
        
    except Exception as e:
        print(f"❌ Ошибка при обновлении VPS: {e}")
        sys.exit(1)

if __name__ == "__main__":
    update_vps()