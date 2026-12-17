from app.services.env_config_validator import audit_runtime_config


def test_audit_runtime_config_dev_vs_prod():
    dev = audit_runtime_config("development", True, "testforge-dev-secret-key-change-in-production-2026", ["http://localhost:5173"], 60)
    assert dev["ready"] is True

    bad_prod = audit_runtime_config("production", True, "testforge-dev-secret-key-change-in-production-2026", ["*"], 900)
    assert bad_prod["ready"] is False
    assert len(bad_prod["errors"]) == 3
    assert len(bad_prod["warnings"]) == 1

    good_prod = audit_runtime_config("production", False, "x" * 48, ["https://testforge.example.com"], 60)
    assert good_prod["ready"] is True
    assert good_prod["warnings"] == []
