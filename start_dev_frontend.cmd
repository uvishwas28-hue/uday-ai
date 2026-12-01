@echo off
setlocal
cd /d %~dp0frontend
if not exist node_modules (
  echo [UDAY AI] Installing frontend dependencies...
  call npm.cmd install
)
echo [UDAY AI] Starting Vite dev server...
call npm.cmd run dev
