@echo off
cd /d "%~dp0"
findstr /r /c:"^APP_PASSWORD=..*" .env >nul 2>&1
if errorlevel 1 (
  echo.
  echo  Set a password first: open the .env file in Notepad and fill in APP_PASSWORD=
  echo  Jami will type this password when she opens the link.
  echo.
  pause
  exit /b 1
)
echo Starting Jami's Video Maker website...
start "Video Maker server" /min venv\Scripts\python -m uvicorn web.app:app --port 8000
timeout /t 3 >nul
echo.
echo  ================================================================
echo   Look below for a line ending in  .trycloudflare.com
echo   That is the website link. Send it to Jami with the password.
echo   Keep this window open and the computer awake while she uses it.
echo   The link changes each time you start this.
echo  ================================================================
echo.
"C:\Program Files (x86)\cloudflared\cloudflared.exe" tunnel --no-autoupdate --protocol http2 --url http://localhost:8000
