from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from fastapi.openapi.utils import get_openapi
from routers import reports, auth, locations, categories, admin, files, api_documentation, notifications, monitoring
from middleware.cache_middleware import APICacheMiddleware
from middleware.versioning_middleware import APIVersioningMiddleware, VersionDeprecationMiddleware
from middleware.security_middleware import RateLimitMiddleware, SecurityHeadersMiddleware, InputValidationMiddleware
from middleware.logging_middleware import LoggingMiddleware, StructuredLoggingMiddleware
from services.cache_service import cache_service
from services.monitoring_service import performance_monitor
from services.error_tracking_service import error_tracker
from utils.logging_config import setup_logging, get_logging_config, get_logger
from api_docs import API_TAGS, RESPONSE_EXAMPLES, VERSIONING_INFO
from api_standards import create_error_response, get_correlation_id
from utils.cors_config import CORSConfig
import db
import uuid
import os
from datetime import datetime


def custom_openapi():
    """Custom OpenAPI schema with enhanced documentation."""
    if app.openapi_schema:
        return app.openapi_schema
    
    openapi_schema = get_openapi(
        title="CivicEye API",
        version=VERSIONING_INFO["current_version"],
        description="""
# CivicEye Civic Complaint Platform API

CivicEye is a comprehensive civic engagement platform that empowers citizens to report infrastructure issues and public service problems. This RESTful API provides robust endpoints for complaint submission, management, user authentication, and administrative functions.

## 🚀 Key Features

- **📋 Complaint Management**: Submit, track, and manage civic complaints with multi-file uploads
- **📍 Location Services**: GPS-based location capture, geocoding, and reverse geocoding
- **🔐 User Authentication**: JWT-based authentication with role-based access control
- **📁 File Management**: Multi-file upload support with validation, processing, and secure storage
- **👨‍💼 Admin Dashboard**: Administrative tools for complaint oversight and analytics
- **🔍 Advanced Search**: Comprehensive filtering, sorting, and search capabilities
- **📊 Real-time Updates**: Status tracking and notification system

## 🔐 Authentication

Most endpoints require authentication using JWT Bearer tokens. Obtain tokens via the `/api/v1/auth/login` endpoint.

**Include the token in the Authorization header:**
```http
Authorization: Bearer <your_jwt_token>
```

**Token Types:**
- **Access Token**: Used for API authentication (expires in 1 hour)
- **Refresh Token**: Used to obtain new access tokens (expires in 7 days)

## 📝 Request/Response Format

### Success Responses
All successful responses follow a consistent format:
```json
{
    "success": true,
    "message": "Operation completed successfully",
    "data": { ... },
    "correlation_id": "abc123-def456",
    "timestamp": "2024-01-01T12:00:00Z"
}
```

### Error Responses
All error responses include detailed information for debugging:
```json
{
    "error": "Error Type",
    "message": "Human readable error message",
    "details": [
        {
            "field": "field_name",
            "message": "Field-specific error message",
            "code": "ERROR_CODE"
        }
    ],
    "correlation_id": "unique_request_id",
    "timestamp": "2024-01-01T12:00:00Z"
}
```

## 🚦 Rate Limiting

API endpoints are rate-limited to ensure fair usage:

- **Unauthenticated**: 100 requests per minute
- **Authenticated Users**: 1,000 requests per minute  
- **File Uploads**: 10 uploads per minute
- **Admin Users**: 5,000 requests per minute

Rate limit information is included in response headers:
- `X-RateLimit-Limit`: Request limit per window
- `X-RateLimit-Remaining`: Remaining requests in current window
- `X-RateLimit-Reset`: Time when the rate limit resets

## 📋 Pagination

List endpoints support pagination with consistent parameters:

- `page`: Page number (starts from 1)
- `per_page`: Items per page (1-100, default: 20)

Paginated responses include metadata:
```json
{
    "data": [...],
    "pagination": {
        "page": 1,
        "per_page": 20,
        "total": 150,
        "pages": 8,
        "has_next": true,
        "has_prev": false
    }
}
```

## 🔄 API Versioning

This API uses **URL path versioning** for clear version management:

- **Current Version**: v1.0.0 (`/api/v1/`)
- **Supported Versions**: v1.0.0
- **Deprecated Versions**: v0.1.0 (legacy endpoints at `/api/reports`)

### Version Support Policy
- Deprecated versions are supported for 6 months after replacement
- Breaking changes will result in a new major version
- Backward compatibility is maintained within major versions

## 📊 Status Codes

Common HTTP status codes used by this API:

- `200 OK`: Request successful
- `201 Created`: Resource created successfully
- `204 No Content`: Request successful, no content returned
- `400 Bad Request`: Invalid request data
- `401 Unauthorized`: Authentication required
- `403 Forbidden`: Insufficient permissions
- `404 Not Found`: Resource not found
- `409 Conflict`: Resource already exists
- `413 Payload Too Large`: File too large
- `415 Unsupported Media Type`: Invalid file type
- `422 Unprocessable Entity`: Validation error
- `429 Too Many Requests`: Rate limit exceeded
- `500 Internal Server Error`: Server error

## 🏷️ Complaint Categories

Supported complaint categories:
- **Roads**: Potholes, road damage, construction issues
- **Garbage**: Waste collection, littering, recycling
- **Traffic Signals**: Broken lights, timing issues
- **Street Lights**: Outages, maintenance needed
- **Water Issues**: Leaks, flooding, water quality
- **Parks**: Maintenance, vandalism, safety
- **Noise**: Excessive noise complaints
- **Other**: Miscellaneous civic issues

## 📱 Mobile App Support

This API is designed to support both web and mobile applications:
- RESTful design with JSON responses
- Comprehensive error handling
- File upload progress tracking
- Offline capability support
- Push notification integration ready

## 🔧 Development & Testing

- **API Documentation**: Available at `/api/v1/docs` (Swagger UI)
- **Alternative Docs**: Available at `/api/v1/redoc` (ReDoc)
- **OpenAPI Spec**: Available at `/api/v1/openapi.json`
- **Health Check**: Available at `/health`
- **API Info**: Available at `/api/v1/info`

## 📞 Support

For API support and questions:
- **Email**: support@civiceye.com
- **Documentation**: This interactive documentation
- **Status Page**: Check system status and uptime
        """,
        routes=app.routes,
        tags=API_TAGS,
        contact={
            "name": "CivicEye Support Team",
            "email": "support@civiceye.com",
            "url": "https://civiceye.com/support"
        },
        license_info={
            "name": "MIT License",
            "url": "https://opensource.org/licenses/MIT",
        },
        servers=[
            {
                "url": "http://localhost:8000",
                "description": "Development server"
            },
            {
                "url": "https://api.civiceye.com",
                "description": "Production server"
            }
        ]
    )
    
    # Add comprehensive response schemas
    openapi_schema["components"]["schemas"]["StandardErrorResponse"] = {
        "type": "object",
        "properties": {
            "error": {"type": "string", "description": "Error type", "example": "Validation Error"},
            "message": {"type": "string", "description": "Human readable error message", "example": "Request data validation failed"},
            "details": {
                "type": "array",
                "description": "Detailed error information",
                "items": {
                    "type": "object",
                    "properties": {
                        "field": {"type": "string", "description": "Field name that caused the error", "example": "email"},
                        "message": {"type": "string", "description": "Field-specific error message", "example": "Invalid email format"},
                        "code": {"type": "string", "description": "Machine-readable error code", "example": "INVALID_EMAIL"}
                    }
                }
            },
            "correlation_id": {"type": "string", "description": "Unique request identifier for debugging", "example": "abc123-def456-789ghi"},
            "timestamp": {"type": "string", "format": "date-time", "description": "Error timestamp", "example": "2024-01-01T12:00:00Z"},
            "version": {"type": "string", "description": "API version", "example": "1.0.0"}
        },
        "required": ["error", "message", "timestamp"]
    }
    
    openapi_schema["components"]["schemas"]["StandardSuccessResponse"] = {
        "type": "object",
        "properties": {
            "success": {"type": "boolean", "description": "Operation success status", "example": True},
            "message": {"type": "string", "description": "Success message", "example": "Operation completed successfully"},
            "data": {"type": "object", "description": "Response data"},
            "metadata": {"type": "object", "description": "Additional metadata"},
            "correlation_id": {"type": "string", "description": "Unique request identifier", "example": "abc123-def456-789ghi"},
            "timestamp": {"type": "string", "format": "date-time", "description": "Response timestamp", "example": "2024-01-01T12:00:00Z"},
            "version": {"type": "string", "description": "API version", "example": "1.0.0"}
        },
        "required": ["success", "message", "timestamp"]
    }
    
    openapi_schema["components"]["schemas"]["PaginatedResponse"] = {
        "type": "object",
        "properties": {
            "data": {"type": "array", "description": "Array of data items", "items": {"type": "object"}},
            "pagination": {
                "type": "object",
                "description": "Pagination metadata",
                "properties": {
                    "page": {"type": "integer", "description": "Current page number", "example": 1},
                    "per_page": {"type": "integer", "description": "Items per page", "example": 20},
                    "total": {"type": "integer", "description": "Total number of items", "example": 150},
                    "pages": {"type": "integer", "description": "Total number of pages", "example": 8},
                    "has_next": {"type": "boolean", "description": "Whether there is a next page", "example": True},
                    "has_prev": {"type": "boolean", "description": "Whether there is a previous page", "example": False}
                },
                "required": ["page", "per_page", "total", "pages", "has_next", "has_prev"]
            },
            "filters_applied": {"type": "object", "description": "Applied filters"},
            "correlation_id": {"type": "string", "description": "Unique request identifier", "example": "abc123-def456-789ghi"},
            "timestamp": {"type": "string", "format": "date-time", "description": "Response timestamp", "example": "2024-01-01T12:00:00Z"},
            "version": {"type": "string", "description": "API version", "example": "1.0.0"}
        },
        "required": ["data", "pagination", "timestamp"]
    }
    
    openapi_schema["components"]["schemas"]["RateLimitHeaders"] = {
        "type": "object",
        "description": "Rate limiting headers included in responses",
        "properties": {
            "X-RateLimit-Limit": {"type": "string", "description": "Request limit per window", "example": "100"},
            "X-RateLimit-Remaining": {"type": "string", "description": "Remaining requests in current window", "example": "95"},
            "X-RateLimit-Reset": {"type": "string", "description": "Time when rate limit resets (Unix timestamp)", "example": "1704117600"},
            "Retry-After": {"type": "string", "description": "Seconds to wait before retrying (429 responses only)", "example": "60"}
        }
    }
    
    # Add security schemes
    openapi_schema["components"]["securitySchemes"] = {
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": "JWT token obtained from /api/v1/auth/login endpoint. Include in Authorization header as 'Bearer <token>'"
        }
    }
    
    # Add common parameters
    openapi_schema["components"]["parameters"] = {
        "PageParam": {
            "name": "page",
            "in": "query",
            "description": "Page number for pagination (starts from 1)",
            "required": False,
            "schema": {"type": "integer", "minimum": 1, "default": 1},
            "example": 1
        },
        "PerPageParam": {
            "name": "per_page", 
            "in": "query",
            "description": "Number of items per page (1-100)",
            "required": False,
            "schema": {"type": "integer", "minimum": 1, "maximum": 100, "default": 20},
            "example": 20
        },
        "SortByParam": {
            "name": "sort_by",
            "in": "query", 
            "description": "Field to sort by",
            "required": False,
            "schema": {
                "type": "string",
                "enum": ["created_at", "updated_at", "status", "priority", "category"],
                "default": "created_at"
            },
            "example": "created_at"
        },
        "SortOrderParam": {
            "name": "sort_order",
            "in": "query",
            "description": "Sort direction",
            "required": False,
            "schema": {"type": "string", "enum": ["asc", "desc"], "default": "desc"},
            "example": "desc"
        },
        "CategoryParam": {
            "name": "category",
            "in": "query",
            "description": "Filter by complaint category",
            "required": False,
            "schema": {
                "type": "string",
                "enum": ["Roads", "Garbage", "Traffic Signals", "Street Lights", "Water Issues", "Parks", "Noise", "Other"]
            },
            "example": "Roads"
        },
        "StatusParam": {
            "name": "status",
            "in": "query",
            "description": "Filter by complaint status",
            "required": False,
            "schema": {
                "type": "string",
                "enum": ["submitted", "under_review", "in_progress", "resolved", "closed"]
            },
            "example": "submitted"
        },
        "PriorityParam": {
            "name": "priority",
            "in": "query",
            "description": "Filter by priority level",
            "required": False,
            "schema": {
                "type": "string",
                "enum": ["low", "medium", "high", "urgent"]
            },
            "example": "medium"
        },
        "SearchParam": {
            "name": "search",
            "in": "query",
            "description": "Search text in complaint title, description, and address",
            "required": False,
            "schema": {"type": "string", "maxLength": 255},
            "example": "pothole main street"
        },
        "LatitudeParam": {
            "name": "latitude",
            "in": "query",
            "description": "GPS latitude coordinate (-90 to 90 degrees)",
            "required": False,
            "schema": {"type": "number", "minimum": -90, "maximum": 90},
            "example": 40.7128
        },
        "LongitudeParam": {
            "name": "longitude",
            "in": "query",
            "description": "GPS longitude coordinate (-180 to 180 degrees)",
            "required": False,
            "schema": {"type": "number", "minimum": -180, "maximum": 180},
            "example": -74.0060
        },
        "RadiusParam": {
            "name": "radius_km",
            "in": "query",
            "description": "Search radius in kilometers (max 100km, requires lat/lon)",
            "required": False,
            "schema": {"type": "number", "minimum": 0.1, "maximum": 100},
            "example": 5.0
        }
    }
    
    # Add common response codes to all endpoints
    for path in openapi_schema["paths"]:
        for method in openapi_schema["paths"][path]:
            if method in ["get", "post", "put", "delete", "patch"]:
                responses = openapi_schema["paths"][path][method].get("responses", {})
                
                # Add common error responses
                if "400" not in responses:
                    responses["400"] = {
                        "description": "Bad Request - Invalid input data",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/StandardErrorResponse"},
                                "example": {
                                    "error": "Validation Error",
                                    "message": "Invalid input data provided",
                                    "details": [
                                        {
                                            "field": "email",
                                            "message": "Invalid email format",
                                            "code": "INVALID_EMAIL"
                                        }
                                    ],
                                    "correlation_id": "abc123-def456"
                                }
                            }
                        }
                    }
                
                if "401" not in responses:
                    responses["401"] = {
                        "description": "Unauthorized - Authentication required",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/StandardErrorResponse"},
                                "example": {
                                    "error": "Authentication Error",
                                    "message": "Authentication credentials required",
                                    "correlation_id": "abc123-def456"
                                }
                            }
                        }
                    }
                
                if "403" not in responses:
                    responses["403"] = {
                        "description": "Forbidden - Insufficient permissions",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/StandardErrorResponse"},
                                "example": {
                                    "error": "Authorization Error",
                                    "message": "Insufficient permissions to access this resource",
                                    "correlation_id": "abc123-def456"
                                }
                            }
                        }
                    }
                
                if "422" not in responses:
                    responses["422"] = {
                        "description": "Unprocessable Entity - Validation error",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/StandardErrorResponse"},
                                "example": {
                                    "error": "Validation Error",
                                    "message": "Request data validation failed",
                                    "details": [
                                        {
                                            "field": "latitude",
                                            "message": "Latitude must be between -90 and 90",
                                            "code": "INVALID_LATITUDE"
                                        }
                                    ],
                                    "correlation_id": "abc123-def456"
                                }
                            }
                        }
                    }
                
                if "429" not in responses:
                    responses["429"] = {
                        "description": "Too Many Requests - Rate limit exceeded",
                        "headers": {
                            "X-RateLimit-Limit": {"description": "Request limit per window", "schema": {"type": "string"}},
                            "X-RateLimit-Remaining": {"description": "Remaining requests", "schema": {"type": "string"}},
                            "X-RateLimit-Reset": {"description": "Rate limit reset time", "schema": {"type": "string"}},
                            "Retry-After": {"description": "Seconds to wait before retry", "schema": {"type": "string"}}
                        },
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/StandardErrorResponse"},
                                "example": {
                                    "error": "Rate Limit Error",
                                    "message": "Rate limit exceeded",
                                    "details": [
                                        {
                                            "field": "rate_limit",
                                            "message": "Maximum 100 requests per minute exceeded",
                                            "code": "RATE_LIMIT_EXCEEDED"
                                        }
                                    ],
                                    "correlation_id": "abc123-def456",
                                    "timestamp": "2024-01-01T12:00:00Z"
                                }
                            }
                        }
                    }
                
                if "500" not in responses:
                    responses["500"] = {
                        "description": "Internal Server Error",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/StandardErrorResponse"},
                                "example": {
                                    "error": "Internal Server Error",
                                    "message": "An unexpected error occurred",
                                    "correlation_id": "abc123-def456",
                                    "timestamp": "2024-01-01T12:00:00Z"
                                }
                            }
                        }
                    }
                
                # Add common headers to all responses
                for status_code in responses:
                    if "headers" not in responses[status_code]:
                        responses[status_code]["headers"] = {}
                    
                    responses[status_code]["headers"].update({
                        "X-Correlation-ID": {
                            "description": "Unique request identifier for tracing",
                            "schema": {"type": "string"}
                        },
                        "X-API-Version": {
                            "description": "API version used for this request",
                            "schema": {"type": "string"}
                        },
                        "X-Process-Time": {
                            "description": "Request processing time in seconds",
                            "schema": {"type": "string"}
                        }
                    })
                
                openapi_schema["paths"][path][method]["responses"] = responses
    
    app.openapi_schema = openapi_schema
    return app.openapi_schema


