"""
API Documentation Configuration

This module contains comprehensive OpenAPI documentation configuration
including detailed endpoint descriptions, examples, and response schemas.
"""

from typing import Dict, Any


# API Tags with descriptions
API_TAGS = [
    {
        "name": "Authentication",
        "description": """
        User authentication and authorization endpoints.
        
        Handles user registration, login, token refresh, and profile management.
        Uses JWT tokens for secure API access with role-based permissions.
        """,
    },
    {
        "name": "Complaints",
        "description": """
        Core complaint management functionality.
        
        Submit, retrieve, update, and manage civic complaints with support for:
        - Multi-file uploads (images and videos)
        - GPS location capture and manual address entry
        - Status tracking and priority management
        - Advanced filtering and search capabilities
        """,
    },
    {
        "name": "Location Services", 
        "description": """
        Geographic and location-based services.
        
        Provides geocoding, reverse geocoding, and location validation services
        for accurate complaint positioning and address resolution.
        """,
    },
    {
        "name": "Categories",
        "description": """
        Complaint categorization management.
        
        Manage complaint categories for better organization and filtering.
        Includes predefined categories like Roads, Garbage, Traffic Signals, etc.
        """,
    },
    {
        "name": "File Management",
        "description": """
        File upload and management services.
        
        Handle image and video uploads with validation, processing, and storage.
        Supports multiple file formats with size limits and security scanning.
        """,
    },
    {
        "name": "Administration",
        "description": """
        Administrative functions and system management.
        
        Admin-only endpoints for user management, complaint oversight,
        system analytics, and configuration management.
        """,
    },
    {
        "name": "System",
        "description": """
        System health and information endpoints.
        
        Monitor API health, get system information, and check service status.
        Used for monitoring, debugging, and system maintenance.
        """,
    },
    {
        "name": "Legacy API (v0)",
        "description": """
        Deprecated legacy endpoints for backward compatibility.
        
        **⚠️ DEPRECATED**: These endpoints are maintained for backward compatibility
        but will be removed in future versions. Use v1 endpoints instead.
        """,
    },
]


