"""Environment and runtime configuration audit helper for production readiness checks."""
from __future__ import annotations

from typing import Any


DEFAULT_DEV_SECRET_MARKER = "testforge-dev-secret-key"


def audit_runtime_config(
    app_env: str,
    debug: bool,
    secret_key: str,
    cors_origins: list[str],
    execution_timeout_seconds: int,
) -> dict[str, Any]:
    """Audit backend configuration values and return structured warnings/errors."""
    errors: list[str] = []
    warnings: list[str] = []
    env_lower = (app_env or "development").lower()

    if len(secret_key or "") < 32:
        errors.append("SECRET_KEY should be at least 32 characters long.")
    if env_lower == "production":
        if DEFAULT_DEV_SECRET_MARKER in (secret_key or ""):
            errors.append("Default development SECRET_KEY must not be used in production.")
        if debug:
            errors.append("DEBUG must be False in production.")
        if "*" in cors_origins:
            errors.append("Wildcard CORS origin '*' is disallowed in production.")

    if execution_timeout_seconds < 5 or execution_timeout_seconds > 600:
        warnings.append("EXECUTION_TIMEOUT_SECONDS should stay between 5 and 600 seconds.")

    return {
        "environment": env_lower,
        "ready": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
    }