app = FastAPI(
    title="CivicEye API",
    version="1.0.0",
    description="Civic Complaint Platform API",
    docs_url="/api/v1/docs",
    redoc_url="/api/v1/redoc",
    openapi_url="/api/v1/openapi.json"
)

# Set custom OpenAPI schema
app.openapi = custom_openapi

# Initialize logging
logging_config = get_logging_config()
setup_logging(**logging_config)
logger = get_logger(__name__)


# Middleware for request correlation IDs and error handling
@app.middleware("http")
async def add_correlation_id_middleware(request: Request, call_next):
    """Add correlation ID to all requests for tracing."""
    correlation_id = str(uuid.uuid4())
    request.state.correlation_id = correlation_id
    
    try:
        response = await call_next(request)
        response.headers["X-Correlation-ID"] = correlation_id
        return response
    except Exception as e:
        # Handle uncaught exceptions with standardized error response
        return JSONResponse(
            status_code=500,
            content={
                "error": "Internal Server Error",
                "message": "An unexpected error occurred",
                "correlation_id": correlation_id,
                "timestamp": datetime.utcnow().isoformat()
            },
            headers={"X-Correlation-ID": correlation_id}
        )


# Configure CORS based on environment
cors_config = CORSConfig()
cors_kwargs = cors_config.get_middleware_kwargs()
app.add_middleware(CORSMiddleware, **cors_kwargs)