# Common response examples
RESPONSE_EXAMPLES = {
    "complaint_created": {
        "summary": "Complaint created successfully",
        "value": {
            "id": "550e8400-e29b-41d4-a716-446655440000",
            "user_id": "123e4567-e89b-12d3-a456-426614174000",
            "category": "Roads",
            "title": "Pothole on Main Street",
            "description": "Large pothole causing damage to vehicles near intersection",
            "status": "submitted",
            "priority": "medium",
            "latitude": 40.7128,
            "longitude": -74.0060,
            "address": "123 Main Street, New York, NY 10001",
            "landmark": "Near Central Park entrance",
            "created_at": "2024-01-01T12:00:00Z",
            "updated_at": "2024-01-01T12:00:00Z",
            "resolved_at": None,
            "files": [
                {
                    "id": "file123",
                    "complaint_id": "550e8400-e29b-41d4-a716-446655440000",
                    "filename": "pothole_image.jpg",
                    "original_filename": "IMG_001.jpg",
                    "file_type": "image/jpeg",
                    "file_size": 1024000,
                    "storage_url": "/uploads/pothole_image.jpg",
                    "thumbnail_url": "/uploads/thumbnails/pothole_image_thumb.jpg",
                    "created_at": "2024-01-01T12:00:00Z"
                }
            ]
        }
    },
    
    "complaints_list": {
        "summary": "List of complaints with pagination",
        "value": {
            "complaints": [
                {
                    "id": "550e8400-e29b-41d4-a716-446655440000",
                    "category": "Roads",
                    "title": "Pothole on Main Street",
                    "status": "submitted",
                    "priority": "medium",
                    "created_at": "2024-01-01T12:00:00Z",
                    "latitude": 40.7128,
                    "longitude": -74.0060,
                    "files": []
                },
                {
                    "id": "660f9511-f3ac-52e5-b827-557766551111",
                    "category": "Garbage",
                    "title": "Overflowing trash bin",
                    "status": "under_review",
                    "priority": "low",
                    "created_at": "2024-01-01T10:30:00Z",
                    "latitude": 40.7589,
                    "longitude": -73.9851,
                    "files": []
                }
            ],
            "pagination": {
                "page": 1,
                "per_page": 20,
                "total": 150,
                "pages": 8,
                "has_next": True,
                "has_prev": False
            },
            "filters_applied": {
                "category": None,
                "status": None,
                "priority": None,
                "search": None,
                "sort_by": "created_at",
                "sort_order": "desc"
            }
        }
    },
    
    "user_login_success": {
        "summary": "Successful login response",
        "value": {
            "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjNlNDU2Ny1lODliLTEyZDMtYTQ1Ni00MjY2MTQxNzQwMDAiLCJlbWFpbCI6ImpvaG4uZG9lQGV4YW1wbGUuY29tIiwicm9sZSI6ImNpdGl6ZW4iLCJleHAiOjE3MDQxMTc2MDB9.signature",
            "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjNlNDU2Ny1lODliLTEyZDMtYTQ1Ni00MjY2MTQxNzQwMDAiLCJlbWFpbCI6ImpvaG4uZG9lQGV4YW1wbGUuY29tIiwiZXhwIjoxNzA0NzIyNDAwfQ.signature",
            "token_type": "bearer",
            "expires_in": 3600
        }
    },
    
    "validation_error": {
        "summary": "Validation error response",
        "value": {
            "error": "Validation Error",
            "message": "Request data validation failed",
            "details": [
                {
                    "field": "email",
                    "message": "Invalid email format",
                    "code": "INVALID_EMAIL"
                },
                {
                    "field": "latitude",
                    "message": "Latitude must be between -90 and 90",
                    "code": "INVALID_LATITUDE"
                }
            ],
            "correlation_id": "abc123-def456-789ghi",
            "timestamp": "2024-01-01T12:00:00Z"
        }
    },
    
    "authentication_error": {
        "summary": "Authentication error response",
        "value": {
            "error": "Authentication Error",
            "message": "Invalid or expired token",
            "correlation_id": "abc123-def456-789ghi",
            "timestamp": "2024-01-01T12:00:00Z"
        }
    },
    
    "not_found_error": {
        "summary": "Resource not found error",
        "value": {
            "error": "Not Found",
            "message": "Complaint not found",
            "details": [
                {
                    "field": "id",
                    "message": "Complaint with ID '123' does not exist",
                    "code": "COMPLAINT_NOT_FOUND"
                }
            ],
            "correlation_id": "abc123-def456-789ghi",
            "timestamp": "2024-01-01T12:00:00Z"
        }
    },
    
    "file_upload_error": {
        "summary": "File upload error response",
        "value": {
            "error": "File Upload Error",
            "message": "File validation failed",
            "details": [
                {
                    "field": "files",
                    "message": "File 'document.pdf' has unsupported type 'application/pdf'. Allowed types: image/jpeg, image/png, video/mp4, video/quicktime",
                    "code": "INVALID_FILE_TYPE"
                },
                {
                    "field": "files",
                    "message": "File 'large_video.mp4' exceeds maximum size of 10MB",
                    "code": "FILE_TOO_LARGE"
                }
            ],
            "correlation_id": "abc123-def456-789ghi",
            "timestamp": "2024-01-01T12:00:00Z"
        }
    },
    
    "health_check_healthy": {
        "summary": "System healthy response",
        "value": {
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
    },
    
    "health_check_unhealthy": {
        "summary": "System unhealthy response",
        "value": {
            "status": "unhealthy",
            "timestamp": "2024-01-01T12:00:00Z",
            "version": "1.0.0",
            "services": {
                "database": "disconnected",
                "cache": "unavailable",
                "storage": "available"
            },
            "errors": [
                "Database connection failed",
                "Cache service unavailable"
            ],
            "uptime": 3600
        }
    }
}


# Common parameter descriptions
PARAMETER_DESCRIPTIONS = {
    "page": "Page number for pagination (starts from 1)",
    "per_page": "Number of items per page (1-100, default: 20)",
    "sort_by": "Field to sort by (created_at, updated_at, status, priority, category)",
    "sort_order": "Sort direction (asc for ascending, desc for descending)",
    "category": "Filter by complaint category (e.g., 'Roads', 'Garbage', 'Traffic Signals')",
    "status": "Filter by complaint status (submitted, under_review, in_progress, resolved, closed)",
    "priority": "Filter by priority level (low, medium, high, urgent)",
    "search": "Search text in complaint title, description, and address",
    "latitude": "GPS latitude coordinate (-90 to 90 degrees)",
    "longitude": "GPS longitude coordinate (-180 to 180 degrees)",
    "radius_km": "Search radius in kilometers (max 100km, requires lat/lon)",
    "date_from": "Filter complaints from this date (ISO format: YYYY-MM-DDTHH:MM:SS)",
    "date_to": "Filter complaints until this date (ISO format: YYYY-MM-DDTHH:MM:SS)",
    "user_id": "Filter by user ID who submitted the complaint"
}


# Security requirements for different endpoint types
SECURITY_REQUIREMENTS = {
    "public": [],  # No authentication required
    "authenticated": [{"BearerAuth": []}],  # JWT token required
    "admin": [{"BearerAuth": ["admin"]}],  # Admin role required
}


def get_endpoint_documentation(
    summary: str,
    description: str,
    tags: list,
    security: str = "public",
    examples: Dict[str, Any] = None
) -> Dict[str, Any]:
    """
    Generate comprehensive endpoint documentation.
    
    Args:
        summary: Brief endpoint summary
        description: Detailed endpoint description
        tags: List of tags for grouping
        security: Security requirement level (public, authenticated, admin)
        examples: Dictionary of response examples
    
    Returns:
        Dictionary with OpenAPI documentation configuration
    """
    doc = {
        "summary": summary,
        "description": description,
        "tags": tags,
        "security": SECURITY_REQUIREMENTS.get(security, [])
    }
    
    if examples:
        doc["responses"] = {}
        for status_code, example in examples.items():
            doc["responses"][status_code] = {
                "description": example.get("description", "Response"),
                "content": {
                    "application/json": {
                        "examples": {
                            "example": example
                        }
                    }
                }
            }
    
    return doc


# Rate limiting information for documentation
RATE_LIMITS = {
    "default": {
        "requests": 100,
        "window": "1 minute",
        "description": "Default rate limit for unauthenticated requests"
    },
    "authenticated": {
        "requests": 1000,
        "window": "1 minute", 
        "description": "Rate limit for authenticated users"
    },
    "file_upload": {
        "requests": 10,
        "window": "1 minute",
        "description": "Rate limit for file upload endpoints"
    },
    "admin": {
        "requests": 5000,
        "window": "1 minute",
        "description": "Rate limit for admin users"
    }
}


# API versioning information
VERSIONING_INFO = {
    "current_version": "1.0.0",
    "supported_versions": ["1.0.0"],
    "deprecated_versions": ["0.1.0"],
    "version_strategy": "URL path versioning (/api/v1/)",
    "deprecation_policy": "Deprecated versions supported for 6 months after replacement",
    "migration_guide": "/api/v1/docs#migration-guide",
    "version_history": {
        "1.0.0": {
            "release_date": "2024-01-01",
            "status": "current",
            "changes": [
                "Enhanced complaint management with multi-file uploads",
                "Improved user authentication with JWT tokens",
                "Added comprehensive location services",
                "Implemented admin dashboard functionality",
                "Added real-time status tracking"
            ],
            "breaking_changes": [
                "Changed complaint creation endpoint from /api/reports to /api/v1/complaints",
                "Updated response format to include standardized error handling",
                "Modified file upload structure to support multiple files"
            ]
        },
        "0.1.0": {
            "release_date": "2023-06-01",
            "status": "deprecated",
            "deprecation_date": "2024-01-01",
            "end_of_life": "2024-07-01",
            "changes": [
                "Initial API implementation",
                "Basic complaint submission with single image",
                "Simple location capture"
            ]
        }
    }
}


# Enhanced error code documentation with HTTP status mappings
ERROR_CODE_DOCUMENTATION = {
    # 400 Bad Request
    "VALIDATION_ERROR": {
        "http_status": 400,
        "description": "Request data validation failed",
        "example": {
            "error": "Validation Error",
            "message": "Request data validation failed",
            "details": [
                {
                    "field": "email",
                    "message": "Invalid email format",
                    "code": "INVALID_EMAIL"
                }
            ]
        }
    },
    "INVALID_COORDINATES": {
        "http_status": 400,
        "description": "Invalid GPS coordinates provided",
        "example": {
            "error": "Validation Error",
            "message": "Invalid GPS coordinates",
            "details": [
                {
                    "field": "latitude",
                    "message": "Latitude must be between -90 and 90",
                    "code": "INVALID_COORDINATES"
                }
            ]
        }
    },
    
    # 401 Unauthorized
    "AUTH_REQUIRED": {
        "http_status": 401,
        "description": "Authentication required to access this resource",
        "example": {
            "error": "Authentication Error",
            "message": "Authentication credentials required",
            "correlation_id": "abc123-def456"
        }
    },
    "INVALID_TOKEN": {
        "http_status": 401,
        "description": "Invalid or expired authentication token",
        "example": {
            "error": "Authentication Error",
            "message": "Invalid or expired token",
            "correlation_id": "abc123-def456"
        }
    },
    
    # 403 Forbidden
    "INSUFFICIENT_PERMISSIONS": {
        "http_status": 403,
        "description": "User lacks required permissions for this action",
        "example": {
            "error": "Authorization Error",
            "message": "Insufficient permissions to access this resource",
            "correlation_id": "abc123-def456"
        }
    },
    
    # 404 Not Found
    "COMPLAINT_NOT_FOUND": {
        "http_status": 404,
        "description": "Requested complaint does not exist",
        "example": {
            "error": "Not Found",
            "message": "Complaint not found",
            "details": [
                {
                    "field": "id",
                    "message": "Complaint with ID '123' does not exist",
                    "code": "COMPLAINT_NOT_FOUND"
                }
            ]
        }
    },
    
    # 413 Payload Too Large
    "FILE_TOO_LARGE": {
        "http_status": 413,
        "description": "Uploaded file exceeds maximum size limit",
        "example": {
            "error": "File Upload Error",
            "message": "File exceeds maximum size limit",
            "details": [
                {
                    "field": "files",
                    "message": "File 'large_video.mp4' exceeds maximum size of 10MB",
                    "code": "FILE_TOO_LARGE"
                }
            ]
        }
    },
    
    # 415 Unsupported Media Type
    "INVALID_FILE_TYPE": {
        "http_status": 415,
        "description": "Uploaded file type is not supported",
        "example": {
            "error": "File Upload Error",
            "message": "Unsupported file type",
            "details": [
                {
                    "field": "files",
                    "message": "File 'document.pdf' has unsupported type. Allowed: image/jpeg, image/png, video/mp4",
                    "code": "INVALID_FILE_TYPE"
                }
            ]
        }
    },
    
    # 422 Unprocessable Entity
    "INCOMPLETE_COORDINATES": {
        "http_status": 422,
        "description": "Both latitude and longitude must be provided together",
        "example": {
            "error": "Validation Error",
            "message": "Incomplete location data",
            "details": [
                {
                    "field": "coordinates",
                    "message": "Both latitude and longitude must be provided together",
                    "code": "INCOMPLETE_COORDINATES"
                }
            ]
        }
    },
    
    # 429 Too Many Requests
    "RATE_LIMIT_EXCEEDED": {
        "http_status": 429,
        "description": "API rate limit exceeded",
        "example": {
            "error": "Rate Limit Error",
            "message": "Rate limit exceeded",
            "details": [
                {
                    "field": "rate_limit",
                    "message": "Maximum 100 requests per minute exceeded",
                    "code": "RATE_LIMIT_EXCEEDED"
                }
            ]
        }
    },
    
    # 500 Internal Server Error
    "INTERNAL_SERVER_ERROR": {
        "http_status": 500,
        "description": "An unexpected server error occurred",
        "example": {
            "error": "Internal Server Error",
            "message": "An unexpected error occurred",
            "correlation_id": "abc123-def456"
        }
    }
}