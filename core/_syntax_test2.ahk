#Requires AutoHotkey v2.0
#SingleInstance Force

; Проверка точного варианта пользователя с \' внутри
TestSyntax(*)
{
    RunWait('powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "Get-Process pythonw,python -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -like \'*sample_project*\' } | Stop-Process -Force"', , "Hide")
}

TestSyntax()
