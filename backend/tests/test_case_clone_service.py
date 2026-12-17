"""Integration test for deep-cloning test cases with steps and version snapshots."""


def test_clone_test_case_service(client, db_session, admin_headers, qa_headers):
    from app.models.user import User
    from app.services.test_case_clone_service import clone_test_case

    proj = client.post(
        "/api/v1/projects",
        headers=admin_headers,
        json={"name": "Clone Project", "key": "CLONE"},
    ).json()

    tc = client.post(
        "/api/v1/test-cases",
        headers=qa_headers,
        json={
            "project_id": proj["id"],
            "title": "Original Checkout Flow",
            "expected_result": "Order confirmed",
            "steps": [
                {"step_number": 1, "action": "Add item", "expected_result": "Cart count 1"},
                {"step_number": 2, "action": "Checkout", "expected_result": "Receipt issued"},
            ],
        },
    ).json()

    actor = db_session.query(User).filter(User.username == "test_qa").first()
    cloned = clone_test_case(db_session, tc["id"], actor)
    assert cloned.id != tc["id"]
    assert cloned.code == "CLONE-TC-002"
    assert cloned.status == "draft"
    assert len(cloned.steps) == 2
