"""
VentureForge AI — Input Validators
Validates and sanitizes user inputs across the API layer.
"""
from __future__ import annotations

import re
import unicodedata


class ValidationError(ValueError):
    pass


def validate_idea_input(idea: str) -> None:
    """
    Validate a startup idea description.
    Raises ValidationError with a clear message if invalid.
    """
    if not idea or not idea.strip():
        raise ValidationError("Idea description cannot be empty.")

    length = len(idea.strip())
    if length < 20:
        raise ValidationError(
            f"Idea description too short ({length} chars). "
            "Please provide at least 20 characters describing your startup idea."
        )
    if length > 3000:
        raise ValidationError(
            f"Idea description too long ({length} chars). "
            "Please limit to 3000 characters."
        )

    # Check for obvious injection patterns
    suspicious = ["<script", "javascript:", "eval(", "exec(", "__import__"]
    idea_lower = idea.lower()
    for pattern in suspicious:
        if pattern in idea_lower:
            raise ValidationError("Idea description contains invalid characters.")


def sanitize_string(s: str, max_length: int = 1000) -> str:
    """
    Sanitize a string for safe storage and display:
    - Normalize unicode
    - Strip control characters
    - Truncate to max_length
    """
    if not s:
        return ""
    # Normalize unicode
    s = unicodedata.normalize("NFKC", s)
    # Remove control characters except newlines and tabs
    s = re.sub(r"[\x00-\x08\x0b-\x0c\x0e-\x1f\x7f]", "", s)
    # Truncate
    return s[:max_length]


def validate_project_id(project_id: str) -> None:
    """Validate that a project_id has the expected format."""
    if not re.match(r"^project_[a-f0-9]{32}$", project_id):
        raise ValidationError(f"Invalid project ID format: {project_id}")


def validate_session_id(session_id: str) -> None:
    """Validate session ID is a valid UUID-like string."""
    if not re.match(r"^[a-f0-9]{8}-?[a-f0-9]{4}-?[a-f0-9]{4}-?[a-f0-9]{4}-?[a-f0-9]{12}$", session_id, re.IGNORECASE):
        raise ValidationError(f"Invalid session ID format: {session_id}")
