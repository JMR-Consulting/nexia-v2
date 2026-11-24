@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title NEX.IA v2
echo NEX.IA v2 - preparando el entorno...
set "PY="
py -3 --version >nul 2>nul && set "PY=py -3"
if not defined PY python --version >nul 2>nul && set "PY=python"
if not defined PY (
  echo.
  echo Falta Python 3.13 o 3.14. Instalelo desde https://www.python.org/downloads/windows/ con "Windows installer (64-bit)", marcando "Add python.exe to PATH", y vuelva a ejecutar este archivo.
  pause
  exit /b 1
)
%PY% --version
if not exist ".venv\Scripts\python.exe" (
  %PY% -m venv .venv
  if errorlevel 1 goto error
)
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -q -r backend\requirements.txt
if errorlevel 1 goto error
".venv\Scripts\python.exe" iniciar_nexia.py
pause
exit /b 0
:error
echo.
echo No se pudo preparar el entorno de Python. Revise su conexion a internet y vuelva a intentarlo.
pause
exit /b 1