# Add logging and monitoring middleware (first for comprehensive tracking)
app.add_middleware(
    LoggingMiddleware,
    log_requests=True,
    log_responses=True,
    log_request_body=os.getenv("LOG_REQUEST_BODIES", "false").lower() == "true",
    log_response_body=os.getenv("LOG_RESPONSE_BODIES", "false").lower() == "true"
)
app.add_middleware(StructuredLoggingMiddleware)

# Add security middleware (order matters - security after logging)
app.add_middleware(SecurityHeadersMiddleware, enable_hsts=(os.getenv("ENVIRONMENT", "development").lower() == "production"))
app.add_middleware(RateLimitMiddleware)
app.add_middleware(InputValidationMiddleware, max_request_size=50 * 1024 * 1024)  # 50MB limit

# Add caching middleware
app.add_middleware(APICacheMiddleware, default_ttl=300)

# Add versioning middleware
app.add_middleware(APIVersioningMiddleware, enable_logging=True)
app.add_middleware(VersionDeprecationMiddleware)


@app.on_event("startup")
def on_startup():
    import time
    
    # Track application start time for uptime calculation
    app.state.start_time = time.time()
    
    logger.info("🚀 Starting CivicEye API v1.0.0...")
    
    # Initialize database
    logger.info("📊 Initializing database...")
    db.init_db()
    logger.info("✓ Database initialized successfully")
    
    # Initialize cache service
    logger.info("🔄 Initializing cache service...")
    if cache_service.is_available():
        logger.info("✓ Cache service initialized successfully")
    else:
        logger.warning("⚠ Cache service unavailable - running without caching")
    
    # Start performance monitoring
    logger.info("📊 Starting performance monitoring...")
    try:
        performance_monitor.start_system_monitoring()
        logger.info("✓ Performance monitoring started successfully")
    except Exception as e:
        logger.error(f"⚠ Warning: Could not start performance monitoring: {e}")
    
    # Seed default categories if none exist
    logger.info("📂 Seeding default categories...")
    from services.category_service import get_category_service
    db_session = db.SessionLocal()
    try:
        category_service = get_category_service(db_session)
        category_service.seed_default_categories()
        logger.info("✓ Default categories seeded successfully")
    except Exception as e:
        logger.warning(f"⚠ Warning: Could not seed default categories: {e}")
    finally:
        db_session.close()
    
    # Start background tasks for notifications
    logger.info("⏰ Starting background task scheduler...")
    try:
        from services.background_tasks import start_background_tasks
        start_background_tasks()
        logger.info("✓ Background task scheduler started successfully")
    except Exception as e:
        logger.warning(f"⚠ Warning: Could not start background tasks: {e}")
    
    logger.info("✅ CivicEye API startup completed successfully")
    logger.info("📖 API Documentation available at: /api/v1/docs")
    logger.info("📋 ReDoc Documentation available at: /api/v1/redoc")
    logger.info("🔍 OpenAPI Specification available at: /api/v1/openapi.json")
    logger.info("🔍 Health Check available at: /health")
    logger.info("📊 Monitoring available at: /api/v1/monitoring/status")


