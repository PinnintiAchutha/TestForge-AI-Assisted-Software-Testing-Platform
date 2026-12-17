"""Export TestRun & TestResult records into standard CI-compatible JUnit XML."""

import xml.etree.ElementTree as ET

from app.models.execution import TestRun


def export_run_to_junit_xml(run: TestRun) -> str:
    """Serialize a TestRun and its TestResults into JUnit XML format."""
    suite = ET.Element(
        "testsuite",
        attrib={
            "name": run.name,
            "tests": str(run.total_tests),
            "failures": str(run.failed_tests),
            "skipped": str(run.skipped_tests),
            "time": str(run.duration_seconds),
        },
    )
    for res in run.results:
        tc = ET.SubElement(
            suite,
            "testcase",
            attrib={
                "classname": run.framework,
                "name": res.test_name,
                "time": str(round(res.duration_ms / 1000.0, 4)),
            },
        )
        if res.status in {"failed", "error"}:
            fail = ET.SubElement(
                tc,
                "failure",
                attrib={"message": res.error_message or "Test failed"},
            )
            fail.text = res.stack_trace or res.error_message or ""
        elif res.status == "skipped":
            ET.SubElement(tc, "skipped", attrib={"message": "Skipped"})

    return '<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(suite, encoding="unicode")
