import hashlib
import hmac
import pytest

from app.services.webhook_payload_validator import (
    extract_branch_from_ref,
    matches_branch_filter,
    validate_webhook_payload,
    verify_github_signature,
)


def test_verify_github_signature_valid_and_invalid():
    body = b'{"ref":"refs/heads/main"}'
    secret = "top-secret"
    digest = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    assert verify_github_signature(body, secret, digest) is True
    assert verify_github_signature(body, secret, "sha256=bad") is False
    assert verify_github_signature(body, secret, None) is False
    assert verify_github_signature(body, "", None) is True


def test_branch_extraction_and_glob_matching():
    assert extract_branch_from_ref("refs/heads/feature/auth") == "feature/auth"
    assert extract_branch_from_ref("main") == "main"
    assert matches_branch_filter("refs/heads/release/v1.2", ["main", "release/*"]) is True
    assert matches_branch_filter("feature/x", ["main", "release/*"]) is False
    assert matches_branch_filter("anything", []) is True


def test_validate_github_and_gitlab_payloads():
    gh = validate_webhook_payload(
        "github",
        {
            "ref": "refs/heads/main",
            "after": "abc123def456",
            "repository": {"full_name": "org/testforge"},
            "sender": {"login": "qa-lead"},
        },
    )
    assert gh["branch"] == "main"
    assert gh["repository"] == "org/testforge"
    assert gh["actor"] == "qa-lead"

    gl = validate_webhook_payload(
        "gitlab",
        {
            "object_kind": "merge_request",
            "ref": "refs/heads/develop",
            "checkout_sha": "deadbeef",
            "project": {"path_with_namespace": "team/app"},
            "user_username": "dev1",
        },
    )
    assert gl["event_type"] == "merge_request"
    assert gl["branch"] == "develop"


def test_validate_webhook_rejects_invalid_provider():
    with pytest.raises(ValueError, match="Unsupported webhook provider"):
        validate_webhook_payload("bitbucket-invalid", {"a": 1})
