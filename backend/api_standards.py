"""
API Standards and Response Utilities

This module provides standardized response formats, error handling,
and API versioning utilities for the CivicEye API.
"""

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, List, Any, Dict
from datetime import datetime
import uuid


class APIError(BaseModel):
    """Standardized API error model."""
    error: str
    message: str
    details: Optional[List[Dict[str, Any]]] = None
    correlation_id: Optional[str] = None
    timestamp: Optional[str] = None


class APISuccess(BaseModel):
    """Standardized API success response model."""
    success: bool = True
    message: str
    data: Optional[Dict[str, Any]] = None
    correlation_id: Optional[str] = None
    timestamp: Optional[str] = None


class PaginatedResponse(BaseModel):
    """Standardized paginated response model."""
    data: List[Any]
    pagination: Dict[str, Any]
    filters_applied: Optional[Dict[str, Any]] = None
    correlation_id: Optional[str] = None
    timestamp: Optional[str] = None


def get_correlation_id(request: Request) -> str:
    """Get correlation ID from request state."""
    return getattr(request.state, 'correlation_id', str(uuid.uuid4()))


def create_error_response(
    error_type: str,
    message: str,
    status_code: int = 400,
    details: Optional[List[Dict[str, Any]]] = None,
    correlation_id: Optional[str] = None
) -> JSONResponse:
    """
    Create a standardized error response.
    
    Args:
        error_type: Type of error (e.g., "Validation Error")
        message: Human-readable error message
        status_code: HTTP status code
        details: List of detailed error information
        correlation_id: Request correlation ID for tracing
    
    Returns:
        JSONResponse with standardized error format
    """
    error_data = APIError(
        error=error_type,
        message=message,
        details=details,
        correlation_id=correlation_id,
        timestamp=datetime.utcnow().isoformat() + "Z"
    )
    
    return JSONResponse(
        status_code=status_code,
        content=error_data.dict(exclude_none=True),
        headers={"X-Correlation-ID": correlation_id} if correlation_id else {}
    )


def create_success_response(
    message: str,
    data: Optional[Dict[str, Any]] = None,
    status_code: int = 200,
    correlation_id: Optional[str] = None
) -> JSONResponse:
    """
    Create a standardized success response.
    
    Args:
        message: Success message
        data: Optional response data
        status_code: HTTP status code
        correlation_id: Request correlation ID for tracing
    
    Returns:
        JSONResponse with standardized success format
    """
    success_data = APISuccess(
        message=message,
        data=data,
        correlation_id=correlation_id,
        timestamp=datetime.utcnow().isoformat() + "Z"
    )
    
    return JSONResponse(
        status_code=status_code,
        content=success_data.dict(exclude_none=True),
        headers={"X-Correlation-ID": correlation_id} if correlation_id else {}
    )


def create_paginated_response(
    data: List[Any],
    pagination: Dict[str, Any],
    filters_applied: Optional[Dict[str, Any]] = None,
    correlation_id: Optional[str] = None
) -> JSONResponse:
    """
    Create a standardized paginated response.
    
    Args:
        data: List of data items
        pagination: Pagination metadata
        filters_applied: Applied filters information
        correlation_id: Request correlation ID for tracing
    
    Returns:
        JSONResponse with standardized paginated format
    """
    response_data = PaginatedResponse(
        data=data,
        pagination=pagination,
        filters_applied=filters_applied,
        correlation_id=correlation_id,
        timestamp=datetime.utcnow().isoformat() + "Z"
    )
    
    return JSONResponse(
        status_code=200,
        content=response_data.dict(exclude_none=True),
        headers={"X-Correlation-ID": correlation_id} if correlation_id else {}
    )


