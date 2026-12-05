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

echo ============================================
echo  Yu-Gi-Oh! Pack / Card Viewer
echo ============================================
echo.

if defined PY (
  echo [1/2] Checking for new packs ... this may take a minute.
  %PY% "tools\update.py" --quick
  echo.
) else (
  echo [1/2] No Python with lxml found. Opening with existing data.
  echo       To enable auto-update: pip install lxml
  echo.
)

echo [2/2] Opening viewer ...
if defined PY (
  %PY% "tools\open_viewer.py"
) else (
  echo Please open the html file in this folder manually.
  explorer "%~dp0"
)
