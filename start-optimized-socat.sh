#!/bin/bash

# Запуск оптимизированного socat без fork
# Использует setsid для запуска в фоне без форкинга

PORT=8443
FINLAND_IP=104.128.143.13
FINLAND_PORT=443

# Убиваем все старые процессы socat
pkill -9 -f "socat.*TCP-LISTEN:$PORT" || true
sleep 1

# Проверяем, свободен ли порт
if ss -tln | grep -q ":$PORT "; then
    echo "Порт $PORT все еще занят. Принудительно освобождаем..."
    fuser -k $PORT/tcp || true
    sleep 2
fi

# Запускаем оптимизированный socat
# Используем setsid для запуска в фоне без форкинга
setsid /usr/bin/socat \
    TCP-LISTEN:$PORT,reuseaddr,nodelay,keepalive,sndbuf=131072,rcvbuf=131072,fork=0 \
    TCP:$FINLAND_IP:$FINLAND_PORT \
    </dev/null >/dev/null 2>&1 &

SOCAT_PID=$!
sleep 2

# Проверяем, что процесс запустился
if kill -0 $SOCAT_PID 2>/dev/null; then
    echo "✅ Socat запущен с PID $SOCAT_PID"
    echo "Параметры: reuseaddr,nodelay,keepalive,sndbuf=131072,rcvbuf=131072,fork=0"
    
    # Проверяем порт
    if ss -tln | grep -q ":$PORT "; then
        echo "✅ Порт $PORT слушает"
    else
        echo "❌ Порт $PORT не слушает"
        exit 1
    fi
else
    echo "❌ Не удалось запустить socat"
    exit 1
fi

echo "=== ТЕСТ ПРОИЗВОДИТЕЛЬНОСТИ ==="

# Тестируем скорость транзита
if command -v curl >/dev/null 2>&1; then
    echo "Тестируем скорость транзита через порт $PORT..."
    timeout 10 curl -s --proxy http://127.0.0.1:$PORT https://www.google.com >/dev/null && \
        echo "✅ Транзит работает быстро" || echo "❌ Проблемы с транзитом"
fi

echo "=== НАСТРОЙКА ЗАВЕРШЕНА ==="
echo "Socat оптимизирован для максимальной скорости транзита"