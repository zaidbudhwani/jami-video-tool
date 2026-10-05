@echo off
cd /d "%~dp0"
title Jami Video Maker - keep this window open
set OK=0
if exist users.json set OK=1
findstr /r /c:"^APP_PASSWORD=..*" .env >nul 2>&1 && set OK=1
if "%OK%"=="0" (
  echo.
  echo  There are no accounts yet. Add one first, then start this again:
  echo      venv\Scripts\python manage_users.py add NAME --admin
  echo.
  pause
  exit /b 1
)
rem Stop any older copy of the site that is still running, so the new code is the one she gets
powershell -NoProfile -Command "Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }"
echo Starting Jami's Video Maker website...
start "Video Maker server" /min venv\Scripts\python -m uvicorn web.app:app --port 8000
timeout /t 4 >nul
echo Starting the tunnel that gives it a web address (a free one gets a NEW address every time)...
venv\Scripts\python tunnel.py
echo.
echo The tunnel stopped. Close this window, or press a key to start again.
pause
