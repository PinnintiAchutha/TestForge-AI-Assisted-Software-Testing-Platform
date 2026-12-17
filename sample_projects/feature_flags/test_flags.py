from flags import FeatureFlag, evaluate_flag


def test_allowlist_and_denylist_precedence():
    flag = FeatureFlag(
        key="new-dashboard",
        enabled=True,
        rollout_percent=0,
        allowlist={"vip-1"},
        denylist={"vip-1", "blocked"},
    )
    assert evaluate_flag(flag, "vip-1") is False
    assert evaluate_flag(flag, "blocked") is False

    flag2 = FeatureFlag(key="beta-ui", enabled=True, rollout_percent=0, allowlist={"qa-1"})
    assert evaluate_flag(flag2, "qa-1") is True
    assert evaluate_flag(flag2, "other-user") is False


def test_rollout_percentage_determinism():
    flag = FeatureFlag(key="gradual", enabled=True, rollout_percent=50)
    first = [evaluate_flag(flag, f"user-{i}") for i in range(40)]
    second = [evaluate_flag(flag, f"user-{i}") for i in range(40)]
    assert first == second
    assert any(first) and not all(first)
