@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if not errorlevel 1 (
  py -3 atualizar.py
  goto fim
)
python atualizar.py
:fim
pause
