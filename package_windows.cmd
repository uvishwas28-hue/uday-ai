@echo off
setlocal
cd /d %~dp0
echo [UDAY AI] Phase 10 Windows packaging helper
echo 1) Build frontend dist
call build_frontend.cmd
if errorlevel 1 exit /b %errorlevel%

echo 2) Prepare backend environment
cd /d %~dp0backend
if not exist .venv (
  py -3 -m venv .venv
)
call .venv\Scripts\activate
pip install -r requirements.txt
pip install -r requirements-packaging.txt

echo 3) Build executable with PyInstaller (best effort)
echo    Output will be under backend\dist\UDAY-AI\
pyinstaller --noconfirm --clean --name UDAY-AI ^
  --add-data "..\frontend\dist;frontend\dist" ^
  --collect-all app ^
  launch_uday_ai.py
set EXITCODE=%ERRORLEVEL%
if %EXITCODE%==0 (
  echo.
  echo [UDAY AI] Packaging build completed. Run: backend\dist\UDAY-AI\UDAY-AI.exe
) else (
  echo.
  echo [UDAY AI] PyInstaller build failed (exit %EXITCODE%). Use start_uday_ai_packaged.cmd as the supported local packaged run mode.
)
exit /b %EXITCODE%
