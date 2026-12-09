Write-Host "[1/2] Заливаю свежий src и перезапускаю бота (3 сек)..." -ForegroundColor Cyan
tar -czf "$env:TEMP\src.tgz" --exclude=__pycache__ -C "$PSScriptRoot\projects\tg_control" src
scp -q "$env:TEMP\src.tgz" "$env:DEPLOY_USER@$env:DEPLOY_HOST:/root/src.tgz"
ssh "$env:DEPLOY_USER@$env:DEPLOY_HOST" "rm -rf /opt/tg_control/src && tar -xzf /root/src.tgz -C /opt/tg_control && docker restart $env:DEPLOY_CONTAINER > /dev/null"

Write-Host "[2/2] Жду готовность моста и отправляю отчёт в Telegram..." -ForegroundColor Cyan
ssh "$env:DEPLOY_USER@$env:DEPLOY_HOST" "docker exec -i $env:DEPLOY_CONTAINER python3 - < /opt/tg_control/notify_done.py"
Write-Host "`nГОТОВО! Проверь пуш в @spaceportTEMA_bot." -ForegroundColor Green
Start-Sleep -Seconds 2
