$ErrorActionPreference = "Stop"
# Bionic Hand Lab v1.1.0 — one-command demo start (prebuilt UI; no Node.js required).
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$url = "http://127.0.0.1:8765/animation/"
$listening = Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue
if ($listening) {
    Write-Host "Bionic Hand Lab server is already running on port 8765." -ForegroundColor Cyan
    Write-Host "Opening $url"
    Start-Process $url
    exit 0
}

if (-not (Test-Path "animation/dist/index.html") -or -not (Test-Path "web/dist/index.html")) {
    throw "Prebuilt UI is missing. Use the full repository or run scripts/setup.ps1 first."
}

$py = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) {
    Write-Host "==> Creating Python virtual environment (.venv)" -ForegroundColor Cyan
    $base = Get-Command python -ErrorAction SilentlyContinue
    if (-not $base) { $base = Get-Command py -ErrorAction SilentlyContinue }
    if (-not $base) { throw "Python 3.11+ was not found on PATH. Install Python, then run this script again." }
    if ($base.Name -eq "py.exe") { & py -3 -m venv .venv } else { & python -m venv .venv }
    $py = Join-Path $root ".venv\Scripts\python.exe"
    Write-Host "==> Installing Python dependencies (requirements.txt)" -ForegroundColor Cyan
    & $py -m pip install --upgrade pip
    & $py -m pip install -r requirements.txt
}

$env:PYTHONIOENCODING = "utf-8"
Write-Host ""
Write-Host "  BIONIC HAND LAB v1.1.0" -ForegroundColor White
Write-Host "  Interactive showcase : $url" -ForegroundColor Cyan
Write-Host "  Legacy 4-mode viewer : http://127.0.0.1:8765/" -ForegroundColor DarkGray
Write-Host "  Press Ctrl+C to stop the server." -ForegroundColor DarkGray
Write-Host ""

# Open the browser once the server has had a moment to bind.
Start-Process powershell -WindowStyle Hidden -ArgumentList "-NoProfile", "-Command", "Start-Sleep -Seconds 2; Start-Process '$url'" | Out-Null
& $py -m simulation.server
