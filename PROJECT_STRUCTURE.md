# CivicEye Project Structure

This document outlines the clean, organized structure of the CivicEye civic complaint platform.

## Project Overview

CivicEye is a comprehensive civic engagement platform that allows citizens to report infrastructure issues and public service problems. The platform consists of a React frontend and a FastAPI backend.

## Directory Structure

```
CivicEye/
├── .kiro/                          # Kiro IDE configuration
│   └── specs/                      # Project specifications
│       └── civic-complaint-platform/
├── backend/                        # FastAPI backend application
│   ├── alembic/                   # Database migration files
│   ├── logs/                      # Application logs
│   ├── middleware/                # Custom middleware components
│   ├── routers/                   # API route handlers
│   ├── services/                  # Business logic services
│   ├── tests/                     # Unit and integration tests
│   ├── uploads/                   # File upload storage
│   ├── utils/                     # Utility functions
│   ├── .env.example              # Environment variables template
│   ├── alembic.ini               # Alembic configuration
│   ├── api_docs.py               # API documentation configuration
│   ├── api_standards.py          # API standards and helpers
│   ├── auth.py                   # Authentication utilities
│   ├── civiceye.db               # SQLite database file
│   ├── db.py                     # Database models and configuration
│   ├── db_utils.py               # Database utility functions
│   ├── Dockerfile                # Docker configuration for backend
│   ├── init.sql                  # Database initialization script
│   ├── main.py                   # FastAPI application entry point
│   ├── migrate.py                # Database migration utilities
│   ├── models.py                 # Pydantic models for API
│   ├── pytest.ini               # Pytest configuration
│   ├── requirements.txt          # Python dependencies
│   ├── requirements-test.txt     # Testing dependencies
│   ├── run_dev.ps1              # Development server script
│   ├── seed_data.py             # Database seeding utilities
│   ├── setup.ps1                # Backend setup script
│   └── storage.py               # File storage utilities
├── frontend/                      # React frontend application
│   ├── dist/                     # Built application files
│   ├── node_modules/             # Node.js dependencies
│   ├── public/                   # Static public assets
│   ├── src/                      # React source code
│   ├── .dockerignore            # Docker ignore file
│   ├── .npmrc                   # NPM configuration
│   ├── Dockerfile               # Docker configuration for frontend
│   ├── index.html               # Main HTML template
│   ├── nginx.conf               # Nginx configuration for production
│   ├── package.json             # Node.js dependencies and scripts
│   ├── package-lock.json        # Locked dependency versions
│   ├── setup.ps1                # Frontend setup script
│   └── vite.config.js           # Vite build configuration
└── PROJECT_STRUCTURE.md          # This file
```

## Backend Components

### Core Files
- **main.py**: FastAPI application with middleware, routing, and startup configuration
- **db.py**: SQLAlchemy models and database configuration
- **models.py**: Pydantic models for request/response validation
- **auth.py**: JWT authentication and password hashing utilities
- **storage.py**: File upload and storage management

### API Routes (`routers/`)
- **reports.py**: Complaint/report management endpoints
- **auth.py**: Authentication and user management
- **files.py**: File upload and management
- **locations.py**: Location services and geocoding
- **categories.py**: Complaint category management
- **admin.py**: Administrative functions
- **notifications.py**: Notification system
- **monitoring.py**: System monitoring and health checks

### Services (`services/`)
- Business logic layer separating concerns from route handlers
- Includes services for reports, users, files, notifications, etc.

### Middleware (`middleware/`)
- Custom middleware for caching, security, logging, rate limiting
- API versioning and deprecation handling

### Utilities (`utils/`)
- Helper functions for validation, formatting, logging, etc.

## Frontend Components

### Source Structure (`src/`)
- **components/**: Reusable React components
- **pages/**: Page-level components and routing
- **services/**: API client and data fetching
- **utils/**: Frontend utility functions
- **styles/**: CSS and styling files

## Key Features

### Backend Features
- **RESTful API**: Comprehensive REST API with OpenAPI documentation
- **Authentication**: JWT-based authentication with role-based access
- **File Management**: Multi-file upload with validation and processing
- **Database**: SQLAlchemy ORM with Alembic migrations
- **Caching**: Redis-based caching for performance
- **Monitoring**: Health checks and performance monitoring
- **Security**: Rate limiting, input validation, and security headers

### Frontend Features
- **React Application**: Modern React with hooks and functional components
- **Responsive Design**: Mobile-first responsive design
- **Real-time Updates**: WebSocket integration for live updates
- **File Upload**: Drag-and-drop file upload interface
- **Maps Integration**: Interactive maps for location-based complaints
- **Progressive Web App**: PWA capabilities for mobile experience

## Development Setup

### Backend Setup
```bash
cd backend
pip install -r requirements.txt
python main.py
```

### Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

### Using PowerShell Scripts
```powershell
# Backend
.\backend\setup.ps1
.\backend\run_dev.ps1

# Frontend
.\frontend\setup.ps1
npm run dev
```

## Database

The application uses SQLite for development and can be configured for PostgreSQL in production. Key tables include:

- **users**: User accounts and authentication
- **complaints**: Complaint/report records
- **complaint_categories**: Predefined complaint categories
- **complaint_files**: File attachments for complaints
- **complaint_status_history**: Status change tracking
- **notifications**: User notification system

## API Documentation

The API is fully documented using OpenAPI/Swagger and is available at:
- Development: `http://localhost:8000/api/v1/docs`
- Alternative docs: `http://localhost:8000/api/v1/redoc`

## Testing

### Backend Testing
```bash
cd backend
pytest
```

### Frontend Testing
```bash
cd frontend
npm test
```

## Deployment

Both frontend and backend include Dockerfile configurations for containerized deployment. The application can be deployed using Docker Compose or individual containers.

## Environment Configuration

Copy `.env.example` to `.env` in the backend directory and configure:
- Database connection strings
- JWT secret keys
- File storage settings
- External service API keys

## Contributing

1. Follow the existing code structure and patterns
2. Add tests for new features
3. Update documentation as needed
4. Use the provided setup scripts for consistent development environment

## Support

For questions or issues, refer to the API documentation or check the application logs in the `backend/logs/` directory.