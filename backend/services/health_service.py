"""
Comprehensive health check service for system monitoring.

This service provides detailed health checks for all system components
and dependencies, with configurable thresholds and alerting capabilities.
"""

import time
import asyncio
import os
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass
from enum import Enum
import logging
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from db import SessionLocal
from services.cache_service import cache_service
from utils.logging_config import get_logger

logger = get_logger(__name__)

class HealthStatus(Enum):
    """Health status levels."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"

@dataclass
class HealthCheckResult:
    """Result of a health check."""
    name: str
    status: HealthStatus
    message: str
    details: Dict[str, Any]
    duration_ms: float
    timestamp: datetime
    error: Optional[str] = None

class HealthChecker:
    """Base class for health checkers."""
    
    def __init__(self, name: str, timeout: float = 5.0):
        self.name = name
        self.timeout = timeout
    
    async def check(self) -> HealthCheckResult:
        """Perform the health check."""
        start_time = time.time()
        
        try:
            result = await asyncio.wait_for(self._check_impl(), timeout=self.timeout)
            duration_ms = (time.time() - start_time) * 1000
            
            return HealthCheckResult(
                name=self.name,
                status=result.get("status", HealthStatus.UNKNOWN),
                message=result.get("message", "Health check completed"),
                details=result.get("details", {}),
                duration_ms=duration_ms,
                timestamp=datetime.utcnow()
            )
        except asyncio.TimeoutError:
            duration_ms = (time.time() - start_time) * 1000
            return HealthCheckResult(
                name=self.name,
                status=HealthStatus.UNHEALTHY,
                message=f"Health check timed out after {self.timeout}s",
                details={"timeout": self.timeout},
                duration_ms=duration_ms,
                timestamp=datetime.utcnow(),
                error="timeout"
            )
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            logger.error(f"Health check failed for {self.name}: {e}")
            return HealthCheckResult(
                name=self.name,
                status=HealthStatus.UNHEALTHY,
                message=f"Health check failed: {str(e)}",
                details={"error_type": type(e).__name__},
                duration_ms=duration_ms,
                timestamp=datetime.utcnow(),
                error=str(e)
            )
    
    async def _check_impl(self) -> Dict[str, Any]:
        """Implementation of the health check. Override in subclasses."""
        raise NotImplementedError

class DatabaseHealthChecker(HealthChecker):
    """Health checker for database connectivity and performance."""
    
    def __init__(self):
        super().__init__("database", timeout=10.0)
    
    async def _check_impl(self) -> Dict[str, Any]:
        """Check database health."""
        db_session = SessionLocal()
        
        try:
            # Test basic connectivity
            start_time = time.time()
            result = db_session.execute(text("SELECT 1 as test"))
            connectivity_time = (time.time() - start_time) * 1000
            
            # Test a simple query
            start_time = time.time()
            db_session.execute(text("SELECT COUNT(*) FROM reports"))
            query_time = (time.time() - start_time) * 1000
            
            # Check connection pool status
            pool = db_session.bind.pool
            pool_status = {
                "size": pool.size(),
                "checked_in": pool.checkedin(),
                "checked_out": pool.checkedout(),
                "overflow": pool.overflow(),
                "invalid": pool.invalid()
            }
            
            # Determine status based on performance
            if connectivity_time > 5000 or query_time > 10000:
                status = HealthStatus.DEGRADED
                message = "Database responding slowly"
            else:
                status = HealthStatus.HEALTHY
                message = "Database is healthy"
            
            return {
                "status": status,
                "message": message,
                "details": {
                    "connectivity_time_ms": connectivity_time,
                    "query_time_ms": query_time,
                    "pool_status": pool_status,
                    "database_url": str(db_session.bind.url).split("@")[-1] if "@" in str(db_session.bind.url) else "local"
                }
            }
            
        except SQLAlchemyError as e:
            return {
                "status": HealthStatus.UNHEALTHY,
                "message": f"Database error: {str(e)}",
                "details": {"error_type": type(e).__name__}
            }
        finally:
            db_session.close()

class CacheHealthChecker(HealthChecker):
    """Health checker for cache service."""
    
    def __init__(self):
        super().__init__("cache", timeout=5.0)
    
    async def _check_impl(self) -> Dict[str, Any]:
        """Check cache service health."""
        if not cache_service.is_available():
            return {
                "status": HealthStatus.UNHEALTHY,
                "message": "Cache service is not available",
                "details": {"available": False}
            }
        
        try:
            # Test cache operations
            test_key = "health_check_test"
            test_value = f"test_{int(time.time())}"
            
            # Test set operation
            start_time = time.time()
            await cache_service.set(test_key, test_value, ttl=60)
            set_time = (time.time() - start_time) * 1000
            
            # Test get operation
            start_time = time.time()
            retrieved_value = await cache_service.get(test_key)
            get_time = (time.time() - start_time) * 1000
            
            # Test delete operation
            start_time = time.time()
            await cache_service.delete(test_key)
            delete_time = (time.time() - start_time) * 1000
            
            # Verify operations worked
            if retrieved_value != test_value:
                return {
                    "status": HealthStatus.UNHEALTHY,
                    "message": "Cache operations failed - data integrity issue",
                    "details": {"expected": test_value, "retrieved": retrieved_value}
                }
            
            # Check performance
            if set_time > 1000 or get_time > 1000:
                status = HealthStatus.DEGRADED
                message = "Cache responding slowly"
            else:
                status = HealthStatus.HEALTHY
                message = "Cache is healthy"
            
            return {
                "status": status,
                "message": message,
                "details": {
                    "set_time_ms": set_time,
                    "get_time_ms": get_time,
                    "delete_time_ms": delete_time,
                    "available": True
                }
            }
            
        except Exception as e:
            return {
                "status": HealthStatus.UNHEALTHY,
                "message": f"Cache operations failed: {str(e)}",
                "details": {"error_type": type(e).__name__}
            }

class StorageHealthChecker(HealthChecker):
    """Health checker for file storage system."""
    
    def __init__(self):
        super().__init__("storage", timeout=5.0)
    
    async def _check_impl(self) -> Dict[str, Any]:
        """Check storage system health."""
        uploads_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "uploads")
        
        try:
            # Check if uploads directory exists and is writable
            if not os.path.exists(uploads_dir):
                os.makedirs(uploads_dir, exist_ok=True)
            
            # Test write operation
            test_file = os.path.join(uploads_dir, "health_check_test.txt")
            test_content = f"health_check_{int(time.time())}"
            
            start_time = time.time()
            with open(test_file, 'w') as f:
                f.write(test_content)
            write_time = (time.time() - start_time) * 1000
            
            # Test read operation
            start_time = time.time()
            with open(test_file, 'r') as f:
                read_content = f.read()
            read_time = (time.time() - start_time) * 1000
            
            # Clean up test file
            os.remove(test_file)
            
            # Verify operations
            if read_content != test_content:
                return {
                    "status": HealthStatus.UNHEALTHY,
                    "message": "Storage operations failed - data integrity issue",
                    "details": {"expected": test_content, "read": read_content}
                }
            
            # Get storage statistics
            stat = os.statvfs(uploads_dir)
            free_space = stat.f_bavail * stat.f_frsize
            total_space = stat.f_blocks * stat.f_frsize
            used_space = total_space - free_space
            usage_percent = (used_space / total_space) * 100 if total_space > 0 else 0
            
            # Check disk usage
            if usage_percent > 95:
                status = HealthStatus.UNHEALTHY
                message = "Storage critically low"
            elif usage_percent > 85:
                status = HealthStatus.DEGRADED
                message = "Storage usage high"
            else:
                status = HealthStatus.HEALTHY
                message = "Storage is healthy"
            
            return {
                "status": status,
                "message": message,
                "details": {
                    "write_time_ms": write_time,
                    "read_time_ms": read_time,
                    "free_space_bytes": free_space,
                    "total_space_bytes": total_space,
                    "usage_percent": usage_percent,
                    "uploads_dir": uploads_dir
                }
            }
            
        except Exception as e:
            return {
                "status": HealthStatus.UNHEALTHY,
                "message": f"Storage operations failed: {str(e)}",
                "details": {"error_type": type(e).__name__, "uploads_dir": uploads_dir}
            }

class SystemHealthChecker(HealthChecker):
    """Health checker for system resources."""
    
    def __init__(self):
        super().__init__("system", timeout=3.0)
    
    async def _check_impl(self) -> Dict[str, Any]:
        """Check system resource health."""
        try:
            import psutil
            
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            
            # Memory usage
            memory = psutil.virtual_memory()
            
            # Disk usage
            disk = psutil.disk_usage('/')
            
            # Load average (Unix-like systems)
            load_avg = None
            try:
                load_avg = os.getloadavg()
            except (AttributeError, OSError):
                pass  # Not available on Windows
            
            # Determine status based on resource usage
            issues = []
            if cpu_percent > 90:
                issues.append("High CPU usage")
            if memory.percent > 90:
                issues.append("High memory usage")
            if disk.percent > 95:
                issues.append("Low disk space")
            
            if issues:
                if cpu_percent > 95 or memory.percent > 95 or disk.percent > 98:
                    status = HealthStatus.UNHEALTHY
                    message = f"Critical resource issues: {', '.join(issues)}"
                else:
                    status = HealthStatus.DEGRADED
                    message = f"Resource issues: {', '.join(issues)}"
            else:
                status = HealthStatus.HEALTHY
                message = "System resources are healthy"
            
            details = {
                "cpu_percent": cpu_percent,
                "memory_percent": memory.percent,
                "memory_used_bytes": memory.used,
                "memory_available_bytes": memory.available,
                "disk_percent": disk.percent,
                "disk_free_bytes": disk.free,
                "disk_total_bytes": disk.total
            }
            
            if load_avg:
                details["load_average"] = {
                    "1min": load_avg[0],
                    "5min": load_avg[1],
                    "15min": load_avg[2]
                }
            
            return {
                "status": status,
                "message": message,
                "details": details
            }
            
        except ImportError:
            return {
                "status": HealthStatus.UNKNOWN,
                "message": "System monitoring not available (psutil not installed)",
                "details": {}
            }
        except Exception as e:
            return {
                "status": HealthStatus.UNHEALTHY,
                "message": f"System check failed: {str(e)}",
                "details": {"error_type": type(e).__name__}
            }

class HealthService:
    """Comprehensive health monitoring service."""
    
    def __init__(self):
        self.checkers = {
            "database": DatabaseHealthChecker(),
            "cache": CacheHealthChecker(),
            "storage": StorageHealthChecker(),
            "system": SystemHealthChecker()
        }
        self._last_check_results: Dict[str, HealthCheckResult] = {}
        self._check_history: List[Dict[str, Any]] = []
        self.max_history = 100
    
    async def check_all(self) -> Dict[str, Any]:
        """Run all health checks and return comprehensive status."""
        start_time = time.time()
        
        # Run all checks concurrently
        tasks = {
            name: checker.check()
            for name, checker in self.checkers.items()
        }
        
        results = {}
        for name, task in tasks.items():
            try:
                result = await task
                results[name] = result
                self._last_check_results[name] = result
            except Exception as e:
                logger.error(f"Health check failed for {name}: {e}")
                results[name] = HealthCheckResult(
                    name=name,
                    status=HealthStatus.UNHEALTHY,
                    message=f"Health check failed: {str(e)}",
                    details={"error_type": type(e).__name__},
                    duration_ms=0,
                    timestamp=datetime.utcnow(),
                    error=str(e)
                )
        
        # Determine overall health
        overall_status = self._determine_overall_status(results)
        total_duration = (time.time() - start_time) * 1000
        
        # Create response
        response = {
            "status": overall_status.value,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "version": "1.0.0",
            "uptime_seconds": self._get_uptime(),
            "total_check_duration_ms": total_duration,
            "services": {
                name: {
                    "status": result.status.value,
                    "message": result.message,
                    "details": result.details,
                    "duration_ms": result.duration_ms,
                    "error": result.error
                }
                for name, result in results.items()
            }
        }
        
        # Add to history
        self._add_to_history(response)
        
        return response
    
    async def check_service(self, service_name: str) -> Dict[str, Any]:
        """Check health of a specific service."""
        if service_name not in self.checkers:
            return {
                "error": f"Unknown service: {service_name}",
                "available_services": list(self.checkers.keys())
            }
        
        result = await self.checkers[service_name].check()
        self._last_check_results[service_name] = result
        
        return {
            "service": service_name,
            "status": result.status.value,
            "message": result.message,
            "details": result.details,
            "duration_ms": result.duration_ms,
            "timestamp": result.timestamp.isoformat() + "Z",
            "error": result.error
        }
    
    def get_last_results(self) -> Dict[str, Any]:
        """Get the last health check results."""
        if not self._last_check_results:
            return {"message": "No health checks performed yet"}
        
        overall_status = self._determine_overall_status(self._last_check_results)
        
        return {
            "status": overall_status.value,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "services": {
                name: {
                    "status": result.status.value,
                    "message": result.message,
                    "last_checked": result.timestamp.isoformat() + "Z",
                    "duration_ms": result.duration_ms
                }
                for name, result in self._last_check_results.items()
            }
        }
    
    def get_health_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent health check history."""
        return self._check_history[-limit:] if self._check_history else []
    
    def _determine_overall_status(self, results: Dict[str, HealthCheckResult]) -> HealthStatus:
        """Determine overall system health from individual check results."""
        if not results:
            return HealthStatus.UNKNOWN
        
        statuses = [result.status for result in results.values()]
        
        # If any critical service is unhealthy, system is unhealthy
        critical_services = ["database"]  # Define critical services
        for service_name in critical_services:
            if service_name in results and results[service_name].status == HealthStatus.UNHEALTHY:
                return HealthStatus.UNHEALTHY
        
        # If any service is unhealthy, system is degraded
        if HealthStatus.UNHEALTHY in statuses:
            return HealthStatus.DEGRADED
        
        # If any service is degraded, system is degraded
        if HealthStatus.DEGRADED in statuses:
            return HealthStatus.DEGRADED
        
        # If all services are healthy, system is healthy
        if all(status == HealthStatus.HEALTHY for status in statuses):
            return HealthStatus.HEALTHY
        
        return HealthStatus.UNKNOWN
    
    def _get_uptime(self) -> int:
        """Get application uptime in seconds."""
        # This would typically be set during application startup
        try:
            from main import app
            start_time = getattr(app.state, 'start_time', time.time())
            return int(time.time() - start_time)
        except:
            return 0
    
    def _add_to_history(self, health_check: Dict[str, Any]) -> None:
        """Add health check result to history."""
        self._check_history.append({
            "timestamp": health_check["timestamp"],
            "status": health_check["status"],
            "duration_ms": health_check["total_check_duration_ms"],
            "services": {
                name: service["status"]
                for name, service in health_check["services"].items()
            }
        })
        
        # Keep only recent history
        if len(self._check_history) > self.max_history:
            self._check_history = self._check_history[-self.max_history:]

# Global health service instance
health_service = HealthService()