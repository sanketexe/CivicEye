"""
Performance monitoring and metrics collection service.

This service provides comprehensive monitoring capabilities including:
- Request/response metrics
- Database performance tracking
- System resource monitoring
- Custom business metrics
"""

import time
import psutil
import threading
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass, field
from collections import defaultdict, deque
from contextlib import contextmanager
import asyncio
import logging
from utils.logging_config import get_logger, log_performance

logger = get_logger(__name__)

@dataclass
class MetricPoint:
    """Individual metric data point."""
    timestamp: datetime
    value: float
    labels: Dict[str, str] = field(default_factory=dict)

@dataclass
class PerformanceMetrics:
    """Performance metrics for an operation."""
    operation: str
    duration_ms: float
    timestamp: datetime
    success: bool
    error_type: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

class MetricsCollector:
    """Collects and stores application metrics."""
    
    def __init__(self, max_points: int = 10000):
        self.max_points = max_points
        self._metrics: Dict[str, deque] = defaultdict(lambda: deque(maxlen=max_points))
        self._counters: Dict[str, int] = defaultdict(int)
        self._gauges: Dict[str, float] = defaultdict(float)
        self._histograms: Dict[str, List[float]] = defaultdict(list)
        self._lock = threading.Lock()
    
    def record_counter(self, name: str, value: int = 1, labels: Dict[str, str] = None) -> None:
        """Record a counter metric."""
        with self._lock:
            key = self._make_key(name, labels or {})
            self._counters[key] += value
            self._add_metric_point(name, value, labels or {})
    
    def record_gauge(self, name: str, value: float, labels: Dict[str, str] = None) -> None:
        """Record a gauge metric."""
        with self._lock:
            key = self._make_key(name, labels or {})
            self._gauges[key] = value
            self._add_metric_point(name, value, labels or {})
    
    def record_histogram(self, name: str, value: float, labels: Dict[str, str] = None) -> None:
        """Record a histogram metric."""
        with self._lock:
            key = self._make_key(name, labels or {})
            self._histograms[key].append(value)
            # Keep only recent values to prevent memory issues
            if len(self._histograms[key]) > 1000:
                self._histograms[key] = self._histograms[key][-1000:]
            self._add_metric_point(name, value, labels or {})
    
    def _make_key(self, name: str, labels: Dict[str, str]) -> str:
        """Create a unique key for metric with labels."""
        if not labels:
            return name
        label_str = ",".join(f"{k}={v}" for k, v in sorted(labels.items()))
        return f"{name}{{{label_str}}}"
    
    def _add_metric_point(self, name: str, value: float, labels: Dict[str, str]) -> None:
        """Add a metric point to the time series."""
        point = MetricPoint(
            timestamp=datetime.utcnow(),
            value=value,
            labels=labels
        )
        self._metrics[name].append(point)
    
    def get_counter(self, name: str, labels: Dict[str, str] = None) -> int:
        """Get current counter value."""
        key = self._make_key(name, labels or {})
        return self._counters.get(key, 0)
    
    def get_gauge(self, name: str, labels: Dict[str, str] = None) -> float:
        """Get current gauge value."""
        key = self._make_key(name, labels or {})
        return self._gauges.get(key, 0.0)
    
    def get_histogram_stats(self, name: str, labels: Dict[str, str] = None) -> Dict[str, float]:
        """Get histogram statistics."""
        key = self._make_key(name, labels or {})
        values = self._histograms.get(key, [])
        
        if not values:
            return {"count": 0, "sum": 0, "avg": 0, "min": 0, "max": 0, "p50": 0, "p95": 0, "p99": 0}
        
        sorted_values = sorted(values)
        count = len(sorted_values)
        
        return {
            "count": count,
            "sum": sum(sorted_values),
            "avg": sum(sorted_values) / count,
            "min": sorted_values[0],
            "max": sorted_values[-1],
            "p50": sorted_values[int(count * 0.5)],
            "p95": sorted_values[int(count * 0.95)],
            "p99": sorted_values[int(count * 0.99)]
        }
    
    def get_metrics_summary(self) -> Dict[str, Any]:
        """Get summary of all metrics."""
        with self._lock:
            return {
                "counters": dict(self._counters),
                "gauges": dict(self._gauges),
                "histograms": {
                    name: self.get_histogram_stats(name.split("{")[0], {})
                    for name in self._histograms.keys()
                },
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }

class PerformanceMonitor:
    """Monitor application performance and collect metrics."""
    
    def __init__(self):
        self.metrics = MetricsCollector()
        self._performance_history: deque = deque(maxlen=1000)
        self._system_metrics_enabled = True
        self._system_metrics_interval = 30  # seconds
        self._system_metrics_task = None
    
    @contextmanager
    def measure_operation(self, operation: str, **metadata):
        """Context manager to measure operation performance."""
        start_time = time.time()
        success = True
        error_type = None
        
        try:
            yield
        except Exception as e:
            success = False
            error_type = type(e).__name__
            raise
        finally:
            duration_ms = (time.time() - start_time) * 1000
            
            # Record metrics
            self.record_performance(
                operation=operation,
                duration_ms=duration_ms,
                success=success,
                error_type=error_type,
                metadata=metadata
            )
    
    def record_performance(
        self,
        operation: str,
        duration_ms: float,
        success: bool = True,
        error_type: Optional[str] = None,
        metadata: Dict[str, Any] = None
    ) -> None:
        """Record performance metrics for an operation."""
        
        perf_metric = PerformanceMetrics(
            operation=operation,
            duration_ms=duration_ms,
            timestamp=datetime.utcnow(),
            success=success,
            error_type=error_type,
            metadata=metadata or {}
        )
        
        self._performance_history.append(perf_metric)
        
        # Record to metrics collector
        labels = {"operation": operation, "success": str(success)}
        if error_type:
            labels["error_type"] = error_type
        
        self.metrics.record_histogram("operation_duration_ms", duration_ms, labels)
        self.metrics.record_counter("operation_total", 1, labels)
        
        if not success:
            self.metrics.record_counter("operation_errors_total", 1, {"operation": operation, "error_type": error_type or "unknown"})
        
        # Log performance
        log_performance(
            logger,
            operation,
            duration_ms,
            success=success,
            error_type=error_type,
            **metadata or {}
        )
    
    def get_performance_summary(self, minutes: int = 60) -> Dict[str, Any]:
        """Get performance summary for the last N minutes."""
        cutoff_time = datetime.utcnow() - timedelta(minutes=minutes)
        
        recent_metrics = [
            m for m in self._performance_history
            if m.timestamp >= cutoff_time
        ]
        
        if not recent_metrics:
            return {
                "period_minutes": minutes,
                "total_operations": 0,
                "success_rate": 0.0,
                "avg_duration_ms": 0.0,
                "operations": {}
            }
        
        # Calculate overall stats
        total_ops = len(recent_metrics)
        successful_ops = sum(1 for m in recent_metrics if m.success)
        success_rate = successful_ops / total_ops if total_ops > 0 else 0.0
        avg_duration = sum(m.duration_ms for m in recent_metrics) / total_ops
        
        # Group by operation
        operations = defaultdict(list)
        for metric in recent_metrics:
            operations[metric.operation].append(metric)
        
        operation_stats = {}
        for op_name, op_metrics in operations.items():
            op_total = len(op_metrics)
            op_successful = sum(1 for m in op_metrics if m.success)
            op_durations = [m.duration_ms for m in op_metrics]
            
            operation_stats[op_name] = {
                "total": op_total,
                "success_rate": op_successful / op_total if op_total > 0 else 0.0,
                "avg_duration_ms": sum(op_durations) / len(op_durations),
                "min_duration_ms": min(op_durations),
                "max_duration_ms": max(op_durations),
                "error_types": list(set(m.error_type for m in op_metrics if m.error_type))
            }
        
        return {
            "period_minutes": minutes,
            "total_operations": total_ops,
            "success_rate": success_rate,
            "avg_duration_ms": avg_duration,
            "operations": operation_stats,
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }
    
    def start_system_monitoring(self) -> None:
        """Start background system metrics collection."""
        if self._system_metrics_task is None:
            self._system_metrics_task = asyncio.create_task(self._collect_system_metrics())
            logger.info("Started system metrics collection")
    
    def stop_system_monitoring(self) -> None:
        """Stop background system metrics collection."""
        if self._system_metrics_task:
            self._system_metrics_task.cancel()
            self._system_metrics_task = None
            logger.info("Stopped system metrics collection")
    
    async def _collect_system_metrics(self) -> None:
        """Collect system metrics periodically."""
        while True:
            try:
                # CPU metrics
                cpu_percent = psutil.cpu_percent(interval=1)
                self.metrics.record_gauge("system_cpu_percent", cpu_percent)
                
                # Memory metrics
                memory = psutil.virtual_memory()
                self.metrics.record_gauge("system_memory_percent", memory.percent)
                self.metrics.record_gauge("system_memory_used_bytes", memory.used)
                self.metrics.record_gauge("system_memory_available_bytes", memory.available)
                
                # Disk metrics
                disk = psutil.disk_usage('/')
                self.metrics.record_gauge("system_disk_percent", disk.percent)
                self.metrics.record_gauge("system_disk_used_bytes", disk.used)
                self.metrics.record_gauge("system_disk_free_bytes", disk.free)
                
                # Network metrics (if available)
                try:
                    network = psutil.net_io_counters()
                    self.metrics.record_counter("system_network_bytes_sent", network.bytes_sent)
                    self.metrics.record_counter("system_network_bytes_recv", network.bytes_recv)
                except:
                    pass  # Network stats might not be available
                
                await asyncio.sleep(self._system_metrics_interval)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error collecting system metrics: {e}")
                await asyncio.sleep(self._system_metrics_interval)

