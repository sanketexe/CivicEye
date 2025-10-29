# Design Document

## Overview

CivicEye is a civic engagement platform built with a modern web architecture using FastAPI for the backend and React for the frontend. The current system provides basic complaint submission with image uploads and location capture. This design document outlines the enhanced architecture that will support robust complaint management, improved user experience, cloud deployment readiness, and mobile API integration.

The system follows a three-tier architecture with a React frontend, FastAPI REST API backend, and SQLAlchemy-based data layer with support for both local SQLite and cloud databases. The design emphasizes scalability, security, and maintainability while preparing for AWS deployment and mobile app integration.

## Architecture

### High-Level Architecture

```mermaid
graph TB
    subgraph "Client Layer"
        WEB[Web Browser]
        MOB[Mobile App - Future]
    end
    
    subgraph "API Gateway Layer"
        LB[Load Balancer]
        API[FastAPI Application]
    end
    
    subgraph "Business Logic Layer"
        AUTH[Authentication Service]
        COMP[Complaint Service]
        LOC[Location Service]
        FILE[File Management Service]
        NOTIF[Notification Service]
    end
    
    subgraph "Data Layer"
        DB[(Database)]
        CACHE[(Redis Cache)]
        STORAGE[File Storage]
    end
    
    subgraph "External Services"
        GEO[Geocoding API]
        MAP[Map Services]
        EMAIL[Email Service]
    end
    
    WEB --> LB
    MOB --> LB
    LB --> API
    API --> AUTH
    API --> COMP
    API --> LOC
    API --> FILE
    API --> NOTIF
    
    COMP --> DB
    COMP --> CACHE
    FILE --> STORAGE
    LOC --> GEO
    WEB --> MAP
    NOTIF --> EMAIL
```

### Technology Stack

**Frontend:**
- React 18 with Vite for fast development and building
- React Leaflet for interactive maps
- Axios for API communication
- Modern CSS with responsive design
- Progressive Web App (PWA) capabilities for mobile-like experience

**Backend:**
- FastAPI for high-performance REST API
- SQLAlchemy ORM with Alembic for database migrations
- Pydantic for data validation and serialization
- Python-multipart for file upload handling
- Boto3 for AWS S3 integration
- Redis for caching and session management

**Database:**
- SQLite for local development
- PostgreSQL for production deployment
- Redis for caching and real-time features

**Infrastructure:**
- Docker containers for consistent deployment
- AWS S3 for file storage
- AWS RDS for managed database
- AWS CloudFront for CDN
- GitHub Actions for CI/CD

## Components and Interfaces

### Frontend Components

#### Core Components
1. **ComplaintForm Component**
   - File upload with drag-and-drop support
   - Category selection dropdown
   - Location capture with GPS integration
   - Form validation and error handling
   - Progress indicators for uploads

2. **MapView Component**
   - Interactive map using React Leaflet
   - Complaint markers with clustering
   - Location selection for manual entry
   - Filter controls for complaint categories

3. **ComplaintList Component**
   - Paginated list of complaints
   - Search and filter functionality
   - Status indicators and progress tracking
   - Responsive card layout

4. **ComplaintDetail Component**
   - Full complaint information display
   - Image/video gallery with lightbox
   - Status timeline and updates
   - Share and export functionality

#### Utility Components
- **LocationPicker**: GPS capture and manual location selection
- **FileUploader**: Multi-file upload with preview
- **StatusBadge**: Visual status indicators
- **LoadingSpinner**: Consistent loading states

### Backend Services

#### API Router Structure
```
/api/v1/
├── complaints/
│   ├── POST /          # Create complaint
│   ├── GET /           # List complaints with filters
│   ├── GET /{id}       # Get complaint details
│   ├── PUT /{id}       # Update complaint
│   └── DELETE /{id}    # Delete complaint
├── categories/
│   └── GET /           # Get complaint categories
├── locations/
│   ├── POST /geocode   # Geocode address
│   └── POST /reverse   # Reverse geocode coordinates
├── files/
│   ├── POST /upload    # Upload files
│   └── GET /{id}       # Get file metadata
├── users/
│   ├── POST /register  # User registration
│   ├── POST /login     # User authentication
│   └── GET /profile    # User profile
└── admin/
    ├── GET /stats      # System statistics
    └── GET /reports    # Admin reports
```

#### Service Layer Architecture

1. **ComplaintService**
   - Business logic for complaint CRUD operations
   - Status management and workflow
   - Validation and data processing
   - Integration with location and file services

2. **LocationService**
   - GPS coordinate validation
   - Geocoding and reverse geocoding
   - Geographic boundary checking
   - Location-based search functionality

3. **FileService**
   - File upload and validation
   - Image/video processing and optimization
   - Storage management (local/S3)
   - Metadata extraction and storage

4. **AuthenticationService**
   - User registration and login
   - JWT token management
   - Role-based access control
   - Session management

5. **NotificationService**
   - Email notifications for status updates
   - Real-time updates via WebSocket
   - Admin alert system
   - Bulk notification handling

## Data Models

### Enhanced Database Schema

