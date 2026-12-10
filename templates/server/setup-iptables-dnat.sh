#!/usr/bin/env bash
# =============================================================================
# setup-iptables-dnat.sh — прямой проброс через iptables DNAT
# -----------------------------------------------------------------------------
# Максимальная производительность без промежуточного процесса: VPS принимает
# трафик на <LOCAL_PORT> и прозрачно перенаправляет его на прокси-узел.
# Замените плейсхолдеры <PROXY_IP>, <LOCAL_PORT>, <PROXY_PORT>, <IFACE>.
#
# ВНИМАНИЕ: скрипт очищает таблицы nat/mangle. Не запускайте на хосте, где
# уже есть важные правила — сначала сохраните их (iptables-save).
# =============================================================================
set -euo pipefail

LOCAL_PORT="${LOCAL_PORT:-<LOCAL_PORT>}"
PROXY_IP="${PROXY_IP:-<PROXY_IP>}"
PROXY_PORT="${PROXY_PORT:-<PROXY_PORT>}"
IFACE="${IFACE:-<IFACE>}"

echo "=== НАСТРОЙКА ПРЯМОГО IPTABLES DNAT ==="

pkill -9 socat 2>/dev/null || true
sleep 2

iptables -t nat -F
iptables -t mangle -F

sysctl -w net.ipv4.ip_forward=1

iptables -t nat -A PREROUTING -p tcp --dport "$LOCAL_PORT" -j DNAT --to-destination "${PROXY_IP}:${PROXY_PORT}"
iptables -t nat -A POSTROUTING -p tcp -d "$PROXY_IP" --dport "$PROXY_PORT" -j MASQUERADE

# MSS clamping для мобильных сетей.
iptables -t mangle -A POSTROUTING -p tcp --tcp-flags SYN,RST SYN -j TCPMSS --clamp-mss-to-pmtu

echo "=== ПРОВЕРКА НАСТРОЙКИ ==="
echo "Правила NAT:"
iptables -t nat -L -n --line-numbers
echo
echo "Правила MANGLE:"
iptables -t mangle -L -n --line-numbers

if ss -tln | grep -q ":${LOCAL_PORT} "; then
    echo "❌ Порт ${LOCAL_PORT} всё ещё занят"
    exit 1
else
    echo "✅ Порт ${LOCAL_PORT} свободен для iptables"
fi

echo "=== СОХРАНЕНИЕ НАСТРОЕК ==="

cat > /etc/network/if-up.d/99-iptables-dnat <<EOF
#!/bin/sh
# Применение DNAT-правил при поднятии интерфейса.
if [ "\$IFACE" = "${IFACE}" ]; then
    sysctl -w net.ipv4.ip_forward=1
    iptables -t nat -F
    iptables -t mangle -F
    iptables -t nat -A PREROUTING -p tcp --dport ${LOCAL_PORT} -j DNAT --to-destination ${PROXY_IP}:${PROXY_PORT}
    iptables -t nat -A POSTROUTING -p tcp -d ${PROXY_IP} --dport ${PROXY_PORT} -j MASQUERADE
    iptables -t mangle -A POSTROUTING -p tcp --tcp-flags SYN,RST SYN -j TCPMSS --clamp-mss-to-pmtu
fi
EOF

chmod +x /etc/network/if-up.d/99-iptables-dnat

sed -i 's/^#*net.ipv4.ip_forward=.*/net.ipv4.ip_forward=1/' /etc/sysctl.conf
sysctl -p

echo "=== НАСТРОЙКА ЗАВЕРШЕНА ==="
echo "✅ Прямой iptables DNAT настроен"
echo "📍 Порт ${LOCAL_PORT} -> ${PROXY_IP}:${PROXY_PORT}"
echo "⚡ Максимальная производительность (без промежуточного процесса)"
echo "📱 MSS clamping для мобильных сетей включён"
