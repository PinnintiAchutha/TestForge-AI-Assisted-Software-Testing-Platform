"""Idempotent enterprise database seed script for TestForge."""

from datetime import datetime, timedelta, timezone

from app.core.database import SessionLocal, init_db
from app.core.security import hash_password
from app.models.analytics import CoverageReport
from app.models.api_testing import APICollection, APIRequest
from app.models.bug import BugComment, BugReport, BugStatusHistory
from app.models.execution import ScheduledJob, TestResult, TestRun, TestScript
from app.models.project import Project, ProjectActivity, ProjectMember
from app.models.system import Notification, NotificationPreference, SystemConfig
from app.models.test_management import Requirement, TestCase, TestCaseVersion, TestStep, TestSuite, TestSuiteCase
from app.models.user import Role, User
from app.services.auth_service import ensure_roles_and_permissions


def seed_database() -> None:
    init_db()
    db = SessionLocal()
    try:
        ensure_roles_and_permissions(db)

        if db.query(User).count() > 0:
            print("Database already seeded.")
            return

        roles = {r.name: r for r in db.query(Role).all()}

        admin = User(
            email="admin@testforge.io",
            username="admin",
            full_name="Elena Vance",
            password_hash=hash_password("Admin@1234"),
            role_id=roles["admin"].id,
            job_title="Principal Platform Admin",
            avatar_color="#6366f1",
        )
        qa = User(
            email="qa@testforge.io",
            username="qa_lead",
            full_name="Marcus Chen",
            password_hash=hash_password("QaLead@1234"),
            role_id=roles["qa_engineer"].id,
            job_title="Staff QA Automation Engineer",
            avatar_color="#10b981",
        )
        dev = User(
            email="dev@testforge.io",
            username="dev_alex",
            full_name="Alex Rivera",
            password_hash=hash_password("DevAlex@1234"),
            role_id=roles["developer"].id,
            job_title="Senior Backend Engineer",
            avatar_color="#3b82f6",
        )
        pm = User(
            email="pm@testforge.io",
            username="pm_priya",
            full_name="Priya Nair",
            password_hash=hash_password("PmPriya@1234"),
            role_id=roles["project_manager"].id,
            job_title="Quality Engineering Manager",
            avatar_color="#f59e0b",
        )
        db.add_all([admin, qa, dev, pm])
        db.flush()

        for u in [admin, qa, dev, pm]:
            db.add(NotificationPreference(user_id=u.id))

        # System configs
        configs = [
            SystemConfig(key="execution.default_timeout_seconds", value="60", value_type="int", description="Default script execution timeout"),
            SystemConfig(key="execution.max_parallel_workers", value="4", value_type="int", description="Maximum concurrent workers per test run"),
            SystemConfig(key="ai.duplicate_similarity_threshold", value="0.68", value_type="string", description="TF-IDF cosine similarity threshold"),
            SystemConfig(key="coverage.minimum_threshold_percent", value="80", value_type="int", description="Target line coverage percentage"),
        ]
        db.add_all(configs)

        # Projects
        proj1 = Project(
            name="FinCore Payment Gateway",
            key="FIN",
            description="High-throughput payment authorization, ledger reconciliation, and refund microservice suite.",
            status="active",
            repository_path="sample_projects/calculator_service",
            base_url="http://127.0.0.1:8000",
            config={"target_coverage": 85, "environment": "staging"},
            owner_id=pm.id,
        )
        proj2 = Project(
            name="ShopSphere E-Commerce API",
            key="SHOP",
            description="Customer checkout, inventory reservation, promo engine, and order tracking APIs.",
            status="active",
            repository_path="sample_projects/ecommerce_api",
            base_url="http://127.0.0.1:8000",
            config={"target_coverage": 80, "environment": "qa"},
            owner_id=qa.id,
        )
        db.add_all([proj1, proj2])
        db.flush()

        for u, r in [(admin, "admin"), (qa, "qa_lead"), (dev, "developer"), (pm, "manager")]:
            db.add(ProjectMember(project_id=proj1.id, user_id=u.id, project_role=r))
            db.add(ProjectMember(project_id=proj2.id, user_id=u.id, project_role=r))

        # Requirements
        req1 = Requirement(
            project_id=proj1.id,
            title="JWT Authentication & Role Authorization",
            description="Users must authenticate using email and password with bcrypt hashing. JWT access tokens expire after 120 minutes. Admin endpoints must reject unauthorized roles with HTTP 403.",
            module_name="auth_gateway",
            category="security",
            priority="critical",
            business_impact=5,
            extracted_keywords=["jwt", "authentication", "bcrypt", "authorization", "token", "role"],
            created_by=pm.id,
        )
        req2 = Requirement(
            project_id=proj1.id,
            title="Transfer Amount Boundary Validation",
            description="Payment transfers must accept amounts between 1 and 50000 USD. Negative, zero, or amounts exceeding 50000 must be rejected with HTTP 422 validation error.",
            module_name="ledger_transfer",
            category="data_validation",
            priority="high",
            business_impact=5,
            extracted_keywords=["transfer", "amount", "validation", "50000", "422"],
            created_by=qa.id,
        )
        req3 = Requirement(
            project_id=proj2.id,
            title="Cart Promo Code Discount Calculation",
            description="Checkout API must apply valid promo codes up to a maximum discount of 40 percent, reject expired codes, and prevent stacking multiple codes concurrently.",
            module_name="promo_engine",
            category="api",
            priority="high",
            business_impact=4,
            extracted_keywords=["checkout", "promo", "discount", "expired", "concurrent"],
            created_by=pm.id,
        )
        db.add_all([req1, req2, req3])
        db.flush()

        # Test Cases
        tc_specs = [
            (proj1.id, req1.id, "FIN-TC-001", "Verify valid JWT login returns access and refresh tokens", "security", "positive", "critical", "blocker", True, 92.0, 88.0),
            (proj1.id, req1.id, "FIN-TC-002", "Reject expired JWT token on protected endpoint", "security", "negative", "critical", "critical", True, 89.5, 84.0),
            (proj1.id, req2.id, "FIN-TC-003", "Validate minimum and maximum transfer boundary (1 and 50000)", "data_validation", "boundary", "high", "major", True, 91.0, 79.5),
            (proj1.id, req2.id, "FIN-TC-004", "Reject transfer amount above 50000 and zero amount", "data_validation", "negative", "high", "major", False, 86.0, 74.0),
            (proj2.id, req3.id, "SHOP-TC-001", "Apply valid 20% promo code to active cart", "api", "positive", "high", "major", True, 90.0, 76.0),
            (proj2.id, req3.id, "SHOP-TC-002", "Prevent concurrent double-redemption of single-use promo", "api", "edge_case", "critical", "critical", True, 88.0, 91.5),
        ]
        created_tcs = []
        for pid, rid, code, title, cat, ttype, prio, sev, auto, qscore, pscore in tc_specs:
            tc = TestCase(
                project_id=pid,
                requirement_id=rid,
                code=code,
                title=title,
                description=f"Enterprise test case covering {title.lower()}.",
                preconditions="System services initialized and test fixtures loaded.",
                expected_result="Expected status code, response schema, and persisted state match specification.",
                category=cat,
                test_type=ttype,
                priority=prio,
                severity=sev,
                status="active",
                is_automated=auto,
                ai_generated=False,
                quality_score=qscore,
                priority_score=pscore,
                tags=[cat, ttype],
                version=1,
                created_by=qa.id,
            )
            db.add(tc)
            db.flush()
            db.add(
                TestStep(
                    test_case_id=tc.id,
                    step_number=1,
                    action="Send request with prepared test payload",
                    test_data="Nominal fixture payload",
                    expected_result="Service responds deterministically within SLA",
                )
            )
            db.add(
                TestCaseVersion(
                    test_case_id=tc.id,
                    version_number=1,
                    snapshot={"title": title, "category": cat, "priority": prio},
                    change_note="Initial seeded version",
                    changed_by=qa.id,
                )
            )
            created_tcs.append(tc)

        # Test Suite
        suite = TestSuite(
            project_id=proj1.id,
            name="Core Security & Ledger Smoke Suite",
            description="Automated smoke tests run before every release candidate.",
            suite_type="smoke",
            created_by=qa.id,
        )
        db.add(suite)
        db.flush()
        for idx, tc in enumerate(created_tcs[:4]):
            db.add(TestSuiteCase(test_suite_id=suite.id, test_case_id=tc.id, order_index=idx))

        # Executable Automated Test Scripts
        script1 = TestScript(
            project_id=proj1.id,
            test_case_id=created_tcs[0].id,
            name="test_ledger_calculations",
            framework="pytest",
            script_content=(
                "import pytest\n\n"
                "def calculate_fee(amount: float) -> float:\n"
                "    if amount <= 0 or amount > 50000:\n"
                "        raise ValueError('Invalid transfer amount')\n"
                "    return round(amount * 0.015, 2)\n\n"
                "def test_nominal_fee():\n"
                "    assert calculate_fee(1000) == 15.0\n\n"
                "def test_boundary_min_max():\n"
                "    assert calculate_fee(1) == 0.02\n"
                "    assert calculate_fee(50000) == 750.0\n\n"
                "def test_invalid_amount_raises():\n"
                "    with pytest.raises(ValueError):\n"
                "        calculate_fee(0)\n"
            ),
            timeout_seconds=30,
            is_validated=True,
            validation_notes="AST safety validation passed for pytest script.",
            created_by=qa.id,
        )
        script2 = TestScript(
            project_id=proj2.id,
            test_case_id=created_tcs[4].id,
            name="test_promo_discount_rules",
            framework="pytest",
            script_content=(
                "def apply_discount(total: float, pct: float) -> float:\n"
                "    if pct < 0 or pct > 40:\n"
                "        raise ValueError('Discount out of bounds')\n"
                "    return round(total * (1 - pct / 100.0), 2)\n\n"
                "def test_valid_promo():\n"
                "    assert apply_discount(200.0, 20.0) == 160.0\n\n"
                "def test_zero_promo():\n"
                "    assert apply_discount(100.0, 0.0) == 100.0\n"
            ),
            timeout_seconds=30,
            is_validated=True,
            validation_notes="AST safety validation passed for pytest script.",
            created_by=qa.id,
        )
        db.add_all([script1, script2])
        db.flush()

        # Historical Test Runs & Results (including flaky & recurring failure patterns for AI demo)
        now = datetime.now(timezone.utc)
        history_runs = [
            ("Nightly Regression #41", "completed", 5, 4, 1, 0, 1.84, now - timedelta(days=3)),
            ("Nightly Regression #42", "failed", 5, 3, 2, 0, 2.15, now - timedelta(days=2)),
            ("PR #184 Verification", "completed", 5, 5, 0, 0, 1.62, now - timedelta(days=1)),
            ("Release Candidate #44", "failed", 5, 3, 2, 0, 2.31, now - timedelta(hours=6)),
        ]
        failed_result_id = None
        for idx, (rname, rstatus, tot, pas, fai, ski, dur, ts) in enumerate(history_runs):
            run = TestRun(
                project_id=proj1.id,
                test_suite_id=suite.id,
                name=rname,
                trigger_type="ci" if idx < 3 else "manual",
                framework="pytest",
                status=rstatus,
                parallel_workers=2,
                timeout_seconds=60,
                total_tests=tot,
                passed_tests=pas,
                failed_tests=fai,
                skipped_tests=ski,
                duration_seconds=dur,
                execution_log=f"Executed {tot} tests in {dur}s. Passed={pas}, Failed={fai}.",
                triggered_by=qa.id,
                started_at=ts,
                completed_at=ts + timedelta(seconds=dur),
                created_at=ts,
            )
            db.add(run)
            db.flush()

            # Add granular results showing flaky behavior on test_session_refresh_race
            r1 = TestResult(test_run_id=run.id, test_case_id=created_tcs[0].id, test_name="test_jwt_login_success", status="passed", duration_ms=120.5)
            r2 = TestResult(test_run_id=run.id, test_case_id=created_tcs[1].id, test_name="test_expired_jwt_rejected", status="passed", duration_ms=85.2)
            r3 = TestResult(
                test_run_id=run.id,
                test_case_id=created_tcs[2].id,
                test_name="test_session_refresh_race",
                status="failed" if idx % 2 == 1 else "passed",
                duration_ms=410.0,
                error_message="TimeoutError: Token refresh lock timed out after 500ms" if idx % 2 == 1 else None,
                stack_trace="File auth_service.py, line 142: TimeoutError: Token refresh lock timed out" if idx % 2 == 1 else None,
            )
            r4 = TestResult(
                test_run_id=run.id,
                test_case_id=created_tcs[3].id,
                test_name="test_transfer_precision_rounding",
                status="failed" if fai >= 2 else "passed",
                duration_ms=94.0,
                error_message="AssertionError: expected 19.99 != 20.00" if fai >= 2 else None,
                stack_trace="AssertionError: Decimal rounding mismatch in ledger_transfer.py line 88" if fai >= 2 else None,
            )
            r5 = TestResult(test_run_id=run.id, test_name="test_audit_log_emission", status="passed", duration_ms=64.0)
            db.add_all([r1, r2, r3, r4, r5])
            db.flush()
            if idx == 3:
                failed_result_id = r4.id

        # Bug Reports
        bug1 = BugReport(
            project_id=proj1.id,
            test_result_id=failed_result_id,
            bug_key="FIN-BUG-0001",
            title="Decimal rounding mismatch on 1.5% transfer fee",
            description="Floating point multiplication causes 19.995 to round inconsistently across edge amounts.",
            steps_to_reproduce="Call calculate_fee(1333.0) and compare against Decimal HALF_UP specification.",
            environment="staging",
            status="in_progress",
            severity="critical",
            priority="urgent",
            category="assertion_mismatch",
            root_cause_suggestion="Binary float representation drift in fee calculation; use Python Decimal with ROUND_HALF_UP.",
            debugging_steps=["Replace float arithmetic with decimal.Decimal.", "Add boundary rounding regression tests."],
            reporter_id=qa.id,
            assignee_id=dev.id,
        )
        bug2 = BugReport(
            project_id=proj1.id,
            bug_key="FIN-BUG-0002",
            title="Intermittent timeout on concurrent JWT refresh requests",
            description="When 2 parallel tabs invoke /auth/refresh simultaneously, second call hits lock timeout.",
            steps_to_reproduce="Trigger two concurrent refresh requests with same refresh token.",
            environment="staging",
            status="open",
            severity="major",
            priority="high",
            category="timeout_or_network",
            root_cause_suggestion="External dependency or lock contention timed out during concurrent execution.",
            debugging_steps=["Inspect token rotation lock window.", "Allow brief grace window for concurrent refresh."],
            is_flaky_suspected=True,
            reporter_id=qa.id,
            assignee_id=dev.id,
        )
        db.add_all([bug1, bug2])
        db.flush()
        db.add(BugStatusHistory(bug_id=bug1.id, old_status=None, new_status="open", changed_by=qa.id, note="Reported from CI failure"))
        db.add(BugStatusHistory(bug_id=bug1.id, old_status="open", new_status="in_progress", changed_by=dev.id, note="Investigating Decimal fix"))
        db.add(BugComment(bug_id=bug1.id, author_id=dev.id, content="Reproduced locally; switching ledger fee math to Decimal."))

        # Coverage Report baseline
        cov = CoverageReport(
            project_id=proj1.id,
            target_path="sample_projects/calculator_service",
            line_coverage=88.5,
            branch_coverage=82.0,
            total_statements=120,
            covered_statements=106,
            missing_statements=14,
            module_breakdown=[
                {"module": "calculator.py", "statements": 65, "covered_lines": 60, "missing_lines": 5, "line_coverage": 92.3, "missing_line_numbers": [41, 42, 67]},
                {"module": "tax_rules.py", "statements": 55, "covered_lines": 46, "missing_lines": 9, "line_coverage": 83.6, "missing_line_numbers": [18, 22, 29, 34]},
            ],
            uncovered_modules=[],
            recommendations=["Add negative branch test for tax-exempt corporate accounts in tax_rules.py."],
            created_by=qa.id,
        )
        db.add(cov)

        # API Collection & Requests
        api_col = APICollection(
            project_id=proj1.id,
            name="TestForge Self-Check API Suite",
            description="Health and OpenAPI contract verification collection.",
            base_url="http://127.0.0.1:8000",
            default_headers={"Accept": "application/json"},
            created_by=qa.id,
        )
        db.add(api_col)
        db.flush()
        db.add(
            APIRequest(
                collection_id=api_col.id,
                name="Platform Health Check",
                method="GET",
                url="/api/v1/health",
                expected_status=200,
                max_response_time_ms=500,
                response_schema={
                    "type": "object",
                    "required": ["status", "service"],
                    "properties": {"status": {"type": "string"}, "service": {"type": "string"}},
                },
            )
        )
        db.add(
            APIRequest(
                collection_id=api_col.id,
                name="OpenAPI Schema Endpoint",
                method="GET",
                url="/openapi.json",
                expected_status=200,
                max_response_time_ms=1000,
            )
        )

        # Scheduled job
        db.add(
            ScheduledJob(
                project_id=proj1.id,
                name="Hourly Ledger Smoke Run",
                framework="pytest",
                script_ids=[script1.id],
                interval_minutes=60,
                is_active=True,
                next_run_at=now + timedelta(minutes=60),
                created_by=qa.id,
            )
        )

        # Notifications & Project Activities
        db.add(
            Notification(
                user_id=admin.id,
                category="system",
                title="Welcome to TestForge Enterprise",
                message="Platform initialized with sample projects, AI test engines, and execution pipelines.",
                link="/dashboard",
            )
        )
        db.add(
            Notification(
                user_id=dev.id,
                category="bug_assigned",
                title="Bug Assigned: FIN-BUG-0001",
                message="Marcus Chen assigned you to Decimal rounding mismatch on 1.5% transfer fee (critical).",
                link="/bugs",
            )
        )
        db.add(
            ProjectActivity(
                project_id=proj1.id,
                actor_id=pm.id,
                action="project.initialized",
                entity_type="project",
                entity_id=proj1.id,
                summary="Priya Nair initialized FinCore Payment Gateway workspace",
            )
        )

        db.commit()
        print("TestForge enterprise seed completed successfully.")
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
