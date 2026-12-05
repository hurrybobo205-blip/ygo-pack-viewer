@echo off
setlocal
cd /d "%~dp0"
set "PYTHONIOENCODING=utf-8"
set "PY=%USERPROFILE%\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
if not exist "%PY%" set "PY=python"

set "TAG=%~1"
if "%TAG%"=="" set /p TAG=请输入版本标签（例如 v2.7）: 

if "%GITHUB_TOKEN%"=="" set /p GITHUB_TOKEN=请输入 GitHub token: 

echo.
echo [1/3] 更新数据 ...
"%PY%" "tools\update.py" --quick || goto :err

echo.
echo [2/3] 打包 APK ...
"%PY%" "tools\apk_build.py" || goto :err

echo.
echo [3/3] 发布到 GitHub Release %TAG% ...
"%PY%" "tools\publish_release.py" --token "%GITHUB_TOKEN%" --tag %TAG% --notes CHANGELOG.md --apk "游戏王卡包查询器.apk" || goto :err

echo.
echo 完成：https://github.com/hurrybobo205-blip/ygo-pack-viewer/releases
pause
exit /b 0

:err
echo.
echo 出错了，看看上面的输出。
pause
exit /b 1
