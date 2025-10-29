# CivicEye Deployment Script for Windows
# This script handles deployment to different environments

param(
    [Parameter(Mandatory=$true)]
    [ValidateSet("development", "staging", "production")]
    [string]$Environment,
    
    [Parameter(Mandatory=$false)]
    [string]$ImageTag = "latest"
)

# Configuration
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectRoot = Split-Path -Parent $ScriptDir
$Registry = "ghcr.io"

# Colors for output
$Colors = @{
    Red = "Red"
    Green = "Green"
    Yellow = "Yellow"
    Blue = "Blue"
    White = "White"
}

# Logging functions
function Write-Info {
    param([string]$Message)
    Write-Host "[INFO] $Message" -ForegroundColor $Colors.Blue
}

function Write-Success {
    param([string]$Message)
    Write-Host "[SUCCESS] $Message" -ForegroundColor $Colors.Green
}

function Write-Warning {
    param([string]$Message)
    Write-Host "[WARNING] $Message" -ForegroundColor $Colors.Yellow
}

function Write-Error {
    param([string]$Message)
    Write-Host "[ERROR] $Message" -ForegroundColor $Colors.Red
}

# Function to check if required tools are installed
function Test-Dependencies {
    Write-Info "Checking dependencies..."
    
    $deps = @("docker", "docker-compose")
    
    if ($Environment -eq "production" -or $Environment -eq "staging") {
        $deps += "aws"
    }
    
    foreach ($dep in $deps) {
        if (-not (Get-Command $dep -ErrorAction SilentlyContinue)) {
            Write-Error "$dep is required but not installed"
            exit 1
        }
    }
    
    Write-Success "All dependencies are available"
}

# Function to load environment variables
function Import-Environment {
    Write-Info "Loading environment configuration for: $Environment"
    
    $envFile = Join-Path $ProjectRoot ".env.$Environment"
    
    if (Test-Path $envFile) {
        Get-Content $envFile | ForEach-Object {
            if ($_ -match '^([^=]+)=(.*)$') {
                [Environment]::SetEnvironmentVariable($matches[1], $matches[2], "Process")
            }
        }
        Write-Success "Environment configuration loaded"
    } else {
        Write-Warning "Environment file $envFile not found, using defaults"
    }
}

# Function to build Docker images
function Build-Images {
    Write-Info "Building Docker images..."
    
    # Build backend image
    Write-Info "Building backend image..."
    $backendPath = Join-Path $ProjectRoot "backend"
    docker build -t "civiceye-backend:$ImageTag" $backendPath
    
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Failed to build backend image"
        exit 1
    }
    
    # Build frontend image
    Write-Info "Building frontend image..."
    $frontendPath = Join-Path $ProjectRoot "frontend"
    docker build -t "civiceye-frontend:$ImageTag" $frontendPath
    
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Failed to build frontend image"
        exit 1
    }
    
    Write-Success "Docker images built successfully"
}

# Function to tag and push images to registry
function Push-Images {
    Write-Info "Pushing images to registry..."
    
    # Tag and push backend image
    docker tag "civiceye-backend:$ImageTag" "$Registry/civiceye/backend:$ImageTag"
    docker push "$Registry/civiceye/backend:$ImageTag"
    
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Failed to push backend image"
        exit 1
    }
    
    # Tag and push frontend image
    docker tag "civiceye-frontend:$ImageTag" "$Registry/civiceye/frontend:$ImageTag"
    docker push "$Registry/civiceye/frontend:$ImageTag"
    
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Failed to push frontend image"
        exit 1
    }
    
    Write-Success "Images pushed to registry"
}

# Function to deploy to local development environment
function Deploy-Development {
    Write-Info "Deploying to development environment..."
    
    Set-Location $ProjectRoot
    
    # Stop existing containers
    docker-compose down
    
    # Build and start services
    docker-compose up --build -d
    
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Failed to start services"
        exit 1
    }
    
    # Wait for services to be healthy
    Write-Info "Waiting for services to be healthy..."
    Start-Sleep -Seconds 10
    
    # Check health
    try {
        $backendHealth = Invoke-WebRequest -Uri "http://localhost:8000/health" -UseBasicParsing -TimeoutSec 10
        if ($backendHealth.StatusCode -eq 200) {
            Write-Success "Backend is healthy"
        } else {
            throw "Backend health check failed"
        }
    } catch {
        Write-Error "Backend health check failed: $_"
        exit 1
    }
    
    try {
        $frontendHealth = Invoke-WebRequest -Uri "http://localhost:80/health" -UseBasicParsing -TimeoutSec 10
        if ($frontendHealth.StatusCode -eq 200) {
            Write-Success "Frontend is healthy"
        } else {
            throw "Frontend health check failed"
        }
    } catch {
        Write-Error "Frontend health check failed: $_"
        exit 1
    }
    
    Write-Success "Development deployment completed"
    Write-Info "Backend API: http://localhost:8000"
    Write-Info "Frontend: http://localhost:80"
    Write-Info "API Docs: http://localhost:8000/api/v1/docs"
}

