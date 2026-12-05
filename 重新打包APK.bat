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
  echo Python with lxml not found. pip install lxml
  pause
  exit /b 1
)

echo [1/2] Updating card data ...
%PY% "tools\update.py" --quick
if errorlevel 1 goto :fail

echo.
echo [2/2] Building APK ...
%PY% "tools\apk_build.py"
if errorlevel 1 goto :fail

echo.
echo Done. The APK is in this folder: YGO pack viewer .apk
explorer "%~dp0"
pause
exit /b 0

:fail
echo.
echo Build failed. Check the messages above.
pause
exit /b 1
