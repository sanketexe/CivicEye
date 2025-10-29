"""
Caching middleware for API response caching.
"""

import json
import hashlib
from typing import Callable, Dict, Any, Optional
from datetime import timedelta
from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from services.cache_service import cache_service, CacheKeys


class APICacheMiddleware(BaseHTTPMiddleware):
    """Middleware for caching API responses."""
    
    def __init__(
        self, 
        app,
        default_ttl: int = 300,  # 5 minutes default
        cache_patterns: Optional[Dict[str, Dict[str, Any]]] = None
    ):
        """
        Initialize the cache middleware.
        
        Args:
            app: FastAPI application
            default_ttl: Default cache TTL in seconds
            cache_patterns: Dict of URL patterns and their cache configurations
        """
        super().__init__(app)
        self.default_ttl = default_ttl
        self.cache_patterns = cache_patterns or {}
        
        # Default cache patterns for static/semi-static endpoints
        self.default_patterns = {
            "/api/v1/categories": {
                "ttl": 3600,  # 1 hour
                "methods": ["GET"],
                "cache_query_params": True
            },
            "/api/v1/admin/stats": {
                "ttl": 600,  # 10 minutes
                "methods": ["GET"],
                "cache_query_params": False
            },
            "/api/v1/locations/geocode": {
                "ttl": 86400,  # 24 hours
                "methods": ["POST"],
                "cache_query_params": True,
                "cache_body": True
            },
            "/api/v1/locations/reverse": {
                "ttl": 86400,  # 24 hours
                "methods": ["POST"],
                "cache_query_params": True,
                "cache_body": True
            }
        }
        
        # Merge with provided patterns
        self.cache_patterns.update(self.default_patterns)
    
    def _should_cache_request(self, request: Request) -> Optional[Dict[str, Any]]:
        """
        Determine if a request should be cached and return cache config.
        
        Args:
            request: FastAPI request object
            
        Returns:
            Cache configuration dict or None if shouldn't cache
        """
        path = request.url.path
        method = request.method
        
        # Check exact path matches first
        if path in self.cache_patterns:
            config = self.cache_patterns[path]
            if method in config.get("methods", ["GET"]):
                return config
        
        # Check pattern matches
        for pattern, config in self.cache_patterns.items():
            if pattern.endswith("*"):
                prefix = pattern[:-1]
                if path.startswith(prefix) and method in config.get("methods", ["GET"]):
                    return config
        
        return None
    
    def _generate_cache_key(self, request: Request, config: Dict[str, Any], body: bytes = None) -> str:
        """
        Generate a cache key for the request.
        
        Args:
            request: FastAPI request object
            config: Cache configuration
            body: Request body for POST requests
            
        Returns:
            Cache key string
        """
        key_parts = [
            "api_response",
            request.method,
            request.url.path
        ]
        
        # Include query parameters if configured
        if config.get("cache_query_params", True) and request.query_params:
            query_string = str(request.query_params)
            key_parts.append(f"query:{query_string}")
        
        # Include request body for POST requests if configured
        if config.get("cache_body", False) and body:
            body_hash = hashlib.md5(body).hexdigest()
            key_parts.append(f"body:{body_hash}")
        
        # Create final key
        key_string = "|".join(key_parts)
        return hashlib.md5(key_string.encode()).hexdigest()
    
    def _is_cacheable_response(self, response: Response) -> bool:
        """
        Check if a response should be cached.
        
        Args:
            response: FastAPI response object
            
        Returns:
            True if response should be cached
        """
        # Only cache successful responses
        if response.status_code < 200 or response.status_code >= 300:
            return False
        
        # Don't cache responses with certain headers
        cache_control = response.headers.get("cache-control", "").lower()
        if "no-cache" in cache_control or "no-store" in cache_control:
            return False
        
        return True
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        Process the request and handle caching.
        
        Args:
            request: FastAPI request object
            call_next: Next middleware/handler in chain
            
        Returns:
            Response object
        """
        # Check if this request should be cached
        cache_config = self._should_cache_request(request)
        if not cache_config or not cache_service.is_available():
            return await call_next(request)
        
        # Read request body for POST requests if needed
        body = None
        if request.method == "POST" and cache_config.get("cache_body", False):
            body = await request.body()
        
        # Generate cache key
        cache_key = self._generate_cache_key(request, cache_config, body)
        
        # Try to get cached response
        cached_response = cache_service.get(cache_key)
        if cached_response is not None:
            # Return cached response
            return JSONResponse(
                content=cached_response["content"],
                status_code=cached_response["status_code"],
                headers={
                    **cached_response.get("headers", {}),
                    "X-Cache": "HIT"
                }
            )
        
        # Process request normally
        response = await call_next(request)
        
        # Cache the response if it's cacheable
        if self._is_cacheable_response(response):
            try:
                # Read response content
                if hasattr(response, 'body'):
                    content = json.loads(response.body.decode())
                elif isinstance(response, JSONResponse):
                    content = response.body
                else:
                    # For other response types, try to extract content
                    content = None
                
                if content is not None:
                    # Prepare cache data
                    cache_data = {
                        "content": content,
                        "status_code": response.status_code,
                        "headers": dict(response.headers)
                    }
                    
                    # Cache the response
                    ttl = cache_config.get("ttl", self.default_ttl)
                    cache_service.set(cache_key, cache_data, ttl)
                    
                    # Add cache header
                    response.headers["X-Cache"] = "MISS"
                
            except Exception as e:
                # Log error but don't fail the request
                print(f"Error caching response: {e}")
        
        return response


def create_cache_middleware(
    default_ttl: int = 300,
    custom_patterns: Optional[Dict[str, Dict[str, Any]]] = None
) -> APICacheMiddleware:
    """
    Factory function to create cache middleware with custom configuration.
    
    Args:
        default_ttl: Default cache TTL in seconds
        custom_patterns: Custom cache patterns to add/override
        
    Returns:
        Configured APICacheMiddleware instance
    """
    return lambda app: APICacheMiddleware(
        app, 
        default_ttl=default_ttl, 
        cache_patterns=custom_patterns
    )


# Cache invalidation helpers for specific endpoints
class APICacheInvalidator:
    """Helper class for invalidating API response caches."""
    
    @staticmethod
    def invalidate_categories():
        """Invalidate category-related API caches."""
        cache_service.delete_pattern("api_response:GET:/api/v1/categories*")
    
    @staticmethod
    def invalidate_stats():
        """Invalidate statistics API caches."""
        cache_service.delete_pattern("api_response:GET:/api/v1/admin/stats*")
    
    @staticmethod
    def invalidate_complaints():
        """Invalidate complaint listing API caches."""
        cache_service.delete_pattern("api_response:GET:/api/v1/complaints*")
    
    @staticmethod
    def invalidate_all():
        """Invalidate all API response caches."""
        cache_service.delete_pattern("api_response:*")