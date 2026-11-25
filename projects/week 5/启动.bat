@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ============================================
echo   中国长城数据库
echo ============================================
echo   服务在后台最小化的窗口里运行
echo   要停止服务，关掉那个最小化窗口即可
echo ============================================
echo.

start "greatwall-server" /min python server.py
timeout /t 2 >nul

rem 直接指定浏览器，避免系统默认浏览器关联失效（如未安装的 360 浏览器）
set "EDGE=C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
set "EDGE64=C:\Program Files\Microsoft\Edge\Application\msedge.exe"
set "CHROME=C:\Program Files\Google\Chrome\Application\chrome.exe"

if exist "%EDGE%" (
  start "" "%EDGE%" http://127.0.0.1:8000/
) else if exist "%EDGE64%" (
  start "" "%EDGE64%" http://127.0.0.1:8000/
) else if exist "%CHROME%" (
  start "" "%CHROME%" http://127.0.0.1:8000/
) else (
  start "" http://127.0.0.1:8000/
)

echo 已在浏览器打开（若没反应，请手动访问 http://127.0.0.1:8000/）
timeout /t 3 >nul
