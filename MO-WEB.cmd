@echo off
cd /d "%~dp0"
echo LiftSense: http://localhost:8765/
echo Giu cua so nay mo khi su dung he thong.
powershell.exe -NoProfile -File "%~dp0start-dashboard.ps1"
pause
