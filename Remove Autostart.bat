@echo off
powershell -NoProfile -Command "Remove-Item -ErrorAction SilentlyContinue ([Environment]::GetFolderPath('Startup')+'\Jami Video Maker.lnk')"
echo Done. The website no longer starts by itself.
pause
