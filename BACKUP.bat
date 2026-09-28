@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if not errorlevel 1 (
  py -3 backup.py
  goto fim
)
python backup.py
:fim
pause
