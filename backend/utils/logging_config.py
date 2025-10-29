"""
Comprehensive logging configuration for CivicEye platform.

This module provides structured logging with correlation IDs, performance metrics,
and error tracking capabilities for monitoring and debugging.
"""

import logging
import logging.config
import sys
import os
import json
import time
from datetime import datetime
from typing import Dict, Any, Optional
from contextvars import ContextVar
from pathlib import Path

# Context variable for correlation ID tracking
correlation_id_var: ContextVar[Optional[str]] = ContextVar('correlation_id', default=None)

class CorrelationIdFilter(logging.Filter):
    """Add correlation ID to log records."""
    
    def filter(self, record):
        record.correlation_id = correlation_id_var.get() or 'no-correlation-id'
        return True

class PerformanceFilter(logging.Filter):
    """Add performance metrics to log records."""
    
    def filter(self, record):
        # Add timestamp for performance tracking
        record.timestamp_ms = int(time.time() * 1000)
        return True

class JSONFormatter(logging.Formatter):
    """JSON formatter for structured logging."""
    
    def format(self, record):
        log_entry = {
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'correlation_id': getattr(record, 'correlation_id', 'no-correlation-id'),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno,
            'process_id': os.getpid(),
            'thread_id': record.thread,
        }
        
        # Add exception information if present
        if record.exc_info and record.exc_info[0] is not None:
            log_entry['exception'] = {
                'type': record.exc_info[0].__name__,
                'message': str(record.exc_info[1]),
                'traceback': self.formatException(record.exc_info)
            }
        
        # Add extra fields from record
        extra_fields = {}
        for key, value in record.__dict__.items():
            if key not in ['name', 'msg', 'args', 'levelname', 'levelno', 'pathname', 
                          'filename', 'module', 'lineno', 'funcName', 'created', 
                          'msecs', 'relativeCreated', 'thread', 'threadName', 
                          'processName', 'process', 'getMessage', 'exc_info', 
                          'exc_text', 'stack_info', 'correlation_id', 'timestamp_ms']:
                extra_fields[key] = value
        
        if extra_fields:
            log_entry['extra'] = extra_fields
            
        return json.dumps(log_entry, default=str)

class ColoredConsoleFormatter(logging.Formatter):
    """Colored console formatter for development."""
    
    COLORS = {
        'DEBUG': '\033[36m',     # Cyan
        'INFO': '\033[32m',      # Green
        'WARNING': '\033[33m',   # Yellow
        'ERROR': '\033[31m',     # Red
        'CRITICAL': '\033[35m',  # Magenta
    }
    RESET = '\033[0m'
    
    def format(self, record):
        color = self.COLORS.get(record.levelname, '')
        reset = self.RESET
        
        # Format: [TIMESTAMP] [LEVEL] [CORRELATION_ID] MODULE.FUNCTION:LINE - MESSAGE
        correlation_id = getattr(record, 'correlation_id', 'no-correlation-id')[:8]
        
        formatted = (
            f"{color}[{datetime.utcnow().strftime('%H:%M:%S')}] "
            f"[{record.levelname:8}] "
            f"[{correlation_id}] "
            f"{record.module}.{record.funcName}:{record.lineno} - "
            f"{record.getMessage()}{reset}"
        )
        
        if record.exc_info:
            formatted += f"\n{self.formatException(record.exc_info)}"
            
        return formatted

