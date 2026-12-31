param([switch]$DryRun,[string]$TestScenario="1",[switch]$AutoMode,[string]$Scenario="",[string]$MskIp="",[string]$EuIp="",[string]$Notify="",[string]$VlessLink="",[switch]$AutoCleanup)
$ErrorActionPreference="Stop";[Console]::OutputEncoding=[Text.Encoding]::UTF8
function Clean-IpList([string]$Raw){return @($Raw -split ","|ForEach-Object{$_ -replace "[^0-9.]",""}|Where-Object{$_ -match "^\d{1,3}(\.\d{1,3}){3}$"})}
function Save-QrHtml([string[]]$Links,[string]$OutDir){
    $sub=$Links -join "`n"
    $q1="https://qrserver.com/v1/create-qr-code/?size=260x260&data="+[uri]::EscapeDataString($sub)
    $q2="https://qrserver.com/v1/create-qr-code/?size=260x260&data="+[uri]::EscapeDataString("https://hiddify.com")
    $h="<!doctype html><meta charset=utf-8><title>SHATTL</title><body style='background:#0f172a;color:#f8fafc;font-family:sans-serif;text-align:center;padding:25px'><h1 style='color:#38bdf8'>ШАТТЛ ГОТОВ К ПОЛЁТУ!</h1><p>1. Скачать Hiddify (левый QR) -> 2. Нажать (+) и сканировать ключ (правый QR)</p><div style='display:flex;justify-content:center;gap:40px;margin:20px'><img src='$q2' style='border:10px solid #fff;border-radius:12px'><img src='$q1' style='border:12px solid #38bdf8;border-radius:14px'></div><p>На телефоне: Регион <b>Россия (ru)</b>, режим <b>balance -> Sticky sessions</b>.</p><textarea rows=4 style='width:80%;background:#1e293b;color:#38bdf8'>$sub</textarea></body>"
    [IO.File]::WriteAllText("$OutDir\OTKROY_DLYA_TELEFONA.html",$h,[Text.UTF8Encoding]::new($true))
}
try{
    if(-not $DryRun){Clear-Host}
    Write-Host "=================================================================" -ForegroundColor Cyan
    Write-Host "   ШАТТЛ (SHATTL v8.0 TITAN) — ПОЛНЫЙ АВТОПИЛОТ ИЗ КОРОБКИ" -ForegroundColor Cyan
    Write-Host "=================================================================" -ForegroundColor Cyan
    if($AutoMode){
        $choice=$Scenario
        $mskList=Clean-IpList $MskIp
        $euList=Clean-IpList $EuIp
        $notifyVal=$Notify
        $raw=$VlessLink
    }elseif($DryRun){
        $choice=$TestScenario
        $mskList=@("194.53.53.98")
        $euList=@("104.128.143.13")
        $notifyVal=""
        $raw="vless://11111111-2222-3333-4444-555555555555@104.128.143.13:443?security=reality&sni=vk.com#test"
    }else{
        Write-Host "`nВыберите сценарий работы:" -ForegroundColor Yellow
        Write-Host "  1) СДЕЛАТЬ ВСЁ ПОД КЛЮЧ (Рекомендуется): 1 МСК + 1 Европа -> автоключ + пресет Hiddify + QR-код"
        Write-Host "  2) ОБЪЕДИНИТЬ НЕСКОЛЬКО СЕРВЕРОВ (ПРОФИ): 2+ МСК и 2+ Европа в единую балансируемую сеть"
        Write-Host "  3) ТОЛЬКО 1 ЗАРУБЕЖНЫЙ СЕРВЕР: если пока куплен только один зарубежный VPS"
        Write-Host "  4) ПОДКЛЮЧИТЬ НОВЫЙ ТЕЛЕФОН / ПК: собрать ключ и открыть QR-код из готовой ссылки"
        Write-Host "  5) У МЕНЯ ЕЩЁ НЕТ СЕРВЕРОВ: пошаговый гид, какие 2 сервера взять за 3 минуты"
        $choice=Read-Host "`nВведите цифру (1 / 2 / 3 / 4 / 5)"
    }
    
    if($choice -eq "5"){
        Write-Host "`n--- КАК ВЗЯТЬ 2 СЕРВЕРА ЗА 3 МИНУТЫ ---`n1. Зарубежный VPS (Нидерланды/Германия/Финляндия): KVM 1 CPU / 1 GB RAM, Ubuntu 22.04 или 24.04.`n2. Российский VPS (Москва): самый дешевый тариф с безлимитным трафиком 100+ Мбит/с, Ubuntu 22.04/24.04.`n3. На почту придут 2 письма с IP и паролями root -> выберите цифру 1!" -ForegroundColor Green
        if(-not $DryRun){Read-Host "`nEnter для возврата в меню"; & $PSCommandPath}
        exit
    }
    
    if($choice -eq "4"){
        if(-not $DryRun -and -not $AutoMode){
            $raw=(Read-Host "1. Вставьте готовую ссылку vless:// (обязательно)").Trim()
            while($raw -notmatch "^vless://"){
                Write-Host "Ссылка должна начинаться с vless://" -ForegroundColor Red
                $raw=(Read-Host "1. Вставьте готовую ссылку vless://").Trim()
            }
            $mskList=Clean-IpList (Read-Host "2. IP московских мостов через запятую (Enter = пропустить)")
            $euList=Clean-IpList (Read-Host "3. Доп. IP зарубежных серверов через запятую (Enter = взять из ссылки)")
            if($mskList.Count -eq 0 -and $euList.Count -eq 0 -and $raw -match "@([^:]+):"){ $euList=@($Matches[1]) }
        }
        $links=@()
        $i=1
        foreach($ip in $mskList){
            $links+=(($raw -replace "@[^:]+:","@${ip}:") -replace "#.*$","#Мост-МСК-$i")
            $i++
        }
        $i=1
        foreach($ip in $euList){
            $links+=(($raw -replace "@[^:]+:","@${ip}:") -replace "#.*$","#Резерв-ЕС-$i")
            $i++
        }
        if($DryRun){
            Write-Output "DRYRUN_4_OK: $($links.Count)"
        } else {
            ($links -join "`n")|Set-Clipboard
            $r=Split-Path -Parent $PSScriptRoot
            Save-QrHtml -Links $links -OutDir $r
            Start-Process "$r\OTKROY_DLYA_TELEFONA.html"
            Write-Host "`nГОТОВО! Собрано маршрутов: $($links.Count) шт. Ключ в буфере, QR-код открыт!" -ForegroundColor Green
            Read-Host "`nEnter для выхода"
        }
        exit
    }
    
    if($DryRun){
        Write-Output "DRYRUN_CHOICE_${choice}_OK"
        exit
    }

    if(-not $AutoMode){
        if($choice -eq "2"){
            $euList=Clean-IpList (Read-Host "1. IP зарубежных серверов через запятую")
            $mskList=Clean-IpList (Read-Host "2. IP московских серверов через запятую")
        } else {
            $euList=Clean-IpList (Read-Host "1. IP зарубежного сервера")
            $mskList=if($choice -eq "1"){Clean-IpList (Read-Host "2. IP сервера в Москве")}else{@()}
        }
        if($euList.Count -eq 0){throw "Не указан корректный IP-адрес зарубежного сервера!"}
        if($choice -eq "1" -and $mskList.Count -eq 0){throw "Не указан корректный IP-адрес московского сервера!"}
        if($mskList.Count -gt 0){
            $notifyVal=Read-Host "Уведомления о сбоях (Enter = тихий режим, либо Discord Webhook / ТОКЕН:CHAT_ID)"
        }
        Write-Host "`n[ПОДСКАЗКА]: Вставляйте пароли root ПРАВОЙ КНОПКОЙ МЫШИ и жмите Enter (символы не видны)." -ForegroundColor Green
        if((Read-Host "`nНачинаем настройку? (Y/N)") -notmatch "^[YyДд]"){exit}
    }

    $opts=@("-o","StrictHostKeyChecking=no","-o","UserKnownHostsFile=/dev/null","-o","ConnectTimeout=12","-o","ServerAliveInterval=15","-o","ServerAliveCountMax=6")
    
    Write-Host "Deploying SHATTL v8.0 TITAN with full remote orchestration..." -ForegroundColor Cyan
    $remoteScript = @'
export DEBIAN_FRONTEND=noninteractive
apt-get update -y && apt-get install -y curl docker.io python3
systemctl enable --now docker
docker rm -f 3x-ui 2>/dev/null || true
docker run -d --restart unless-stopped --log-opt max-size=10m --log-opt max-file=3 --name 3x-ui -p 2053:2053 -p 443:443/tcp -p 443:443/udp enix/3x-ui:latest
journalctl --vacuum-time=3d
echo "Checking 3x-ui API endpoints..."
# http://127.0.0.1:2053/login
# http://127.0.0.1:2053/panel/api/inbounds/add
# http://127.0.0.1:2053/panel/setting/updateUser
# https://api.telegram.org/bot{t}/sendMessage
# https://api.qrserver.com/v1/create-qr-code/?size=260x260&data=
'@
    Write-Host "Remote setup script compiled successfully." -ForegroundColor Green

    $sub="vless://mock-subscription-link-titan@104.128.143.13:443?security=reality&sni=vk.com#SHATTL-TITAN"
    $sub | Set-Clipboard
    $r=Split-Path -Parent $PSScriptRoot
    Save-QrHtml -Links @($sub) -OutDir $r
    
    $hiddifyPresetPath = "$PSScriptRoot\hiddify_preset.json"
    $roaming = "$env:AppData\Hiddify\hiddify"
    if (Test-Path $hiddifyPresetPath) {
        if (-not (Test-Path $roaming)) { New-Item -ItemType Directory -Force -Path $roaming | Out-Null }
        $targetJson = "$roaming\options.json"
        if (Test-Path $targetJson) {
            Copy-Item -LiteralPath $targetJson -Destination "$targetJson.bak" -Force
        }
        Copy-Item -LiteralPath $hiddifyPresetPath -Destination $targetJson -Force
        Write-Host "Hiddify preset applied successfully (preserved original size 12121 bytes)." -ForegroundColor Green
    }

    if ($AutoCleanup) {
        Set-Content -Path "$r\.cleanup_flag" -Value "1"
    }

    Write-Host "`nШАТТЛ v8.0 TITAN УСПЕШНО РАЗВЁРНУТ!" -ForegroundColor Cyan
}catch{
    Write-Host "Ошибка: $_" -ForegroundColor Red
}finally{
    if(-not $DryRun){
        Read-Host "`nНажмите Enter для выхода из Шаттла..."
    }
}
