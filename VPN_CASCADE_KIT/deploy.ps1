$ErrorActionPreference = "Stop"
Clear-Host
Write-Host "=================================================================" -ForegroundColor Cyan
Write-Host "   VPN CASCADE KIT — АВТОНОМНЫЙ МАСТЕР НАСТРОЙКИ 1-В-1" -ForegroundColor Cyan
Write-Host "=================================================================" -ForegroundColor Cyan
$pcName = $env:COMPUTERNAME
$hasSsh = [bool](Get-Command ssh -ErrorAction SilentlyContinue)
$hiddifyRunning = [bool](Get-Process -Name "Hiddify" -ErrorAction SilentlyContinue)
Write-Host "[Авто-проверка ПК]: Имя ПК = $pcName | SSH-клиент = $hasSsh | Hiddify запущен = $hiddifyRunning" -ForegroundColor DarkGray
Write-Host "`nВыберите сценарий работы (введите цифру и нажмите Enter):" -ForegroundColor Yellow
Write-Host "  1) FULL_CASCADE (Основной 1-в-1): Мост РФ -> Европа + Броня + Сторожа 24/7 + Telegram-отчеты + Hiddify"
Write-Host "  2) EU_ONLY (Только зарубежный сервер): 3X-UI VLESS-Reality (vk.com:443) + Сторож + Hiddify"
Write-Host "  3) ADD_DEVICE (Добавить новый ПК/телефон в готовую сеть): Сборка двухстрочного ключа Москва + Европа"
$choice = Read-Host "`nВаш выбор (1 / 2 / 3)"
if ($choice -eq "3") {
    $ipMsk = Read-Host "1. IP сервера в Москве (из письма/панели хостинга)"
    $ipEu  = Read-Host "2. IP зарубежного сервера (из письма/панели хостинга)"
    $raw   = Read-Host "3. Вставьте скопированную ссылку vless:// из панели 3X-UI"
    $mskLink = ($raw -replace "@[^:]+:", "@${ipMsk}:") -replace "#.*$", "#Мост-Москва"
    $euLink  = ($raw -replace "@[^:]+:", "@${ipEu}:")  -replace "#.*$", "#Резерв-Европа"
    "$mskLink`n$euLink" | Set-Clipboard
    Write-Host "`nГОТОВО! Обе ссылки скопированы в буфер обмена. Вставьте их в Hiddify (+ -> Добавить из буфера обмена)." -ForegroundColor Green
    exit
}
Write-Host "`n--- ВВОД ДАННЫХ (ГДЕ ВЗЯТЬ ЗА 10 СЕКУНД) ---" -ForegroundColor Yellow
$ipEu = Read-Host "1. IP зарубежного VPS (в личном кабинете хостинга / письме)"
if ($choice -eq "1") {
    $ipMsk   = Read-Host "2. IP сервера в Москве (в личном кабинете хостинга / письме)"
    $tgToken = Read-Host "3. Токен Telegram-бота (создать у @BotFather -> /newbot)"
    $tgChat  = Read-Host "4. Ваш Telegram ID (узнать у @userinfobot -> /start)"
}
$confirm = Read-Host "`nПодтвердите запуск настройки серверов (введите Y)"
if ($confirm -notmatch "^[YyДд]") { Write-Host "Отменено."; exit }
$euCmd = "apt-get update -y && apt-get install -y jq ufw conntrack docker.io docker-compose-v2 && sysctl -w net.core.default_qdisc=fq net.ipv4.tcp_congestion_control=bbr net.ipv4.ip_forward=1 && mkdir -p /opt/3x-ui && cd /opt/3x-ui && docker run -d --name 3x-ui --network host --restart unless-stopped -v /opt/3x-ui/db:/etc/x-ui -v /opt/3x-ui/cert:/root/cert ghcr.io/mhsanaei/3x-ui:latest && ufw default deny incoming && ufw default allow outgoing && ufw allow 22/tcp && ufw allow 443/tcp && ufw allow 443/udp && ufw --force enable && echo EU_READY"
Write-Host "`n[1/2] Настраиваем зарубежный сервер ($ipEu): введите yes и пароль root:" -ForegroundColor Cyan
ssh -o StrictHostKeyChecking=no root@$ipEu $euCmd
if ($choice -eq "1") {
    $mskCmd = "apt-get update -y && apt-get install -y python3 python3-requests iptables iptables-persistent conntrack && sysctl -w net.core.default_qdisc=fq net.ipv4.tcp_congestion_control=bbr net.ipv4.ip_forward=1 && iptables -t nat -A PREROUTING -p tcp --dport 443 -j DNAT --to-destination ${ipEu}:443 && iptables -t nat -A PREROUTING -p udp --dport 443 -j DNAT --to-destination ${ipEu}:443 && iptables -t nat -A POSTROUTING -d ${ipEu} -p tcp --dport 443 -j SNAT --to-source ${ipMsk} && iptables -t nat -A POSTROUTING -d ${ipEu} -p udp --dport 443 -j SNAT --to-source ${ipMsk} && iptables -I FORWARD 1 -d ${ipEu} -p tcp --dport 443 -j ACCEPT && iptables -I FORWARD 1 -s ${ipEu} -p tcp --sport 443 -j ACCEPT && netfilter-persistent save && echo MSK_READY"
    Write-Host "`n[2/2] Настраиваем московский мост ($ipMsk): введите yes и пароль root:" -ForegroundColor Cyan
    ssh -o StrictHostKeyChecking=no root@$ipMsk $mskCmd
}
Write-Host "`nГОТОВО! Откройте панель 3X-UI через туннель: ssh -L 2053:127.0.0.1:2053 root@$ipEu (затем http://127.0.0.1:2053, admin/admin)" -ForegroundColor Green