@app.on_event("shutdown")
def on_shutdown():
    """Clean up resources on application shutdown."""
    logger.info("🛑 Shutting down CivicEye API...")
    
    # Stop performance monitoring
    try:
        performance_monitor.stop_system_monitoring()
        logger.info("✓ Performance monitoring stopped")
    except Exception as e:
        logger.warning(f"⚠ Warning: Error stopping performance monitoring: {e}")
    
    # Stop background tasks
    try:
        from services.background_tasks import stop_background_tasks
        stop_background_tasks()
        logger.info("✓ Background task scheduler stopped")
    except Exception as e:
        logger.warning(f"⚠ Warning: Error stopping background tasks: {e}")
    
    logger.info("✅ CivicEye API shutdown completed")


# Include routers with comprehensive documentation
app.include_router(
    auth.router, 
    prefix="/api/v1/auth", 
    tags=["Authentication"],
    responses={
        401: {"description": "Authentication failed"},
        403: {"description": "Insufficient permissions"}
    }
)

app.include_router(
    reports.router, 
    prefix="/api/v1/complaints", 
    tags=["Complaints"],
    responses={
        404: {"description": "Complaint not found"},
        422: {"description": "Invalid complaint data"}
    }
)

app.include_router(
    locations.router, 
    prefix="/api/v1/locations", 
    tags=["Location Services"],
    responses={
        400: {"description": "Invalid location data"},
        503: {"description": "Location service unavailable"}
    }
)

