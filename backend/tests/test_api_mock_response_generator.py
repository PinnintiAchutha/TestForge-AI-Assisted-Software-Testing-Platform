from app.services.api_mock_response_generator import generate_mock_from_schema


def test_generate_mock_from_nested_schema():
    schema = {
        "type": "object",
        "properties": {
            "id": {"type": "integer", "minimum": 10},
            "status": {"type": "string", "enum": ["active", "paused"]},
            "email": {"type": "string", "format": "email"},
            "active": {"type": "boolean"},
            "tags": {"type": "array", "items": {"type": "string"}},
        },
    }
    mock = generate_mock_from_schema(schema)
    assert mock["id"] == 10
    assert mock["status"] == "active"
    assert mock["email"] == "sample@example.test"
    assert mock["active"] is True
    assert mock["tags"] == ["sample-value"]