```sql
-- Users table for authentication and tracking
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE,
    phone VARCHAR(20),
    name VARCHAR(255),
    role VARCHAR(50) DEFAULT 'citizen',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Enhanced complaints table
CREATE TABLE complaints (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id),
    category VARCHAR(100) NOT NULL,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    status VARCHAR(50) DEFAULT 'submitted',
    priority VARCHAR(20) DEFAULT 'medium',
    
    -- Location data
    latitude DECIMAL(10, 8),
    longitude DECIMAL(11, 8),
    address TEXT,
    landmark VARCHAR(255),
    
    -- Metadata
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP,
    
    -- Indexes for performance
    INDEX idx_category (category),
    INDEX idx_status (status),
    INDEX idx_location (latitude, longitude),
    INDEX idx_created_at (created_at)
);

-- File attachments table
CREATE TABLE complaint_files (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    complaint_id UUID REFERENCES complaints(id) ON DELETE CASCADE,
    filename VARCHAR(255) NOT NULL,
    original_filename VARCHAR(255),
    file_type VARCHAR(50),
    file_size INTEGER,
    storage_url TEXT NOT NULL,
    thumbnail_url TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Status history for tracking
CREATE TABLE complaint_status_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    complaint_id UUID REFERENCES complaints(id) ON DELETE CASCADE,
    old_status VARCHAR(50),
    new_status VARCHAR(50) NOT NULL,
    changed_by UUID REFERENCES users(id),
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Categories configuration
CREATE TABLE complaint_categories (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100) UNIQUE NOT NULL,
    description TEXT,
    icon VARCHAR(50),
    color VARCHAR(7),
    is_active BOOLEAN DEFAULT true,
    sort_order INTEGER DEFAULT 0
);
```

### Pydantic Models

```python
# Request/Response models
class ComplaintCreate(BaseModel):
    category: str
    title: str
    description: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    address: Optional[str] = None
    landmark: Optional[str] = None

class ComplaintResponse(BaseModel):
    id: UUID
    category: str
    title: str
    description: Optional[str]
    status: str
    priority: str
    latitude: Optional[float]
    longitude: Optional[float]
    address: Optional[str]
    created_at: datetime
    updated_at: datetime
    files: List[FileResponse]
    
class FileResponse(BaseModel):
    id: UUID
    filename: str
    file_type: str
    storage_url: str
    thumbnail_url: Optional[str]
```

## Error Handling

### Frontend Error Handling
- Global error boundary for React components
- Toast notifications for user feedback
- Retry mechanisms for failed API calls
- Offline support with service workers
- Form validation with real-time feedback

### Backend Error Handling
- Custom exception classes for different error types
- Structured error responses with error codes
- Logging with correlation IDs for tracing
- Rate limiting and abuse prevention
- Input validation and sanitization

### Error Response Format
```json
{
    "error": {
        "code": "VALIDATION_ERROR",
        "message": "Invalid file format",
        "details": {
            "field": "image",
            "allowed_formats": ["jpg", "png", "mp4"]
        },
        "correlation_id": "abc123"
    }
}
```

## Testing Strategy

### Frontend Testing
- **Unit Tests**: Component testing with React Testing Library
- **Integration Tests**: API integration and user flow testing
- **E2E Tests**: Cypress for critical user journeys
- **Visual Tests**: Screenshot comparison for UI consistency
- **Performance Tests**: Lighthouse CI for performance monitoring

### Backend Testing
- **Unit Tests**: Service layer and utility function testing
- **Integration Tests**: Database and external service integration
- **API Tests**: Endpoint testing with test database
- **Load Tests**: Performance testing with realistic data volumes
- **Security Tests**: Authentication and authorization testing

### Test Data Management
- Factory pattern for test data generation
- Database fixtures for consistent test environments
- Mock services for external API dependencies
- Automated test data cleanup
- Separate test databases for isolation

### Continuous Integration
- Automated testing on pull requests
- Code coverage reporting with minimum thresholds
- Security scanning with dependency checks
- Performance regression testing
- Automated deployment to staging environments

## Security Considerations

### Authentication & Authorization
- JWT-based authentication with refresh tokens
- Role-based access control (citizen, admin, moderator)
- API rate limiting per user and endpoint
- CORS configuration for allowed origins
- Input validation and sanitization

### Data Protection
- Encryption at rest for sensitive data
- HTTPS enforcement for all communications
- File upload validation and virus scanning
- Personal data anonymization options
- GDPR compliance for data handling

### Infrastructure Security
- Environment variable management for secrets
- Database connection security
- File storage access controls
- Audit logging for sensitive operations
- Regular security updates and patches

## Cloud Deployment Architecture

### AWS Infrastructure Design
```mermaid
graph TB
    subgraph "AWS Cloud"
        subgraph "Public Subnet"
            ALB[Application Load Balancer]
            CF[CloudFront CDN]
        end
        
        subgraph "Private Subnet"
            ECS[ECS Fargate Containers]
            RDS[(RDS PostgreSQL)]
            REDIS[(ElastiCache Redis)]
        end
        
        subgraph "Storage"
            S3[S3 Bucket]
        end
        
        subgraph "Monitoring"
            CW[CloudWatch]
            XR[X-Ray Tracing]
        end
    end
    
    CF --> ALB
    ALB --> ECS
    ECS --> RDS
    ECS --> REDIS
    ECS --> S3
    ECS --> CW
    ECS --> XR
```

### Deployment Strategy
- **Containerization**: Docker containers for consistent deployment
- **Orchestration**: AWS ECS Fargate for serverless container management
- **Database**: AWS RDS PostgreSQL with automated backups
- **File Storage**: AWS S3 with CloudFront CDN
- **Caching**: AWS ElastiCache Redis for performance
- **Monitoring**: CloudWatch and X-Ray for observability
- **CI/CD**: GitHub Actions with AWS deployment

### Scalability Considerations
- Horizontal scaling with load balancers
- Database read replicas for query performance
- CDN for static asset delivery
- Caching strategies for frequently accessed data
- Asynchronous processing for heavy operations

This design provides a robust foundation for the CivicEye platform that can handle current requirements while being prepared for future expansion to mobile applications and cloud deployment.