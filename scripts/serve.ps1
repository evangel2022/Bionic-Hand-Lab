$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$py = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) { throw "Missing .venv. Run scripts/setup.ps1 first." }
$env:PYTHONIOENCODING = "utf-8"
& $py -m simulation.server
