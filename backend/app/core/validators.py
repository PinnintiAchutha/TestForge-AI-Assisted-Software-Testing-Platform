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
