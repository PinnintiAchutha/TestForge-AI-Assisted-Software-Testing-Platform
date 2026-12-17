"""Runtime environment, storage writability, and package diagnostics service."""

import importlib.util
import shutil
from pathlib import Path
from typing import Any, Dict

from app.core.config import get_settings


def collect_environment_diagnostics() -> Dict[str, Any]:
    """Inspect runtime libraries, storage directories, and free disk space."""
    settings = get_settings()
    packages = ["fastapi", "sqlalchemy", "sklearn", "pytest", "coverage", "httpx", "reportlab", "openpyxl"]
    pkg_status = {p: importlib.util.find_spec(p) is not None for p in packages}

    storage = Path(settings.STORAGE_DIR)
    storage.mkdir(parents=True, exist_ok=True)
    usage = shutil.disk_usage(storage)

    return {
        "packages": pkg_status,
        "all_core_packages_ready": all(pkg_status.values()),
        "storage_dir": str(storage),
        "storage_exists": storage.exists(),
        "disk_free_gb": round(usage.free / (1024**3), 2),
    }
