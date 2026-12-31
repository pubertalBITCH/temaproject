Add-Type -AssemblyName System.Windows.Forms
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

function Find-AgentBin([string]$CmdName, [string[]]$ExtraPaths) {
    $inPath = Get-Command $CmdName -ErrorAction SilentlyContinue
    if ($inPath) { return $inPath.Source }
    foreach ($p in $ExtraPaths) {
        if ($p -and (Test-Path $p)) { return $p }
    }
    return $null
}

$catalog = @(
    @{ Name = "OpenCode Desktop"; Type = "IDE"; Cmd = "opencode-gui-none"; Paths = @("C:\WORK\01_PROJECTS\KOSMODROM\ps_bridge\sandbox\SHATTL_FINAL_CHECK\mock\ai.opencode.desktop\OpenCode.exe", "C:\WORK\01_PROJECTS\KOSMODROM\ps_bridge\sandbox\SHATTL_FINAL_CHECK\mock\ai.opencode.desktop\opencode-cli.exe") },
    @{ Name = "VS Code (Cline / Copilot)"; Type = "IDE"; Cmd = "code-none"; Paths = @("C:\WORK\01_PROJECTS\KOSMODROM\ps_bridge\sandbox\SHATTL_FINAL_CHECK\mock\VSCode\code.cmd") }
)

$found = @()
foreach ($item in $catalog) {
    $bin = Find-AgentBin -CmdName $item.Cmd -ExtraPaths $item.Paths
    if ($bin) {
        $found += [PSCustomObject]@{ Name = $item.Name; Type = $item.Type; Bin = $bin }
    }
}
Write-Output "FOUND_AGENTS_COUNT = $($found.Count)"
$found | ForEach-Object { Write-Output "  -> $($_.Name) [$($_.Type)]: $($_.Bin)" }