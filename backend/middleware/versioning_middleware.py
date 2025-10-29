"""
API Versioning Middleware

This middleware handles API version detection, validation, and response header management.
It supports both URL path versioning and Accept header versioning.
"""

from fastapi import Request, Response, HTTPException, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from typing import Callable
import time

from api_standards import APIVersioning, create_error_response


class APIVersioningMiddleware(BaseHTTPMiddleware):
    """
    Middleware for API versioning support.
    
    Features:
    - Automatic version detection from URL path or Accept header
    - Version validation and deprecation warnings
    - Standardized version headers in responses
    - Request/response logging with version information
    """
    
    def __init__(self, app, enable_logging: bool = True):
        super().__init__(app)
        self.enable_logging = enable_logging
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request with version handling."""
        start_time = time.time()
        
        # Skip versioning for static files and health checks
        if self._should_skip_versioning(request.url.path):
            return await call_next(request)
        
        # Detect API version
        version = self._detect_version(request)
        
        # Validate version
        if version and not APIVersioning.is_version_supported(version):
            return self._create_unsupported_version_response(version, request)
        
        # Add version info to request state
        request.state.api_version = version
        request.state.version_info = APIVersioning.get_version_info(version) if version else None
        
        # Process request
        try:
            response = await call_next(request)
        except Exception as e:
            # Handle errors with version context
            return self._create_error_response_with_version(e, version, request)
        
        # Add version headers to response
        if version:
            version_headers = APIVersioning.create_version_headers(version)
            for header_name, header_value in version_headers.items():
                response.headers[header_name] = header_value
        
        # Add processing time header
        process_time = time.time() - start_time
        response.headers["X-Process-Time"] = str(process_time)
        
        # Log request if enabled
        if self.enable_logging:
            self._log_request(request, response, version, process_time)
        
        return response
    
    def _should_skip_versioning(self, path: str) -> bool:
        """Check if path should skip versioning."""
        skip_patterns = [
            "/uploads/",
            "/static/",
            "/health",
            "/favicon.ico",
            "/robots.txt"
        ]
        return any(pattern in path for pattern in skip_patterns)
    
    def _detect_version(self, request: Request) -> str:
        """Detect API version from request."""
        # First try URL path
        path_version = APIVersioning.get_version_from_path(request.url.path)
        if path_version:
            return path_version
        
        # Then try Accept header
        headers = dict(request.headers)
        header_version = APIVersioning.get_version_from_header(headers)
        if header_version:
            return header_version
        
        # Default to current version for unversioned requests
        return APIVersioning.CURRENT_VERSION
    
    def _create_unsupported_version_response(self, version: str, request: Request) -> JSONResponse:
        """Create response for unsupported API version."""
        correlation_id = getattr(request.state, 'correlation_id', 'unknown')
        
        return create_error_response(
            error_type="Unsupported API Version",
            message=f"API version '{version}' is not supported",
            status_code=status.HTTP_400_BAD_REQUEST,
            details=[
                {
                    "field": "version",
                    "message": f"Supported versions: {', '.join(APIVersioning.SUPPORTED_VERSIONS + APIVersioning.DEPRECATED_VERSIONS)}",
                    "code": "UNSUPPORTED_VERSION"
                }
            ],
            correlation_id=correlation_id
        )
    
    def _create_error_response_with_version(self, error: Exception, version: str, request: Request) -> JSONResponse:
        """Create error response with version context."""
        correlation_id = getattr(request.state, 'correlation_id', 'unknown')
        
        # Handle different types of exceptions
        if isinstance(error, HTTPException):
            return create_error_response(
                error_type="HTTP Error",
                message=str(error.detail),
                status_code=error.status_code,
                correlation_id=correlation_id
            )
        
        # Generic server error
        return create_error_response(
            error_type="Internal Server Error",
            message="An unexpected error occurred",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            details=[
                {
                    "field": "server",
                    "message": str(error),
                    "code": "INTERNAL_ERROR"
                }
            ],
            correlation_id=correlation_id
        )
    
    def _log_request(self, request: Request, response: Response, version: str, process_time: float):
        """Log request with version information."""
        log_data = {
            "method": request.method,
            "path": request.url.path,
            "version": version,
            "status_code": response.status_code,
            "process_time": round(process_time, 4),
            "user_agent": request.headers.get("user-agent", "unknown"),
            "correlation_id": getattr(request.state, 'correlation_id', 'unknown')
        }
        
        # Log level based on status code
        if response.status_code >= 500:
            print(f"ERROR: {log_data}")
        elif response.status_code >= 400:
            print(f"WARNING: {log_data}")
        else:
            print(f"INFO: {log_data}")


class VersionDeprecationMiddleware(BaseHTTPMiddleware):
    """
    Middleware specifically for handling deprecated API versions.
    
    Adds deprecation warnings and tracks usage of deprecated endpoints.
    """
    
    def __init__(self, app):
        super().__init__(app)
        self.deprecation_warnings = {}
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Add deprecation handling to requests."""
        response = await call_next(request)
        
        # Check if using deprecated version
        version = getattr(request.state, 'api_version', None)
        if version and APIVersioning.is_version_deprecated(version):
            # Add deprecation headers
            response.headers["X-API-Deprecated"] = "true"
            response.headers["X-API-Deprecation-Date"] = "2024-01-01"
            response.headers["X-API-Sunset-Date"] = "2024-07-01"
            response.headers["Link"] = f'</api/v1/docs#migration-guide>; rel="successor-version"'
            
            # Add warning header
            warning_message = f'299 - "API version {version} is deprecated. Please upgrade to {APIVersioning.CURRENT_VERSION}"'
            response.headers["Warning"] = warning_message
            
            # Track deprecation usage (in production, this would go to metrics/logging system)
            endpoint = f"{request.method} {request.url.path}"
            self.deprecation_warnings[endpoint] = self.deprecation_warnings.get(endpoint, 0) + 1
        
        return response