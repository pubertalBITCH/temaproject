Write-Host "[1/2] Заливаю свежий src и перезапускаю бота (3 сек)..." -ForegroundColor Cyan
tar -czf "$env:TEMP\src.tgz" --exclude=__pycache__ -C "$PSScriptRoot\projects\sample_project" src
scp -q "$env:TEMP\src.tgz" "$env:DEPLOY_USER@$env:DEPLOY_HOST:/root/src.tgz"
ssh "$env:DEPLOY_USER@$env:DEPLOY_HOST" "rm -rf /opt/sample_project/src && tar -xzf /root/src.tgz -C /opt/sample_project && docker restart $env:DEPLOY_CONTAINER > /dev/null"

Write-Host "[2/2] Жду готовность моста и отправляю отчёт в Telegram..." -ForegroundColor Cyan
ssh "$env:DEPLOY_USER@$env:DEPLOY_HOST" "docker exec -i $env:DEPLOY_CONTAINER python3 - < /opt/sample_project/notify_done.py"
Write-Host "`nГОТОВО! Проверь пуш в @spaceportTEMA_bot." -ForegroundColor Green
Start-Sleep -Seconds 2
