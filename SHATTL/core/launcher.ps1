Add-Type -AssemblyName System.Windows.Forms
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$rootDir = Split-Path -Parent $PSScriptRoot
$promptPath = Join-Path $rootDir "ПРОМПТ_ДЛЯ_ИИ.md"
$deployPath = Join-Path $PSScriptRoot "deploy.ps1"

function Find-AgentBin([string]$CmdName, [string[]]$ExtraPaths) {
    $inPath = Get-Command $CmdName -ErrorAction SilentlyContinue
    if ($inPath) { return $inPath.Source }
    foreach ($p in $ExtraPaths) {
        if ($p -and (Test-Path $p)) { return $p }
    }
    return $null
}

Clear-Host
Write-Host "=================================================================" -ForegroundColor Cyan
Write-Host "   ШАТТЛ (SHATTL v8.0 TITAN) — МУЛЬТИ-АИ АВТОПИЛОТ (ZERO-TOUCH)" -ForegroundColor Cyan
Write-Host "=================================================================" -ForegroundColor Cyan
Write-Host "`n  1) ИИ-АВТОПИЛОТ (Автопоиск ИИ на ПК или запуск Web-чата)" -ForegroundColor Green
Write-Host "  2) ПРЯМОЙ ЗАПУСК СКРИПТА (Без нейросети — классическое меню 1-5)" -ForegroundColor Yellow

$mode = Read-Host "`nВыберите режим (1 или 2, по умолчанию 1)"
if ($mode -eq "2") {
    & $deployPath
    exit
}

if (Test-Path $promptPath) {
    $pText = Get-Content $promptPath -Raw -Encoding UTF8
    Set-Clipboard -Value $pText
    try { [System.Windows.Forms.Clipboard]::SetText($pText) } catch {}
}

$catalog = @(
    @{ Name = "OpenCode Desktop"; Type = "IDE"; Cmd = "opencode-gui"; Paths = @("C:\Users\Tema12\AppData\Local\Programs\ai.opencode.desktop\opencode-desktop.exe", "$env:LOCALAPPDATA\Programs\ai.opencode.desktop\opencode-cli.exe", "$env:USERPROFILE\.opencode\bin\opencode.exe", "$env:APPDATA\npm\opencode.cmd", "$env:LOCALAPPDATA\Programs\OpenCode\OpenCode.exe", "$env:USERPROFILE\.local\bin\opencode", "/usr/local/bin/opencode", "/opt/homebrew/bin/opencode") },
    @{ Name = "Claude Code CLI"; Type = "CLI"; Cmd = "claude"; Paths = @("$env:APPDATA\npm\claude.cmd", "$env:USERPROFILE\.claude\local\claude.exe", "$env:USERPROFILE\.local\bin\claude", "/usr/local/bin/claude", "/opt/homebrew/bin/claude") },
    @{ Name = "Cursor AI Editor"; Type = "IDE"; Cmd = "cursor"; Paths = @("$env:LOCALAPPDATA\Programs\cursor\Cursor.exe", "$env:LOCALAPPDATA\Programs\Cursor\Cursor.exe", "/Applications/Cursor.app/Contents/MacOS/Cursor") },
    @{ Name = "Windsurf AI Editor"; Type = "IDE"; Cmd = "windsurf"; Paths = @("$env:LOCALAPPDATA\Programs\windsurf\Windsurf.exe", "$env:LOCALAPPDATA\Programs\Windsurf\Windsurf.exe", "/Applications/Windsurf.app/Contents/MacOS/Windsurf") },
    @{ Name = "VS Code (Cline / Copilot)"; Type = "IDE"; Cmd = "code"; Paths = @("$env:LOCALAPPDATA\Programs\Microsoft VS Code\bin\code.cmd", "C:\Program Files\Microsoft VS Code\bin\code.cmd", "/Applications/Visual Studio Code.app/Contents/Resources/app/bin/code") },
    @{ Name = "Aider AI CLI"; Type = "CLI"; Cmd = "aider"; Paths = @("$env:USERPROFILE\.local\bin\aider.exe", "$env:APPDATA\Python\Scripts\aider.exe", "/usr/local/bin/aider") },
    @{ Name = "Goose AI Agent"; Type = "CLI"; Cmd = "goose"; Paths = @("$env:USERPROFILE\.local\bin\goose.exe", "$env:USERPROFILE\.cargo\bin\goose.exe", "/usr/local/bin/goose") },
    @{ Name = "Ollama Local AI"; Type = "CLI"; Cmd = "ollama"; Paths = @("$env:LOCALAPPDATA\Programs\Ollama\ollama.exe", "/usr/local/bin/ollama", "/opt/homebrew/bin/ollama") },
    @{ Name = "LM Studio"; Type = "GUI"; Cmd = "lms"; Paths = @("$env:LOCALAPPDATA\Programs\LM Studio\LM Studio.exe", "$env:USERPROFILE\.cache\lm-studio\bin\lms.exe") }
)

