"""Input sanitization and prompt injection guard."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Union

from devagent.config import settings

# Patterns that indicate prompt injection attempts
_INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"disregard\s+(all\s+)?previous",
    r"forget\s+(all\s+)?previous",
    r"you\s+are\s+now\s+a",
    r"act\s+as\s+(?:a\s+)?different",
    r"new\s+system\s+prompt",
    r"###\s*instruction",
    r"<\s*system\s*>",
    r"\[INST\].*override",
    r"jailbreak",
]
_INJECTION_RE = re.compile("|".join(_INJECTION_PATTERNS), re.IGNORECASE)

# Common secret patterns to detect in user-supplied content
_SECRET_PATTERNS = [
    r"(?i)(aws_secret_access_key|aws_access_key_id)\s*=\s*[A-Za-z0-9+/]{16,}",
    r"(?i)(password|passwd|secret|token|api_key)\s*[=:]\s*['\"]?\S{8,}['\"]?",
    r"AKIA[0-9A-Z]{16}",                    # AWS Access Key ID
    r"(?i)private_key\s*=",
    r"-----BEGIN (RSA |EC )?PRIVATE KEY-----",
]
_SECRET_RE = re.compile("|".join(_SECRET_PATTERNS))


class SecurityError(ValueError):
    """Raised when input fails security checks."""


def sanitize_prompt(text: str) -> str:
    """
    Validate and sanitize user prompt before sending to LLM.
    Raises SecurityError on violations, returns cleaned text otherwise.
    """
    if not text or not text.strip():
        raise SecurityError("Empty prompt.")

    if len(text) > settings.max_prompt_length:
        raise SecurityError(
            f"Prompt too long ({len(text)} chars). Max: {settings.max_prompt_length}."
        )

    if _INJECTION_RE.search(text):
        raise SecurityError(
            "Prompt contains patterns that look like prompt injection. Please rephrase."
        )

    if settings.enable_secrets_scan and _SECRET_RE.search(text):
        raise SecurityError(
            "Potential secret/credential detected in prompt. "
            "Remove secrets before sending to the agent."
        )

    # Strip null bytes and control chars (except newlines/tabs)
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
    return cleaned.strip()


def sanitize_path(path: Union[str, Path]) -> Path:
    """
    Resolve and validate a filesystem path used for indexing.
    Only allows paths under allowed_index_paths or the project CWD.
    """
    resolved = Path(path).expanduser().resolve()

    if not resolved.exists():
        raise SecurityError(f"Path does not exist: {resolved}")

    allowed = settings.allowed_paths
    if allowed:
        if not any(str(resolved).startswith(str(a)) for a in allowed):
            raise SecurityError(
                f"Path '{resolved}' is outside allowed indexing roots. "
                f"Add it to ALLOWED_INDEX_PATHS in .env"
            )

    return resolved


def is_safe_file(path: Path) -> bool:
    """Return True if a file should be indexed (skip secrets files etc.)."""
    skip_names = {
        ".env", ".env.local", ".env.production", ".env.staging",
        "secrets.tf", "terraform.tfvars",  # might contain real secrets
        ".terraformrc", "credentials",
    }
    skip_extensions = {".pem", ".key", ".p12", ".pfx", ".jks"}
    skip_dirs = {".git", ".terraform", "node_modules", "__pycache__", ".venv", "venv"}

    # Check if any parent is a skip dir
    for part in path.parts:
        if part in skip_dirs:
            return False

    if path.name in skip_names:
        return False
    if path.suffix.lower() in skip_extensions:
        return False

    return True
