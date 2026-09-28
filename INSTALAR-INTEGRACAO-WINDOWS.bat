@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if not errorlevel 1 (
  py -3 desktop_helper.py --install
  goto fim
)
python desktop_helper.py --install
:fim
pause
