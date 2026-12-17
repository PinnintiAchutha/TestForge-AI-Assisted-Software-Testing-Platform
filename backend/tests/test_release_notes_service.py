from app.services.release_notes_service import build_release_readiness_notes


def test_build_release_readiness_notes_full_and_empty():
    md = build_release_readiness_notes(
        project_name="TestForge Core",
        version_tag="v1.4.0",
        gate_verdict="PASSED",
        checks=[{"label": "Min Pass Rate", "actual": 98.5, "threshold": ">= 95%", "passed": True}],
        resolved_bugs=[{"bug_key": "TF-101", "severity": "high", "title": "Fix JWT refresh race"}],
        open_blockers=[],
        pass_rate=98.5,
        coverage_percent=84.2,
    )
    assert "# Release Readiness Notes — TestForge Core (v1.4.0)" in md
    assert "`PASSED`" in md
    assert "TF-101" in md
    assert "None — ready for deployment" in md

    minimal = build_release_readiness_notes("App", "v0.1", "FAILED", [], [], [{"bug_key": "B-1", "title": "Crash"}], 50, 30)
    assert "_No quality gate checks recorded._" in minimal
    assert "B-1" in minimal