app.include_router(
    categories.router, 
    prefix="/api/v1/categories", 
    tags=["Categories"],
    responses={
        404: {"description": "Category not found"}
    }
)

app.include_router(
    admin.router, 
    prefix="/api/v1/admin", 
    tags=["Administration"],
    responses={
        403: {"description": "Admin access required"}
    }
)

app.include_router(
    files.router, 
    prefix="/api/v1/files", 
    tags=["File Management"],
    responses={
        413: {"description": "File too large"},
        415: {"description": "Unsupported file type"}
    }
)

app.include_router(
    monitoring.router,
    prefix="/api/v1/monitoring",
    tags=["Monitoring"],
    responses={
        503: {"description": "Service unavailable"}
    }
)

app.include_router(
    api_documentation.router,
    prefix="/api/v1/documentation",
    tags=["API Documentation"],
    responses={
        200: {"description": "Documentation retrieved successfully"},
        404: {"description": "Documentation not found"}
    }
)

app.include_router(
    notifications.router,
    prefix="/api/v1/notifications",
    tags=["Notifications"],
    responses={
        404: {"description": "Notification not found"},
        403: {"description": "Access denied"}
    }
)

# Legacy endpoints for backward compatibility (v0)
app.include_router(
    reports.router, 
    prefix="/api/reports", 
    tags=["Legacy API (v0)"],
    deprecated=True,
    responses={
        410: {"description": "Endpoint deprecated, use /api/v1/complaints instead"}
    }
)

