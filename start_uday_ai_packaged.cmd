@echo off
setlocal
cd /d %~dp0
echo [UDAY AI] Building frontend for packaged/same-origin run...
call build_frontend.cmd
if errorlevel 1 exit /b %errorlevel%
cd /d %~dp0backend
if not exist .venv (
  echo [UDAY AI] Creating virtual environment...
  py -3 -m venv .venv
)
call .venv\Scripts\activate
echo [UDAY AI] Installing backend dependencies (if needed)...
pip install -r requirements.txt
echo [UDAY AI] Starting UDAY AI (backend serving frontend/dist) at http://127.0.0.1:8000 ...
start "" http://127.0.0.1:8000/
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
