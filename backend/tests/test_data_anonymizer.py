from app.ai.test_data_anonymizer import anonymize_records, anonymize_value


def test_anonymize_records_determinism_and_shape():
    raw = [
        {
            "email": "alice.smith@company.com",
            "phone": "+1 415-890-1234",
            "api_secret": "live_sk_999",
            "plan": "enterprise",
            "seats": 25,
        }
    ]
    res1 = anonymize_records(raw)
    res2 = anonymize_records(raw)

    assert res1 == res2
    assert res1[0]["email"].endswith("@example.test")
    assert "alice" not in res1[0]["email"]
    assert res1[0]["phone"].startswith("+1-555-01")
    assert res1[0]["api_secret"].startswith("anon_")
    assert res1[0]["plan"] == "enterprise"
    assert res1[0]["seats"] == 25
    assert anonymize_value("note", "") == ""