class APIVersioning:
    """API versioning utilities with comprehensive version management."""
    
    CURRENT_VERSION = "1.0.0"
    SUPPORTED_VERSIONS = ["1.0.0"]
    DEPRECATED_VERSIONS = ["0.1.0"]
    
    # Version mapping for different URL patterns
    VERSION_MAPPING = {
        "/api/v1/": "1.0.0",
        "/api/reports": "0.1.0",  # Legacy endpoint
    }
    
    # Version compatibility matrix
    COMPATIBILITY_MATRIX = {
        "1.0.0": {
            "compatible_with": [],
            "breaking_changes_from": ["0.1.0"],
            "migration_required": True
        },
        "0.1.0": {
            "compatible_with": [],
            "breaking_changes_from": [],
            "migration_required": False
        }
    }
    
    @staticmethod
    def get_version_from_path(path: str) -> Optional[str]:
        """Extract API version from request path."""
        for pattern, version in APIVersioning.VERSION_MAPPING.items():
            if pattern in path:
                return version
        return None
    
    @staticmethod
    def get_version_from_header(headers: dict) -> Optional[str]:
        """Extract API version from Accept header."""
        accept_header = headers.get("accept", "")
        if "application/vnd.civiceye.v1+json" in accept_header:
            return "1.0.0"
        elif "application/vnd.civiceye.v0+json" in accept_header:
            return "0.1.0"
        return None
    
    @staticmethod
    def is_version_supported(version: str) -> bool:
        """Check if API version is supported."""
        return version in APIVersioning.SUPPORTED_VERSIONS + APIVersioning.DEPRECATED_VERSIONS
    
    @staticmethod
    def is_version_deprecated(version: str) -> bool:
        """Check if API version is deprecated."""
        return version in APIVersioning.DEPRECATED_VERSIONS
    
    @staticmethod
    def get_version_info(version: str) -> Dict[str, Any]:
        """Get detailed version information."""
        if version not in APIVersioning.SUPPORTED_VERSIONS + APIVersioning.DEPRECATED_VERSIONS:
            return {"error": "Version not found"}
        
        is_current = version == APIVersioning.CURRENT_VERSION
        is_deprecated = version in APIVersioning.DEPRECATED_VERSIONS
        is_supported = version in APIVersioning.SUPPORTED_VERSIONS
        
        info = {
            "version": version,
            "status": "current" if is_current else ("deprecated" if is_deprecated else "supported"),
            "is_current": is_current,
            "is_deprecated": is_deprecated,
            "is_supported": is_supported,
            "compatibility": APIVersioning.COMPATIBILITY_MATRIX.get(version, {})
        }
        
        if is_deprecated:
            info["deprecation_notice"] = f"Version {version} is deprecated. Please migrate to version {APIVersioning.CURRENT_VERSION}"
            info["migration_guide"] = f"/api/v1/docs#migration-from-{version.replace('.', '-')}"
        
        return info
    
    @staticmethod
    def create_version_headers(version: str) -> Dict[str, str]:
        """Create version-related response headers."""
        headers = {
            "X-API-Version": version,
            "X-API-Current-Version": APIVersioning.CURRENT_VERSION
        }
        
        if APIVersioning.is_version_deprecated(version):
            headers["X-API-Deprecated"] = "true"
            headers["X-API-Deprecation-Date"] = "2024-01-01"
            headers["X-API-Sunset-Date"] = "2024-07-01"
            headers["Warning"] = f'299 - "API version {version} is deprecated. Please upgrade to {APIVersioning.CURRENT_VERSION}"'
        
        return headers


# Common HTTP status codes with descriptions
HTTP_STATUS_CODES = {
    200: "OK - Request successful",
    201: "Created - Resource created successfully", 
    204: "No Content - Request successful, no content returned",
    400: "Bad Request - Invalid request data",
    401: "Unauthorized - Authentication required",
    403: "Forbidden - Insufficient permissions",
    404: "Not Found - Resource not found",
    409: "Conflict - Resource already exists",
    413: "Payload Too Large - Request entity too large",
    415: "Unsupported Media Type - Invalid file type",
    422: "Unprocessable Entity - Validation error",
    429: "Too Many Requests - Rate limit exceeded",
    500: "Internal Server Error - Server error occurred",
    502: "Bad Gateway - Upstream server error",
    503: "Service Unavailable - Service temporarily unavailable"
}


