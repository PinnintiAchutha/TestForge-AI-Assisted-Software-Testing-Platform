"""Synthetic Test Data Generator, CSV/JSON/Excel Dataset Manager, Validator, and Parameterized Execution Engine."""

import csv
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from faker import Faker
from fastapi import HTTPException
from openpyxl import Workbook, load_workbook
from sqlalchemy.orm import Session

from app.models.data_driven import ParameterizedRun, TestDataset
from app.models.execution import TestResult, TestRun, TestScript
from app.models.project import Project
from app.models.user import User
from app.schemas.data_driven import (
    DatasetCreateRequest,
    DatasetFieldSpec,
    ParameterizedRunRequest,
    SyntheticGenerateRequest,
)
from app.services.audit_service import record_project_activity
from app.services.execution_engine import validate_script_safety


def _generate_nominal_value(fake: Faker, f: DatasetFieldSpec) -> Any:
    ft = f.field_type.lower()
    lo = int(f.min_value) if f.min_value is not None else 1
    hi = int(f.max_value) if f.max_value is not None else 100
    if hi < lo:
        hi = lo + 10

    if ft == "integer":
        return fake.random_int(min=lo, max=hi)
    if ft == "float":
        lo_f = float(f.min_value) if f.min_value is not None else 1.0
        hi_f = float(f.max_value) if f.max_value is not None else 100.0
        return round(fake.pyfloat(min_value=lo_f, max_value=hi_f), 2)
    if ft == "email":
        return fake.email()
    if ft == "boolean":
        return fake.boolean()
    if ft == "uuid":
        return str(uuid.uuid4())
    if ft == "date":
        return fake.date()
    if ft == "url":
        return fake.url()
    if ft == "password":
        return fake.password(length=max(10, lo), special_chars=True, digits=True, upper_case=True)
    if ft == "enum" and f.enum_values:
        return fake.random_element(elements=f.enum_values)
    max_len = min(40, int(f.max_value)) if f.max_value else 16
    min_len = max(3, int(f.min_value)) if f.min_value else 4
    if max_len < min_len:
        max_len = min_len + 4
    word = fake.pystr(min_chars=min_len, max_chars=max_len)
    return word


def _generate_boundary_values(f: DatasetFieldSpec) -> List[Any]:
    ft = f.field_type.lower()
    lo = f.min_value if f.min_value is not None else 1
    hi = f.max_value if f.max_value is not None else 100
    if ft == "integer":
        return [int(lo), int(hi), int(lo) - 1, int(hi) + 1, 0]
    if ft == "float":
        return [float(lo), float(hi), round(float(lo) - 0.01, 2), round(float(hi) + 0.01, 2), 0.0]
    if ft in {"string", "password"}:
        min_l = max(1, int(lo))
        max_l = min(256, int(hi))
        return ["a" * min_l, "a" * max_l, "a" * max(0, min_l - 1), "a" * (max_l + 1)]
    if ft == "email":
        return ["a@b.co", f"{'x' * 40}@example.com", "invalid-email"]
    if ft == "enum" and f.enum_values:
        return [f.enum_values[0], f.enum_values[-1], "__UNKNOWN_ENUM__"]
    return [None, ""]


def _generate_invalid_edge_values(f: DatasetFieldSpec) -> List[Any]:
    ft = f.field_type.lower()
    common_probes = [None, "", "   ", "' OR '1'='1", "<script>alert(1)</script>", "тест-🚀-unicode"]
    if ft in {"integer", "float"}:
        return [None, "not_a_number", -99999999, 10**9]
    if ft == "email":
        return [None, "missing-at.com", "@nodomain.com", "user@.invalid", "' OR 1=1--"]
    if ft == "boolean":
        return [None, "maybe", 2]
    return common_probes


