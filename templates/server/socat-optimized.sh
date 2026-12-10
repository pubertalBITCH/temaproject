#!/usr/bin/env bash
# =============================================================================
# socat-optimized.sh — запуск оптимизированного socat с контролем форкинга
# -----------------------------------------------------------------------------
# Альтернатива systemd-юниту: полезно для cron/ручной отладки и бенчмарков.
# Замените плейсхолдеры <PROXY_IP>, <LOCAL_PORT>, <PROXY_PORT>.
# =============================================================================
set -uo pipefail

LOCAL_PORT="${LOCAL_PORT:-<LOCAL_PORT>}"
PROXY_IP="${PROXY_IP:-<PROXY_IP>}"
PROXY_PORT="${PROXY_PORT:-<PROXY_PORT>}"

# Убиваем старые процессы и освобождаем порт.
pkill -9 socat 2>/dev/null || true
sleep 2
fuser -k "${LOCAL_PORT}/tcp" 2>/dev/null || true
sleep 2

if ss -tln | grep -q ":${LOCAL_PORT} "; then
    echo "❌ Порт ${LOCAL_PORT} всё ещё занят"
    exit 1
fi

echo "Запуск оптимизированного socat..."

/usr/bin/socat \
    "TCP-LISTEN:${LOCAL_PORT},reuseaddr,nodelay,keepalive,sndbuf=131072,rcvbuf=131072,fork,max-children=10" \
    "TCP:${PROXY_IP}:${PROXY_PORT}" \
    </dev/null >/dev/null 2>&1 &

SOCAT_PID=$!
sleep 3

if kill -0 "$SOCAT_PID" 2>/dev/null; then
    echo "✅ Socat запущен с PID ${SOCAT_PID}"
    echo "Параметры: reuseaddr,nodelay,keepalive,sndbuf=131072,rcvbuf=131072,fork,max-children=10"
else
    echo "❌ Socat не запустился"
    exit 1
fi

if ss -tln | grep -q ":${LOCAL_PORT} "; then
    echo "✅ Порт ${LOCAL_PORT} слушает"
else
    echo "❌ Порт ${LOCAL_PORT} не слушает"
    exit 1
fi

echo "=== ТЕСТ ПРОИЗВОДИТЕЛЬНОСТИ ==="

if command -v curl >/dev/null 2>&1; then
    echo "Тестируем скорость транзита..."
    timeout 10 curl -s --proxy "http://127.0.0.1:${LOCAL_PORT}" https://www.google.com >/dev/null \
        && echo "✅ Транзит работает быстро" \
        || echo "❌ Проблемы с транзитом"
fi

echo "=== НАСТРОЙКА ЗАВЕРШЕНА ==="
echo "Socat оптимизирован с контролем форкинга (max 10 процессов)"
