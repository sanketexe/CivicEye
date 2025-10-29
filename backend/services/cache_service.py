"""
Redis caching service for performance optimization.
"""

import json
import pickle
from typing import Any, Optional, Union, Dict, List
from datetime import timedelta
import redis
import os
from functools import wraps
import hashlib


class CacheService:
    """Redis-based caching service for frequently accessed data."""
    
    def __init__(self):
        """Initialize Redis connection."""
        self.redis_url = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
        self.redis_client = None
        self._connect()
    
    def _connect(self):
        """Establish Redis connection with fallback handling."""
        try:
            self.redis_client = redis.from_url(
                self.redis_url,
                decode_responses=False,  # We'll handle encoding ourselves
                socket_connect_timeout=5,
                socket_timeout=5,
                retry_on_timeout=True,
                health_check_interval=30
            )
            # Test connection
            self.redis_client.ping()
            print("✓ Redis connection established")
        except (redis.ConnectionError, redis.TimeoutError) as e:
            print(f"⚠ Redis connection failed: {e}")
            print("⚠ Caching will be disabled")
            self.redis_client = None
    
    def is_available(self) -> bool:
        """Check if Redis is available."""
        if not self.redis_client:
            return False
        try:
            self.redis_client.ping()
            return True
        except:
            return False
    
    def _serialize_key(self, key: str) -> str:
        """Create a consistent cache key."""
        return f"civiceye:{key}"
    
    def _serialize_value(self, value: Any) -> bytes:
        """Serialize value for storage."""
        if isinstance(value, (dict, list)):
            return json.dumps(value, default=str).encode('utf-8')
        elif isinstance(value, (str, int, float, bool)):
            return json.dumps(value).encode('utf-8')
        else:
            # Use pickle for complex objects
            return pickle.dumps(value)
    
    def _deserialize_value(self, value: bytes) -> Any:
        """Deserialize value from storage."""
        try:
            # Try JSON first
            return json.loads(value.decode('utf-8'))
        except (json.JSONDecodeError, UnicodeDecodeError):
            # Fall back to pickle
            return pickle.loads(value)
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        if not self.is_available():
            return None
        
        try:
            cache_key = self._serialize_key(key)
            value = self.redis_client.get(cache_key)
            if value is None:
                return None
            return self._deserialize_value(value)
        except Exception as e:
            print(f"Cache get error for key {key}: {e}")
            return None
    
    def set(self, key: str, value: Any, ttl: Optional[Union[int, timedelta]] = None) -> bool:
        """Set value in cache with optional TTL."""
        if not self.is_available():
            return False
        
        try:
            cache_key = self._serialize_key(key)
            serialized_value = self._serialize_value(value)
            
            if ttl:
                if isinstance(ttl, timedelta):
                    ttl = int(ttl.total_seconds())
                return self.redis_client.setex(cache_key, ttl, serialized_value)
            else:
                return self.redis_client.set(cache_key, serialized_value)
        except Exception as e:
            print(f"Cache set error for key {key}: {e}")
            return False
    
    def delete(self, key: str) -> bool:
        """Delete value from cache."""
        if not self.is_available():
            return False
        
        try:
            cache_key = self._serialize_key(key)
            return bool(self.redis_client.delete(cache_key))
        except Exception as e:
            print(f"Cache delete error for key {key}: {e}")
            return False
    
    def delete_pattern(self, pattern: str) -> int:
        """Delete all keys matching pattern."""
        if not self.is_available():
            return 0
        
        try:
            cache_pattern = self._serialize_key(pattern)
            keys = self.redis_client.keys(cache_pattern)
            if keys:
                return self.redis_client.delete(*keys)
            return 0
        except Exception as e:
            print(f"Cache delete pattern error for pattern {pattern}: {e}")
            return 0
    
    def exists(self, key: str) -> bool:
        """Check if key exists in cache."""
        if not self.is_available():
            return False
        
        try:
            cache_key = self._serialize_key(key)
            return bool(self.redis_client.exists(cache_key))
        except Exception as e:
            print(f"Cache exists error for key {key}: {e}")
            return False
    
    def increment(self, key: str, amount: int = 1) -> Optional[int]:
        """Increment a numeric value in cache."""
        if not self.is_available():
            return None
        
        try:
            cache_key = self._serialize_key(key)
            return self.redis_client.incrby(cache_key, amount)
        except Exception as e:
            print(f"Cache increment error for key {key}: {e}")
            return None
    
    def expire(self, key: str, ttl: Union[int, timedelta]) -> bool:
        """Set expiration time for existing key."""
        if not self.is_available():
            return False
        
        try:
            cache_key = self._serialize_key(key)
            if isinstance(ttl, timedelta):
                ttl = int(ttl.total_seconds())
            return bool(self.redis_client.expire(cache_key, ttl))
        except Exception as e:
            print(f"Cache expire error for key {key}: {e}")
            return False
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        if not self.is_available():
            return {"status": "unavailable"}
        
        try:
            info = self.redis_client.info()
            return {
                "status": "available",
                "connected_clients": info.get("connected_clients", 0),
                "used_memory": info.get("used_memory_human", "0B"),
                "keyspace_hits": info.get("keyspace_hits", 0),
                "keyspace_misses": info.get("keyspace_misses", 0),
                "total_commands_processed": info.get("total_commands_processed", 0)
            }
        except Exception as e:
            return {"status": "error", "error": str(e)}