def validate_dataset_rows(schema_fields: List[Dict[str, Any]], rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Validate dataset rows against declared field types, bounds, enums, and patterns."""
    field_specs = [DatasetFieldSpec(**f) if not isinstance(f, DatasetFieldSpec) else f for f in schema_fields]
    errors: List[Dict[str, Any]] = []
    valid_rows = 0

    for idx, row in enumerate(rows):
        row_errs: List[str] = []
        for spec in field_specs:
            val = row.get(spec.name)
            if spec.required and (val is None or val == ""):
                row_errs.append(f"Field '{spec.name}' is required")
                continue
            if val is None or val == "":
                continue

            ft = spec.field_type.lower()
            if ft == "integer":
                if isinstance(val, bool) or not isinstance(val, int):
                    row_errs.append(f"'{spec.name}' must be integer")
                else:
                    if spec.min_value is not None and val < spec.min_value:
                        row_errs.append(f"'{spec.name}' ({val}) < min {spec.min_value}")
                    if spec.max_value is not None and val > spec.max_value:
                        row_errs.append(f"'{spec.name}' ({val}) > max {spec.max_value}")
            elif ft == "float":
                if isinstance(val, bool) or not isinstance(val, (int, float)):
                    row_errs.append(f"'{spec.name}' must be numeric")
                else:
                    if spec.min_value is not None and val < spec.min_value:
                        row_errs.append(f"'{spec.name}' ({val}) < min {spec.min_value}")
                    if spec.max_value is not None and val > spec.max_value:
                        row_errs.append(f"'{spec.name}' ({val}) > max {spec.max_value}")
            elif ft == "email":
                if not isinstance(val, str) or not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", val):
                    row_errs.append(f"'{spec.name}' is not a valid email")
            elif ft == "enum" and spec.enum_values:
                if str(val) not in spec.enum_values:
                    row_errs.append(f"'{spec.name}' value '{val}' not in enum {spec.enum_values}")
            elif ft in {"string", "password"} and isinstance(val, str):
                if spec.min_value is not None and len(val) < spec.min_value:
                    row_errs.append(f"'{spec.name}' length {len(val)} < min {int(spec.min_value)}")
                if spec.max_value is not None and len(val) > spec.max_value:
                    row_errs.append(f"'{spec.name}' length {len(val)} > max {int(spec.max_value)}")

            if spec.pattern and isinstance(val, str):
                if not re.search(spec.pattern, val):
                    row_errs.append(f"'{spec.name}' does not match pattern {spec.pattern}")

        if row_errs:
            errors.append({"row_index": idx, "errors": row_errs})
        else:
            valid_rows += 1

    return {
        "total_rows": len(rows),
        "valid_rows": valid_rows,
        "invalid_rows": len(errors),
        "is_fully_valid": len(errors) == 0,
        "sample_errors": errors[:25],
    }


def generate_synthetic_dataset(
    db: Session,
    payload: SyntheticGenerateRequest,
    actor: User,
) -> Dict[str, Any]:
    """Generate nominal, boundary-value, and invalid/edge-case synthetic rows and optionally persist."""
    project = db.query(Project).filter(Project.id == payload.project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    fake = Faker()
    if payload.seed is not None:
        Faker.seed(payload.seed)

    rows: List[Dict[str, Any]] = []
    # 1. Nominal rows
    for i in range(payload.nominal_count):
        row = {"_case_type": "nominal", "_row_label": f"nominal_{i + 1}"}
        for f in payload.fields:
            row[f.name] = _generate_nominal_value(fake, f)
        rows.append(row)

    # 2. Boundary rows
    if payload.include_boundary:
        base = {f.name: _generate_nominal_value(fake, f) for f in payload.fields}
        for f in payload.fields:
            for idx, bval in enumerate(_generate_boundary_values(f)):
                r = dict(base)
                r[f.name] = bval
                r["_case_type"] = "boundary"
                r["_row_label"] = f"bva_{f.name}_{idx + 1}"
                rows.append(r)

    # 3. Invalid & edge-case rows
    if payload.include_invalid_edge:
        base = {f.name: _generate_nominal_value(fake, f) for f in payload.fields}
        for f in payload.fields:
            for idx, eval_v in enumerate(_generate_invalid_edge_values(f)[:4]):
                r = dict(base)
                r[f.name] = eval_v
                r["_case_type"] = "invalid_edge"
                r["_row_label"] = f"edge_{f.name}_{idx + 1}"
                rows.append(r)

    schema_dicts = [f.model_dump() for f in payload.fields]
    val_summary = validate_dataset_rows(schema_dicts, rows)

    dataset = None
    if payload.save_dataset:
        dataset = TestDataset(
            project_id=payload.project_id,
            name=payload.name,
            description=payload.description,
            source_format="synthetic",
            schema_fields=schema_dicts,
            rows=rows,
            row_count=len(rows),
            validation_summary=val_summary,
            created_by=actor.id,
        )
        db.add(dataset)
        record_project_activity(
            db,
            project_id=payload.project_id,
            actor_id=actor.id,
            action="dataset.generated",
            entity_type="test_dataset",
            entity_id=None,
            summary=f"Generated synthetic dataset '{payload.name}' ({len(rows)} rows)",
        )
        db.commit()
        db.refresh(dataset)

    return {
        "dataset_id": dataset.id if dataset else None,
        "name": payload.name,
        "row_count": len(rows),
        "validation_summary": val_summary,
        "rows": rows,
        "schema_fields": schema_dicts,
    }


def create_dataset(db: Session, payload: DatasetCreateRequest, actor: User) -> TestDataset:
    project = db.query(Project).filter(Project.id == payload.project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    schema_dicts = [f.model_dump() for f in payload.schema_fields]
    val_summary = validate_dataset_rows(schema_dicts, payload.rows) if schema_dicts else {
        "total_rows": len(payload.rows),
        "valid_rows": len(payload.rows),
        "invalid_rows": 0,
        "is_fully_valid": True,
        "sample_errors": [],
    }
    ds = TestDataset(
        project_id=payload.project_id,
        name=payload.name,
        description=payload.description,
        source_format=payload.source_format,
        schema_fields=schema_dicts,
        rows=payload.rows,
        row_count=len(payload.rows),
        validation_summary=val_summary,
        created_by=actor.id,
    )
    db.add(ds)
    db.commit()
    db.refresh(ds)
    return ds


def import_dataset_file(
    db: Session,
    *,
    project_id: int,
    name: str,
    fmt: str,
    content_bytes: bytes,
    actor: User,
) -> TestDataset:
    """Parse CSV, JSON, or Excel (.xlsx) upload into a persisted TestDataset."""
    rows: List[Dict[str, Any]] = []
    fmt_lower = fmt.lower()
    if fmt_lower == "json":
        parsed = json.loads(content_bytes.decode("utf-8"))
        if not isinstance(parsed, list):
            raise HTTPException(status_code=400, detail="JSON dataset must be an array of objects")
        rows = [dict(r) for r in parsed if isinstance(r, dict)]
    elif fmt_lower == "csv":
        reader = csv.DictReader(io.StringIO(content_bytes.decode("utf-8", errors="replace")))
        rows = [dict(r) for r in reader]
    elif fmt_lower == "xlsx":
        wb = load_workbook(io.BytesIO(content_bytes), read_only=True, data_only=True)
        ws = wb.active
        all_vals = list(ws.iter_rows(values_only=True))
        if len(all_vals) >= 2:
            headers = [str(h) if h is not None else f"col_{i}" for i, h in enumerate(all_vals[0])]
            for row_vals in all_vals[1:]:
                rows.append(dict(zip(headers, row_vals)))
    else:
        raise HTTPException(status_code=400, detail="Format must be csv, json, or xlsx")

    if not rows:
        raise HTTPException(status_code=400, detail="Uploaded dataset contains zero rows")

    inferred_schema = [
        {"name": k, "field_type": "string", "required": False}
        for k in rows[0].keys()
        if not str(k).startswith("_")
    ]
    return create_dataset(
        db,
        DatasetCreateRequest(
            project_id=project_id,
            name=name,
            source_format=fmt_lower,
            schema_fields=[DatasetFieldSpec(**f) for f in inferred_schema],
            rows=rows,
        ),
        actor,
    )


def export_dataset_bytes(dataset: TestDataset, fmt: str) -> bytes:
    """Serialize a TestDataset into CSV, JSON, or Excel (.xlsx) bytes."""
    fmt_lower = fmt.lower()
    rows = dataset.rows or []
    if fmt_lower == "json":
        return json.dumps(rows, indent=2, default=str).encode("utf-8")

    headers = list(rows[0].keys()) if rows else [f.get("name", "col") for f in (dataset.schema_fields or [])]
    if fmt_lower == "csv":
        out = io.StringIO()
        writer = csv.DictWriter(out, fieldnames=headers, extrasaction="ignore")
        writer.writeheader()
        for r in rows:
            writer.writerow(r)
        return out.getvalue().encode("utf-8")

    if fmt_lower == "xlsx":
        wb = Workbook()
        ws = wb.active
        ws.title = "Dataset"
        ws.append(headers)
        for r in rows:
            ws.append([r.get(h) for h in headers])
        buf = io.BytesIO()
        wb.save(buf)
        return buf.getvalue()

    raise HTTPException(status_code=400, detail="Export format must be csv, json, or xlsx")


def execute_parameterized_run(
    db: Session,
    payload: ParameterizedRunRequest,
    actor: User,
) -> ParameterizedRun:
    """Execute a validated TestScript parameterized across every row of a TestDataset."""
    ds = db.query(TestDataset).filter(TestDataset.id == payload.dataset_id, TestDataset.project_id == payload.project_id).first()
    if not ds:
        raise HTTPException(status_code=404, detail="TestDataset not found")
    script = db.query(TestScript).filter(TestScript.id == payload.test_script_id, TestScript.project_id == payload.project_id).first()
    if not script:
        raise HTTPException(status_code=404, detail="TestScript not found")

    is_safe, note = validate_script_safety(script.script_content, script.framework)
    if not is_safe:
        raise HTTPException(status_code=400, detail=f"Script failed safety validation: {note}")

    run = TestRun(
        project_id=payload.project_id,
        name=f"[Data-Driven] {payload.name}",
        trigger_type="data_driven",
        framework=script.framework,
        status="running",
        parallel_workers=1,
        timeout_seconds=payload.timeout_per_row_seconds,
        triggered_by=actor.id,
        started_at=datetime.now(timezone.utc),
    )
    db.add(run)
    db.flush()

    rows_to_run = (ds.rows or [])[: payload.max_rows]
    row_results: List[Dict[str, Any]] = []
    passed = failed = 0
    t_start = time.perf_counter()

    with tempfile.TemporaryDirectory(prefix="tf_ddt_") as tmp_dir:
        tmp_path = Path(tmp_dir)
        script_file = tmp_path / "test_parameterized.py"
        script_file.write_text(script.script_content, encoding="utf-8")

        for idx, row in enumerate(rows_to_run):
            row_label = str(row.get("_row_label") or f"row_{idx + 1}")
            env = os.environ.copy()
            env["TESTFORGE_ROW_JSON"] = json.dumps(row, default=str)
            env["PYTHONDONTWRITEBYTECODE"] = "1"
            r_t0 = time.perf_counter()
            try:
                proc = subprocess.run(
                    [sys.executable, "-m", "pytest", str(script_file), "-q", "--tb=short"],
                    cwd=str(tmp_path),
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=payload.timeout_per_row_seconds,
                )
                ok = proc.returncode == 0
                err = None if ok else (proc.stdout or proc.stderr)[-400:]
            except subprocess.TimeoutExpired:
                ok = False
                err = f"Timed out after {payload.timeout_per_row_seconds}s"
            dur_ms = round((time.perf_counter() - r_t0) * 1000, 2)

            if ok:
                passed += 1
            else:
                failed += 1

            row_results.append(
                {
                    "row_index": idx,
                    "row_label": row_label,
                    "case_type": row.get("_case_type", "custom"),
                    "status": "passed" if ok else "failed",
                    "duration_ms": dur_ms,
                    "error": err,
                    "inputs": {k: v for k, v in row.items() if not str(k).startswith("_")},
                }
            )
            db.add(
                TestResult(
                    test_run_id=run.id,
                    test_script_id=script.id,
                    test_name=f"{script.name}[{row_label}]",
                    status="passed" if ok else "failed",
                    duration_ms=dur_ms,
                    error_message=err,
                )
            )

    total_dur = round(time.perf_counter() - t_start, 3)
    run.total_tests = len(rows_to_run)
    run.passed_tests = passed
    run.failed_tests = failed
    run.duration_seconds = total_dur
    run.status = "completed" if failed == 0 else "failed"
    run.completed_at = datetime.now(timezone.utc)
    run.execution_log = f"Data-driven run executed {len(rows_to_run)} rows: {passed} passed, {failed} failed."

    ddt_run = ParameterizedRun(
        project_id=payload.project_id,
        dataset_id=ds.id,
        test_script_id=script.id,
        test_run_id=run.id,
        name=payload.name,
        total_rows=len(rows_to_run),
        passed_rows=passed,
        failed_rows=failed,
        duration_seconds=total_dur,
        row_results=row_results,
        created_by=actor.id,
    )
    db.add(ddt_run)
    record_project_activity(
        db,
        project_id=payload.project_id,
        actor_id=actor.id,
        action="data_driven.executed",
        entity_type="parameterized_run",
        entity_id=None,
        summary=f"Executed data-driven run '{payload.name}': {passed}/{len(rows_to_run)} rows passed",
    )
    db.commit()
    db.refresh(ddt_run)
    return ddt_run
