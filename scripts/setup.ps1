$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "==> Creating Python virtual environment" -ForegroundColor Cyan
    python -m venv .venv
}
$py = Join-Path $root ".venv\Scripts\python.exe"
Write-Host "==> Installing Python dependencies" -ForegroundColor Cyan
& $py -m pip install --upgrade pip
& $py -m pip install -r requirements.txt

Write-Host "==> Installing web dependencies and building the UI" -ForegroundColor Cyan
Push-Location web
try {
    npm install
    npm run build
} finally {
    Pop-Location
}
Write-Host "==> Setup complete. Run scripts/run_all.ps1" -ForegroundColor Green
