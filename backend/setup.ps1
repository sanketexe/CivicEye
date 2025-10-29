# Backend setup script for Windows PowerShell
# - Creates virtualenv (fallback to virtualenv if venv/ensurepip fails)
# - Activates the environment
# - Installs dependencies
# - Runs the FastAPI dev server

param(
    [int]$Port = 8000
)

function Ensure-Python {
    Write-Host "Checking Python..."
    if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
        Write-Error "Python is not found in PATH. Please install Python 3.8+ from https://www.python.org/downloads/ and re-open PowerShell."
        exit 1
    }
    python --version
}

function Create-Venv {
    Write-Host "Creating virtual environment .venv..."
    try {
        python -m venv .venv 2>&1 | Write-Host
        return $LASTEXITCODE
    } catch {
        Write-Warning "venv creation failed; will try virtualenv fallback."
    }

    Write-Host "Installing virtualenv (user) and creating .venv..."
    python -m pip install --user virtualenv
    python -m virtualenv .venv
}

function Activate-Venv {
    $activate = Join-Path -Path ".venv" -ChildPath "Scripts\Activate.ps1"
    if (-not (Test-Path $activate)) {
        Write-Error "Activation script not found at $activate. Did venv creation succeed?"
        exit 1
    }

    # Ensure execution policy allows running the activate script
    try {
        Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser -Force | Out-Null
    } catch {
        Write-Warning "Could not set execution policy; if activation fails, run PowerShell as Administrator or set execution policy manually."
    }

    Write-Host "Activating virtual environment..."
    & $activate
}

function Install-Requirements {
    Write-Host "Installing Python requirements..."
    python -m pip install --upgrade pip
    pip install -r requirements.txt
}

function Run-Server {
    Write-Host "Starting the FastAPI dev server on port $Port..."
    # use module execution to avoid PATH/uvicorn not found
    python -m uvicorn main:app --reload --port $Port
}

# Script flow
Ensure-Python
Create-Venv
Activate-Venv
Install-Requirements
Run-Server