# Common error codes for consistent error handling
ERROR_CODES = {
    # Validation errors
    "VALIDATION_ERROR": "Request data validation failed",
    "INVALID_EMAIL": "Invalid email format",
    "INVALID_PHONE": "Invalid phone number format",
    "INVALID_COORDINATES": "Invalid GPS coordinates",
    "INCOMPLETE_COORDINATES": "Both latitude and longitude required",
    "INVALID_DATE_FORMAT": "Invalid date format, use ISO format",
    "INVALID_PRIORITY": "Invalid priority level",
    "INVALID_STATUS": "Invalid status value",
    "INVALID_CATEGORY": "Invalid complaint category",
    
    # Authentication errors
    "AUTH_REQUIRED": "Authentication required",
    "INVALID_TOKEN": "Invalid or expired token",
    "INSUFFICIENT_PERMISSIONS": "Insufficient permissions",
    "USER_NOT_FOUND": "User not found",
    "INVALID_CREDENTIALS": "Invalid email or password",
    "EMAIL_ALREADY_EXISTS": "Email already registered",
    
    # File upload errors
    "FILE_TOO_LARGE": "File exceeds maximum size limit",
    "INVALID_FILE_TYPE": "Unsupported file type",
    "TOO_MANY_FILES": "Too many files uploaded",
    "FILE_UPLOAD_FAILED": "File upload failed",
    "FILE_NOT_FOUND": "File not found",
    
    # Resource errors
    "COMPLAINT_NOT_FOUND": "Complaint not found",
    "CATEGORY_NOT_FOUND": "Category not found",
    "USER_NOT_FOUND": "User not found",
    "RESOURCE_ALREADY_EXISTS": "Resource already exists",
    
    # Location service errors
    "LOCATION_SERVICE_ERROR": "Location service unavailable",
    "GEOCODING_FAILED": "Address geocoding failed",
    "INVALID_ADDRESS": "Invalid address format",
    "LOCATION_OUT_OF_BOUNDS": "Location outside service area",
    
    # System errors
    "DATABASE_ERROR": "Database operation failed",
    "CACHE_ERROR": "Cache service error",
    "EXTERNAL_SERVICE_ERROR": "External service unavailable",
    "RATE_LIMIT_EXCEEDED": "Rate limit exceeded",
    "MAINTENANCE_MODE": "System under maintenance"
}


def get_error_message(error_code: str) -> str:
    """Get human-readable error message for error code."""
    return ERROR_CODES.get(error_code, "An error occurred")


# Response examples for OpenAPI documentation
RESPONSE_EXAMPLES = {
    "success_response": {
        "success": True,
        "message": "Operation completed successfully",
        "data": {"id": "123", "status": "created"},
        "correlation_id": "abc123-def456",
        "timestamp": "2024-01-01T12:00:00Z"
    },
    
    "error_response": {
        "error": "Validation Error",
        "message": "Request data validation failed",
        "details": [
            {
                "field": "email",
                "message": "Invalid email format",
                "code": "INVALID_EMAIL"
            }
        ],
        "correlation_id": "abc123-def456",
        "timestamp": "2024-01-01T12:00:00Z"
    },
    
    "paginated_response": {
        "data": [
            {"id": "1", "title": "Sample Item 1"},
            {"id": "2", "title": "Sample Item 2"}
        ],
        "pagination": {
            "page": 1,
            "per_page": 20,
            "total": 100,
            "pages": 5,
            "has_next": True,
            "has_prev": False
        },
        "filters_applied": {
            "category": "roads",
            "status": "submitted"
        },
        "correlation_id": "abc123-def456",
        "timestamp": "2024-01-01T12:00:00Z"
    }
}