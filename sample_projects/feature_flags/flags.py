"""Deterministic feature flag evaluation sample module supporting rollout percentages."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field


@dataclass
class FeatureFlag:
    key: str
    enabled: bool = True
    rollout_percent: int = 100
    allowlist: set[str] = field(default_factory=set)
    denylist: set[str] = field(default_factory=set)


def _bucket_for_user(flag_key: str, user_id: str) -> int:
    digest = hashlib.sha256(f"{flag_key}:{user_id}".encode("utf-8")).hexdigest()
    return int(digest[:8], 16) % 100


def evaluate_flag(flag: FeatureFlag, user_id: str) -> bool:
    """Evaluate flag state respecting denylist -> enabled -> allowlist -> percentage hash."""
    if user_id in flag.denylist:
        return False
    if not flag.enabled:
        return False
    if user_id in flag.allowlist:
        return True
    if flag.rollout_percent <= 0:
        return False
    if flag.rollout_percent >= 100:
        return True
    return _bucket_for_user(flag.key, user_id) < flag.rollout_percent
