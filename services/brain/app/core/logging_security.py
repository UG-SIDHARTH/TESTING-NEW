"""Log redaction and safe error handling utilities preventing credential leakage."""

from __future__ import annotations

import logging
import re

_REDACT_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"(Bearer\s+)[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE), r"\1[REDACTED]"),
    (
        re.compile(r"([?&](?:token|access_token|api_key)=)[^&\s\"']+", re.IGNORECASE),
        r"\1[REDACTED]",
    ),
    (
        re.compile(
            r"([\"']?(?:password|access_token|jwt_secret|jwt_secret_key|api_key)"
            r"[\"']?\s*[:=]\s*[\"']?)[^\"',\s}]+",
            re.IGNORECASE,
        ),
        r"\1[REDACTED]",
    ),
    (
        re.compile(
            r"\b(?:sk-[A-Za-z0-9_-]{8,}|AIza[0-9A-Za-z_-]{10,}|"
            r"pplx-[A-Za-z0-9_-]{8,}|ghp_[A-Za-z0-9]{8,})\b"
        ),
        "[REDACTED_KEY]",
    ),
]


def redact_sensitive_text(text: str) -> str:
    """Scrub bearer tokens, query tokens, passwords, and API keys from log lines."""
    masked = text
    for pattern, replacement in _REDACT_PATTERNS:
        masked = pattern.sub(replacement, masked)
    return masked


class SensitiveDataFilter(logging.Filter):
    """Logging filter scrubbing secrets from formatted messages and tuple arguments."""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            rendered = record.getMessage()
        except Exception:
            rendered = str(record.msg)
        scrubbed = redact_sensitive_text(rendered)
        if scrubbed != rendered:
            record.msg = scrubbed
            record.args = ()
        elif isinstance(record.msg, str):
            record.msg = redact_sensitive_text(record.msg)
        return True


class _RedactingLogRecord(logging.LogRecord):
    """LogRecord subclass guaranteeing formatted getMessage() output is scrubbed."""

    def getMessage(self) -> str:
        return redact_sensitive_text(super().getMessage())


_LOGGING_CONFIGURED = False


def install_secure_logging() -> None:
    """Install process-wide redacting LogRecord factory and handler/logger filters."""
    global _LOGGING_CONFIGURED
    if not _LOGGING_CONFIGURED:
        logging.setLogRecordFactory(_RedactingLogRecord)
        _LOGGING_CONFIGURED = True

    filt = SensitiveDataFilter()
    for logger_name in ("", "uvicorn", "uvicorn.access", "uvicorn.error", "httpx", "apollon"):
        logger = logging.getLogger(logger_name)
        if not any(isinstance(existing, SensitiveDataFilter) for existing in logger.filters):
            logger.addFilter(filt)
        for handler in logger.handlers:
            if not any(isinstance(existing, SensitiveDataFilter) for existing in handler.filters):
                handler.addFilter(filt)
