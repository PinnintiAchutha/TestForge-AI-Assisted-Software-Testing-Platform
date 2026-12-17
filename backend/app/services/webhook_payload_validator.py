"""GitHub and GitLab webhook payload schema and branch filter validation."""
from __future__ import annotations

import fnmatch
import hmac
import hashlib
from typing import Any


SUPPORTED_PROVIDERS = {"github", "gitlab", "generic"}


def verify_github_signature(payload_body: bytes, secret: str, signature_header: str | None) -> bool:
    """Verify X-Hub-Signature-256 HMAC signature header using constant-time comparison."""
    if not secret:
        return True
    if not signature_header or not signature_header.startswith("sha256="):
        return False
    expected = "sha256=" + hmac.new(secret.encode("utf-8"), payload_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature_header.strip())


def extract_branch_from_ref(ref: str | None) -> str:
    """Strip refs/heads/ prefix from Git reference strings."""
    if not ref:
        return ""
    value = ref.strip()
    if value.startswith("refs/heads/"):
        return value[len("refs/heads/"):]
    return value


def matches_branch_filter(branch: str, patterns: list[str] | None) -> bool:
    """Return True if branch matches any glob filter pattern, or if filters are empty."""
    if not patterns:
        return True
    clean_branch = extract_branch_from_ref(branch)
    return any(fnmatch.fnmatch(clean_branch, pat.strip()) for pat in patterns if pat.strip())


def validate_webhook_payload(provider: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Validate and normalize an incoming CI/CD webhook payload into a unified event dict."""
    prov = (provider or "generic").lower().strip()
    if prov not in SUPPORTED_PROVIDERS:
        raise ValueError(f"Unsupported webhook provider '{provider}'. Expected one of {sorted(SUPPORTED_PROVIDERS)}")

    if not isinstance(payload, dict) or not payload:
        raise ValueError("Webhook payload must be a non-empty JSON object")

    if prov == "github":
        branch = extract_branch_from_ref(payload.get("ref") or "")
        commit_sha = str(payload.get("after") or (payload.get("head_commit") or {}).get("id") or "")
        repo = (payload.get("repository") or {}).get("full_name") or "unknown/repo"
        actor = (payload.get("sender") or {}).get("login") or "github-bot"
        event_type = "pull_request" if "pull_request" in payload else "push"
    elif prov == "gitlab":
        branch = extract_branch_from_ref(payload.get("ref") or "")
        commit_sha = str(payload.get("checkout_sha") or payload.get("after") or "")
        repo = (payload.get("project") or {}).get("path_with_namespace") or "unknown/repo"
        actor = payload.get("user_username") or payload.get("user_name") or "gitlab-bot"
        event_type = str(payload.get("object_kind") or "push")
    else:
        branch = extract_branch_from_ref(payload.get("branch") or "main")
        commit_sha = str(payload.get("commit_sha") or payload.get("sha") or "")
        repo = str(payload.get("repository") or "local/repo")
        actor = str(payload.get("actor") or "webhook")
        event_type = str(payload.get("event") or "trigger")

    return {
        "provider": prov,
        "event_type": event_type,
        "branch": branch or "main",
        "commit_sha": commit_sha[:40],
        "repository": repo,
        "actor": actor,
    }
