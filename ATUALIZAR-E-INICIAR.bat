@echo off
setlocal
cd /d "%~dp0"
title Santtos Redacao - Atualizar e iniciar
where py >nul 2>nul
if not errorlevel 1 (
  set "SANTTOS_PY=py -3"
  goto verificar
)
where python >nul 2>nul
if not errorlevel 1 (
  set "SANTTOS_PY=python"
  goto verificar
)
echo Python nao encontrado. Instale Python 3.11 ou superior.
goto falha

:verificar
%SANTTOS_PY% -c "import sys; sys.exit(0 if sys.version_info >= (3,11) else 1)"
if errorlevel 1 (
  echo Este sistema requer Python 3.11 ou superior.
  goto falha
)
echo Atualizando o Santtos Redacao...
echo Se o servidor estiver aberto, encerre-o com Ctrl+C antes de continuar.
%SANTTOS_PY% atualizar.py
if errorlevel 1 goto falha

echo Registrando a integracao do Windows neste computador...
%SANTTOS_PY% desktop_helper.py --install
if errorlevel 1 goto falha

echo Iniciando o servidor e abrindo o navegador...
echo Se o navegador ja estava aberto, pressione Ctrl+F5.
%SANTTOS_PY% server.py --open
if errorlevel 1 goto falha
exit /b 0

:falha
echo.
echo Operacao interrompida. Confira a mensagem acima.
echo Se o servidor ainda estiver aberto, pare com Ctrl+C e execute este arquivo novamente.
pause
exit /b 1
