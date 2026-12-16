"""Tests for Selenium & Playwright browser automation, POM generation, and flow execution."""


def test_browser_capabilities_and_pom_generation(client, qa_headers):
    caps = client.get("/api/v1/browser/capabilities", headers=qa_headers)
    assert caps.status_code == 200
    assert "playwright" in caps.json()["supported_frameworks"]
    assert "selenium" in caps.json()["supported_frameworks"]

    for fw in ["playwright", "selenium"]:
        pom = client.post(
            "/api/v1/browser/generate-pom",
            headers=qa_headers,
            json={
                "page_name": "Checkout",
                "framework": fw,
                "base_url": "http://127.0.0.1:5173",
                "elements": [
                    {"name": "coupon_input", "selector_type": "id", "selector": "coupon", "element_type": "input"},
                    {"name": "pay_btn", "selector_type": "testid", "selector": "pay-now", "element_type": "button"},
                ],
            },
        )
        assert pom.status_code == 200
        assert pom.json()["class_name"] == "CheckoutPage"
        assert "def fill_coupon_input" in pom.json()["code"]
        assert "def click_pay_btn" in pom.json()["code"]


def test_browser_flow_compile_and_execute_with_dom_fixture(client, admin_headers, qa_headers):
    proj = client.post(
        "/api/v1/projects",
        headers=admin_headers,
        json={"name": "UI Portal", "key": "UIPORTAL"},
    ).json()

    sample_html = (
        "<html><head><title>TestForge Portal</title></head>"
        "<body><h1>Welcome QA</h1><input id='user'/><button data-testid='go'>Go</button></body></html>"
    )

    exec_pass = client.post(
        "/api/v1/browser/execute-flow",
        headers=qa_headers,
        json={
            "project_id": proj["id"],
            "flow_name": "Login DOM Smoke",
            "framework": "playwright",
            "target_url": "http://127.0.0.1:5173",
            "custom_html": sample_html,
            "steps": [
                {"step_number": 1, "action": "goto"},
                {"step_number": 2, "action": "assert_title", "value": "TestForge"},
                {"step_number": 3, "action": "assert_element_exists", "selector": "#user"},
                {"step_number": 4, "action": "assert_element_exists", "selector": "[data-testid='go']"},
                {"step_number": 5, "action": "screenshot"},
            ],
        },
    )
    assert exec_pass.status_code == 200
    data = exec_pass.json()
    assert data["status"] == "completed"
    assert data["passed_steps"] == 5
    assert "sync_playwright" in data["compiled_script"]

    # SSRF protection blocks metadata IP
    ssrf = client.post(
        "/api/v1/browser/compile-flow",
        headers=qa_headers,
        json={
            "flow_name": "Bad SSRF",
            "framework": "selenium",
            "target_url": "http://169.254.169.254/latest/meta-data",
            "steps": [{"step_number": 1, "action": "goto"}],
        },
    )
    assert ssrf.status_code == 400
