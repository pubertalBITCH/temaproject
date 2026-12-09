#!/bin/bash

# Полная оптимизация сети для максимальной скорости транзита
# Включает: TCP параметры ядра, BBR, MSS clamping, увеличение буферов

set -e

echo "=== ПОЛНАЯ ОПТИМИЗАЦИЯ СЕТИ ==="

# 1. Оптимизация TCP параметров ядра
echo "Оптимизация TCP параметров ядра..."

# Увеличиваем буферы TCP
sysctl -w net.core.rmem_max=134217728
sysctl -w net.core.wmem_max=134217728
sysctl -w net.core.rmem_default=1048576
sysctl -w net.core.wmem_default=1048576

# Оптимизация TCP стек
sysctl -w net.ipv4.tcp_rmem="4096 1048576 134217728"
sysctl -w net.ipv4.tcp_wmem="4096 1048576 134217728"
sysctl -w net.ipv4.tcp_mem="786432 1048576 1572864"

# Включаем быстрые ACK и оконные scaling
sysctl -w net.ipv4.tcp_window_scaling=1
sysctl -w net.ipv4.tcp_timestamps=1
sysctl -w net.ipv4.tcp_sack=1
sysctl -w net.ipv4.tcp_fack=1

# Уменьшаем таймауты для быстрого восстановления
sysctl -w net.ipv4.tcp_keepalive_time=300
sysctl -w net.ipv4.tcp_keepalive_intvl=30
sysctl -w net.ipv4.tcp_keepalive_probes=3
sysctl -w net.ipv4.tcp_fin_timeout=10

# 2. Включаем BBR congestion control
echo "Включение BBR congestion control..."
sysctl -w net.core.default_qdisc=fq
sysctl -w net.ipv4.tcp_congestion_control=bbr

# 3. Настройка MSS clamping для мобильных сетей
echo "Настройка TCP MSS clamping..."

# Очищаем старые правила
iptables -t mangle -F POSTROUTING 2>/dev/null || true

# Устанавливаем MSS clamping для предотвращения фрагментации
# Особенно важно для мобильного интернета и Wi-Fi
iptables -t mangle -A POSTROUTING -p tcp --tcp-flags SYN,RST SYN -j TCPMSS --clamp-mss-to-pmtu

# Альтернатива: фиксированный MSS 1360 для лучшей стабильности
# iptables -t mangle -A POSTROUTING -p tcp --tcp-flags SYN,RST SYN -j TCPMSS --set-mss 1360

# 4. Увеличиваем лимиты файловых дескрипторов
echo "Увеличение лимитов файловых дескрипторов..."
ulimit -n 65536

# 5. Сохраняем настройки для автоматической загрузки
echo "Сохранение настроек для автоматической загрузки..."

# Создаем файл для системных настроек
cat > /etc/sysctl.d/99-network-optimization.conf << EOF
# Network optimization for high-speed transit
net.core.rmem_max = 134217728
net.core.wmem_max = 134217728
net.core.rmem_default = 1048576
net.core.wmem_default = 1048576
net.ipv4.tcp_rmem = 4096 1048576 134217728
net.ipv4.tcp_wmem = 4096 1048576 134217728
net.ipv4.tcp_mem = 786432 1048576 1572864
net.ipv4.tcp_window_scaling = 1
net.ipv4.tcp_timestamps = 1
net.ipv4.tcp_sack = 1
net.ipv4.tcp_fack = 1
net.ipv4.tcp_keepalive_time = 300
net.ipv4.tcp_keepalive_intvl = 30
net.ipv4.tcp_keepalive_probes = 3
net.ipv4.tcp_fin_timeout = 10
net.core.default_qdisc = fq
net.ipv4.tcp_congestion_control = bbr
EOF

# Создаем скрипт для применения iptables правил при загрузке
cat > /etc/network/if-up.d/99-mss-clamping << 'EOF'
#!/bin/sh
# Apply MSS clamping on network interface up
if [ "$IFACE" = "eth0" ] || [ "$IFACE" = "ens3" ]; then
    iptables -t mangle -F POSTROUTING 2>/dev/null
    iptables -t mangle -A POSTROUTING -p tcp --tcp-flags SYN,RST SYN -j TCPMSS --clamp-mss-to-pmtu
fi
EOF

chmod +x /etc/network/if-up.d/99-mss-clamping

# 6. Применяем настройки немедленно
echo "Применение настроек..."
sysctl -p /etc/sysctl.d/99-network-optimization.conf

# 7. Проверяем настройки
echo "=== ПРОВЕРКА НАСТРОЕК ==="
echo "TCP congestion control: $(sysctl net.ipv4.tcp_congestion_control | cut -d' ' -f3)"
echo "BBR enabled: $(sysctl net.ipv4.tcp_congestion_control | grep -q bbr && echo '✅' || echo '❌')"
echo "MSS clamping: $(iptables -t mangle -L POSTROUTING -n | grep -q TCPMSS && echo '✅' || echo '❌')"
echo "Buffer sizes: rmem_max=$(sysctl net.core.rmem_max | cut -d' ' -f3)"

echo "=== ОПТИМИЗАЦИЯ ЗАВЕРШЕНА ==="
echo "Сеть оптимизирована для максимальной скорости транзита"
echo "- BBR congestion control включен"
echo "- TCP буферы увеличены"
echo "- MSS clamping предотвращает фрагментацию пакетов"
echo "- Настройки сохраняются после перезагрузки"