# Function to deploy to staging environment
function Deploy-Staging {
    Write-Info "Deploying to staging environment..."
    
    # Run database migrations
    Write-Info "Running database migrations..."
    $migrationTask = aws ecs run-task `
        --cluster civiceye-staging `
        --task-definition civiceye-migration-task `
        --launch-type FARGATE `
        --network-configuration "awsvpcConfiguration={subnets=[$env:STAGING_SUBNETS],securityGroups=[$env:STAGING_SECURITY_GROUPS],assignPublicIp=ENABLED}"
    
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Failed to run database migrations"
        exit 1
    }
    
    # Update ECS services
    Write-Info "Updating ECS services..."
    aws ecs update-service `
        --cluster civiceye-staging `
        --service civiceye-backend-staging `
        --force-new-deployment
    
    aws ecs update-service `
        --cluster civiceye-staging `
        --service civiceye-frontend-staging `
        --force-new-deployment
    
    # Wait for deployment to complete
    Write-Info "Waiting for deployment to complete..."
    aws ecs wait services-stable `
        --cluster civiceye-staging `
        --services civiceye-backend-staging civiceye-frontend-staging
    
    Write-Success "Staging deployment completed"
}

# Function to deploy to production environment
function Deploy-Production {
    Write-Info "Deploying to production environment..."
    
    # Confirmation prompt
    $confirm = Read-Host "Are you sure you want to deploy to PRODUCTION? (yes/no)"
    if ($confirm -ne "yes") {
        Write-Info "Production deployment cancelled"
        exit 0
    }
    
    # Run database migrations
    Write-Info "Running database migrations..."
    aws ecs run-task `
        --cluster civiceye-production `
        --task-definition civiceye-migration-task `
        --launch-type FARGATE `
        --network-configuration "awsvpcConfiguration={subnets=[$env:PRODUCTION_SUBNETS],securityGroups=[$env:PRODUCTION_SECURITY_GROUPS],assignPublicIp=ENABLED}"
    
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Failed to run database migrations"
        exit 1
    }
    
    # Update ECS services
    Write-Info "Updating ECS services..."
    aws ecs update-service `
        --cluster civiceye-production `
        --service civiceye-backend-production `
        --force-new-deployment
    
    aws ecs update-service `
        --cluster civiceye-production `
        --service civiceye-frontend-production `
        --force-new-deployment
    
    # Wait for deployment to complete
    Write-Info "Waiting for deployment to complete..."
    aws ecs wait services-stable `
        --cluster civiceye-production `
        --services civiceye-backend-production civiceye-frontend-production
    
    # Run health checks
    Write-Info "Running health checks..."
    Start-Sleep -Seconds 30
    
    try {
        $backendHealth = Invoke-WebRequest -Uri "https://api.civiceye.com/health" -UseBasicParsing -TimeoutSec 30
        if ($backendHealth.StatusCode -eq 200) {
            Write-Success "Production backend is healthy"
        } else {
            throw "Production backend health check failed"
        }
    } catch {
        Write-Error "Production backend health check failed: $_"
        exit 1
    }
    
    try {
        $frontendHealth = Invoke-WebRequest -Uri "https://civiceye.com/health" -UseBasicParsing -TimeoutSec 30
        if ($frontendHealth.StatusCode -eq 200) {
            Write-Success "Production frontend is healthy"
        } else {
            throw "Production frontend health check failed"
        }
    } catch {
        Write-Error "Production frontend health check failed: $_"
        exit 1
    }
    
    Write-Success "Production deployment completed successfully"
}

# Function to show usage
function Show-Usage {
    Write-Host "Usage: .\deploy.ps1 -Environment <environment> [-ImageTag <tag>]"
    Write-Host ""
    Write-Host "Environments:"
    Write-Host "  development  - Deploy to local development environment"
    Write-Host "  staging      - Deploy to AWS staging environment"
    Write-Host "  production   - Deploy to AWS production environment"
    Write-Host ""
    Write-Host "Options:"
    Write-Host "  -ImageTag    - Docker image tag to deploy (default: latest)"
    Write-Host ""
    Write-Host "Examples:"
    Write-Host "  .\deploy.ps1 -Environment development"
    Write-Host "  .\deploy.ps1 -Environment staging -ImageTag v1.2.3"
    Write-Host "  .\deploy.ps1 -Environment production -ImageTag latest"
}

# Main deployment logic
function Main {
    Write-Info "Starting CivicEye deployment..."
    Write-Info "Environment: $Environment"
    Write-Info "Image Tag: $ImageTag"
    
    # Check dependencies
    Test-Dependencies
    
    # Load environment configuration
    Import-Environment
    
    # Deploy based on environment
    switch ($Environment) {
        "development" {
            Build-Images
            Deploy-Development
        }
        "staging" {
            Build-Images
            Push-Images
            Deploy-Staging
        }
        "production" {
            Build-Images
            Push-Images
            Deploy-Production
        }
    }
    
    Write-Success "Deployment completed successfully!"
}

# Error handling
trap {
    Write-Error "An error occurred: $_"
    exit 1
}

# Run main function
try {
    Main
} catch {
    Write-Error "Deployment failed: $_"
    exit 1
}