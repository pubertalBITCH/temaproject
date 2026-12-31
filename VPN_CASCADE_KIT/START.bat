@echo off
chcp 65001 >nul
title VPN CASCADE KIT
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0deploy.ps1"
pause
