"""
Centralized Logging Configuration

Provides structured logging with:
- JSON formatting for log aggregation (ELK, Splunk)
- Correlation IDs for distributed tracing
- Performance metrics auto-logging
- Configurable log levels per module

Usage:
    from src.utils.logger import get_logger
    logger = get_logger(__name__)
    logger.info("Processing started", extra={"records": 1000, "layer": "bronze"})
"""

import logging
import sys
import json
from datetime import datetime
from typing import Any, Dict
import uuid
from pathlib import Path


class StructuredFormatter(logging.Formatter):
    """
    Formats logs as JSON for easier parsing by log aggregation tools.
    
    Output example:
    {
        "timestamp": "2026-02-13T17:54:02.123Z",
        "level": "INFO",
        "logger": "src.pipeline.orchestrator",
        "message": "Pipeline started",
        "correlation_id": "abc-123-def",
        "extra": {"records": 1000}
    }
    """
    
    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "file": f"{record.filename}:{record.lineno}",
        }
        
        # Add correlation ID for distributed tracing
        if hasattr(record, 'correlation_id'):
            log_data['correlation_id'] = record.correlation_id
        
        # Add any extra fields passed via extra={}
        if hasattr(record, 'extra_data'):
            log_data['extra'] = record.extra_data
        
        # Include exception info if present
        if record.exc_info:
            log_data['exception'] = self.formatException(record.exc_info)
        
        return json.dumps(log_data, ensure_ascii=False)


class CorrelationFilter(logging.Filter):
    """
    Adds correlation ID to all log records for tracing requests across services.
    
    In distributed systems, correlation IDs help track a single request
    through multiple microservices/pipeline stages.
    """
    
    def __init__(self):
        super().__init__()
        self.correlation_id = None
    
    def filter(self, record: logging.LogRecord) -> bool:
        if not hasattr(record, 'correlation_id'):
            record.correlation_id = self.correlation_id or str(uuid.uuid4())[:8]
        return True


def get_logger(
    name: str,
    level: str = None,
    structured: bool = True,
    log_file: str = None
) -> logging.Logger:
    """
    Factory function to create configured loggers.
    
    Args:
        name: Logger name (typically __name__ from calling module)
        level: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        structured: If True, outputs JSON; if False, human-readable format
        log_file: Optional file path to write logs to disk
    
    Returns:
        Configured logger instance
    
    Example:
        logger = get_logger(__name__, level="DEBUG")
        logger.info("Processing batch", extra={"batch_size": 1000})
    """
    logger = logging.getLogger(name)
    
    # Prevent duplicate handlers if logger already configured
    if logger.handlers:
        return logger
    
    # Set log level from environment or parameter
    import os
    log_level = level or os.getenv('LOG_LEVEL', 'INFO')
    logger.setLevel(getattr(logging, log_level.upper()))
    
    # Console handler (stdout)
    console_handler = logging.StreamHandler(sys.stdout)
    
    if structured:
        # JSON format for production (easier to parse by log aggregators)
        formatter = StructuredFormatter()
    else:
        # Human-readable format for development
        formatter = logging.Formatter(
            '%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
    
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # Optional file handler for log persistence
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    # Add correlation filter for distributed tracing
    correlation_filter = CorrelationFilter()
    logger.addFilter(correlation_filter)
    
    return logger


def set_correlation_id(logger: logging.Logger, correlation_id: str):
    """
    Set correlation ID for tracing across distributed systems.
    
    Use at the beginning of a pipeline run to track all logs
    from that execution.
    
    Args:
        logger: Logger instance
        correlation_id: Unique ID (e.g., execution_date, batch_id)
    """
    for filter in logger.filters:
        if isinstance(filter, CorrelationFilter):
            filter.correlation_id = correlation_id


# Performance logging decorator
def log_execution_time(logger: logging.Logger):
    """
    Decorator to automatically log function execution time.
    
    Useful for identifying performance bottlenecks in ETL pipelines.
    
    Usage:
        @log_execution_time(logger)
        def process_data(df):
            # ... processing logic
            return result
    """
    import functools
    import time
    
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            logger.debug(f"Starting {func.__name__}")
            
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start_time
                logger.info(
                    f"Completed {func.__name__}",
                    extra={'extra_data': {'duration_seconds': round(duration, 2)}}
                )
                return result
            except Exception as e:
                duration = time.time() - start_time
                logger.error(
                    f"Failed {func.__name__} after {duration:.2f}s",
                    exc_info=True
                )
                raise
        
        return wrapper
    return decorator
