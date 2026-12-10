@echo off
echo 🔄 Обновление VPS сервера sample_project...

REM Проверяем, что мы в корне проекта
if not exist .env (
    echo ❌ Файл .env не найден. Сначала выполните настройку VPS.
    exit /b 1
)

echo ⏹ Останавливаем контейнеры...
docker-compose down

echo 📥 Получаем обновления из Git...
git pull origin main

echo 🐍 Обновляем зависимости Python...
pip install -r requirements.txt

echo 🐳 Пересобираем контейнеры...
docker-compose build

echo 🚀 Запускаем контейнеры...
docker-compose up -d

echo ✅ Обновление VPS завершено!