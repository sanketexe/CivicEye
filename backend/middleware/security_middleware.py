"""
Security middleware for input validation, rate limiting, and security headers.
"""

import time
import hashlib
import re
from typing import Dict, Optional, Set, List, Any
from collections import defaultdict, deque
from datetime import datetime, timedelta
from fastapi import Request, Response, HTTPException, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from api_standards import create_error_response, get_correlation_id


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Rate limiting middleware with different limits for different user types and endpoints.
    
    Features:
    - Per-IP rate limiting for unauthenticated users
    - Per-user rate limiting for authenticated users
    - Different limits for different endpoint types
    - Sliding window rate limiting
    - Rate limit headers in responses
    """
    
    def __init__(self, app):
        super().__init__(app)
        
        # Rate limit configurations (requests per minute)
        self.rate_limits = {
            "unauthenticated": 100,
            "authenticated": 1000,
            "admin": 5000,
            "file_upload": 10,
            "auth_endpoints": 20
        }
        
        # Storage for rate limit tracking
        self.request_counts: Dict[str, deque] = defaultdict(deque)
        self.cleanup_interval = 300  # Clean up old entries every 5 minutes
        self.last_cleanup = time.time()
        
        # Endpoint patterns for special rate limits
        self.file_upload_patterns = [
            r"/api/v\d+/files/upload",
            r"/api/v\d+/complaints.*files"
        ]
        
        self.auth_patterns = [
            r"/api/v\d+/auth/login",
            r"/api/v\d+/auth/register",
            r"/api/v\d+/auth/refresh"
        ]
    
    def _get_client_identifier(self, request: Request) -> str:
        """Get unique identifier for rate limiting."""
        # Try to get user ID from request state (set by auth middleware)
        user_id = getattr(request.state, 'user_id', None)
        if user_id:
            return f"user:{user_id}"
        
        # Fall back to IP address
        client_ip = request.client.host
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            client_ip = forwarded_for.split(",")[0].strip()
        
        return f"ip:{client_ip}"
    
    def _get_user_role(self, request: Request) -> str:
        """Get user role for rate limiting."""
        user_role = getattr(request.state, 'user_role', None)
        if user_role == 'admin':
            return 'admin'
        elif user_role in ['citizen', 'moderator']:
            return 'authenticated'
        else:
            return 'unauthenticated'
    
    def _get_endpoint_type(self, request: Request) -> str:
        """Determine endpoint type for rate limiting."""
        path = request.url.path
        
        # Check for file upload endpoints
        for pattern in self.file_upload_patterns:
            if re.match(pattern, path):
                return 'file_upload'
        
        # Check for auth endpoints
        for pattern in self.auth_patterns:
            if re.match(pattern, path):
                return 'auth_endpoints'
        
        return 'default'
    
    def _get_rate_limit(self, request: Request) -> int:
        """Get rate limit for the request."""
        endpoint_type = self._get_endpoint_type(request)
        
        # Special endpoint limits take precedence
        if endpoint_type in self.rate_limits:
            return self.rate_limits[endpoint_type]
        
        # Default to user role-based limits
        user_role = self._get_user_role(request)
        return self.rate_limits.get(user_role, self.rate_limits['unauthenticated'])
    
    def _cleanup_old_entries(self):
        """Clean up old rate limit entries."""
        current_time = time.time()
        cutoff_time = current_time - 60  # Keep last 60 seconds
        
        for client_id in list(self.request_counts.keys()):
            requests = self.request_counts[client_id]
            
            # Remove old requests
            while requests and requests[0] < cutoff_time:
                requests.popleft()
            
            # Remove empty entries
            if not requests:
                del self.request_counts[client_id]
        
        self.last_cleanup = current_time
    
    def _is_rate_limited(self, client_id: str, rate_limit: int) -> tuple[bool, int, int]:
        """
        Check if client is rate limited.
        
        Returns:
            (is_limited, current_count, remaining_count)
        """
        current_time = time.time()
        window_start = current_time - 60  # 1-minute window
        
        # Get request history for client
        requests = self.request_counts[client_id]
        
        # Remove old requests outside the window
        while requests and requests[0] < window_start:
            requests.popleft()
        
        current_count = len(requests)
        remaining = max(0, rate_limit - current_count)
        
        return current_count >= rate_limit, current_count, remaining
    
    def _add_request(self, client_id: str):
        """Add current request to rate limit tracking."""
        current_time = time.time()
        self.request_counts[client_id].append(current_time)
    
    def _create_rate_limit_response(self, request: Request, rate_limit: int, current_count: int) -> JSONResponse:
        """Create rate limit exceeded response."""
        correlation_id = get_correlation_id(request)
        
        return create_error_response(
            error_type="Rate Limit Error",
            message="Rate limit exceeded",
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            details=[
                {
                    "field": "rate_limit",
                    "message": f"Maximum {rate_limit} requests per minute exceeded",
                    "code": "RATE_LIMIT_EXCEEDED"
                }
            ],
            correlation_id=correlation_id,
            headers={
                "X-RateLimit-Limit": str(rate_limit),
                "X-RateLimit-Remaining": "0",
                "X-RateLimit-Reset": str(int(time.time() + 60)),
                "Retry-After": "60"
            }
        )
    
    async def dispatch(self, request: Request, call_next) -> Response:
        """Process request with rate limiting."""
        # Periodic cleanup
        if time.time() - self.last_cleanup > self.cleanup_interval:
            self._cleanup_old_entries()
        
        # Skip rate limiting for health checks and static files
        if request.url.path in ["/health", "/favicon.ico"] or "/static/" in request.url.path:
            return await call_next(request)
        
        # Get rate limiting parameters
        client_id = self._get_client_identifier(request)
        rate_limit = self._get_rate_limit(request)
        
        # Check rate limit
        is_limited, current_count, remaining = self._is_rate_limited(client_id, rate_limit)
        
        if is_limited:
            return self._create_rate_limit_response(request, rate_limit, current_count)
        
        # Add current request to tracking
        self._add_request(client_id)
        
        # Process request
        response = await call_next(request)
        
        # Add rate limit headers to response
        response.headers["X-RateLimit-Limit"] = str(rate_limit)
        response.headers["X-RateLimit-Remaining"] = str(remaining - 1)
        response.headers["X-RateLimit-Reset"] = str(int(time.time() + 60))
        
        return response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Middleware to add security headers to all responses.
    
    Adds headers for:
    - Content Security Policy
    - X-Frame-Options
    - X-Content-Type-Options
    - X-XSS-Protection
    - Strict-Transport-Security
    - Referrer-Policy
    """
    
    def __init__(self, app, enable_hsts: bool = False):
        super().__init__(app)
        self.enable_hsts = enable_hsts
        
        # Security headers configuration
        self.security_headers = {
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "X-XSS-Protection": "1; mode=block",
            "Referrer-Policy": "strict-origin-when-cross-origin",
            "Content-Security-Policy": (
                "default-src 'self'; "
                "script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
                "style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data: https:; "
                "font-src 'self'; "
                "connect-src 'self'; "
                "media-src 'self'; "
                "object-src 'none'; "
                "frame-ancestors 'none';"
            )
        }
        
        # Add HSTS header for HTTPS
        if self.enable_hsts:
            self.security_headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    
    async def dispatch(self, request: Request, call_next) -> Response:
        """Add security headers to response."""
        response = await call_next(request)
        
        # Add security headers
        for header_name, header_value in self.security_headers.items():
            response.headers[header_name] = header_value
        
        return response


