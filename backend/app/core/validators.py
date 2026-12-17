"""Reusable input validation and security policy helpers for TestForge."""

import re
from typing import List, Tuple


def validate_password_strength(password: str) -> Tuple[bool, List[str]]:
    """
    Evaluate password complexity against enterprise policy:
    - Minimum 8 characters, maximum 128
    - At least one uppercase letter, lowercase letter, digit, and special character
    """
    issues: List[str] = []
    if len(password) < 8:
        issues.append("Password must be at least 8 characters long.")
    if len(password) > 128:
        issues.append("Password must not exceed 128 characters.")
    if not re.search(r"[A-Z]", password):
        issues.append("Password must include at least one uppercase letter.")
    if not re.search(r"[a-z]", password):
        issues.append("Password must include at least one lowercase letter.")
    if not re.search(r"\d", password):
        issues.append("Password must include at least one digit.")
    if not re.search(r"[^A-Za-z0-9\s]", password):
        issues.append("Password must include at least one special character.")
    return len(issues) == 0, issues


def normalize_project_key(raw_key: str) -> str:
    """Normalize a project key to uppercase alphanumeric/underscore format (2-24 chars)."""
    cleaned = re.sub(r"[^A-Za-z0-9_-]", "", raw_key.strip()).upper()
    if len(cleaned) < 2:
        raise ValueError("Project key must contain at least 2 alphanumeric characters.")
    return cleaned[:24]


def sanitize_safe_filename(filename: str) -> str:
    """Strip directory traversal segments, null bytes, and unsafe characters from filenames."""
    base = filename.replace("\x00", "").replace("\\", "/").split("/")[-1].strip()
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", base)
    if not safe or safe in {".", ".."}:
        return "attachment.bin"
    return safe[:180]