# Health check and API info endpoints
@app.get(
    "/health",
    tags=["System"],
    summary="Health Check",
    description="Check the health status of the API and its dependencies",
    responses={
        200: {
            "description": "System is healthy",
            "content": {
                "application/json": {
                    "example": {
                        "status": "healthy",
                        "timestamp": "2024-01-01T12:00:00Z",
                        "version": "1.0.0",
                        "services": {
                            "database": "connected",
                            "cache": "available",
                            "storage": "available"
                        },
                        "uptime": 3600
                    }
                }
            }
        },
        503: {
            "description": "System is unhealthy",
            "content": {
                "application/json": {
                    "example": {
                        "status": "unhealthy",
                        "timestamp": "2024-01-01T12:00:00Z",
                        "version": "1.0.0",
                        "services": {
                            "database": "disconnected",
                            "cache": "unavailable",
                            "storage": "available"
                        },
                        "errors": ["Database connection failed"]
                    }
                }
            }
        }
    }
)
async def health_check():
    """
    Health check endpoint with comprehensive system status.
    
    Returns the current health status of the API and all its dependencies including:
    - Database connectivity
    - Cache service availability  
    - File storage accessibility
    - System uptime and version information
    """
    try:
        from services.health_service import health_service
        health_status = await health_service.check_all()
        
        if health_status["status"] == "healthy":
            return health_status
        else:
            return JSONResponse(
                status_code=503,
                content=health_status
            )
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "message": "Health check system failure",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        )


