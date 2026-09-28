@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if not errorlevel 1 (
  py -3 server.py --open
  goto fim
)
where python >nul 2>nul
if not errorlevel 1 (
  python server.py --open
  goto fim
)
echo Python nao encontrado. Instale Python 3.11 ou superior e execute novamente.
:fim
pause
