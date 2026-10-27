@echo off
setlocal
cd /d "%~dp0"
title Santtos Redacao - Pautas de teste
where py >nul 2>nul
if not errorlevel 1 (
  py -3 preencher_testes.py
  goto fim
)
where python >nul 2>nul
if not errorlevel 1 (
  python preencher_testes.py
  goto fim
)
echo Python nao encontrado. Instale Python 3.11 ou superior.
:fim
pause
