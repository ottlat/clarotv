@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Claro Video EPG - Colombia Argentina Mexico Ecuador
python --version >nul 2>&1
if errorlevel 1 (
  echo No se encontro Python. Instala Python 3 desde https://www.python.org/downloads/
  echo Durante la instalacion marca "Add Python to PATH".
  pause
  exit /b 1
)
python -m pip install --user requests
if errorlevel 1 (
  echo No se pudo instalar la dependencia requests.
  pause
  exit /b 1
)
python "%~dp0generar_epg_claro.py"
echo.
pause
