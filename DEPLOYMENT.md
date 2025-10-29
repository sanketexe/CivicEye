# CivicEye Deployment Guide

This guide covers the deployment process for the CivicEye civic complaint platform across different environments.

## Table of Contents

- [Prerequisites](#prerequisites)
- [Environment Configuration](#environment-configuration)
- [Local Development Deployment](#local-development-deployment)
- [Staging Deployment](#staging-deployment)
- [Production Deployment](#production-deployment)
- [Database Migrations](#database-migrations)
- [Monitoring and Health Checks](#monitoring-and-health-checks)
- [Troubleshooting](#troubleshooting)

## Prerequisites

### Required Tools

- **Docker** (v20.10+)
- **Docker Compose** (v2.0+)
- **AWS CLI** (v2.0+) - for staging/production deployments
- **Git** - for version control

### AWS Setup (for staging/production)

1. **AWS Account**: Ensure you have access to an AWS account with appropriate permissions
2. **IAM Roles**: Create the following IAM roles:
   - `ecsTaskExecutionRole` - for ECS task execution
   - `civiceye-task-role` - for application-specific permissions
3. **AWS Services**: Set up the following AWS services:
   - **ECS Clusters**: `civiceye-staging`, `civiceye-production`
   - **RDS**: PostgreSQL databases for staging and production
   - **ElastiCache**: Redis clusters for caching
   - **S3**: Buckets for file storage
   - **Secrets Manager**: Store sensitive configuration
   - **CloudWatch**: For logging and monitoring

## Environment Configuration

### Environment Files

Create environment-specific configuration files:

```bash
# Development
cp .env.example .env

# Staging
cp .env.staging .env.staging

# Production
cp .env.production .env.production
```

### Required Environment Variables

#### Database Configuration
```bash
DATABASE_URL=postgresql://user:password@host:port/database
REDIS_URL=redis://password@host:port/db
```

#### Application Security
```bash
SECRET_KEY=your-32-character-secret-key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
REFRESH_TOKEN_EXPIRE_DAYS=7
```

#### AWS Configuration
```bash
AWS_ACCESS_KEY_ID=your-access-key
AWS_SECRET_ACCESS_KEY=your-secret-key
AWS_REGION=us-east-1
S3_BUCKET=your-s3-bucket
```

#### Email Configuration
```bash
SMTP_HOST=your-smtp-host
SMTP_PORT=587
SMTP_USERNAME=your-smtp-username
SMTP_PASSWORD=your-smtp-password
```

## Local Development Deployment

### Quick Start

1. **Clone the repository**:
   ```bash
   git clone https://github.com/your-org/civiceye.git
   cd civiceye
   ```

2. **Set up environment**:
   ```bash
   cp .env.example .env
   # Edit .env with your local configuration
   ```

3. **Deploy using Docker Compose**:
   ```bash
   # Linux/macOS
   ./scripts/deploy.sh development
   
   # Windows
   .\scripts\deploy.ps1 -Environment development
   ```

4. **Access the application**:
   - Frontend: http://localhost:80
   - Backend API: http://localhost:8000
   - API Documentation: http://localhost:8000/api/v1/docs

### Manual Development Setup

If you prefer to run services individually:

```bash
# Start database and Redis
docker-compose up -d db redis

# Backend setup
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
python migrate.py migrate
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Frontend setup (in another terminal)
cd frontend
npm install
npm run dev
```

## Staging Deployment

### Prerequisites

1. **AWS CLI Configuration**:
   ```bash
   aws configure
   # Enter your AWS credentials and region
   ```

2. **Docker Registry Access**:
   ```bash
   # Login to GitHub Container Registry
   echo $GITHUB_TOKEN | docker login ghcr.io -u USERNAME --password-stdin
   ```

### Deployment Process

1. **Deploy to staging**:
   ```bash
   # Linux/macOS
   ./scripts/deploy.sh staging

   # Windows
   .\scripts\deploy.ps1 -Environment staging
   ```

2. **Verify deployment**:
   ```bash
   # Check ECS service status
   aws ecs describe-services --cluster civiceye-staging --services civiceye-backend-staging civiceye-frontend-staging

   # Check application health
   curl https://staging.civiceye.com/health
   curl https://staging-api.civiceye.com/health
   ```

### CI/CD Deployment

Staging deployments are automatically triggered when code is pushed to the `develop` branch:

```bash
git checkout develop
git push origin develop
# GitHub Actions will automatically deploy to staging
```

## Production Deployment

### Prerequisites

1. **Production Environment Setup**: Ensure all AWS resources are configured
2. **Database Backup**: Create a backup before deployment
3. **Monitoring**: Ensure monitoring and alerting are configured

### Deployment Process

1. **Manual deployment**:
   ```bash
   # Linux/macOS
   ./scripts/deploy.sh production

   # Windows
   .\scripts\deploy.ps1 -Environment production
   ```

2. **CI/CD deployment** (recommended):
   ```bash
   git checkout main
   git merge develop
   git push origin main
   # GitHub Actions will automatically deploy to production
   ```

### Production Deployment Checklist

- [ ] Database backup completed
- [ ] Staging deployment tested and verified
- [ ] All tests passing in CI/CD pipeline
- [ ] Security scan completed
- [ ] Performance tests passed
- [ ] Monitoring and alerting configured
- [ ] Rollback plan prepared
- [ ] Team notified of deployment

## Database Migrations

### Running Migrations

Migrations are automatically run during deployment, but you can run them manually:

```bash
# Development
cd backend
python migrate.py migrate

# Production (using ECS task)
aws ecs run-task \
  --cluster civiceye-production \
  --task-definition civiceye-migration-task \
  --launch-type FARGATE
```

### Migration Commands

```bash
# Check migration status
python migrate.py status

# Create new migration
python migrate.py init

# Seed initial data
python migrate.py seed
```

### Migration Best Practices

1. **Test migrations** on staging before production
2. **Backup database** before running migrations
3. **Review migration scripts** for potential issues
4. **Monitor performance** during migration execution
5. **Have rollback plan** ready

## Monitoring and Health Checks

### Health Check Endpoints

- **Backend**: `/health`
- **Frontend**: `/health`
- **Database**: Automatic health checks in Docker Compose

### Monitoring Tools

1. **AWS CloudWatch**: Application and infrastructure metrics
2. **ECS Service Monitoring**: Container health and performance
3. **RDS Monitoring**: Database performance metrics
4. **Application Logs**: Structured logging with correlation IDs

### Key Metrics to Monitor

- **Response Time**: API endpoint response times
- **Error Rate**: 4xx and 5xx error rates
- **Database Performance**: Query execution times
- **Resource Usage**: CPU, memory, and disk usage
- **File Upload Success Rate**: File processing metrics

## Troubleshooting

### Common Issues

#### 1. Container Startup Failures

```bash
# Check container logs
docker logs civiceye-backend
docker logs civiceye-frontend

# Check ECS task logs (production)
aws logs get-log-events --log-group-name /ecs/civiceye-backend
```

#### 2. Database Connection Issues

```bash
# Test database connectivity
docker exec -it civiceye-backend python -c "
import os
from sqlalchemy import create_engine
engine = create_engine(os.getenv('DATABASE_URL'))
with engine.connect() as conn:
    result = conn.execute('SELECT 1')
    print('Database connection successful')
"
```

#### 3. File Upload Issues

```bash
# Check S3 permissions
aws s3 ls s3://your-bucket-name

# Check upload directory permissions (development)
ls -la backend/uploads/
```

#### 4. Redis Connection Issues

```bash
# Test Redis connectivity
docker exec -it civiceye-redis redis-cli ping
```

### Rollback Procedures

#### Development Rollback

```bash
# Stop current deployment
docker-compose down

# Checkout previous version
git checkout <previous-commit>

# Redeploy
./scripts/deploy.sh development
```

#### Production Rollback

```bash
# Rollback ECS services to previous task definition
aws ecs update-service \
  --cluster civiceye-production \
  --service civiceye-backend-production \
  --task-definition civiceye-backend-production:PREVIOUS

# Rollback database (if needed)
# Restore from backup using RDS snapshot
```

### Getting Help

1. **Check logs** first for error messages
2. **Review health checks** for service status
3. **Verify environment variables** are correctly set
4. **Check AWS service status** for cloud deployments
5. **Contact the development team** with specific error messages and logs

## Security Considerations

### Production Security Checklist

- [ ] All secrets stored in AWS Secrets Manager
- [ ] HTTPS enabled with valid SSL certificates
- [ ] Security groups configured with minimal required access
- [ ] Database encryption at rest enabled
- [ ] Regular security updates applied
- [ ] Access logs enabled and monitored
- [ ] Rate limiting configured
- [ ] Input validation and sanitization implemented

### Security Best Practices

1. **Rotate secrets regularly**
2. **Use least privilege access**
3. **Enable audit logging**
4. **Regular security scans**
5. **Keep dependencies updated**
6. **Monitor for suspicious activity**

## Performance Optimization

### Production Performance Tips

1. **Enable caching** with Redis
2. **Use CDN** for static assets
3. **Optimize database queries** with proper indexing
4. **Configure connection pooling**
5. **Enable gzip compression**
6. **Monitor and optimize resource usage**

### Scaling Considerations

1. **Horizontal scaling**: Increase ECS service desired count
2. **Database scaling**: Use RDS read replicas
3. **File storage**: Use S3 with CloudFront CDN
4. **Caching**: Scale Redis cluster as needed
5. **Load balancing**: Configure Application Load Balancer

This deployment guide should be updated as the infrastructure and deployment processes evolve.