# Global cache service instance
cache_service = CacheService()


def cache_key_generator(*args, **kwargs) -> str:
    """Generate a consistent cache key from function arguments."""
    key_parts = []
    
    # Add positional arguments
    for arg in args:
        if hasattr(arg, '__dict__'):
            # Skip complex objects like database sessions
            continue
        key_parts.append(str(arg))
    
    # Add keyword arguments
    for k, v in sorted(kwargs.items()):
        if hasattr(v, '__dict__'):
            # Skip complex objects
            continue
        key_parts.append(f"{k}:{v}")
    
    # Create hash of the key parts
    key_string = "|".join(key_parts)
    return hashlib.md5(key_string.encode()).hexdigest()


def cached(ttl: Union[int, timedelta] = 300, key_prefix: str = ""):
    """
    Decorator for caching function results.
    
    Args:
        ttl: Time to live in seconds or timedelta
        key_prefix: Prefix for cache key
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Generate cache key
            func_key = f"{key_prefix}:{func.__name__}" if key_prefix else func.__name__
            arg_key = cache_key_generator(*args, **kwargs)
            cache_key = f"{func_key}:{arg_key}"
            
            # Try to get from cache
            cached_result = cache_service.get(cache_key)
            if cached_result is not None:
                return cached_result
            
            # Execute function and cache result
            result = func(*args, **kwargs)
            cache_service.set(cache_key, result, ttl)
            return result
        
        # Add cache management methods to the function
        wrapper.cache_clear = lambda: cache_service.delete_pattern(f"{key_prefix}:{func.__name__}:*" if key_prefix else f"{func.__name__}:*")
        wrapper.cache_info = lambda: {"cache_available": cache_service.is_available()}
        
        return wrapper
    return decorator


# Predefined cache keys for common data
class CacheKeys:
    """Predefined cache keys for consistent caching."""
    
    # Categories
    CATEGORIES_ALL = "categories:all"
    CATEGORIES_ACTIVE = "categories:active"
    
    # Statistics
    COMPLAINT_STATS = "stats:complaints"
    CATEGORY_STATS = "stats:categories"
    STATUS_STATS = "stats:status"
    
    # User data
    USER_PROFILE = "user:profile:{user_id}"
    USER_COMPLAINTS = "user:complaints:{user_id}"
    
    # Location data
    GEOCODE_RESULT = "geocode:{address_hash}"
    REVERSE_GEOCODE = "reverse_geocode:{lat}:{lon}"
    
    # API responses
    API_RESPONSE = "api:{endpoint}:{params_hash}"
    
    @staticmethod
    def user_profile(user_id: str) -> str:
        return CacheKeys.USER_PROFILE.format(user_id=user_id)
    
    @staticmethod
    def user_complaints(user_id: str) -> str:
        return CacheKeys.USER_COMPLAINTS.format(user_id=user_id)
    
    @staticmethod
    def geocode_result(address: str) -> str:
        address_hash = hashlib.md5(address.encode()).hexdigest()
        return CacheKeys.GEOCODE_RESULT.format(address_hash=address_hash)
    
    @staticmethod
    def reverse_geocode(lat: float, lon: float) -> str:
        return CacheKeys.REVERSE_GEOCODE.format(lat=round(lat, 6), lon=round(lon, 6))
    
    @staticmethod
    def api_response(endpoint: str, params: Dict) -> str:
        params_str = json.dumps(params, sort_keys=True)
        params_hash = hashlib.md5(params_str.encode()).hexdigest()
        return CacheKeys.API_RESPONSE.format(endpoint=endpoint, params_hash=params_hash)


# Cache invalidation helpers
class CacheInvalidator:
    """Helper class for cache invalidation patterns."""
    
    @staticmethod
    def invalidate_user_data(user_id: str):
        """Invalidate all cached data for a user."""
        cache_service.delete_pattern(f"user:{user_id}:*")
    
    @staticmethod
    def invalidate_complaint_data(complaint_id: str):
        """Invalidate cached data related to a complaint."""
        cache_service.delete_pattern(f"complaint:{complaint_id}:*")
        cache_service.delete(CacheKeys.COMPLAINT_STATS)
        cache_service.delete(CacheKeys.STATUS_STATS)
    
    @staticmethod
    def invalidate_category_data():
        """Invalidate cached category data."""
        cache_service.delete(CacheKeys.CATEGORIES_ALL)
        cache_service.delete(CacheKeys.CATEGORIES_ACTIVE)
        cache_service.delete(CacheKeys.CATEGORY_STATS)
    
    @staticmethod
    def invalidate_stats():
        """Invalidate all cached statistics."""
        cache_service.delete_pattern("stats:*")