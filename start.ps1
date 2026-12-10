# RETENX Windows Startup Script
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

Write-Host "Starting RETENX Backend (FastAPI on http://127.0.0.1:8000)..." -ForegroundColor Cyan
$backend = Start-Process -FilePath ".\.venv\Scripts\python.exe" -ArgumentList "-m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000" -PassThru

Write-Host "Starting RETENX Frontend (Vite on http://127.0.0.1:5173)..." -ForegroundColor Cyan
Set-Location (Join-Path $root "frontend")
npm run dev

Stop-Process -Id $backend.Id -Force -ErrorAction SilentlyContinue
