#!/bin/bash

# Настройка прямого проброса через iptables DNAT
# Максимальная производительность без промежуточного процесса

set -e

LOCAL_PORT=8443
FINLAND_IP=104.128.143.13
FINLAND_PORT=443

echo "=== НАСТРОЙКА ПРЯМОГО IPTABLES DNAT ==="

# Останавливаем все socat процессы
pkill -9 socat 2>/dev/null || true
sleep 2

# Очищаем старые правила iptables
iptables -t nat -F
iptables -t mangle -F

# Включаем IP forwarding
sysctl -w net.ipv4.ip_forward=1

# Настраиваем DNAT проброс
# PREROUTING: меняем адрес назначения на финский сервер
# POSTROUTING: маскируем исходящий трафик (MASQUERADE)
iptables -t nat -A PREROUTING -p tcp --dport $LOCAL_PORT -j DNAT --to-destination $FINLAND_IP:$FINLAND_PORT
iptables -t nat -A POSTROUTING -p tcp -d $FINLAND_IP --dport $FINLAND_PORT -j MASQUERADE

# Настраиваем MSS clamping для мобильных сетей
iptables -t mangle -A POSTROUTING -p tcp --tcp-flags SYN,RST SYN -j TCPMSS --clamp-mss-to-pmtu

echo "=== ПРОВЕРКА НАСТРОЙКИ ==="

# Проверяем правила iptables
echo "Правила NAT:"
iptables -t nat -L -n --line-numbers
echo
echo "Правила MANGLE:"
iptables -t mangle -L -n --line-numbers

# Проверяем, что порт свободен
if ss -tln | grep -q ":$LOCAL_PORT "; then
    echo "❌ Порт $LOCAL_PORT все еще занят"
    exit 1
else
    echo "✅ Порт $LOCAL_PORT свободен для iptables"
fi

echo "=== СОХРАНЕНИЕ НАСТРОЕК ==="

# Сохраняем настройки для автоматической загрузки
cat > /etc/network/if-up.d/99-iptables-dnat << 'EOF'
#!/bin/sh
# Apply iptables DNAT rules on network interface up
if [ "$IFACE" = "eth0" ] || [ "$IFACE" = "ens3" ]; then
    # Enable IP forwarding
    sysctl -w net.ipv4.ip_forward=1
    
    # Clear old rules
    iptables -t nat -F
    iptables -t mangle -F
    
    # Setup DNAT forwarding
    iptables -t nat -A PREROUTING -p tcp --dport 8443 -j DNAT --to-destination 104.128.143.13:443
    iptables -t nat -A POSTROUTING -p tcp -d 104.128.143.13 --dport 443 -j MASQUERADE
    
    # MSS clamping for mobile networks
    iptables -t mangle -A POSTROUTING -p tcp --tcp-flags SYN,RST SYN -j TCPMSS --clamp-mss-to-pmtu
fi
EOF

chmod +x /etc/network/if-up.d/99-iptables-dnat

# Сохраняем IP forwarding
sed -i 's/^#*net.ipv4.ip_forward=.*/net.ipv4.ip_forward=1/' /etc/sysctl.conf
sysctl -p

echo "=== НАСТРОЙКА ЗАВЕРШЕНА ==="
echo "✅ Прямой iptables DNAT настроен"
echo "📍 Порт 8443 -> $FINLAND_IP:$FINLAND_PORT"
echo "⚡ Максимальная производительность (без промежуточного процесса)"
echo "📱 MSS clamping для мобильных сетей включен"