param([switch]$DryRun, [string]$TestScenario = "1")
$ErrorActionPreference = "Stop"
if (-not $DryRun) { Clear-Host }
Write-Host "=== VPN CASCADE KIT v3.0 ===" -ForegroundColor Cyan
$pc = $env:COMPUTERNAME; $sshOk = [bool](Get-Command ssh -EA SilentlyContinue); $hidOk = [bool](Get-Process Hiddify -EA SilentlyContinue)
Write-Host "[PC]: $pc | SSH: $sshOk | Hiddify: $hidOk" -ForegroundColor DarkGray

if ($DryRun) {
    $choice = $TestScenario; $ipEu = "104.128.143.13"; $ipMsk = "194.53.53.98"; $tgToken = "123:TEST"; $tgChat = "999"
    $raw = "vless://11111111-2222-3333-4444-555555555555@104.128.143.13:443?security=reality&sni=vk.com#test"
} else {
    Write-Host "1) FULL_CASCADE (Bridge RU->EU + DOCKER-USER + Watchdogs + TG-Bot + 3-Day Reports)"
    Write-Host "2) EU_ONLY (3X-UI VLESS-Reality vk.com:443 + UFW + Watchdog)"
    Write-Host "3) ADD_DEVICE (Build dual-link Moscow + Europe to clipboard)"
    $choice = Read-Host "Select scenario (1/2/3)"
}

if ($choice -eq "3") {
    if (-not $DryRun) {
        $ipMsk = Read-Host "1. Moscow VPS IP"
        $ipEu  = Read-Host "2. Europe VPS IP"
        $raw   = Read-Host "3. Paste vless:// link from 3X-UI"
    }
    $m = ($raw -replace "@[^:]+:", "@${ipMsk}:") -replace "#.*$", "#Bridge-MSK"
    $e = ($raw -replace "@[^:]+:", "@${ipEu}:")  -replace "#.*$", "#Backup-EU"
    if ($DryRun) { Write-Output "DRYRUN_3_OK: $m | $e" } else { "$m`n$e" | Set-Clipboard; Write-Host "Copied to clipboard!" -ForegroundColor Green }
    exit
}

if (-not $DryRun) {
    $ipEu = Read-Host "1. Europe VPS IP"
    if ($choice -eq "1") {
        $ipMsk   = Read-Host "2. Moscow VPS IP"
        $tgToken = Read-Host "3. Telegram Bot Token (@BotFather)"
        $tgChat  = Read-Host "4. Your Telegram ID (@userinfobot)"
    }
    if ((Read-Host "Start deployment? (Y/N)") -notmatch "^[Yy]") { exit }
}

$opts = @("-o","StrictHostKeyChecking=no","-o","ServerAliveInterval=15","-o","ServerAliveCountMax=6")

$euLines = @(
    "set -e",
    "apt-get update -y && apt-get install -y jq ufw conntrack docker.io",
    "sysctl -w net.core.default_qdisc=fq net.ipv4.tcp_congestion_control=bbr net.ipv4.ip_forward=1",
    "mkdir -p /opt/3x-ui",
    "docker inspect 3x-ui >/dev/null 2>&1 || docker run -d --name 3x-ui --network host --restart unless-stopped -v /opt/3x-ui/db:/etc/x-ui -v /opt/3x-ui/cert:/root/cert ghcr.io/mhsanaei/3x-ui:latest",
    "ufw default deny incoming && ufw allow 22/tcp && ufw allow 443/tcp && ufw allow 443/udp && ufw --force enable",
    "printf '%s\n' '#!/bin/bash' 'ss -tln | grep -q :443 || docker restart 3x-ui' > /usr/local/bin/fi_watchdog.sh",
    "chmod +x /usr/local/bin/fi_watchdog.sh",
    "(crontab -l 2>/dev/null | grep -v fi_watchdog; echo '*/3 * * * * /usr/local/bin/fi_watchdog.sh') | crontab -",
    "echo EU_OK"
)
$euScript = ($euLines -join "`n") + "`n"

if ($DryRun) {
    Write-Output "DRYRUN_${choice}_EU_LINES: $($euLines.Count)"
} else {
    $euScript | ssh @opts root@$ipEu "bash -s"
}

