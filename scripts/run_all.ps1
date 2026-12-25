param(
    [switch]$SkipVideo,
    [switch]$SkipTests
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$py = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) { throw "Missing .venv. Run scripts/setup.ps1 first." }

Write-Host "==> Recording MuJoCo trajectories (meshing + dexterity)" -ForegroundColor Cyan
& $py -m simulation.runner
Write-Host "==> Running timestep study (0.5 / 1.0 / 2.0 ms)" -ForegroundColor Cyan
& $py -m simulation.timestep_study
Write-Host "==> Running free-lift gait search (147 candidates)" -ForegroundColor Cyan
& $py -m simulation.free_lift_study | Out-Null
Write-Host "==> Running controller-fault detection and recovery study" -ForegroundColor Cyan
& $py -m simulation.recovery_study | Out-Null
Write-Host "==> Running experimental-mode robustness sweeps" -ForegroundColor Cyan
& $py -m simulation.experimental_study | Out-Null
Write-Host "==> Running P1.5 retractable-pin production run" -ForegroundColor Cyan
& $py -m simulation.p15 | Out-Null
Write-Host "==> Running P1.5 geometry analysis" -ForegroundColor Cyan
& $py -m simulation.p15_geometry | Out-Null
Write-Host "==> Running P1.5 formal 20-trial study" -ForegroundColor Cyan
& $py -m simulation.p15_formal | Out-Null
Write-Host "==> Running P1.5 failure scenarios" -ForegroundColor Cyan
& $py -m simulation.p15_failures | Out-Null
Write-Host "==> Running P2 production run (single-gear insertion)" -ForegroundColor Cyan
& $py -m simulation.p2 | Out-Null
Write-Host "==> Running P2 geometry / alignment analysis" -ForegroundColor Cyan
& $py -m simulation.p2_geometry | Out-Null
Write-Host "==> Running P2 formal 20-trial study" -ForegroundColor Cyan
& $py -m simulation.p2_formal | Out-Null
Write-Host "==> Running P2 failure scenarios" -ForegroundColor Cyan
& $py -m simulation.p2_failures | Out-Null
Write-Host "==> Running P3.0 reach analysis (analysis only; P3 not implemented)" -ForegroundColor Cyan
& $py -m simulation.p3_reach | Out-Null
Write-Host "==> Computing supplementary analysis" -ForegroundColor Cyan
& $py -m simulation.analyze_runs | Out-Null
if (-not $SkipTests) {
    Write-Host "==> Running test suite" -ForegroundColor Cyan
    & $py -m pytest tests -q
}
Write-Host "==> Starting server at http://127.0.0.1:8765" -ForegroundColor Green
& $py -m simulation.server
