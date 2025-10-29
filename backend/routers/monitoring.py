"""
Monitoring and health check endpoints.

This module provides comprehensive monitoring endpoints for:
- Health checks
- Performance metrics
- Error tracking
- System status
"""

from fastapi import APIRouter, HTTPException, Query, Depends
from fastapi.responses import JSONResponse
from typing import Dict, Any, Optional, List
from datetime import datetime
import asyncio

from services.health_service import health_service
from services.monitoring_service import get_metrics_summary, performance_monitor
from services.error_tracking_service import get_error_summary, get_error_details, error_tracker
from utils.logging_config import get_logger

logger = get_logger(__name__)

router = APIRouter()

@router.get(
    "/health",
    tags=["Monitoring"],
    summary="Comprehensive Health Check",
    description="Get detailed health status of all system components",
    responses={
        200: {
            "description": "System is healthy",
            "content": {
                "application/json": {
                    "example": {
                        "status": "healthy",
                        "timestamp": "2024-01-01T12:00:00Z",
                        "version": "1.0.0",
                        "uptime_seconds": 3600,
                        "total_check_duration_ms": 150.5,
                        "services": {
                            "database": {
                                "status": "healthy",
                                "message": "Database is healthy",
                                "details": {
                                    "connectivity_time_ms": 25.3,
                                    "query_time_ms": 45.2
                                },
                                "duration_ms": 70.5
                            }
                        }
                    }
                }
            }
        },
        503: {
            "description": "System is unhealthy",
            "content": {
                "application/json": {
                    "example": {
                        "status": "unhealthy",
                        "timestamp": "2024-01-01T12:00:00Z",
                        "version": "1.0.0",
                        "services": {
                            "database": {
                                "status": "unhealthy",
                                "message": "Database connection failed",
                                "error": "Connection timeout"
                            }
                        }
                    }
                }
            }
        }
    }
)
async def comprehensive_health_check():
    """
    Perform comprehensive health check of all system components.
    
    This endpoint checks:
    - Database connectivity and performance
    - Cache service availability
    - File storage accessibility
    - System resource usage
    
    Returns detailed status information for monitoring and alerting systems.
    """
    try:
        health_status = await health_service.check_all()
        
        if health_status["status"] == "healthy":
            return health_status
        else:
            return JSONResponse(
                status_code=503,
                content=health_status
            )
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "message": "Health check system failure",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        )

@router.get(
    "/health/{service}",
    tags=["Monitoring"],
    summary="Service-Specific Health Check",
    description="Check health of a specific service component"
)
async def service_health_check(service: str):
    """
    Check health of a specific service.
    
    Available services:
    - database: Database connectivity and performance
    - cache: Cache service availability and performance
    - storage: File storage accessibility
    - system: System resource usage
    """
    try:
        result = await health_service.check_service(service)
        
        if "error" in result:
            raise HTTPException(status_code=404, detail=result["error"])
        
        if result.get("status") == "unhealthy":
            return JSONResponse(status_code=503, content=result)
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Service health check failed for {service}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Health check failed for service {service}"
        )

@router.get(
    "/health/history",
    tags=["Monitoring"],
    summary="Health Check History",
    description="Get recent health check history"
)
async def health_check_history(
    limit: int = Query(10, ge=1, le=100, description="Number of recent checks to return")
):
    """Get recent health check history for trend analysis."""
    try:
        history = health_service.get_health_history(limit)
        return {
            "history": history,
            "count": len(history),
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }
    except Exception as e:
        logger.error(f"Failed to get health history: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve health history")

@router.get(
    "/metrics",
    tags=["Monitoring"],
    summary="Performance Metrics",
    description="Get comprehensive performance and system metrics"
)
async def get_performance_metrics():
    """
    Get comprehensive performance and system metrics.
    
    Returns:
    - Request/response performance metrics
    - System resource usage
    - Business metrics
    - Database performance statistics
    """
    try:
        metrics = get_metrics_summary()
        return metrics
    except Exception as e:
        logger.error(f"Failed to get metrics: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve metrics")

