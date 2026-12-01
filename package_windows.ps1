# UDAY AI Phase 10 Windows packaging helper (PowerShell)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

Write-Host "[UDAY AI] Building frontend dist..."
cmd /c "$root\build_frontend.cmd"

Write-Host "[UDAY AI] Preparing backend environment..."
Set-Location "$root\backend"
if (!(Test-Path ".venv")) { py -3 -m venv .venv }
. .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -r requirements-packaging.txt

Write-Host "[UDAY AI] Building executable with PyInstaller (best effort)..."
pyinstaller --noconfirm --clean --name UDAY-AI `
  --add-data "..\frontend\dist;frontend\dist" `
  --collect-all app `
  launch_uday_ai.py

Write-Host "[UDAY AI] If successful, run: backend\dist\UDAY-AI\UDAY-AI.exe"
