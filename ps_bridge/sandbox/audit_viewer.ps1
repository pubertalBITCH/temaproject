$rootDir = Split-Path -Parent $PSScriptRoot
$logFile = Join-Path $rootDir "audit.log"

Write-Host "=== KOSMODROM AUDIT INSPECTOR ===" -ForegroundColor Cyan
try {
    if (-not (Test-Path -LiteralPath $logFile)) {
        Write-Warning "Файл журнала audit.log не найден по пути: $logFile"
        exit 0
    }
    $raw = Get-Content -LiteralPath $logFile -Raw -Encoding UTF8 -ErrorAction Stop
    $entries = ($raw -split '-{60}') | ForEach-Object { $_.Trim() } | Where-Object { $_ -ne '' }
    $lastFive = $entries | Select-Object -Last 5
    Write-Host "Всего записей: $($entries.Count). Показываю последние $($lastFive.Count):`n" -ForegroundColor Green
    $i = 1
    foreach ($entry in $lastFive) {
        Write-Host "--- Запись #$i ---" -ForegroundColor Yellow
        Write-Host $entry
        $i++
    }
} catch {
    Write-Host "ОШИБКА ДОСТУПА К ЖУРНАЛУ: $($_.Exception.Message)" -ForegroundColor Red
}