@router.get(
    "/metrics/performance",
    tags=["Monitoring"],
    summary="Performance Summary",
    description="Get performance summary for operations"
)
async def get_performance_summary(
    minutes: int = Query(60, ge=1, le=1440, description="Time period in minutes")
):
    """Get performance summary for the specified time period."""
    try:
        summary = performance_monitor.get_performance_summary(minutes)
        return summary
    except Exception as e:
        logger.error(f"Failed to get performance summary: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve performance summary")

@router.get(
    "/errors",
    tags=["Monitoring"],
    summary="Error Summary",
    description="Get error tracking summary and statistics"
)
async def get_error_tracking_summary(
    hours: int = Query(24, ge=1, le=168, description="Time period in hours")
):
    """
    Get error tracking summary for the specified time period.
    
    Returns:
    - Total error count
    - Error rate
    - Errors by type and severity
    - Top errors by frequency
    """
    try:
        summary = get_error_summary(hours)
        return summary
    except Exception as e:
        logger.error(f"Failed to get error summary: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve error summary")

@router.get(
    "/errors/{fingerprint}",
    tags=["Monitoring"],
    summary="Error Details",
    description="Get detailed information about a specific error"
)
async def get_error_detail(fingerprint: str):
    """Get detailed information about a specific error by fingerprint."""
    try:
        details = get_error_details(fingerprint)
        
        if details is None:
            raise HTTPException(
                status_code=404,
                detail=f"Error with fingerprint {fingerprint} not found"
            )
        
        return details
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get error details: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve error details")

@router.get(
    "/alerts/rules",
    tags=["Monitoring"],
    summary="Alert Rules",
    description="Get configured alert rules"
)
async def get_alert_rules():
    """Get all configured alert rules for error monitoring."""
    try:
        rules = error_tracker.get_alert_rules()
        return {
            "rules": rules,
            "count": len(rules),
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }
    except Exception as e:
        logger.error(f"Failed to get alert rules: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve alert rules")

@router.get(
    "/status",
    tags=["Monitoring"],
    summary="System Status Overview",
    description="Get high-level system status overview"
)
async def get_system_status():
    """
    Get high-level system status overview.
    
    Provides a quick summary of:
    - Overall system health
    - Recent error rates
    - Performance indicators
    - Service availability
    """
    try:
        # Get health status (but don't wait too long)
        health_task = asyncio.create_task(health_service.check_all())
        
        # Get other metrics
        error_summary = get_error_summary(1)  # Last hour
        perf_summary = performance_monitor.get_performance_summary(60)  # Last hour
        
        # Wait for health check with timeout
        try:
            health_status = await asyncio.wait_for(health_task, timeout=5.0)
        except asyncio.TimeoutError:
            health_status = {
                "status": "unknown",
                "message": "Health check timed out",
                "services": {}
            }
        
        # Determine overall status
        overall_status = "healthy"
        if health_status["status"] in ["unhealthy", "degraded"]:
            overall_status = health_status["status"]
        elif error_summary["total_errors"] > 50:  # High error rate
            overall_status = "degraded"
        elif perf_summary["success_rate"] < 0.95:  # Low success rate
            overall_status = "degraded"
        
        return {
            "status": overall_status,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "health": {
                "status": health_status["status"],
                "services_healthy": sum(
                    1 for service in health_status.get("services", {}).values()
                    if service.get("status") == "healthy"
                ),
                "total_services": len(health_status.get("services", {}))
            },
            "errors": {
                "last_hour": error_summary["total_errors"],
                "error_rate": error_summary["error_rate"],
                "unique_errors": error_summary["unique_errors"]
            },
            "performance": {
                "success_rate": perf_summary["success_rate"],
                "avg_response_time_ms": perf_summary["avg_duration_ms"],
                "total_operations": perf_summary["total_operations"]
            }
        }
    except Exception as e:
        logger.error(f"Failed to get system status: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve system status")

@router.get(
    "/ping",
    tags=["Monitoring"],
    summary="Simple Ping",
    description="Simple ping endpoint for basic availability checks"
)
async def ping():
    """Simple ping endpoint for load balancers and basic monitoring."""
    return {
        "status": "ok",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "version": "1.0.0"
    }