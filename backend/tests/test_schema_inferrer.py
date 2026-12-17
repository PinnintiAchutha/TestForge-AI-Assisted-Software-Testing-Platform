"""Unit tests for JSON Schema inferrer."""

import jsonschema

from app.services.schema_inferrer import infer_json_schema


def test_infer_json_schema_validates_payload():
    sample = {"status": "ok", "count": 3, "items": [{"id": 1, "active": True}]}
    schema = infer_json_schema(sample)
    assert schema["type"] == "object"
    assert "status" in schema["required"]
    jsonschema.validate(instance=sample, schema=schema)
