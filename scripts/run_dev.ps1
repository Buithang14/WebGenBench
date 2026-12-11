$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

Write-Host "Starting WebGenBench FastAPI Dev Server on http://127.0.0.1:8000 ..."
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$RepoRoot'; .\.venv\Scripts\python.exe main.py api --reload"

Write-Host "Starting WebGenBench Vite Dev Server on http://127.0.0.1:5173 ..."
Set-Location (Join-Path $RepoRoot "frontend")
npm.cmd run dev
