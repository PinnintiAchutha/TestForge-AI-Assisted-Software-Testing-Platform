"""Tests for custom roles, permission matrix updates, project ACLs, sessions, and PDF/CSV audit exports."""


def test_custom_rbac_acl_sessions_and_audit_exports(client, admin_headers, dev_headers):
    # 1. Create custom role
    role_resp = client.post(
        "/api/v1/governance/roles",
        headers=admin_headers,
        json={
            "name": "security_auditor",
            "display_name": "Security Auditor",
            "permission_codes": ["projects:read", "reports:generate"],
        },
    )
    assert role_resp.status_code == 201
    role_id = role_resp.json()["id"]

    # 2. Update role permissions
    upd = client.patch(
        f"/api/v1/governance/roles/{role_id}/permissions",
        headers=admin_headers,
        json={"permission_codes": ["projects:read", "bugs:read", "reports:generate"]},
    )
    assert upd.status_code == 200
    assert len(upd.json()["permissions"]) == 3

    # 3. Project ACL override for dev user
    proj = client.post(
        "/api/v1/projects",
        headers=admin_headers,
        json={"name": "ACL Project", "key": "ACLP"},
    ).json()
    dev_me = client.get("/api/v1/auth/me", headers=dev_headers).json()

    acl = client.post(
        "/api/v1/governance/project-acl",
        headers=admin_headers,
        json={
            "project_id": proj["id"],
            "user_id": dev_me["id"],
            "granted_permissions": ["admin:manage"],
            "revoked_permissions": ["execution:run"],
        },
    )
    assert acl.status_code == 200

    eff = client.get(f"/api/v1/governance/effective-permissions/{proj['id']}", headers=dev_headers)
    assert eff.status_code == 200
    assert "admin:manage" in eff.json()["effective_permissions"]
    assert "execution:run" not in eff.json()["effective_permissions"]

    # 4. Session registration & revocation
    sess = client.post("/api/v1/governance/sessions/register", headers=dev_headers)
    assert sess.status_code == 201
    rev = client.post(f"/api/v1/governance/sessions/{sess.json()['id']}/revoke", headers=admin_headers)
    assert rev.status_code == 200
    assert rev.json()["is_revoked"] is True

    # 5. Security events & PDF/CSV export
    evs = client.get("/api/v1/governance/security-events", headers=admin_headers)
    assert evs.status_code == 200
    assert len(evs.json()) >= 3

    csv_exp = client.get("/api/v1/governance/audit-export?format=csv", headers=admin_headers)
    assert csv_exp.status_code == 200
    assert b"security_event" in csv_exp.content

    pdf_exp = client.get("/api/v1/governance/audit-export?format=pdf", headers=admin_headers)
    assert pdf_exp.status_code == 200
    assert pdf_exp.content.startswith(b"%PDF")