class InputValidationMiddleware(BaseHTTPMiddleware):
    """
    Middleware for input validation and sanitization.
    
    Features:
    - SQL injection detection
    - XSS prevention
    - Path traversal detection
    - Malicious payload detection
    - Request size limits
    """
    
    def __init__(self, app, max_request_size: int = 50 * 1024 * 1024):  # 50MB default
        super().__init__(app)
        self.max_request_size = max_request_size
        
        # Malicious patterns to detect
        self.sql_injection_patterns = [
            r"(\b(SELECT|INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|EXEC|UNION)\b)",
            r"(--|#|/\*|\*/)",
            r"(\b(OR|AND)\s+\d+\s*=\s*\d+)",
            r"(\'\s*(OR|AND)\s*\'\w*\'\s*=\s*\'\w*)",
        ]
        
        self.xss_patterns = [
            r"<script[^>]*>.*?</script>",
            r"javascript:",
            r"on\w+\s*=",
            r"<iframe[^>]*>.*?</iframe>",
            r"<object[^>]*>.*?</object>",
            r"<embed[^>]*>.*?</embed>",
        ]
        
        self.path_traversal_patterns = [
            r"\.\./",
            r"\.\.\\",
            r"%2e%2e%2f",
            r"%2e%2e\\",
        ]
        
        # Compile patterns for performance
        self.compiled_patterns = {
            'sql': [re.compile(pattern, re.IGNORECASE) for pattern in self.sql_injection_patterns],
            'xss': [re.compile(pattern, re.IGNORECASE) for pattern in self.xss_patterns],
            'path': [re.compile(pattern, re.IGNORECASE) for pattern in self.path_traversal_patterns],
        }
    
    def _detect_malicious_content(self, content: str) -> List[Dict[str, str]]:
        """Detect malicious content in input."""
        threats = []
        
        # Check for SQL injection
        for pattern in self.compiled_patterns['sql']:
            if pattern.search(content):
                threats.append({
                    "type": "SQL_INJECTION",
                    "message": "Potential SQL injection detected",
                    "pattern": pattern.pattern
                })
        
        # Check for XSS
        for pattern in self.compiled_patterns['xss']:
            if pattern.search(content):
                threats.append({
                    "type": "XSS_ATTEMPT",
                    "message": "Potential XSS attack detected",
                    "pattern": pattern.pattern
                })
        
        # Check for path traversal
        for pattern in self.compiled_patterns['path']:
            if pattern.search(content):
                threats.append({
                    "type": "PATH_TRAVERSAL",
                    "message": "Potential path traversal attack detected",
                    "pattern": pattern.pattern
                })
        
        return threats
    
    def _sanitize_string(self, content: str) -> str:
        """Sanitize string content."""
        # Remove null bytes
        content = content.replace('\x00', '')
        
        # Normalize whitespace
        content = re.sub(r'\s+', ' ', content).strip()
        
        # Remove potentially dangerous characters for file paths
        if any(char in content for char in ['<', '>', '|', ':', '*', '?', '"']):
            # Only sanitize if it looks like a file path or contains HTML
            if '/' in content or '\\' in content or '<' in content:
                content = re.sub(r'[<>|:*?"\\]', '', content)
        
        return content
    
    def _validate_request_size(self, request: Request) -> Optional[JSONResponse]:
        """Validate request size."""
        content_length = request.headers.get("content-length")
        if content_length and int(content_length) > self.max_request_size:
            correlation_id = get_correlation_id(request)
            return create_error_response(
                error_type="Request Too Large",
                message=f"Request size exceeds maximum allowed size of {self.max_request_size} bytes",
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                details=[
                    {
                        "field": "content_length",
                        "message": f"Maximum allowed size: {self.max_request_size} bytes",
                        "code": "REQUEST_TOO_LARGE"
                    }
                ],
                correlation_id=correlation_id
            )
        return None
    
    def _create_security_violation_response(self, request: Request, threats: List[Dict[str, str]]) -> JSONResponse:
        """Create response for security violations."""
        correlation_id = get_correlation_id(request)
        
        details = []
        for threat in threats:
            details.append({
                "field": "request_content",
                "message": threat["message"],
                "code": threat["type"]
            })
        
        return create_error_response(
            error_type="Security Violation",
            message="Malicious content detected in request",
            status_code=status.HTTP_400_BAD_REQUEST,
            details=details,
            correlation_id=correlation_id
        )
    
    async def dispatch(self, request: Request, call_next) -> Response:
        """Validate and sanitize request input."""
        # Skip validation for certain endpoints
        if request.url.path in ["/health", "/favicon.ico"] or "/static/" in request.url.path:
            return await call_next(request)
        
        # Validate request size
        size_error = self._validate_request_size(request)
        if size_error:
            return size_error
        
        # Validate query parameters
        query_string = str(request.query_params)
        if query_string:
            threats = self._detect_malicious_content(query_string)
            if threats:
                return self._create_security_violation_response(request, threats)
        
        # Validate URL path
        path_threats = self._detect_malicious_content(request.url.path)
        if path_threats:
            return self._create_security_violation_response(request, path_threats)
        
        # For POST/PUT requests, validate body content
        if request.method in ["POST", "PUT", "PATCH"]:
            try:
                # Read body for validation (this consumes the stream)
                body = await request.body()
                if body:
                    body_str = body.decode('utf-8', errors='ignore')
                    body_threats = self._detect_malicious_content(body_str)
                    if body_threats:
                        return self._create_security_violation_response(request, body_threats)
                
                # Create new request with the body for downstream processing
                async def receive():
                    return {"type": "http.request", "body": body}
                
                request._receive = receive
                
            except UnicodeDecodeError:
                # Skip validation for binary content (like file uploads)
                pass
            except Exception:
                # If we can't read the body, let it pass through
                pass
        
        return await call_next(request)