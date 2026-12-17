"""Deterministic JSON Schema mock payload generator for offline API testing."""
from __future__ import annotations

from typing import Any


def generate_mock_from_schema(schema: dict[str, Any], depth: int = 0) -> Any:
    """Recursively synthesize deterministic sample JSON matching a JSON Schema object."""
    if not isinstance(schema, dict) or depth > 6:
        return None

    if "enum" in schema and isinstance(schema["enum"], list) and schema["enum"]:
        return schema["enum"][0]

    schema_type = schema.get("type", "object" if "properties" in schema else "string")
    if isinstance(schema_type, list):
        schema_type = next((t for t in schema_type if t != "null"), "string")

    if schema_type == "object":
        props = schema.get("properties") or {}
        return {k: generate_mock_from_schema(v, depth + 1) for k, v in props.items()}

    if schema_type == "array":
        item_schema = schema.get("items") or {"type": "string"}
        return [generate_mock_from_schema(item_schema, depth + 1)]

    if schema_type == "integer":
        return int(schema.get("minimum", 1))
    if schema_type == "number":
        return float(schema.get("minimum", 1.5))
    if schema_type == "boolean":
        return True

    fmt = schema.get("format", "")
    if fmt == "email":
        return "sample@example.test"
    if fmt == "date-time":
        return "2026-01-01T00:00:00Z"
    if fmt == "uuid":
        return "00000000-0000-4000-8000-000000000001"
    return "sample-value"
