"""
Error tracking and alerting service.

This service provides comprehensive error tracking, analysis, and alerting
capabilities for monitoring application health and debugging issues.
"""

import time
import traceback
import hashlib
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass, field
from collections import defaultdict, deque
from enum import Enum
import logging
import asyncio
import json

from utils.logging_config import get_logger, log_error_with_context

logger = get_logger(__name__)

class ErrorSeverity(Enum):
    """Error severity levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class AlertChannel(Enum):
    """Alert delivery channels."""
    LOG = "log"
    EMAIL = "email"
    WEBHOOK = "webhook"
    CONSOLE = "console"

@dataclass
class ErrorEvent:
    """Represents an error event."""
    id: str
    timestamp: datetime
    error_type: str
    message: str
    traceback: str
    context: Dict[str, Any]
    severity: ErrorSeverity
    operation: Optional[str] = None
    user_id: Optional[str] = None
    correlation_id: Optional[str] = None
    fingerprint: Optional[str] = None
    count: int = 1
    first_seen: Optional[datetime] = None
    last_seen: Optional[datetime] = None

@dataclass
class AlertRule:
    """Configuration for error alerting."""
    name: str
    condition: Callable[[ErrorEvent], bool]
    severity: ErrorSeverity
    channels: List[AlertChannel]
    cooldown_minutes: int = 5
    max_alerts_per_hour: int = 10
    enabled: bool = True

class ErrorTracker:
    """Tracks and analyzes application errors."""
    
    def __init__(self, max_events: int = 10000):
        self.max_events = max_events
        self._events: deque = deque(maxlen=max_events)
        self._error_counts: Dict[str, int] = defaultdict(int)
        self._error_fingerprints: Dict[str, ErrorEvent] = {}
        self._alert_history: Dict[str, List[datetime]] = defaultdict(list)
        self._alert_rules: List[AlertRule] = []
        self._setup_default_rules()
    
    def track_error(
        self,
        error: Exception,
        context: Dict[str, Any] = None,
        operation: str = None,
        user_id: str = None,
        correlation_id: str = None,
        severity: ErrorSeverity = None
    ) -> ErrorEvent:
        """Track an error event."""
        
        # Generate error fingerprint for deduplication
        fingerprint = self._generate_fingerprint(error, operation)
        
        # Determine severity if not provided
        if severity is None:
            severity = self._determine_severity(error, context or {})
        
        # Check if this is a duplicate error
        if fingerprint in self._error_fingerprints:
            existing_event = self._error_fingerprints[fingerprint]
            existing_event.count += 1
            existing_event.last_seen = datetime.utcnow()
            existing_event.context.update(context or {})
            
            # Update severity if this occurrence is more severe
            if severity.value > existing_event.severity.value:
                existing_event.severity = severity
            
            event = existing_event
        else:
            # Create new error event
            event = ErrorEvent(
                id=f"error_{int(time.time() * 1000)}_{hash(fingerprint) % 10000}",
                timestamp=datetime.utcnow(),
                error_type=type(error).__name__,
                message=str(error),
                traceback=traceback.format_exc(),
                context=context or {},
                severity=severity,
                operation=operation,
                user_id=user_id,
                correlation_id=correlation_id,
                fingerprint=fingerprint,
                first_seen=datetime.utcnow(),
                last_seen=datetime.utcnow()
            )
            
            self._error_fingerprints[fingerprint] = event
        
        # Add to events list
        self._events.append(event)
        
        # Update error counts
        self._error_counts[event.error_type] += 1
        
        # Log the error with context
        log_error_with_context(
            logger,
            error,
            {
                "operation": operation,
                "user_id": user_id,
                "correlation_id": correlation_id,
                "severity": severity.value,
                "fingerprint": fingerprint,
                "count": event.count,
                **(context or {})
            },
            operation
        )
        
        # Check alert rules
        asyncio.create_task(self._check_alert_rules(event))
        
        return event
    
    def get_error_summary(self, hours: int = 24) -> Dict[str, Any]:
        """Get error summary for the specified time period."""
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)
        
        recent_events = [
            event for event in self._events
            if event.timestamp >= cutoff_time
        ]
        
        if not recent_events:
            return {
                "period_hours": hours,
                "total_errors": 0,
                "unique_errors": 0,
                "error_rate": 0.0,
                "by_type": {},
                "by_severity": {},
                "top_errors": []
            }
        
        # Group by error type
        by_type = defaultdict(int)
        by_severity = defaultdict(int)
        
        for event in recent_events:
            by_type[event.error_type] += event.count
            by_severity[event.severity.value] += event.count
        
        # Get top errors by frequency
        error_frequency = defaultdict(int)
        for event in recent_events:
            error_frequency[event.fingerprint] += event.count
        
        top_errors = []
        for fingerprint in sorted(error_frequency.keys(), key=lambda x: error_frequency[x], reverse=True)[:10]:
            event = self._error_fingerprints[fingerprint]
            top_errors.append({
                "fingerprint": fingerprint,
                "error_type": event.error_type,
                "message": event.message[:200],
                "count": event.count,
                "severity": event.severity.value,
                "first_seen": event.first_seen.isoformat() + "Z",
                "last_seen": event.last_seen.isoformat() + "Z"
            })
        
        total_errors = sum(event.count for event in recent_events)
        error_rate = total_errors / hours if hours > 0 else 0
        
        return {
            "period_hours": hours,
            "total_errors": total_errors,
            "unique_errors": len(set(event.fingerprint for event in recent_events)),
            "error_rate": error_rate,
            "by_type": dict(by_type),
            "by_severity": dict(by_severity),
            "top_errors": top_errors,
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }
    
    def get_error_details(self, fingerprint: str) -> Optional[Dict[str, Any]]:
        """Get detailed information about a specific error."""
        if fingerprint not in self._error_fingerprints:
            return None
        
        event = self._error_fingerprints[fingerprint]
        
        return {
            "id": event.id,
            "fingerprint": fingerprint,
            "error_type": event.error_type,
            "message": event.message,
            "traceback": event.traceback,
            "severity": event.severity.value,
            "count": event.count,
            "first_seen": event.first_seen.isoformat() + "Z",
            "last_seen": event.last_seen.isoformat() + "Z",
            "context": event.context,
            "operation": event.operation,
            "user_id": event.user_id,
            "correlation_id": event.correlation_id
        }
    
    def add_alert_rule(self, rule: AlertRule) -> None:
        """Add a new alert rule."""
        self._alert_rules.append(rule)
        logger.info(f"Added alert rule: {rule.name}")
    
    def remove_alert_rule(self, rule_name: str) -> bool:
        """Remove an alert rule by name."""
        for i, rule in enumerate(self._alert_rules):
            if rule.name == rule_name:
                del self._alert_rules[i]
                logger.info(f"Removed alert rule: {rule_name}")
                return True
        return False
    
    def get_alert_rules(self) -> List[Dict[str, Any]]:
        """Get all configured alert rules."""
        return [
            {
                "name": rule.name,
                "severity": rule.severity.value,
                "channels": [channel.value for channel in rule.channels],
                "cooldown_minutes": rule.cooldown_minutes,
                "max_alerts_per_hour": rule.max_alerts_per_hour,
                "enabled": rule.enabled
            }
            for rule in self._alert_rules
        ]
    
    def _generate_fingerprint(self, error: Exception, operation: str = None) -> str:
        """Generate a unique fingerprint for error deduplication."""
        # Use error type, message, and operation to create fingerprint
        content = f"{type(error).__name__}:{str(error)}"
        if operation:
            content += f":{operation}"
        
        # Also include the first few lines of traceback for more specificity
        tb_lines = traceback.format_exc().split('\n')
        relevant_lines = [line for line in tb_lines if 'File "' in line and 'line' in line][:3]
        if relevant_lines:
            content += ":" + "|".join(relevant_lines)
        
        return hashlib.md5(content.encode()).hexdigest()
    
    def _determine_severity(self, error: Exception, context: Dict[str, Any]) -> ErrorSeverity:
        """Determine error severity based on error type and context."""
        
        # Critical errors
        if isinstance(error, (SystemExit, KeyboardInterrupt, MemoryError)):
            return ErrorSeverity.CRITICAL
        
        # Database errors are typically high severity
        if "database" in str(error).lower() or "sql" in str(error).lower():
            return ErrorSeverity.HIGH
        
        # Authentication/authorization errors
        if "auth" in str(error).lower() or "permission" in str(error).lower():
            return ErrorSeverity.MEDIUM
        
        # Validation errors are typically low severity
        if "validation" in str(error).lower() or isinstance(error, ValueError):
            return ErrorSeverity.LOW
        
        # File/IO errors
        if isinstance(error, (IOError, OSError, FileNotFoundError)):
            return ErrorSeverity.MEDIUM
        
        # Network errors
        if "connection" in str(error).lower() or "timeout" in str(error).lower():
            return ErrorSeverity.MEDIUM
        
        # Default to medium severity
        return ErrorSeverity.MEDIUM
    
    def _setup_default_rules(self) -> None:
        """Setup default alert rules."""
        
        # Critical error rule
        self.add_alert_rule(AlertRule(
            name="critical_errors",
            condition=lambda event: event.severity == ErrorSeverity.CRITICAL,
            severity=ErrorSeverity.CRITICAL,
            channels=[AlertChannel.LOG, AlertChannel.CONSOLE],
            cooldown_minutes=1,
            max_alerts_per_hour=100
        ))
        
        # High frequency error rule
        self.add_alert_rule(AlertRule(
            name="high_frequency_errors",
            condition=lambda event: event.count >= 10,
            severity=ErrorSeverity.HIGH,
            channels=[AlertChannel.LOG],
            cooldown_minutes=15,
            max_alerts_per_hour=4
        ))
        
        # Database error rule
        self.add_alert_rule(AlertRule(
            name="database_errors",
            condition=lambda event: "database" in event.message.lower() or "sql" in event.message.lower(),
            severity=ErrorSeverity.HIGH,
            channels=[AlertChannel.LOG, AlertChannel.CONSOLE],
            cooldown_minutes=5,
            max_alerts_per_hour=12
        ))
    
    async def _check_alert_rules(self, event: ErrorEvent) -> None:
        """Check if any alert rules are triggered by the event."""
        for rule in self._alert_rules:
            if not rule.enabled:
                continue
            
            try:
                if rule.condition(event):
                    await self._send_alert(rule, event)
            except Exception as e:
                logger.error(f"Error checking alert rule {rule.name}: {e}")
    
    async def _send_alert(self, rule: AlertRule, event: ErrorEvent) -> None:
        """Send alert for the given rule and event."""
        
        # Check cooldown
        now = datetime.utcnow()
        rule_key = f"{rule.name}:{event.fingerprint}"
        
        if rule_key in self._alert_history:
            last_alerts = self._alert_history[rule_key]
            
            # Remove old alerts outside cooldown period
            cutoff_time = now - timedelta(minutes=rule.cooldown_minutes)
            recent_alerts = [alert_time for alert_time in last_alerts if alert_time > cutoff_time]
            self._alert_history[rule_key] = recent_alerts
            
            # Check if we're in cooldown period
            if recent_alerts:
                return
            
            # Check hourly rate limit
            hourly_cutoff = now - timedelta(hours=1)
            hourly_alerts = [alert_time for alert_time in last_alerts if alert_time > hourly_cutoff]
            if len(hourly_alerts) >= rule.max_alerts_per_hour:
                return
        
        # Send alert to configured channels
        alert_data = {
            "rule": rule.name,
            "severity": rule.severity.value,
            "event": {
                "id": event.id,
                "error_type": event.error_type,
                "message": event.message,
                "count": event.count,
                "severity": event.severity.value,
                "operation": event.operation,
                "correlation_id": event.correlation_id,
                "timestamp": event.timestamp.isoformat() + "Z"
            },
            "timestamp": now.isoformat() + "Z"
        }
        
        for channel in rule.channels:
            try:
                await self._send_to_channel(channel, alert_data)
            except Exception as e:
                logger.error(f"Failed to send alert to {channel.value}: {e}")
        
        # Record alert
        if rule_key not in self._alert_history:
            self._alert_history[rule_key] = []
        self._alert_history[rule_key].append(now)
    
    async def _send_to_channel(self, channel: AlertChannel, alert_data: Dict[str, Any]) -> None:
        """Send alert to specific channel."""
        
        if channel == AlertChannel.LOG:
            logger.error(
                f"ALERT: {alert_data['rule']} - {alert_data['event']['error_type']}: {alert_data['event']['message']}",
                extra={"alert_data": alert_data}
            )
        
        elif channel == AlertChannel.CONSOLE:
            print(f"🚨 ALERT [{alert_data['severity'].upper()}]: {alert_data['rule']}")
            print(f"   Error: {alert_data['event']['error_type']}: {alert_data['event']['message']}")
            print(f"   Count: {alert_data['event']['count']}")
            if alert_data['event']['correlation_id']:
                print(f"   Correlation ID: {alert_data['event']['correlation_id']}")
        
        elif channel == AlertChannel.EMAIL:
            # Email implementation would go here
            # For now, just log that we would send an email
            logger.info(f"Would send email alert: {alert_data['rule']}")
        
        elif channel == AlertChannel.WEBHOOK:
            # Webhook implementation would go here
            # For now, just log that we would send a webhook
            logger.info(f"Would send webhook alert: {alert_data['rule']}")

class ErrorMiddleware:
    """Middleware for automatic error tracking."""
    
    def __init__(self, error_tracker: ErrorTracker):
        self.error_tracker = error_tracker
    
    def track_request_error(
        self,
        error: Exception,
        request_path: str,
        method: str,
        user_id: str = None,
        correlation_id: str = None
    ) -> ErrorEvent:
        """Track an error that occurred during request processing."""
        
        context = {
            "request_path": request_path,
            "method": method,
            "request_type": "http_request"
        }
        
        return self.error_tracker.track_error(
            error=error,
            context=context,
            operation=f"{method} {request_path}",
            user_id=user_id,
            correlation_id=correlation_id
        )

# Global error tracker instance
error_tracker = ErrorTracker()
error_middleware = ErrorMiddleware(error_tracker)

# Convenience functions
def track_error(
    error: Exception,
    context: Dict[str, Any] = None,
    operation: str = None,
    user_id: str = None,
    correlation_id: str = None,
    severity: ErrorSeverity = None
) -> ErrorEvent:
    """Track an error event."""
    return error_tracker.track_error(error, context, operation, user_id, correlation_id, severity)

def get_error_summary(hours: int = 24) -> Dict[str, Any]:
    """Get error summary for the specified time period."""
    return error_tracker.get_error_summary(hours)

def get_error_details(fingerprint: str) -> Optional[Dict[str, Any]]:
    """Get detailed information about a specific error."""
    return error_tracker.get_error_details(fingerprint)