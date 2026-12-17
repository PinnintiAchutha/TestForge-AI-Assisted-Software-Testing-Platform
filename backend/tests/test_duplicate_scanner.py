"""Unit tests for pairwise TF-IDF duplicate test case scanner."""

from app.ai.duplicate_scanner import scan_project_duplicates


def test_scan_project_duplicates():
    cases = [
        {"id": 1, "code": "FIN-1", "title": "Verify user login with valid JWT token", "description": "Valid password returns token"},
        {"id": 2, "code": "FIN-2", "title": "Verify user login with valid JWT token", "description": "Valid password returns JWT token"},
        {"id": 3, "code": "FIN-3", "title": "Calculate regional tax exemption for corporate checkout", "description": "EU VAT calculation"},
    ]
    res = scan_project_duplicates(cases, threshold=0.70)
    assert res["total_cases"] == 3
    assert res["duplicate_pair_count"] == 1
    assert res["duplicate_pairs"][0]["case_a_code"] == "FIN-1"
    assert res["duplicate_pairs"][0]["case_b_code"] == "FIN-2"
