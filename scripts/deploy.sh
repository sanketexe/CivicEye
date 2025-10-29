#!/bin/bash

# CivicEye Deployment Script
# This script handles deployment to different environments

set -e  # Exit on any error

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
ENVIRONMENT=${1:-development}
REGISTRY="ghcr.io"
IMAGE_TAG=${2:-latest}

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to check if required tools are installed
check_dependencies() {
    log_info "Checking dependencies..."
    
    local deps=("docker" "docker-compose")
    
    if [[ "$ENVIRONMENT" == "production" || "$ENVIRONMENT" == "staging" ]]; then
        deps+=("aws")
    fi
    
    for dep in "${deps[@]}"; do
        if ! command -v "$dep" &> /dev/null; then
            log_error "$dep is required but not installed"
            exit 1
        fi
    done
    
    log_success "All dependencies are available"
}

# Function to load environment variables
load_environment() {
    log_info "Loading environment configuration for: $ENVIRONMENT"
    
    local env_file="$PROJECT_ROOT/.env.$ENVIRONMENT"
    
    if [[ -f "$env_file" ]]; then
        set -a  # Automatically export all variables
        source "$env_file"
        set +a
        log_success "Environment configuration loaded"
    else
        log_warning "Environment file $env_file not found, using defaults"
    fi
}

# Function to build Docker images
build_images() {
    log_info "Building Docker images..."
    
    # Build backend image
    log_info "Building backend image..."
    docker build -t "civiceye-backend:$IMAGE_TAG" "$PROJECT_ROOT/backend"
    
    # Build frontend image
    log_info "Building frontend image..."
    docker build -t "civiceye-frontend:$IMAGE_TAG" "$PROJECT_ROOT/frontend"
    
    log_success "Docker images built successfully"
}

# Function to tag and push images to registry
push_images() {
    log_info "Pushing images to registry..."
    
    # Tag and push backend image
    docker tag "civiceye-backend:$IMAGE_TAG" "$REGISTRY/civiceye/backend:$IMAGE_TAG"
    docker push "$REGISTRY/civiceye/backend:$IMAGE_TAG"
    
    # Tag and push frontend image
    docker tag "civiceye-frontend:$IMAGE_TAG" "$REGISTRY/civiceye/frontend:$IMAGE_TAG"
    docker push "$REGISTRY/civiceye/frontend:$IMAGE_TAG"
    
    log_success "Images pushed to registry"
}

# Function to deploy to local development environment
deploy_development() {
    log_info "Deploying to development environment..."
    
    cd "$PROJECT_ROOT"
    
    # Stop existing containers
    docker-compose down
    
    # Build and start services
    docker-compose up --build -d
    
    # Wait for services to be healthy
    log_info "Waiting for services to be healthy..."
    sleep 10
    
    # Check health
    if curl -f http://localhost:8000/health > /dev/null 2>&1; then
        log_success "Backend is healthy"
    else
        log_error "Backend health check failed"
        exit 1
    fi
    
    if curl -f http://localhost:80/health > /dev/null 2>&1; then
        log_success "Frontend is healthy"
    else
        log_error "Frontend health check failed"
        exit 1
    fi
    
    log_success "Development deployment completed"
    log_info "Backend API: http://localhost:8000"
    log_info "Frontend: http://localhost:80"
    log_info "API Docs: http://localhost:8000/api/v1/docs"
}

# Function to deploy to staging environment
deploy_staging() {
    log_info "Deploying to staging environment..."
    
    # Run database migrations
    log_info "Running database migrations..."
    aws ecs run-task \
        --cluster civiceye-staging \
        --task-definition civiceye-migration-task \
        --launch-type FARGATE \
        --network-configuration "awsvpcConfiguration={subnets=[${STAGING_SUBNETS}],securityGroups=[${STAGING_SECURITY_GROUPS}],assignPublicIp=ENABLED}"
    
    # Update ECS services
    log_info "Updating ECS services..."
    aws ecs update-service \
        --cluster civiceye-staging \
        --service civiceye-backend-staging \
        --force-new-deployment
    
    aws ecs update-service \
        --cluster civiceye-staging \
        --service civiceye-frontend-staging \
        --force-new-deployment
    
    # Wait for deployment to complete
    log_info "Waiting for deployment to complete..."
    aws ecs wait services-stable \
        --cluster civiceye-staging \
        --services civiceye-backend-staging civiceye-frontend-staging
    
    log_success "Staging deployment completed"
}

