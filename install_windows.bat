@echo off
setlocal
cd /d "%~dp0"
echo UzCorpus Manager - installation
where node >nul 2>nul
if errorlevel 1 goto node_missing
where npm >nul 2>nul
if errorlevel 1 goto node_missing
where py >nul 2>nul
if errorlevel 1 (
  python -m venv backend\.venv
) else (
  py -3 -m venv backend\.venv
)
if errorlevel 1 goto failed
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
if errorlevel 1 goto failed
pushd frontend
call npm ci
if errorlevel 1 (
  popd
  goto failed
)
call npm run build
if errorlevel 1 (
  popd
  goto failed
)
popd
echo Installation completed. Run start_all.bat.
pause
exit /b 0
:node_missing
echo Install Node.js 22 LTS or newer, then reopen this file.
pause
exit /b 1
:failed
echo Installation failed. Read the message above. Python 3.11 or newer is required.
pause
exit /b 1
