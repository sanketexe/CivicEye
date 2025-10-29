"""
Comprehensive logging middleware for request/response tracking and monitoring.

This middleware provides:
- Request/response logging with correlation IDs
- Performance monitoring
- Error tracking and alerting
- Metrics collection
"""

import time
import uuid
import json
from datetime import datetime
from typing import Callable, Dict, Any, Optional
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from fastapi import HTTPException
from fastapi.responses import JSONResponse

from utils.logging_config import get_logger, set_correlation_id, get_correlation_id
from services.monitoring_service import performance_monitor, record_business_metric
from services.error_tracking_service import error_middleware, ErrorSeverity
from services.health_service import health_service

logger = get_logger(__name__)

class LoggingMiddleware(BaseHTTPMiddleware):
    """Comprehensive logging and monitoring middleware."""
    
    def __init__(
        self,
        app,
        log_requests: bool = True,
        log_responses: bool = True,
        log_request_body: bool = False,
        log_response_body: bool = False,
        exclude_paths: Optional[list] = None,
        max_body_size: int = 1024 * 10  # 10KB
    ):
        super().__init__(app)
        self.log_requests = log_requests
        self.log_responses = log_responses
        self.log_request_body = log_request_body
        self.log_response_body = log_response_body
        self.exclude_paths = exclude_paths or ["/health", "/favicon.ico", "/static/"]
        self.max_body_size = max_body_size
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request with comprehensive logging and monitoring."""
        
        # Skip logging for excluded paths
        if any(path in str(request.url.path) for path in self.exclude_paths):
            return await call_next(request)
        
        # Generate or extract correlation ID
        correlation_id = request.headers.get("X-Correlation-ID") or str(uuid.uuid4())
        set_correlation_id(correlation_id)
        
        # Start performance monitoring
        start_time = time.time()
        
        # Extract request information
        request_info = await self._extract_request_info(request)
        
        # Log request
        if self.log_requests:
            logger.info(
                f"Request started: {request.method} {request.url.path}",
                extra={
                    "event_type": "request_started",
                    "method": request.method,
                    "path": request.url.path,
                    "query_params": dict(request.query_params),
                    "headers": dict(request.headers),
                    "client_ip": self._get_client_ip(request),
                    "user_agent": request.headers.get("user-agent"),
                    **request_info
                }
            )
        
        # Process request and handle errors
        response = None
        error_occurred = False
        error_details = None
        
        try:
            # Use performance monitoring context
            with performance_monitor.measure_operation(
                f"{request.method} {request.url.path}",
                method=request.method,
                path=request.url.path,
                client_ip=self._get_client_ip(request)
            ):
                response = await call_next(request)
            
        except Exception as e:
            error_occurred = True
            error_details = {
                "error_type": type(e).__name__,
                "error_message": str(e),
                "traceback": str(e)
            }
            
            # Track error
            error_event = error_middleware.track_request_error(
                error=e,
                request_path=request.url.path,
                method=request.method,
                user_id=self._get_user_id(request),
                correlation_id=correlation_id
            )
            
            # Create error response
            if isinstance(e, HTTPException):
                response = JSONResponse(
                    status_code=e.status_code,
                    content={
                        "error": "HTTP Exception",
                        "message": e.detail,
                        "correlation_id": correlation_id,
                        "timestamp": datetime.utcnow().isoformat() + "Z"
                    }
                )
            else:
                response = JSONResponse(
                    status_code=500,
                    content={
                        "error": "Internal Server Error",
                        "message": "An unexpected error occurred",
                        "correlation_id": correlation_id,
                        "timestamp": datetime.utcnow().isoformat() + "Z"
                    }
                )
        
        # Calculate processing time
        processing_time = time.time() - start_time
        processing_time_ms = processing_time * 1000
        
        # Add response headers
        response.headers["X-Correlation-ID"] = correlation_id
        response.headers["X-Process-Time"] = f"{processing_time:.3f}"
        response.headers["X-API-Version"] = "1.0.0"
        
        # Extract response information
        response_info = await self._extract_response_info(response)
        
        # Record business metrics
        self._record_business_metrics(request, response, processing_time_ms)
        
        # Log response
        if self.log_responses:
            log_level = "error" if error_occurred or response.status_code >= 400 else "info"
            log_message = f"Request completed: {request.method} {request.url.path} - {response.status_code}"
            
            log_extra = {
                "event_type": "request_completed",
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "processing_time_ms": processing_time_ms,
                "response_size_bytes": len(response.body) if hasattr(response, 'body') else 0,
                "success": not error_occurred and response.status_code < 400,
                **request_info,
                **response_info
            }
            
            if error_occurred:
                log_extra["error_details"] = error_details
            
            if log_level == "error":
                logger.error(log_message, extra=log_extra)
            else:
                logger.info(log_message, extra=log_extra)
        
        return response
    
    async def _extract_request_info(self, request: Request) -> Dict[str, Any]:
        """Extract relevant information from the request."""
        info = {
            "url": str(request.url),
            "base_url": str(request.base_url),
            "path_params": dict(request.path_params),
            "content_type": request.headers.get("content-type"),
            "content_length": request.headers.get("content-length"),
            "accept": request.headers.get("accept"),
            "authorization_present": "authorization" in request.headers
        }
        
        # Add request body if enabled and not too large
        if self.log_request_body and request.headers.get("content-length"):
            try:
                content_length = int(request.headers.get("content-length", 0))
                if content_length <= self.max_body_size:
                    body = await request.body()
                    if body:
                        # Try to parse as JSON, otherwise store as string
                        try:
                            info["request_body"] = json.loads(body.decode())
                        except (json.JSONDecodeError, UnicodeDecodeError):
                            info["request_body"] = body.decode(errors='ignore')[:500]
            except Exception as e:
                info["request_body_error"] = str(e)
        
        return info
    
    async def _extract_response_info(self, response: Response) -> Dict[str, Any]:
        """Extract relevant information from the response."""
        info = {
            "content_type": response.headers.get("content-type"),
            "content_length": response.headers.get("content-length"),
            "cache_control": response.headers.get("cache-control"),
        }
        
        # Add response body if enabled and not too large
        if self.log_response_body and hasattr(response, 'body'):
            try:
                body_size = len(response.body)
                if body_size <= self.max_body_size:
                    # Try to parse as JSON, otherwise store as string
                    try:
                        info["response_body"] = json.loads(response.body.decode())
                    except (json.JSONDecodeError, UnicodeDecodeError):
                        info["response_body"] = response.body.decode(errors='ignore')[:500]
            except Exception as e:
                info["response_body_error"] = str(e)
        
        return info
    
    def _get_client_ip(self, request: Request) -> str:
        """Extract client IP address from request."""
        # Check for forwarded headers first (for load balancers/proxies)
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip
        
        # Fall back to direct client IP
        if hasattr(request, "client") and request.client:
            return request.client.host
        
        return "unknown"
    
    def _get_user_id(self, request: Request) -> Optional[str]:
        """Extract user ID from request if available."""
        # This would typically extract from JWT token or session
        # For now, return None - implement based on your auth system
        return getattr(request.state, 'user_id', None)
    
    def _record_business_metrics(self, request: Request, response: Response, processing_time_ms: float) -> None:
        """Record business-specific metrics."""
        
        # Record request metrics
        record_business_metric(
            "http_requests_total",
            1,
            {
                "method": request.method,
                "path": request.url.path,
                "status_code": str(response.status_code),
                "status_class": f"{response.status_code // 100}xx"
            }
        )
        
        # Record response time metrics
        record_business_metric(
            "http_request_duration_ms",
            processing_time_ms,
            {
                "method": request.method,
                "path": request.url.path,
                "status_class": f"{response.status_code // 100}xx"
            }
        )
        
        # Record error metrics
        if response.status_code >= 400:
            record_business_metric(
                "http_errors_total",
                1,
                {
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": str(response.status_code),
                    "error_type": "client_error" if response.status_code < 500 else "server_error"
                }
            )
        
        # Record specific endpoint metrics
        if request.url.path.startswith("/api/v1/complaints"):
            if request.method == "POST":
                record_business_metric("complaints_submitted_total", 1)
            elif request.method == "GET":
                record_business_metric("complaints_viewed_total", 1)
        
        elif request.url.path.startswith("/api/v1/files"):
            if request.method == "POST":
                record_business_metric("files_uploaded_total", 1)
        
        elif request.url.path.startswith("/api/v1/auth"):
            if request.method == "POST" and "login" in request.url.path:
                if response.status_code == 200:
                    record_business_metric("successful_logins_total", 1)
                else:
                    record_business_metric("failed_logins_total", 1)

class StructuredLoggingMiddleware(BaseHTTPMiddleware):
    """Middleware for structured logging with correlation IDs."""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Add structured logging context to requests."""
        
        # Set correlation ID for the request context
        correlation_id = request.headers.get("X-Correlation-ID") or str(uuid.uuid4())
        set_correlation_id(correlation_id)
        
        # Add request context to state
        request.state.correlation_id = correlation_id
        request.state.start_time = time.time()
        
        try:
            response = await call_next(request)
            response.headers["X-Correlation-ID"] = correlation_id
            return response
        except Exception as e:
            # Ensure correlation ID is in error responses
            logger.error(f"Unhandled exception in request: {e}", exc_info=True)
            raise

# Convenience function to create configured middleware
def create_logging_middleware(
    log_level: str = "INFO",
    log_requests: bool = True,
    log_responses: bool = True,
    log_bodies: bool = False
) -> LoggingMiddleware:
    """Create a configured logging middleware instance."""
    
    return LoggingMiddleware(
        app=None,  # Will be set by FastAPI
        log_requests=log_requests,
        log_responses=log_responses,
        log_request_body=log_bodies,
        log_response_body=log_bodies,
        exclude_paths=["/health", "/favicon.ico", "/static/", "/metrics"]
    )