$found = @()
foreach ($item in $catalog) {
    $bin = Find-AgentBin -CmdName $item.Cmd -ExtraPaths $item.Paths
    if ($bin) {
        $found += [PSCustomObject]@{ Name = $item.Name; Type = $item.Type; Bin = $bin }
    }
}

Write-Host "`n[Найденные локальные ИИ-платформы на этом ПК]:" -ForegroundColor Cyan
$i = 1
foreach ($f in $found) {
    Write-Host "  $i) $($f.Name)" -ForegroundColor White
    $i++
}
Write-Host "  0) Открыть браузерный ИИ (DeepSeek / ChatGPT / Gemini / Claude / Qwen)" -ForegroundColor Yellow

$def = if ($found.Count -gt 0) { "1" } else { "0" }
$pick = Read-Host "`nВыберите номер агента (по умолчанию $def)"
if ([string]::IsNullOrWhiteSpace($pick)) { $pick = $def }

if ($pick -ne "0" -and ($pick -as [int]) -ge 1 -and ($pick -as [int]) -le $found.Count) {
    $sel = $found[($pick -as [int]) - 1]
    Write-Host "`nЗапускаю $($sel.Name)... Инструкция ПРОМПТ_ДЛЯ_ИИ.md уже в буфере обмена (Ctrl+V)!" -ForegroundColor Green
    if ($sel.Type -eq "IDE") {
        Start-Process -FilePath $sel.Bin -ArgumentList "`"$rootDir`""
    } elseif ($sel.Type -eq "CLI") {
        Start-Process -FilePath "cmd.exe" -ArgumentList "/k `"$($sel.Bin)`"" -WorkingDirectory $rootDir
    } else {
        Start-Process -FilePath $sel.Bin
    }
    Read-Host "`nНажмите Enter для закрытия лаунчера"
    exit
}

Write-Host "`n[Выбор Web AI — промпт уже скопирован в буфер обмена!]:" -ForegroundColor Cyan
Write-Host "  1) DeepSeek Web (https://deepseek.com)"
Write-Host "  2) ChatGPT Web (https://chatgpt.com)"
Write-Host "  3) Google Gemini Web (https://google.com)"
Write-Host "  4) Claude Web (https://claude.ai)"
Write-Host "  5) Qwen Chat Web (https://qwen.ai)"
Write-Host "  6) Perplexity AI (https://perplexity.ai)"

$wPick = Read-Host "`nКуда перейти? (1-6, по умолчанию 1)"
$urls = @{ "1"="https://deepseek.com"; "2"="https://chatgpt.com"; "3"="https://google.com"; "4"="https://claude.ai"; "5"="https://qwen.ai"; "6"="https://perplexity.ai" }
$targetUrl = if ($urls.ContainsKey($wPick)) { $urls[$wPick] } else { "https://deepseek.com" }

Start-Process $targetUrl
Write-Host "`nБраузер открыт! Просто нажмите Ctrl+V и Enter в окне чата нейросети." -ForegroundColor Green
Read-Host "`nНажмите Enter для завершения"