"""
Structured logging setup with JSON output and request tracing.
"""

import json
import logging
import sys
import uuid
from contextvars import ContextVar
from datetime import datetime, timezone
from typing import Any

from app.config import config

# ---------------------------------------------------------------------------
# Formatters
# ---------------------------------------------------------------------------


class JSONFormatter(logging.Formatter):
    """JSON formatter for structured/production logging."""

    def format(self, record: logging.LogRecord) -> str:
        log_obj: dict[str, Any] = {
            "timestamp": datetime.now(tz=timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }

        for field in ("user_id", "event_id", "request_id"):
            if hasattr(record, field):
                log_obj[field] = getattr(record, field)

        extra_data = getattr(record, "extra_data", None)
        if extra_data is not None:
            log_obj["extra"] = extra_data

        if record.exc_info:
            log_obj["exception"] = self.formatException(record.exc_info)

        return json.dumps(log_obj)


class PlainFormatter(logging.Formatter):
    """Plain text formatter for local development."""

    FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

    def format(self, record: logging.LogRecord) -> str:
        extras = [
            f"{field}={getattr(record, field)}"
            for field in ("user_id", "event_id", "request_id")
            if hasattr(record, field)
        ]
        if extras:
            record.msg = f"{record.msg} [{', '.join(extras)}]"
        return super().format(record)


# ---------------------------------------------------------------------------
# Setup
# ---------------------------------------------------------------------------


def setup_logging() -> None:
    """Configure application-wide logging."""
    root_logger = logging.getLogger()
    root_logger.setLevel(config.LOG_LEVEL)
    root_logger.handlers = []

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(config.LOG_LEVEL)
    console_handler.setFormatter(
        JSONFormatter() if config.LOG_FORMAT == "json" else PlainFormatter()
    )
    root_logger.addHandler(console_handler)

    for noisy in ("boto3", "botocore", "urllib3", "sqlalchemy"):
        logging.getLogger(noisy).setLevel(logging.WARNING)


def get_logger(name: str) -> logging.LoggerAdapter:
    """Return a LoggerAdapter with empty default context."""
    return logging.LoggerAdapter(logging.getLogger(name), {})


# ---------------------------------------------------------------------------
# Request ID context
# ---------------------------------------------------------------------------

_request_id_var: ContextVar[str] = ContextVar("request_id", default="")


class RequestIdContext:
    """
    Per-request ID tracking using contextvars.

    Each async task (request) gets its own isolated value — no shared
    state, no race conditions under concurrent load.
    """

    @staticmethod
    def set_id(request_id: str) -> None:
        """Set the request ID for the current async context."""
        _request_id_var.set(request_id)

    @staticmethod
    def generate_id() -> str:
        """Generate a new UUID, set it in context, and return it."""
        request_id = str(uuid.uuid4())
        _request_id_var.set(request_id)
        return request_id

    @staticmethod
    def get_id() -> str:
        """Get the current request ID, or a new UUID if none is set."""
        return _request_id_var.get() or str(uuid.uuid4())


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def log_with_context(
    logger: logging.LoggerAdapter,
    level: str,
    message: str,
    **kwargs: Any,
) -> None:
    """Log a message with arbitrary extra context."""
    getattr(logger, level)(message, extra={"extra_data": kwargs})