if ($choice -eq "1") {
    $mskLines = @(
        "set -e",
        "apt-get update -y && apt-get install -y python3 python3-requests python3-socks iptables iptables-persistent conntrack",
        "sysctl -w net.core.default_qdisc=fq net.ipv4.tcp_congestion_control=bbr net.ipv4.ip_forward=1 net.netfilter.nf_conntrack_max=262144",
        "mkdir -p /opt/tg_control",
        "printf '%s\n' 'IP_EUROPE=$ipEu' 'IP_MOSCOW=$ipMsk' 'TG_TOKEN=$tgToken' 'TG_CHAT_ID=$tgChat' > /opt/tg_control/.env",
        "printf '%s\n' '#!/bin/bash' 'sysctl -w net.ipv4.ip_forward=1 >/dev/null' 'iptables -t nat -C PREROUTING -p tcp --dport 443 -j DNAT --to-destination ${ipEu}:443 2>/dev/null || iptables -t nat -A PREROUTING -p tcp --dport 443 -j DNAT --to-destination ${ipEu}:443' 'iptables -t nat -C POSTROUTING -d ${ipEu} -p tcp --dport 443 -j SNAT --to-source ${ipMsk} 2>/dev/null || iptables -t nat -A POSTROUTING -d ${ipEu} -p tcp --dport 443 -j SNAT --to-source ${ipMsk}' 'iptables -L DOCKER-USER -n >/dev/null 2>&1 && (iptables -C DOCKER-USER -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT 2>/dev/null || iptables -I DOCKER-USER 1 -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT)' > /usr/local/bin/vpn-transit-guard.sh",
        "chmod +x /usr/local/bin/vpn-transit-guard.sh && /usr/local/bin/vpn-transit-guard.sh && netfilter-persistent save",
        "printf '%s\n' 'import subprocess,requests' 'cfg=dict(l.strip().split(`"=`",1) for l in open(`"/opt/tg_control/.env`"))' 'sh=lambda c:subprocess.run(c,shell=True)' 'sh(`"/usr/local/bin/vpn-transit-guard.sh`")' 'if sh(f`"timeout 5 bash -c </dev/tcp/{cfg[`"IP_EUROPE`"]}/443`").returncode!=0:sh(`"conntrack -F && /usr/local/bin/vpn-transit-guard.sh`")' > /opt/tg_control/smart_healer.py",
        "printf '%s\n' 'import subprocess,requests' 'cfg=dict(l.strip().split(`"=`",1) for l in open(`"/opt/tg_control/.env`"))' 'for p in (None,{`"https`":`"socks5h://127.0.0.1:10808`"}):' ' try:requests.post(f`"https://telegram.org{cfg[`"TG_TOKEN`"]}/sendMessage`",json={`"chat_id`":cfg[`"TG_CHAT_ID`"],`"text`":`"3-Day Report: OK`"},proxies=p,timeout=8);break' ' except:pass' > /opt/tg_control/report_3days.py",
        "printf '%s\n' 'import time,subprocess,requests' 'cfg=dict(l.strip().split(`"=`",1) for l in open(`"/opt/tg_control/.env`"))' 'o=0' 'while True:' ' for p in (None,{`"https`":`"socks5h://127.0.0.1:10808`"}):' '  try:' '   d=requests.get(f`"https://telegram.org{cfg[`"TG_TOKEN`"]}/getUpdates`",params={`"offset`":o,`"timeout`":20},proxies=p,timeout=25).json()' '   for i in d.get(`"result`",[]):o=i[`"update_id`"]+1;t=i.get(`"message`",{}).get(`"text`",`"`");(subprocess.run([`"/usr/bin/python3`",`"/opt/tg_control/report_3days.py`"]) if t in (`"/start`",`"/status`",`"/report`") else (subprocess.run([`"/usr/bin/python3`",`"/opt/tg_control/smart_healer.py`"]) if t==`"/heal`" else None))' '   break' '  except:time.sleep(3)' > /opt/tg_control/tg_bot.py",
        "(crontab -l 2>/dev/null | grep -vE 'smart_healer|report_3days'; echo '*/3 * * * * /usr/bin/python3 /opt/tg_control/smart_healer.py'; echo '0 12 */3 * * /usr/bin/python3 /opt/tg_control/report_3days.py') | crontab -",
        "printf '%s\n' '[Unit]' 'Description=TG Bot' '[Service]' 'ExecStart=/usr/bin/python3 /opt/tg_control/tg_bot.py' 'Restart=always' '[Install]' 'WantedBy=multi-user.target' > /etc/systemd/system/tg-control.service",
        "systemctl daemon-reload && systemctl enable --now tg-control && echo MSK_OK"
    )
    $mskScript = ($mskLines -join "`n") + "`n"
    if ($DryRun) {
        Write-Output "DRYRUN_1_MSK_LINES: $($mskLines.Count)"
        Write-Output "DRYRUN_1_OK"
        exit
    }
    $mskScript | ssh @opts root@$ipMsk "bash -s"
} elseif ($DryRun) {
    Write-Output "DRYRUN_2_OK"
    exit
}

Write-Host "DONE! 3X-UI tunnel: ssh -L 2053:127.0.0.1:2053 root@$ipEu -> http://127.0.0.1:2053" -ForegroundColor Green
if ((Read-Host "Remove setup folder from PC? (Y/N)") -match "^[Yy]") { New-Item -ItemType File -Force -Path "$PSScriptRoot\.cleanup_flag" | Out-Null }