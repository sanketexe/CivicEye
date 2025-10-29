"""
CORS configuration utilities for different environments.
"""

import os
from typing import List, Union
from fastapi.middleware.cors import CORSMiddleware


class CORSConfig:
    """
    CORS configuration manager for different environments.
    """
    
    def __init__(self):
        self.environment = os.getenv("ENVIRONMENT", "development").lower()
        
        # Development CORS settings (permissive)
        self.development_config = {
            "allow_origins": [
                "http://localhost:3000",
                "http://localhost:5173",
                "http://localhost:8080",
                "http://127.0.0.1:3000",
                "http://127.0.0.1:5173",
                "http://127.0.0.1:8080"
            ],
            "allow_credentials": True,
            "allow_methods": ["*"],
            "allow_headers": ["*"],
            "expose_headers": [
                "X-Correlation-ID",
                "X-API-Version",
                "X-Process-Time",
                "X-RateLimit-Limit",
                "X-RateLimit-Remaining",
                "X-RateLimit-Reset"
            ]
        }
        
        # Production CORS settings (restrictive)
        self.production_config = {
            "allow_origins": self._get_production_origins(),
            "allow_credentials": True,
            "allow_methods": [
                "GET",
                "POST",
                "PUT",
                "DELETE",
                "PATCH",
                "OPTIONS"
            ],
            "allow_headers": [
                "Accept",
                "Accept-Language",
                "Content-Language",
                "Content-Type",
                "Authorization",
                "X-Requested-With",
                "X-API-Version",
                "X-Correlation-ID"
            ],
            "expose_headers": [
                "X-Correlation-ID",
                "X-API-Version",
                "X-Process-Time",
                "X-RateLimit-Limit",
                "X-RateLimit-Remaining",
                "X-RateLimit-Reset",
                "Location"
            ],
            "max_age": 86400  # 24 hours
        }
        
        # Staging CORS settings (moderate)
        self.staging_config = {
            "allow_origins": self._get_staging_origins(),
            "allow_credentials": True,
            "allow_methods": [
                "GET",
                "POST",
                "PUT",
                "DELETE",
                "PATCH",
                "OPTIONS"
            ],
            "allow_headers": [
                "Accept",
                "Accept-Language",
                "Content-Language",
                "Content-Type",
                "Authorization",
                "X-Requested-With",
                "X-API-Version",
                "X-Correlation-ID"
            ],
            "expose_headers": [
                "X-Correlation-ID",
                "X-API-Version",
                "X-Process-Time",
                "X-RateLimit-Limit",
                "X-RateLimit-Remaining",
                "X-RateLimit-Reset",
                "Location"
            ],
            "max_age": 3600  # 1 hour
        }
    
    def _get_production_origins(self) -> List[str]:
        """Get allowed origins for production environment."""
        # Get from environment variable or use defaults
        origins_env = os.getenv("CORS_ALLOWED_ORIGINS", "")
        if origins_env:
            return [origin.strip() for origin in origins_env.split(",")]
        
        # Default production origins
        return [
            "https://civiceye.com",
            "https://www.civiceye.com",
            "https://app.civiceye.com",
            "https://admin.civiceye.com"
        ]
    
    def _get_staging_origins(self) -> List[str]:
        """Get allowed origins for staging environment."""
        # Get from environment variable or use defaults
        origins_env = os.getenv("CORS_ALLOWED_ORIGINS", "")
        if origins_env:
            return [origin.strip() for origin in origins_env.split(",")]
        
        # Default staging origins
        return [
            "https://staging.civiceye.com",
            "https://staging-app.civiceye.com",
            "https://staging-admin.civiceye.com",
            "http://localhost:3000",
            "http://localhost:5173"
        ]
    
    def get_config(self) -> dict:
        """
        Get CORS configuration for current environment.
        
        Returns:
            CORS configuration dictionary
        """
        if self.environment == "production":
            return self.production_config
        elif self.environment == "staging":
            return self.staging_config
        else:
            return self.development_config
    
    def get_middleware_kwargs(self) -> dict:
        """
        Get CORS middleware keyword arguments.
        
        Returns:
            Dictionary of CORS middleware arguments
        """
        config = self.get_config()
        
        # Convert to CORSMiddleware compatible format
        return {
            "allow_origins": config["allow_origins"],
            "allow_credentials": config["allow_credentials"],
            "allow_methods": config["allow_methods"],
            "allow_headers": config["allow_headers"],
            "expose_headers": config.get("expose_headers", []),
            "max_age": config.get("max_age", 600)
        }
    
    def is_origin_allowed(self, origin: str) -> bool:
        """
        Check if origin is allowed.
        
        Args:
            origin: Origin to check
            
        Returns:
            True if origin is allowed
        """
        config = self.get_config()
        allowed_origins = config["allow_origins"]
        
        # Handle wildcard
        if "*" in allowed_origins:
            return True
        
        # Exact match
        if origin in allowed_origins:
            return True
        
        # Pattern matching for subdomains (if configured)
        for allowed_origin in allowed_origins:
            if allowed_origin.startswith("*."):
                domain = allowed_origin[2:]  # Remove *.
                if origin.endswith(f".{domain}") or origin == domain:
                    return True
        
        return False
    
    def validate_origin(self, origin: str) -> bool:
        """
        Validate origin format and security.
        
        Args:
            origin: Origin to validate
            
        Returns:
            True if origin is valid and secure
        """
        if not origin:
            return False
        
        # Check for dangerous protocols
        if origin.startswith(("javascript:", "data:", "file:")):
            return False
        
        # In production, only allow HTTPS origins (except localhost)
        if self.environment == "production":
            if not origin.startswith("https://") and not origin.startswith("http://localhost"):
                return False
        
        # Basic URL format validation
        import re
        url_pattern = r'^https?://[a-zA-Z0-9.-]+(?::[0-9]+)?$'
        if not re.match(url_pattern, origin):
            return False
        
        return True


