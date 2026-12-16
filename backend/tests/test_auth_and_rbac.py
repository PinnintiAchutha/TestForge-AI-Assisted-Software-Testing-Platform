"""Authentication, JWT, password reset, login activity, and RBAC tests."""


def test_register_login_refresh_and_profile(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "new_qa@testforge.io",
            "username": "new_qa_user",
            "full_name": "New QA User",
            "password": "Password@999",
            "role_name": "qa_engineer",
        },
    )
    assert reg.status_code == 201
    assert reg.json()["role"]["name"] == "qa_engineer"

    login = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "new_qa_user", "password": "Password@999"},
    )
    assert login.status_code == 200
    tokens = login.json()
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["username"] == "new_qa_user"

    ref = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert ref.status_code == 200
    assert "access_token" in ref.json()

    activities = client.get("/api/v1/auth/login-activities", headers=headers)
    assert activities.status_code == 200
    assert len(activities.json()) >= 1


def test_password_reset_workflow(client):
    req = client.post(
        "/api/v1/auth/password-reset/request",
        json={"email": "qa_test@testforge.io"},
    )
    assert req.status_code == 200
    token = req.json()["reset_token_preview"]
    assert token

    confirm = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": token, "new_password": "StrongPass@123"},
    )
    assert confirm.status_code == 200


def test_rbac_enforcement(client, dev_headers, admin_headers):
    unauth = client.get("/api/v1/projects")
    assert unauth.status_code == 401

    forbidden = client.get("/api/v1/admin/users", headers=dev_headers)
    assert forbidden.status_code == 403

    allowed = client.get("/api/v1/admin/users", headers=admin_headers)
    assert allowed.status_code == 200
    assert len(allowed.json()) >= 4
