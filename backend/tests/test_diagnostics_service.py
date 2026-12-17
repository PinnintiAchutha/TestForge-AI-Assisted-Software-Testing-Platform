"""Unit tests for runtime diagnostics service."""

from app.services.diagnostics_service import collect_environment_diagnostics


def test_environment_diagnostics():
    diag = collect_environment_diagnostics()
    assert diag["all_core_packages_ready"] is True
    assert diag["storage_exists"] is True
    assert diag["disk_free_gb"] > 0
