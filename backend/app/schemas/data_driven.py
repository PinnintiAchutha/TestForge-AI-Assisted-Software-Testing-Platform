"""Pydantic schemas for data-driven test matrices, synthetic generation, and parameterized runs."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class DatasetFieldSpec(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    field_type: str = "string"  # string, integer, float, email, boolean, enum, uuid, date, password, url
    required: bool = True
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    enum_values: List[str] = Field(default_factory=list)
    pattern: Optional[str] = None


class SyntheticGenerateRequest(BaseModel):
    project_id: int
    name: str = Field(min_length=2, max_length=180)
    description: Optional[str] = None
    fields: List[DatasetFieldSpec] = Field(min_length=1)
    nominal_count: int = Field(default=5, ge=1, le=200)
    include_boundary: bool = True
    include_invalid_edge: bool = True
    save_dataset: bool = True
    seed: Optional[int] = 42


class DatasetCreateRequest(BaseModel):
    project_id: int
    name: str = Field(min_length=2, max_length=180)
    description: Optional[str] = None
    source_format: str = "json"
    schema_fields: List[DatasetFieldSpec] = Field(default_factory=list)
    rows: List[Dict[str, Any]] = Field(min_length=1)


class DatasetOut(BaseModel):
    id: int
    project_id: int
    name: str
    description: Optional[str] = None
    source_format: str
    schema_fields: List[Dict[str, Any]] = []
    rows: List[Dict[str, Any]] = []
    row_count: int
    validation_summary: Dict[str, Any] = {}
    created_at: datetime

    model_config = {"from_attributes": True}


class ParameterizedRunRequest(BaseModel):
    project_id: int
    dataset_id: int
    test_script_id: int
    name: str = Field(min_length=2, max_length=200)
    max_rows: int = Field(default=50, ge=1, le=200)
    timeout_per_row_seconds: int = Field(default=15, ge=3, le=120)


class ParameterizedRunOut(BaseModel):
    id: int
    project_id: int
    dataset_id: int
    test_script_id: int
    test_run_id: Optional[int] = None
    name: str
    total_rows: int
    passed_rows: int
    failed_rows: int
    duration_seconds: float
    row_results: List[Dict[str, Any]] = []
    created_at: datetime

    model_config = {"from_attributes": True}
