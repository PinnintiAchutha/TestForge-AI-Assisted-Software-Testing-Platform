"""Unit tests for JUnit XML export serializer."""

import xml.etree.ElementTree as ET

from app.models.execution import TestResult, TestRun
from app.services.junit_export_service import export_run_to_junit_xml


def test_export_run_to_junit_xml():
    run = TestRun(
        id=1,
        project_id=1,
        name="Nightly Smoke",
        framework="pytest",
        total_tests=2,
        passed_tests=1,
        failed_tests=1,
        skipped_tests=0,
        duration_seconds=1.25,
    )
    run.results = [
        TestResult(test_name="test_login", status="passed", duration_ms=120.0),
        TestResult(
            test_name="test_refund",
            status="failed",
            duration_ms=250.0,
            error_message="AssertionError: 400 != 200",
            stack_trace="line 42: assert 400 == 200",
        ),
    ]
    xml_text = export_run_to_junit_xml(run)
    root = ET.fromstring(xml_text)
    assert root.tag == "testsuite"
    assert root.attrib["tests"] == "2"
    assert root.attrib["failures"] == "1"
    assert root.find(".//failure").attrib["message"] == "AssertionError: 400 != 200"