def setup_logging(
    log_level: str = "INFO",
    log_format: str = "json",
    log_file: Optional[str] = None,
    enable_console: bool = True
) -> None:
    """
    Setup comprehensive logging configuration.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_format: Format type ('json' or 'console')
        log_file: Optional log file path
        enable_console: Whether to enable console logging
    """
    
    # Create logs directory if it doesn't exist
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level.upper()))
    
    # Clear existing handlers
    root_logger.handlers.clear()
    
    # Add correlation ID filter to all handlers
    correlation_filter = CorrelationIdFilter()
    performance_filter = PerformanceFilter()
    
    handlers = []
    
    # Console handler
    if enable_console:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(getattr(logging, log_level.upper()))
        
        if log_format == "json":
            console_handler.setFormatter(JSONFormatter())
        else:
            console_handler.setFormatter(ColoredConsoleFormatter())
            
        console_handler.addFilter(correlation_filter)
        console_handler.addFilter(performance_filter)
        handlers.append(console_handler)
    
    # File handler
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(getattr(logging, log_level.upper()))
        file_handler.setFormatter(JSONFormatter())  # Always use JSON for files
        file_handler.addFilter(correlation_filter)
        file_handler.addFilter(performance_filter)
        handlers.append(file_handler)
    
    # Add handlers to root logger
    for handler in handlers:
        root_logger.addHandler(handler)
    
    # Configure specific loggers
    configure_logger_levels()

def configure_logger_levels():
    """Configure specific logger levels to reduce noise."""
    
    # Reduce noise from third-party libraries
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.error").setLevel(logging.INFO)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.pool").setLevel(logging.WARNING)
    logging.getLogger("boto3").setLevel(logging.WARNING)
    logging.getLogger("botocore").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    
    # Set application loggers to appropriate levels
    logging.getLogger("civiceye").setLevel(logging.INFO)
    logging.getLogger("services").setLevel(logging.INFO)
    logging.getLogger("routers").setLevel(logging.INFO)
    logging.getLogger("middleware").setLevel(logging.INFO)

def get_logger(name: str) -> logging.Logger:
    """
    Get a logger with the specified name.
    
    Args:
        name: Logger name (typically __name__)
        
    Returns:
        Configured logger instance
    """
    return logging.getLogger(name)

def set_correlation_id(correlation_id: str) -> None:
    """
    Set correlation ID for current context.
    
    Args:
        correlation_id: Unique identifier for request tracing
    """
    correlation_id_var.set(correlation_id)

def get_correlation_id() -> Optional[str]:
    """
    Get current correlation ID.
    
    Returns:
        Current correlation ID or None
    """
    return correlation_id_var.get()

def log_performance(
    logger: logging.Logger,
    operation: str,
    duration_ms: float,
    **kwargs
) -> None:
    """
    Log performance metrics for an operation.
    
    Args:
        logger: Logger instance
        operation: Operation name
        duration_ms: Duration in milliseconds
        **kwargs: Additional metrics
    """
    logger.info(
        f"Performance: {operation}",
        extra={
            'operation': operation,
            'duration_ms': duration_ms,
            'performance_metrics': kwargs
        }
    )

def log_error_with_context(
    logger: logging.Logger,
    error: Exception,
    context: Dict[str, Any],
    operation: str = None
) -> None:
    """
    Log error with additional context information.
    
    Args:
        logger: Logger instance
        error: Exception that occurred
        context: Additional context information
        operation: Optional operation name
    """
    logger.error(
        f"Error in {operation or 'operation'}: {str(error)}",
        extra={
            'error_type': type(error).__name__,
            'error_message': str(error),
            'operation': operation,
            'context': context
        },
        exc_info=True
    )

# Environment-based configuration
def get_logging_config() -> Dict[str, Any]:
    """Get logging configuration based on environment."""
    
    environment = os.getenv("ENVIRONMENT", "development").lower()
    log_level = os.getenv("LOG_LEVEL", "INFO").upper()
    
    if environment == "production":
        return {
            "log_level": log_level,
            "log_format": "json",
            "log_file": "logs/civiceye.log",
            "enable_console": True
        }
    elif environment == "testing":
        return {
            "log_level": "WARNING",
            "log_format": "console",
            "log_file": None,
            "enable_console": False
        }
    else:  # development
        return {
            "log_level": log_level,
            "log_format": "console",
            "log_file": "logs/civiceye-dev.log",
            "enable_console": True
        }

# Initialize logging on module import
if not logging.getLogger().handlers:
    config = get_logging_config()
    setup_logging(**config)