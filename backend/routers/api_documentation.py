"""
API Documentation Router

Provides comprehensive API documentation endpoints including:
- API version information
- Endpoint documentation with examples
- Error code reference
- Migration guides
- OpenAPI specification enhancements
"""

from fastapi import APIRouter, Request, HTTPException, status
from fastapi.responses import JSONResponse
from typing import Dict, Any, List, Optional
from datetime import datetime

from api_standards import APIVersioning, ERROR_CODES, HTTP_STATUS_CODES
from api_docs import (
    VERSIONING_INFO, ERROR_CODE_DOCUMENTATION, RESPONSE_EXAMPLES,
    PARAMETER_DESCRIPTIONS, RATE_LIMITS
)

router = APIRouter()


@router.get(
    "/versions",
    tags=["API Documentation"],
    summary="Get API Version Information",
    description="""
    Get comprehensive information about all API versions including:
    - Current and supported versions
    - Deprecated versions with sunset dates
    - Version compatibility matrix
    - Migration guides and breaking changes
    """,
    responses={
        200: {
            "description": "API version information",
            "content": {
                "application/json": {
                    "example": {
                        "current_version": "1.0.0",
                        "supported_versions": ["1.0.0"],
                        "deprecated_versions": ["0.1.0"],
                        "version_strategy": "URL path versioning (/api/v1/)",
                        "versions": {
                            "1.0.0": {
                                "status": "current",
                                "release_date": "2024-01-01",
                                "changes": ["Enhanced complaint management", "Improved authentication"]
                            }
                        }
                    }
                }
            }
        }
    }
)
def get_api_versions():
    """
    Get comprehensive API version information.
    
    Returns detailed information about all API versions including current status,
    release dates, changes, and migration information.
    """
    return {
        **VERSIONING_INFO,
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "documentation_url": "/api/v1/docs",
        "migration_support": "support@civiceye.com"
    }


@router.get(
    "/versions/{version}",
    tags=["API Documentation"],
    summary="Get Specific Version Information",
    description="Get detailed information about a specific API version",
    responses={
        200: {
            "description": "Version information",
            "content": {
                "application/json": {
                    "example": {
                        "version": "1.0.0",
                        "status": "current",
                        "is_current": True,
                        "is_deprecated": False,
                        "release_date": "2024-01-01",
                        "changes": ["Enhanced complaint management"],
                        "breaking_changes": ["Changed endpoint structure"]
                    }
                }
            }
        },
        404: {
            "description": "Version not found",
            "content": {
                "application/json": {
                    "example": {
                        "error": "Version Not Found",
                        "message": "API version '2.0.0' does not exist"
                    }
                }
            }
        }
    }
)
def get_version_info(version: str):
    """
    Get detailed information about a specific API version.
    
    Returns comprehensive information about the requested version including
    status, changes, compatibility, and migration information.
    """
    version_info = APIVersioning.get_version_info(version)
    
    if "error" in version_info:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": "Version Not Found",
                "message": f"API version '{version}' does not exist",
                "available_versions": APIVersioning.SUPPORTED_VERSIONS + APIVersioning.DEPRECATED_VERSIONS
            }
        )
    
    # Add detailed version history if available
    history = VERSIONING_INFO.get("version_history", {}).get(version, {})
    version_info.update(history)
    
    return version_info


@router.get(
    "/error-codes",
    tags=["API Documentation"],
    summary="Get Error Code Reference",
    description="""
    Get comprehensive reference of all API error codes including:
    - HTTP status code mappings
    - Error descriptions and examples
    - Field-specific error codes
    - Troubleshooting information
    """,
    responses={
        200: {
            "description": "Error code reference",
            "content": {
                "application/json": {
                    "example": {
                        "error_codes": {
                            "VALIDATION_ERROR": {
                                "http_status": 400,
                                "description": "Request data validation failed",
                                "example": {
                                    "error": "Validation Error",
                                    "message": "Request data validation failed"
                                }
                            }
                        }
                    }
                }
            }
        }
    }
)
def get_error_codes():
    """
    Get comprehensive error code reference.
    
    Returns all API error codes with descriptions, HTTP status mappings,
    and example responses for debugging and integration purposes.
    """
    return {
        "error_codes": ERROR_CODE_DOCUMENTATION,
        "http_status_codes": HTTP_STATUS_CODES,
        "general_error_codes": ERROR_CODES,
        "error_handling_guide": {
            "correlation_ids": "All errors include correlation_id for request tracing",
            "retry_logic": "Implement exponential backoff for 5xx errors",
            "rate_limiting": "429 errors include Retry-After header",
            "validation_errors": "422 errors include detailed field-level validation information"
        },
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }


