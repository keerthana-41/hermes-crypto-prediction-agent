# PowerShell startup script for Crypto Prediction Agents

Write-Host "=============================================" -ForegroundColor Cyan
Write-Host "Starting Crypto Prediction Agents..." -ForegroundColor Cyan
Write-Host "=============================================" -ForegroundColor Cyan

# 1. Check for Python
if (Get-Command python -ErrorAction SilentlyContinue) {
    Write-Host "[INFO] Python found." -ForegroundColor Green
} else {
    Write-Host "[ERROR] Python 3.12 or higher is required but was not found on PATH." -ForegroundColor Red
    Exit 1
}

# 2. Check for .env file
if (-not (Test-Path .env)) {
    Write-Host "[INFO] Copying .env.example to .env..." -ForegroundColor Yellow
    Copy-Item .env.example .env
}

# 3. Create virtual environment if it doesn't exist
if (-not (Test-Path .venv)) {
    Write-Host "[INFO] Creating virtual environment (.venv)..." -ForegroundColor Yellow
    python -m venv .venv
}

# 4. Activate virtual environment and install packages
Write-Host "[INFO] Installing dependencies..." -ForegroundColor Yellow
& .venv\Scripts\pip install -r requirements.txt

# 5. Start dev server
Write-Host "[INFO] Launching FastAPI Dev Server on http://localhost:8000" -ForegroundColor Green
& .venv\Scripts\uvicorn app.main:app --reload
