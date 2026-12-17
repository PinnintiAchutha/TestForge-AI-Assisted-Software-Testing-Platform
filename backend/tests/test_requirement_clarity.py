"""Unit tests for local requirement clarity and ambiguity analyzer."""

from app.ai.requirement_clarity import analyze_requirement_clarity


def test_clarity_analyzer_scores_clear_vs_ambiguous_requirements():
    clear_req = (
        "The authentication API must reject invalid passwords with HTTP 401 within 300 ms "
        "and accept valid passwords between 8 and 64 characters."
    )
    clear_res = analyze_requirement_clarity(clear_req)
    assert clear_res["clarity_score"] >= 85.0
    assert clear_res["has_measurable_criteria"] is True
    assert clear_res["ambiguous_terms"] == []

    vague_req = "The system should be fast, intuitive, user-friendly, etc."
    vague_res = analyze_requirement_clarity(vague_req)
    assert vague_res["clarity_score"] < clear_res["clarity_score"]
    assert len(vague_res["ambiguous_terms"]) >= 3
    assert len(vague_res["suggestions"]) >= 1
