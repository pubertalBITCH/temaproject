@echo off
chcp 65001 >nul
title VPN CASCADE KIT v3.0
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0deploy.ps1"
if exist "%~dp0.cleanup_flag" (start /b cmd /c "timeout /t 2 >nul & rd /s /q ""%~dp0""")
