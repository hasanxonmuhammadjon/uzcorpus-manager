@echo off
cd /d "%~dp0"
if not exist .venv (py -3.12 -m venv .venv || py -m venv .venv)
call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
pause
