@echo off
setlocal
cd /d %~dp0backend
if not exist .venv (
  echo [UDAY AI] Creating virtual environment...
  py -3 -m venv .venv
)
call .venv\Scripts\activate
echo [UDAY AI] Installing backend dependencies (if needed)...
pip install -r requirements.txt
echo [UDAY AI] Starting backend on http://127.0.0.1:8000 ...
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
