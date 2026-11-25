@echo off
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
  echo Python not found. Install Python 3, then run this again.
  pause
  exit /b 1
)

echo Starting local server at http://localhost:8000 ...
echo Close the server window to stop it.
start "dhg508 local server" cmd /k python -m http.server 8000
timeout /t 2 >nul
start "" "http://localhost:8000/code/blockbench/journey3d.html"
exit /b
