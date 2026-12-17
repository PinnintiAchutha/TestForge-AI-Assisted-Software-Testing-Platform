"""Integration test for /admin/diagnostics route."""


def test_admin_diagnostics_route(client, admin_headers, dev_headers):
    forbidden = client.get("/api/v1/admin/diagnostics", headers=dev_headers)
    assert forbidden.status_code == 403

    ok = client.get("/api/v1/admin/diagnostics", headers=admin_headers)
    assert ok.status_code == 200
    assert ok.json()["all_core_packages_ready"] is True
