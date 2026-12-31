@echo off
chcp 65001 >nul
attrib +r "%~dp0." >nul 2>&1
attrib +h +s "%~dp0desktop.ini" >nul 2>&1
title SHATTL v6.1 MAX — Zero-Touch Автопилот
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0core\launcher.ps1"
if exist "%~dp0.cleanup_flag" (start /b cmd /c "timeout /t 2 >nul & rd /s /q ""%~dp0""")