# Function to deploy to production environment
deploy_production() {
    log_info "Deploying to production environment..."
    
    # Confirmation prompt
    read -p "Are you sure you want to deploy to PRODUCTION? (yes/no): " confirm
    if [[ $confirm != "yes" ]]; then
        log_info "Production deployment cancelled"
        exit 0
    fi
    
    # Run database migrations
    log_info "Running database migrations..."
    aws ecs run-task \
        --cluster civiceye-production \
        --task-definition civiceye-migration-task \
        --launch-type FARGATE \
        --network-configuration "awsvpcConfiguration={subnets=[${PRODUCTION_SUBNETS}],securityGroups=[${PRODUCTION_SECURITY_GROUPS}],assignPublicIp=ENABLED}"
    
    # Update ECS services
    log_info "Updating ECS services..."
    aws ecs update-service \
        --cluster civiceye-production \
        --service civiceye-backend-production \
        --force-new-deployment
    
    aws ecs update-service \
        --cluster civiceye-production \
        --service civiceye-frontend-production \
        --force-new-deployment
    
    # Wait for deployment to complete
    log_info "Waiting for deployment to complete..."
    aws ecs wait services-stable \
        --cluster civiceye-production \
        --services civiceye-backend-production civiceye-frontend-production
    
    # Run health checks
    log_info "Running health checks..."
    sleep 30
    
    if curl -f https://api.civiceye.com/health > /dev/null 2>&1; then
        log_success "Production backend is healthy"
    else
        log_error "Production backend health check failed"
        exit 1
    fi
    
    if curl -f https://civiceye.com/health > /dev/null 2>&1; then
        log_success "Production frontend is healthy"
    else
        log_error "Production frontend health check failed"
        exit 1
    fi
    
    log_success "Production deployment completed successfully"
}

# Function to show usage
show_usage() {
    echo "Usage: $0 <environment> [image_tag]"
    echo ""
    echo "Environments:"
    echo "  development  - Deploy to local development environment"
    echo "  staging      - Deploy to AWS staging environment"
    echo "  production   - Deploy to AWS production environment"
    echo ""
    echo "Options:"
    echo "  image_tag    - Docker image tag to deploy (default: latest)"
    echo ""
    echo "Examples:"
    echo "  $0 development"
    echo "  $0 staging v1.2.3"
    echo "  $0 production latest"
}

# Main deployment logic
main() {
    log_info "Starting CivicEye deployment..."
    log_info "Environment: $ENVIRONMENT"
    log_info "Image Tag: $IMAGE_TAG"
    
    # Validate environment
    if [[ ! "$ENVIRONMENT" =~ ^(development|staging|production)$ ]]; then
        log_error "Invalid environment: $ENVIRONMENT"
        show_usage
        exit 1
    fi
    
    # Check dependencies
    check_dependencies
    
    # Load environment configuration
    load_environment
    
    # Deploy based on environment
    case "$ENVIRONMENT" in
        "development")
            build_images
            deploy_development
            ;;
        "staging")
            build_images
            push_images
            deploy_staging
            ;;
        "production")
            build_images
            push_images
            deploy_production
            ;;
    esac
    
    log_success "Deployment completed successfully!"
}

# Handle script arguments
if [[ $# -eq 0 ]] || [[ "$1" == "-h" ]] || [[ "$1" == "--help" ]]; then
    show_usage
    exit 0
fi

# Run main function
main "$@"