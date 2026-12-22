@echo off
setlocal
cd /d "%~dp0backend"
.venv\Scripts\python.exe -m pytest -q
if errorlevel 1 goto failed
cd ..\frontend
call npm test
if errorlevel 1 goto failed
call npm run build
if errorlevel 1 goto failed
echo All checks passed.
pause
exit /b 0
:failed
echo Checks failed. Read the error above.
pause
exit /b 1
