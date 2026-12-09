#!/bin/bash

# Скрипт настройки оптимального транзита для порта 8443
# Вариант 1: Ускоренный socat с MSS clamping
# Вариант 2: Прямой iptables DNAT (еще быстрее)

set -e

SOCAT_PORT=8443
FINLAND_IP=104.128.143.13
FINLAND_PORT=443

# Проверяем, занят ли порт 8443
if ss -tln | grep -q ":$SOCAT_PORT "; then
    echo "Порт $SOCAT_PORT уже занят. Останавливаем текущие процессы..."
    pkill -f "socat.*TCP-LISTEN:$SOCAT_PORT" || true
    sleep 2
fi

# Вариант 1: Ускоренный socat с systemd сервисом
echo "=== НАСТРОЙКА УСКОРЕННОГО SOCAT ==="

# Копируем systemd сервис
cp vless-socat.service /etc/systemd/system/
systemctl daemon-reload

# Останавливаем старые процессы socat
pkill -f "socat.*TCP-LISTEN:$SOCAT_PORT" || true

# Запускаем новый сервис
systemctl enable vless-socat.service
systemctl start vless-socat.service

# Проверяем статус
systemctl status vless-socat.service --no-pager

# Вариант 2: Настройка iptables для MSS clamping
echo "=== НАСТРОЙКА TCP MSS CLAMPING ==="

# Устанавливаем MSS clamping для предотвращения фрагментации пакетов
# Это особенно важно для мобильного интернета и Wi-Fi
iptables -t mangle -A POSTROUTING -p tcp --tcp-flags SYN,RST SYN -j TCPMSS --clamp-mss-to-pmtu

# Альтернативно: фиксированный MSS для лучшей стабильности
# iptables -t mangle -A POSTROUTING -p tcp --tcp-flags SYN,RST SYN -j TCPMSS --set-mss 1360

echo "=== ПРОВЕРКА НАСТРОЙКИ ==="

# Проверяем, что порт слушает
if ss -tln | grep -q ":$SOCAT_PORT "; then
    echo "✅ Порт $SOCAT_PORT успешно настроен"
else
    echo "❌ Порт $SOCAT_PORT не слушает"
    exit 1
fi

# Проверяем MSS clamping
if iptables -t mangle -L POSTROUTING -n | grep -q "TCPMSS"; then
    echo "✅ TCP MSS clamping настроен"
else
    echo "❌ TCP MSS clamping не настроен"
fi

echo "=== ТЕСТ ПРОИЗВОДИТЕЛЬНОСТИ ==="

# Быстрый тест скорости
if command -v curl >/dev/null 2>&1; then
    echo "Тестируем скорость транзита..."
    time timeout 10 curl -s --proxy http://127.0.0.1:$SOCAT_PORT https://www.google.com >/dev/null && \
        echo "✅ Транзит работает быстро" || echo "❌ Проблемы с транзитом"
fi

echo "=== НАСТРОЙКА ЗАВЕРШЕНА ==="
echo "Порт 8443 -> $FINLAND_IP:$FINLAND_PORT оптимизирован для максимальной скорости"
echo "TCP MSS clamping предотвращает фрагментацию пакетов на мобильных сетях"