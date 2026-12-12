import json
import logging

from app.core.logging import JsonFormatter


def test_json_formatter_includes_structured_request_fields():
    record = logging.makeLogRecord(
        {
            "name": "app.main",
            "levelno": logging.INFO,
            "levelname": "INFO",
            "msg": "http_request",
            "request_id": "request-123",
            "method": "GET",
            "path": "/api/v1/health/live",
            "status_code": 200,
            "duration_ms": 3.5,
        }
    )

    payload = json.loads(JsonFormatter().format(record))

    assert payload["request_id"] == "request-123"
    assert payload["method"] == "GET"
    assert payload["status_code"] == 200
