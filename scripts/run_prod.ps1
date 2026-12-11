$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location (Join-Path $RepoRoot "frontend")

Write-Host "Building WebGenBench Frontend (tsc + vite build)..."
.\node_modules\.bin\tsc.cmd --noEmit
npm.cmd run build

Set-Location $RepoRoot
Write-Host "Starting WebGenBench Production Server on http://127.0.0.1:8501 ..."
.\.venv\Scripts\python.exe main.py dashboard
