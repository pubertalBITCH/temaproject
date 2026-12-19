@echo off
title KOSMODROM PS Bridge 3.2
for %%I in ("%~dp0.") do set "ROOT_DIR=%%~dpI"
python "%ROOT_DIR%ps_agent_bridge.py" server
pause
