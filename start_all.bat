@echo off
setlocal
cd /d "%~dp0"
if not exist "backend\.venv\Scripts\python.exe" goto missing
if not exist "frontend\node_modules\.bin\vite.cmd" goto missing
start "UzCorpus Backend" cmd /k call "%~dp0start_backend.bat"
start "UzCorpus Frontend" cmd /k call "%~dp0start_frontend.bat"
powershell -NoProfile -Command "$ready=$false; for($i=0;$i -lt 60;$i++){try{$b=Invoke-RestMethod 'http://127.0.0.1:8000/api/health' -TimeoutSec 1; $f=Invoke-WebRequest 'http://localhost:5173' -UseBasicParsing -TimeoutSec 1; if($b.status -eq 'ok' -and $f.StatusCode -eq 200){$ready=$true;break}}catch{}; Start-Sleep -Seconds 1}; if($ready){Start-Process 'http://localhost:5173';exit 0}else{Write-Host 'Server did not start. Check both server windows.';exit 1}"
if errorlevel 1 pause
exit /b
:missing
echo Run install_windows.bat first.
pause
exit /b 1