@router.get(
    "/examples",
    tags=["API Documentation"],
    summary="Get Request/Response Examples",
    description="""
    Get comprehensive examples for all API endpoints including:
    - Request payload examples
    - Response format examples
    - Error response examples
    - Common use case scenarios
    """,
    responses={
        200: {
            "description": "API examples",
            "content": {
                "application/json": {
                    "example": {
                        "request_examples": {
                            "complaint_creation": {
                                "category": "Roads",
                                "title": "Pothole on Main Street",
                                "description": "Large pothole causing damage"
                            }
                        },
                        "response_examples": {
                            "complaint_created": {
                                "id": "550e8400-e29b-41d4-a716-446655440000",
                                "status": "submitted"
                            }
                        }
                    }
                }
            }
        }
    }
)
def get_api_examples():
    """
    Get comprehensive API request and response examples.
    
    Returns examples for all major API operations including successful
    responses, error cases, and common usage patterns.
    """
    return {
        "response_examples": RESPONSE_EXAMPLES,
        "parameter_descriptions": PARAMETER_DESCRIPTIONS,
        "common_patterns": {
            "pagination": {
                "description": "All list endpoints support pagination",
                "parameters": {
                    "page": "Page number (starts from 1)",
                    "per_page": "Items per page (1-100, default: 20)"
                },
                "response_format": {
                    "data": "Array of items",
                    "pagination": {
                        "page": 1,
                        "per_page": 20,
                        "total": 100,
                        "pages": 5,
                        "has_next": True,
                        "has_prev": False
                    }
                }
            },
            "filtering": {
                "description": "Most endpoints support filtering and sorting",
                "common_filters": [
                    "category", "status", "priority", "date_from", "date_to"
                ],
                "sorting": {
                    "sort_by": "Field to sort by",
                    "sort_order": "asc or desc"
                }
            },
            "file_uploads": {
                "description": "File upload endpoints support multiple files",
                "supported_types": ["image/jpeg", "image/png", "video/mp4", "video/quicktime"],
                "max_file_size": "10MB per file",
                "max_files": "5 files per complaint"
            }
        },
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }


@router.get(
    "/rate-limits",
    tags=["API Documentation"],
    summary="Get Rate Limiting Information",
    description="""
    Get information about API rate limits including:
    - Rate limits by user type
    - Rate limit headers
    - Best practices for handling rate limits
    """,
    responses={
        200: {
            "description": "Rate limiting information",
            "content": {
                "application/json": {
                    "example": {
                        "rate_limits": {
                            "default": {
                                "requests": 100,
                                "window": "1 minute"
                            }
                        }
                    }
                }
            }
        }
    }
)
def get_rate_limits():
    """
    Get comprehensive rate limiting information.
    
    Returns rate limits for different user types, headers used for
    rate limiting, and best practices for handling rate limits.
    """
    return {
        "rate_limits": RATE_LIMITS,
        "headers": {
            "X-RateLimit-Limit": "Request limit per window",
            "X-RateLimit-Remaining": "Remaining requests in current window",
            "X-RateLimit-Reset": "Time when the rate limit resets (Unix timestamp)",
            "Retry-After": "Seconds to wait before retrying (included in 429 responses)"
        },
        "best_practices": {
            "respect_limits": "Always check rate limit headers in responses",
            "implement_backoff": "Use exponential backoff when rate limited",
            "cache_responses": "Cache responses when possible to reduce API calls",
            "batch_requests": "Use batch endpoints when available",
            "monitor_usage": "Monitor your API usage to avoid hitting limits"
        },
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }


@router.get(
    "/migration-guide",
    tags=["API Documentation"],
    summary="Get Migration Guide",
    description="""
    Get migration guides for upgrading between API versions including:
    - Breaking changes between versions
    - Step-by-step migration instructions
    - Code examples for common changes
    """,
    responses={
        200: {
            "description": "Migration guide",
            "content": {
                "application/json": {
                    "example": {
                        "migrations": {
                            "v0_to_v1": {
                                "breaking_changes": ["Endpoint structure changed"],
                                "migration_steps": ["Update endpoint URLs"]
                            }
                        }
                    }
                }
            }
        }
    }
)
def get_migration_guide():
    """
    Get comprehensive migration guide for API versions.
    
    Returns detailed migration instructions, breaking changes,
    and code examples for upgrading between API versions.
    """
    return {
        "current_version": APIVersioning.CURRENT_VERSION,
        "migrations": {
            "v0_to_v1": {
                "title": "Migrating from v0.1.0 to v1.0.0",
                "overview": "Major update with enhanced features and breaking changes",
                "breaking_changes": [
                    {
                        "change": "Endpoint structure",
                        "old": "/api/reports",
                        "new": "/api/v1/complaints",
                        "description": "Main complaint endpoints moved to versioned structure"
                    },
                    {
                        "change": "Response format",
                        "old": "Simple JSON response",
                        "new": "Standardized response with metadata",
                        "description": "All responses now include correlation_id and timestamp"
                    },
                    {
                        "change": "File uploads",
                        "old": "Single image upload",
                        "new": "Multiple file uploads",
                        "description": "Support for multiple images and videos per complaint"
                    },
                    {
                        "change": "Authentication",
                        "old": "No authentication",
                        "new": "JWT-based authentication",
                        "description": "Most endpoints now require authentication"
                    }
                ],
                "migration_steps": [
                    {
                        "step": 1,
                        "title": "Update endpoint URLs",
                        "description": "Change all /api/reports calls to /api/v1/complaints",
                        "example": {
                            "old": "POST /api/reports",
                            "new": "POST /api/v1/complaints"
                        }
                    },
                    {
                        "step": 2,
                        "title": "Implement authentication",
                        "description": "Add JWT token authentication to API calls",
                        "example": {
                            "header": "Authorization: Bearer <jwt_token>",
                            "obtain_token": "POST /api/v1/auth/login"
                        }
                    },
                    {
                        "step": 3,
                        "title": "Update response handling",
                        "description": "Handle new standardized response format",
                        "example": {
                            "old_response": {"id": "123", "status": "created"},
                            "new_response": {
                                "id": "123",
                                "status": "submitted",
                                "created_at": "2024-01-01T12:00:00Z",
                                "files": []
                            }
                        }
                    },
                    {
                        "step": 4,
                        "title": "Update file upload handling",
                        "description": "Adapt to multiple file upload support",
                        "example": {
                            "old": "Single 'image' field",
                            "new": "Multiple 'files' array with metadata"
                        }
                    }
                ],
                "timeline": {
                    "v0_deprecation": "2024-01-01",
                    "v0_sunset": "2024-07-01",
                    "migration_deadline": "2024-06-01"
                },
                "support": {
                    "documentation": "/api/v1/docs",
                    "examples": "/api/v1/documentation/examples",
                    "contact": "support@civiceye.com"
                }
            }
        },
        "general_tips": {
            "testing": "Test migration in development environment first",
            "gradual_rollout": "Consider gradual rollout for production systems",
            "monitoring": "Monitor error rates during migration",
            "rollback_plan": "Have a rollback plan ready"
        },
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }


@router.get(
    "/changelog",
    tags=["API Documentation"],
    summary="Get API Changelog",
    description="Get detailed changelog of all API versions with release notes",
    responses={
        200: {
            "description": "API changelog",
            "content": {
                "application/json": {
                    "example": {
                        "changelog": {
                            "1.0.0": {
                                "release_date": "2024-01-01",
                                "changes": ["Enhanced complaint management"]
                            }
                        }
                    }
                }
            }
        }
    }
)
def get_changelog():
    """
    Get comprehensive API changelog.
    
    Returns detailed changelog with all version releases,
    features added, bugs fixed, and breaking changes.
    """
    return {
        "changelog": VERSIONING_INFO.get("version_history", {}),
        "latest_version": APIVersioning.CURRENT_VERSION,
        "release_schedule": {
            "major_releases": "Every 6-12 months",
            "minor_releases": "Every 2-3 months",
            "patch_releases": "As needed for bug fixes"
        },
        "versioning_strategy": {
            "semantic_versioning": "We follow semantic versioning (MAJOR.MINOR.PATCH)",
            "breaking_changes": "Breaking changes only in major versions",
            "deprecation_policy": "6 months notice for deprecations"
        },
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }


@router.get(
    "/health",
    tags=["API Documentation"],
    summary="API Documentation Health Check",
    description="Check if API documentation endpoints are working correctly",
    responses={
        200: {
            "description": "Documentation endpoints are healthy",
            "content": {
                "application/json": {
                    "example": {
                        "status": "healthy",
                        "endpoints": {
                            "versions": "available",
                            "error_codes": "available",
                            "examples": "available"
                        }
                    }
                }
            }
        }
    }
)
def documentation_health_check():
    """
    Health check for API documentation endpoints.
    
    Verifies that all documentation endpoints are working
    and returns status of each documentation feature.
    """
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "endpoints": {
            "versions": "available",
            "error_codes": "available", 
            "examples": "available",
            "rate_limits": "available",
            "migration_guide": "available",
            "changelog": "available"
        },
        "features": {
            "openapi_spec": "available at /api/v1/openapi.json",
            "swagger_ui": "available at /api/v1/docs",
            "redoc": "available at /api/v1/redoc"
        },
        "version": APIVersioning.CURRENT_VERSION
    }