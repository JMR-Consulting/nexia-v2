@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title NEX.IA v2
echo NEX.IA v2 - preparando el entorno...
where python >nul 2>nul
if errorlevel 1 (
  echo.
  echo Falta Python 3.12. Instalelo desde https://www.python.org/downloads/ marcando "Add python.exe to PATH" y vuelva a ejecutar este archivo.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  python -m venv .venv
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