class DatabaseMonitor:
    """Monitor database performance and health."""
    
    def __init__(self, metrics_collector: MetricsCollector):
        self.metrics = metrics_collector
    
    @contextmanager
    def measure_query(self, query_type: str, table: str = None):
        """Measure database query performance."""
        start_time = time.time()
        success = True
        error_type = None
        
        try:
            yield
        except Exception as e:
            success = False
            error_type = type(e).__name__
            raise
        finally:
            duration_ms = (time.time() - start_time) * 1000
            
            labels = {"query_type": query_type, "success": str(success)}
            if table:
                labels["table"] = table
            if error_type:
                labels["error_type"] = error_type
            
            self.metrics.record_histogram("db_query_duration_ms", duration_ms, labels)
            self.metrics.record_counter("db_query_total", 1, labels)
            
            if not success:
                self.metrics.record_counter("db_query_errors_total", 1, {
                    "query_type": query_type,
                    "table": table or "unknown",
                    "error_type": error_type or "unknown"
                })

# Global monitoring instances
performance_monitor = PerformanceMonitor()
database_monitor = DatabaseMonitor(performance_monitor.metrics)

# Convenience functions
def measure_operation(operation: str, **metadata):
    """Decorator/context manager for measuring operations."""
    return performance_monitor.measure_operation(operation, **metadata)

def measure_query(query_type: str, table: str = None):
    """Context manager for measuring database queries."""
    return database_monitor.measure_query(query_type, table)

def record_business_metric(name: str, value: float, labels: Dict[str, str] = None):
    """Record a business metric."""
    performance_monitor.metrics.record_gauge(f"business_{name}", value, labels or {})

def get_metrics_summary() -> Dict[str, Any]:
    """Get comprehensive metrics summary."""
    return {
        "performance": performance_monitor.get_performance_summary(),
        "metrics": performance_monitor.metrics.get_metrics_summary(),
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }