@echo off
setlocal
cd /d %~dp0backend
if not exist .venv (
  echo [UDAY AI] Creating virtual environment...
  py -3 -m venv .venv
)
call .venv\Scripts\activate
echo [UDAY AI] Running backend tests...
python -m unittest discover -s tests -p "test_phase10*.py" -v
set EXITCODE=%ERRORLEVEL%
echo.
if %EXITCODE%==0 (
  echo [UDAY AI] Tests passed.
) else (
  echo [UDAY AI] Tests failed with exit code %EXITCODE%.
)
exit /b %EXITCODE%
