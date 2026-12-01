# BuildWise-AI — Windows Fresh Setup Script
# Creates .venv, installs Python requirements, runs frontend npm ci & build,
# and validates production CSV datasets.

param(
    [string]$PythonExe = "python",
    [switch]$SkipFrontendBuild
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

Write-Host "=== BuildWise-AI v1.0 Windows Setup ===" -ForegroundColor Cyan

# 1. Verify prerequisites
& $PythonExe --version
node --version
npm --version

# 2. Create virtual environment if missing
if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "Creating Python virtual environment at .venv..." -ForegroundColor Yellow
    & $PythonExe -m venv .venv
}

$VenvPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"

# 3. Install Python dependencies
Write-Host "Upgrading pip and installing requirements.txt..." -ForegroundColor Yellow
& $VenvPython -m pip install --upgrade pip
& $VenvPython -m pip install -r requirements.txt

# 4. Validate production CSV datasets and market status
Write-Host "Validating production catalog datasets..." -ForegroundColor Yellow
& $VenvPython validate_data.py

# 5. Install and build frontend using package-lock.json
if (-not $SkipFrontendBuild) {
    Write-Host "Installing frontend dependencies with npm ci..." -ForegroundColor Yellow
    Push-Location (Join-Path $RepoRoot "frontend")
    try {
        if (Test-Path "package-lock.json") {
            npm ci
        } else {
            npm install
        }
        Write-Host "Building React production bundle..." -ForegroundColor Yellow
        npm run build
    }
    finally {
        Pop-Location
    }
}

Write-Host "Setup complete! Run .\scripts\start_windows.ps1 to launch BuildWise-AI." -ForegroundColor Green
