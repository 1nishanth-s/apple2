# BuildWise-AI — Windows Launch Script
# Starts FastAPI + Uvicorn (serving the built React frontend) or Streamlit.

param(
    [string]$BindHost = "127.0.0.1",
    [int]$Port = 8000,
    [switch]$Streamlit,
    [switch]$Reload
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

$VenvPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    Write-Error "Virtual environment not found at .venv. Run .\scripts\setup_windows.ps1 first."
}

if ($Streamlit) {
    Write-Host "Starting BuildWise-AI Streamlit dashboard at http://localhost:8501/ ..." -ForegroundColor Cyan
    & $VenvPython -m streamlit run app.py
} else {
    if (-not (Test-Path "frontend\dist\index.html")) {
        Write-Warning "frontend\dist\index.html not found. Run 'cd frontend; npm run build' so http://${BindHost}:${Port}/ serves the UI."
    }
    Write-Host "Starting BuildWise-AI FastAPI platform at http://${BindHost}:${Port}/ ..." -ForegroundColor Cyan
    if ($Reload) {
        & $VenvPython -m uvicorn src.api.main:app --host $BindHost --port $Port --reload
    } else {
        & $VenvPython -m uvicorn src.api.main:app --host $BindHost --port $Port
    }
}
