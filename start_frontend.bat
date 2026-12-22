@echo off
setlocal
cd /d "%~dp0frontend"
if not exist "node_modules\.bin\vite.cmd" (
  echo Run install_windows.bat first.
  pause
  exit /b 1
)
call npm run dev
if errorlevel 1 pause
