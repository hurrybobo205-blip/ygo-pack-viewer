@echo off
setlocal
cd /d "%~dp0"
set "PYTHONIOENCODING=utf-8"
set "BUNDLED=%USERPROFILE%\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
set "PY="

if exist "%BUNDLED%" (
  "%BUNDLED%" -c "import lxml" >nul 2>nul
  if not errorlevel 1 set "PY=%BUNDLED%"
)
if not defined PY (
  python -c "import lxml" >nul 2>nul
  if not errorlevel 1 set "PY=python"
)
if not defined PY (
  py -3 -c "import lxml" >nul 2>nul
  if not errorlevel 1 set "PY=py -3"
)
if not defined PY (
  echo Python with lxml not found. Please install: pip install lxml
  pause
  exit /b 1
)

echo Starting LAN server for the mobile viewer ...
echo Keep this window open while using your phone.
echo.
%PY% "tools\serve.py"
pause
