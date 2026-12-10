@echo off
echo 🔄 Обновление VPS сервера sample_project через SSH...
echo.
echo 📋 Текущий хеш коммита: dad1b493548dadb70fc42ff0150b4a7b16f57e7c
echo.
echo 📝 Инструкция для ручного обновления:
echo 1. Подключитесь к VPS серверу через SSH
echo 2. Выполните команды:
echo    cd ~/sample_project/projects/sample_project
echo    chmod +x deploy/vps_update.sh
echo    ./deploy/vps_update.sh
echo 3. Проверьте статус: docker compose ps
echo 4. Убедитесь, что хеш коммита совпадает: git log -1 --format=%%H
echo.
echo ✅ После обновления сервер будет работать с гарантированной обработкой видеокружков
echo    и отправкой статуса "🎥 Смотрю и слушаю кружочек..."
pause