@echo off
rem Короткая Windows-обёртка над кроссплатформенным core/push.py.
setlocal
cd /d "%~dp0.."
set "PY=C:\Users\Tema12\AppData\Local\Programs\Python\Python315\python.exe"
if exist "%PY%" (
    "%PY%" core\push.py %*
) else (
    py -3 core\push.py %*
)
set "CODE=%ERRORLEVEL%"
endlocal & exit /b %CODE%