def get_cors_middleware(app) -> CORSMiddleware:
    """
    Get configured CORS middleware for the application.
    
    Args:
        app: FastAPI application instance
        
    Returns:
        Configured CORSMiddleware
    """
    cors_config = CORSConfig()
    middleware_kwargs = cors_config.get_middleware_kwargs()
    
    return CORSMiddleware(app, **middleware_kwargs)


def add_cors_middleware(app):
    """
    Add CORS middleware to FastAPI application.
    
    Args:
        app: FastAPI application instance
    """
    cors_config = CORSConfig()
    middleware_kwargs = cors_config.get_middleware_kwargs()
    
    app.add_middleware(CORSMiddleware, **middleware_kwargs)


def get_cors_headers(origin: str = None) -> dict:
    """
    Get CORS headers for manual response handling.
    
    Args:
        origin: Request origin
        
    Returns:
        Dictionary of CORS headers
    """
    cors_config = CORSConfig()
    config = cors_config.get_config()
    
    headers = {}
    
    # Access-Control-Allow-Origin
    if origin and cors_config.is_origin_allowed(origin):
        headers["Access-Control-Allow-Origin"] = origin
    elif "*" in config["allow_origins"]:
        headers["Access-Control-Allow-Origin"] = "*"
    
    # Access-Control-Allow-Credentials
    if config["allow_credentials"]:
        headers["Access-Control-Allow-Credentials"] = "true"
    
    # Access-Control-Allow-Methods
    if isinstance(config["allow_methods"], list):
        headers["Access-Control-Allow-Methods"] = ", ".join(config["allow_methods"])
    else:
        headers["Access-Control-Allow-Methods"] = "*"
    
    # Access-Control-Allow-Headers
    if isinstance(config["allow_headers"], list):
        headers["Access-Control-Allow-Headers"] = ", ".join(config["allow_headers"])
    else:
        headers["Access-Control-Allow-Headers"] = "*"
    
    # Access-Control-Expose-Headers
    if config.get("expose_headers"):
        headers["Access-Control-Expose-Headers"] = ", ".join(config["expose_headers"])
    
    # Access-Control-Max-Age
    if config.get("max_age"):
        headers["Access-Control-Max-Age"] = str(config["max_age"])
    
    return headers


def create_preflight_response(origin: str = None):
    """
    Create preflight response for CORS.
    
    Args:
        origin: Request origin
        
    Returns:
        Response with CORS headers
    """
    from fastapi.responses import Response
    
    headers = get_cors_headers(origin)
    return Response(status_code=200, headers=headers)


# Environment-specific configurations
def get_development_cors_config():
    """Get CORS config for development."""
    return CORSConfig().development_config


def get_production_cors_config():
    """Get CORS config for production."""
    return CORSConfig().production_config


def get_staging_cors_config():
    """Get CORS config for staging."""
    return CORSConfig().staging_config