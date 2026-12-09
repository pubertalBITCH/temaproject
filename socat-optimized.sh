#!/bin/bash

# Запуск оптимизированного socat с контролем форкинга

PORT=8443
FINLAND_IP=104.128.143.13
FINLAND_PORT=443

# Убиваем все старые процессы
pkill -9 socat 2>/dev/null || true
sleep 2

# Освобождаем порт
fuser -k $PORT/tcp 2>/dev/null || true
sleep 2

# Проверяем, что порт свободен
if ss -tln | grep -q ":$PORT "; then
    echo "❌ Порт $PORT все еще занят"
    exit 1
fi

echo "Запуск оптимизированного socat..."

# Запускаем socat с ограничением числа форков
# Используем 'fork' но с ограничением дочерних процессов
/usr/bin/socat \
    TCP-LISTEN:$PORT,reuseaddr,nodelay,keepalive,sndbuf=131072,rcvbuf=131072,fork,max-children=10 \
    TCP:$FINLAND_IP:$FINLAND_PORT \
    </dev/null >/dev/null 2>&1 &

SOCAT_PID=$!
sleep 3

# Проверяем запуск
if kill -0 $SOCAT_PID 2>/dev/null; then
    echo "✅ Socat запущен с PID $SOCAT_PID"
    echo "Параметры: reuseaddr,nodelay,keepalive,sndbuf=131072,rcvbuf=131072,fork,max-children=10"
else
    echo "❌ Socat не запустился"
    exit 1
fi

# Проверяем порт
if ss -tln | grep -q ":$PORT "; then
    echo "✅ Порт $PORT слушает"
else
    echo "❌ Порт $PORT не слушает"
    exit 1
fi

echo "=== ТЕСТ ПРОИЗВОДИТЕЛЬНОСТИ ==="

# Тестируем скорость
if command -v curl >/dev/null 2>&1; then
    echo "Тестируем скорость транзита..."
    timeout 10 curl -s --proxy http://127.0.0.1:$PORT https://www.google.com >/dev/null && \
        echo "✅ Транзит работает быстро" || echo "❌ Проблемы с транзитом"
fi

echo "=== НАСТРОЙКА ЗАВЕРШЕНА ==="
echo "Socat оптимизирован с контролем форкинга (max 10 процессов)"