"""
API Response Formatting Utilities

Provides standardized response formatting for consistent API responses
across all endpoints with proper error handling and metadata.
"""

from fastapi import Request
from fastapi.responses import JSONResponse
from typing import Any, Dict, List, Optional, Union
from datetime import datetime
from pydantic import BaseModel
import uuid

from api_standards import get_correlation_id


class StandardResponse(BaseModel):
    """Standard API response model."""
    success: bool
    message: str
    data: Optional[Any] = None
    metadata: Optional[Dict[str, Any]] = None
    correlation_id: Optional[str] = None
    timestamp: str
    version: Optional[str] = None


class ErrorResponse(BaseModel):
    """Standard error response model."""
    error: str
    message: str
    details: Optional[List[Dict[str, Any]]] = None
    correlation_id: Optional[str] = None
    timestamp: str
    version: Optional[str] = None


class PaginatedResponse(BaseModel):
    """Standard paginated response model."""
    data: List[Any]
    pagination: Dict[str, Any]
    filters_applied: Optional[Dict[str, Any]] = None
    metadata: Optional[Dict[str, Any]] = None
    correlation_id: Optional[str] = None
    timestamp: str
    version: Optional[str] = None


class ResponseFormatter:
    """Utility class for formatting API responses."""
    
    @staticmethod
    def success(
        message: str,
        data: Optional[Any] = None,
        metadata: Optional[Dict[str, Any]] = None,
        status_code: int = 200,
        request: Optional[Request] = None
    ) -> JSONResponse:
        """
        Create a standardized success response.
        
        Args:
            message: Success message
            data: Response data
            metadata: Additional metadata
            status_code: HTTP status code
            request: FastAPI request object for correlation ID
        
        Returns:
            JSONResponse with standardized format
        """
        correlation_id = get_correlation_id(request) if request else str(uuid.uuid4())
        version = getattr(request.state, 'api_version', None) if request else None
        
        response_data = StandardResponse(
            success=True,
            message=message,
            data=data,
            metadata=metadata,
            correlation_id=correlation_id,
            timestamp=datetime.utcnow().isoformat() + "Z",
            version=version
        )
        
        headers = {"X-Correlation-ID": correlation_id}
        if version:
            headers["X-API-Version"] = version
        
        return JSONResponse(
            status_code=status_code,
            content=response_data.dict(exclude_none=True),
            headers=headers
        )
    
    @staticmethod
    def error(
        error_type: str,
        message: str,
        details: Optional[List[Dict[str, Any]]] = None,
        status_code: int = 400,
        request: Optional[Request] = None
    ) -> JSONResponse:
        """
        Create a standardized error response.
        
        Args:
            error_type: Type of error
            message: Error message
            details: Detailed error information
            status_code: HTTP status code
            request: FastAPI request object for correlation ID
        
        Returns:
            JSONResponse with standardized error format
        """
        correlation_id = get_correlation_id(request) if request else str(uuid.uuid4())
        version = getattr(request.state, 'api_version', None) if request else None
        
        response_data = ErrorResponse(
            error=error_type,
            message=message,
            details=details,
            correlation_id=correlation_id,
            timestamp=datetime.utcnow().isoformat() + "Z",
            version=version
        )
        
        headers = {"X-Correlation-ID": correlation_id}
        if version:
            headers["X-API-Version"] = version
        
        return JSONResponse(
            status_code=status_code,
            content=response_data.dict(exclude_none=True),
            headers=headers
        )
    
    @staticmethod
    def paginated(
        data: List[Any],
        pagination: Dict[str, Any],
        filters_applied: Optional[Dict[str, Any]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        request: Optional[Request] = None
    ) -> JSONResponse:
        """
        Create a standardized paginated response.
        
        Args:
            data: List of data items
            pagination: Pagination metadata
            filters_applied: Applied filters information
            metadata: Additional metadata
            request: FastAPI request object for correlation ID
        
        Returns:
            JSONResponse with standardized paginated format
        """
        correlation_id = get_correlation_id(request) if request else str(uuid.uuid4())
        version = getattr(request.state, 'api_version', None) if request else None
        
        response_data = PaginatedResponse(
            data=data,
            pagination=pagination,
            filters_applied=filters_applied,
            metadata=metadata,
            correlation_id=correlation_id,
            timestamp=datetime.utcnow().isoformat() + "Z",
            version=version
        )
        
        headers = {"X-Correlation-ID": correlation_id}
        if version:
            headers["X-API-Version"] = version
        
        return JSONResponse(
            status_code=200,
            content=response_data.dict(exclude_none=True),
            headers=headers
        )
    
    @staticmethod
    def created(
        message: str,
        data: Any,
        location: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        request: Optional[Request] = None
    ) -> JSONResponse:
        """
        Create a standardized 201 Created response.
        
        Args:
            message: Success message
            data: Created resource data
            location: Location header for created resource
            metadata: Additional metadata
            request: FastAPI request object for correlation ID
        
        Returns:
            JSONResponse with 201 status and standardized format
        """
        correlation_id = get_correlation_id(request) if request else str(uuid.uuid4())
        version = getattr(request.state, 'api_version', None) if request else None
        
        response_data = StandardResponse(
            success=True,
            message=message,
            data=data,
            metadata=metadata,
            correlation_id=correlation_id,
            timestamp=datetime.utcnow().isoformat() + "Z",
            version=version
        )
        
        headers = {"X-Correlation-ID": correlation_id}
        if version:
            headers["X-API-Version"] = version
        if location:
            headers["Location"] = location
        
        return JSONResponse(
            status_code=201,
            content=response_data.dict(exclude_none=True),
            headers=headers
        )
    
    @staticmethod
    def no_content(
        request: Optional[Request] = None
    ) -> JSONResponse:
        """
        Create a standardized 204 No Content response.
        
        Args:
            request: FastAPI request object for correlation ID
        
        Returns:
            JSONResponse with 204 status
        """
        correlation_id = get_correlation_id(request) if request else str(uuid.uuid4())
        version = getattr(request.state, 'api_version', None) if request else None
        
        headers = {"X-Correlation-ID": correlation_id}
        if version:
            headers["X-API-Version"] = version
        
        return JSONResponse(
            status_code=204,
            content=None,
            headers=headers
        )


class ValidationErrorFormatter:
    """Utility for formatting validation errors."""
    
    @staticmethod
    def format_pydantic_errors(errors: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Format Pydantic validation errors into standardized format.
        
        Args:
            errors: List of Pydantic validation errors
        
        Returns:
            List of formatted error details
        """
        formatted_errors = []
        
        for error in errors:
            field_path = " -> ".join(str(loc) for loc in error.get("loc", []))
            
            formatted_error = {
                "field": field_path,
                "message": error.get("msg", "Validation error"),
                "code": error.get("type", "VALIDATION_ERROR").upper(),
                "input": error.get("input")
            }
            
            # Remove None values
            formatted_error = {k: v for k, v in formatted_error.items() if v is not None}
            formatted_errors.append(formatted_error)
        
        return formatted_errors
    
    @staticmethod
    def create_validation_error_response(
        errors: List[Dict[str, Any]],
        request: Optional[Request] = None
    ) -> JSONResponse:
        """
        Create a standardized validation error response.
        
        Args:
            errors: List of validation errors
            request: FastAPI request object
        
        Returns:
            JSONResponse with 422 status and formatted errors
        """
        formatted_errors = ValidationErrorFormatter.format_pydantic_errors(errors)
        
        return ResponseFormatter.error(
            error_type="Validation Error",
            message="Request data validation failed",
            details=formatted_errors,
            status_code=422,
            request=request
        )


class HTTPExceptionFormatter:
    """Utility for formatting HTTP exceptions."""
    
    @staticmethod
    def format_http_exception(
        exception: Exception,
        request: Optional[Request] = None
    ) -> JSONResponse:
        """
        Format HTTP exceptions into standardized error responses.
        
        Args:
            exception: HTTP exception
            request: FastAPI request object
        
        Returns:
            JSONResponse with standardized error format
        """
        from fastapi import HTTPException
        
        if isinstance(exception, HTTPException):
            # Handle FastAPI HTTPException
            error_type = "HTTP Error"
            message = str(exception.detail)
            status_code = exception.status_code
            
            # Extract details if exception.detail is a dict
            details = None
            if isinstance(exception.detail, dict):
                error_type = exception.detail.get("error", error_type)
                message = exception.detail.get("message", message)
                details = exception.detail.get("details")
        else:
            # Handle generic exceptions
            error_type = "Internal Server Error"
            message = "An unexpected error occurred"
            status_code = 500
            details = [
                {
                    "field": "server",
                    "message": str(exception),
                    "code": "INTERNAL_ERROR"
                }
            ]
        
        return ResponseFormatter.error(
            error_type=error_type,
            message=message,
            details=details,
            status_code=status_code,
            request=request
        )


# Convenience functions for common response patterns
def success_response(
    message: str,
    data: Optional[Any] = None,
    request: Optional[Request] = None
) -> JSONResponse:
    """Create a success response."""
    return ResponseFormatter.success(message, data, request=request)


def error_response(
    error_type: str,
    message: str,
    status_code: int = 400,
    details: Optional[List[Dict[str, Any]]] = None,
    request: Optional[Request] = None
) -> JSONResponse:
    """Create an error response."""
    return ResponseFormatter.error(error_type, message, details, status_code, request)


def created_response(
    message: str,
    data: Any,
    location: Optional[str] = None,
    request: Optional[Request] = None
) -> JSONResponse:
    """Create a 201 Created response."""
    return ResponseFormatter.created(message, data, location, request)


def paginated_response(
    data: List[Any],
    pagination: Dict[str, Any],
    filters_applied: Optional[Dict[str, Any]] = None,
    request: Optional[Request] = None
) -> JSONResponse:
    """Create a paginated response."""
    return ResponseFormatter.paginated(data, pagination, filters_applied, request=request)