@app.get(
    "/api/v1/info",
    tags=["System"],
    summary="API Information",
    description="Get comprehensive API information including version, endpoints, and capabilities",
    responses={
        200: {
            "description": "API information",
            "content": {
                "application/json": {
                    "example": {
                        "name": "CivicEye API",
                        "version": "1.0.0",
                        "description": "Civic Complaint Platform API",
                        "documentation": "/api/v1/docs",
                        "openapi_spec": "/api/v1/openapi.json",
                        "supported_versions": ["v1"],
                        "features": [
                            "complaint_management",
                            "user_authentication", 
                            "file_uploads",
                            "location_services",
                            "admin_dashboard"
                        ]
                    }
                }
            }
        }
    }
)
def api_info():
    """
    Get comprehensive API information.
    
    Returns detailed information about the API including:
    - Version and description
    - Available endpoints and documentation links
    - Supported features and capabilities
    - API versioning information
    """
    return {
        "name": "CivicEye API",
        "version": "1.0.0",
        "description": "Civic Complaint Platform API for citizen engagement and complaint management",
        "documentation": "/api/v1/docs",
        "redoc_documentation": "/api/v1/redoc", 
        "openapi_spec": "/api/v1/openapi.json",
        "supported_versions": ["v1"],
        "current_version": "v1",
        "legacy_versions": ["v0"],
        "features": [
            "complaint_management",
            "user_authentication",
            "file_uploads", 
            "location_services",
            "admin_dashboard",
            "real_time_notifications",
            "search_and_filtering",
            "analytics_and_reporting"
        ],
        "endpoints": {
            "complaints": "/api/v1/complaints",
            "authentication": "/api/v1/auth",
            "locations": "/api/v1/locations", 
            "categories": "/api/v1/categories",
            "files": "/api/v1/files",
            "admin": "/api/v1/admin"
        },
        "rate_limits": {
            "default": "100 requests per minute",
            "authenticated": "1000 requests per minute",
            "file_upload": "10 uploads per minute"
        }
    }

# serve uploads folder
import os
uploads_dir = os.path.join(os.path.dirname(__file__), "uploads")
if not os.path.exists(uploads_dir):
    os.makedirs(uploads_dir, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=uploads_dir), name="uploads")