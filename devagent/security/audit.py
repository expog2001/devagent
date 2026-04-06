"""Structured audit logging — every LLM call is recorded locally."""

import structlog
import logging
import json
from datetime import datetime, timezone
from pathlib import Path

from devagent.config import AUDIT_LOG, settings

# Only set up if enabled
if settings.enable_audit_log:
    AUDIT_LOG.parent.mkdir(parents=True, exist_ok=True)

    structlog.configure(
        processors=[
            structlog.stdlib.add_log_level,
            structlog.stdlib.add_logger_name,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.BoundLogger,
        logger_factory=structlog.PrintLoggerFactory(
            file=open(AUDIT_LOG, "a", encoding="utf-8")
        ),
    )

_log = structlog.get_logger("devagent.audit")


def log_query(
    command: str,
    prompt: str,
    model: str,
    rag_docs_used: int = 0,
    response_tokens: int = 0,
) -> None:
    """Record an LLM invocation in the audit log."""
    if not settings.enable_audit_log:
        return
    _log.info(
        "llm_query",
        command=command,
        prompt_preview=prompt[:120].replace("\n", " "),
        model=model,
        rag_docs_used=rag_docs_used,
        response_tokens=response_tokens,
    )


def log_index_event(path: str, file_count: int, action: str = "index") -> None:
    """Record a RAG indexing operation."""
    if not settings.enable_audit_log:
        return
    _log.info("rag_index", action=action, path=path, file_count=file_count)


def log_error(command: str, error: str) -> None:
    if not settings.enable_audit_log:
        return
    _log.error("error", command=command, error=error)
