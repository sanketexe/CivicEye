# Frontend setup script (PowerShell)
param()

function Ensure-Node {
    Write-Host "Checking Node.js and npm..."
    if (-not (Get-Command node -ErrorAction SilentlyContinue)) {
        Write-Error "Node.js not found in PATH. Install Node.js (https://nodejs.org/) and re-open PowerShell."
        exit 1
    }
    node --version
    npm --version
}

function Install-Dependencies {
    Write-Host "Installing npm dependencies..."
    npm install
}

function Run-Dev {
    Write-Host "Starting Vite dev server..."
    npm run dev
}

Ensure-Node
Install-Dependencies
Run-Dev
