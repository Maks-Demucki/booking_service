from io import StringIO
import json

from django.http import HttpResponse
from django.test import RequestFactory
from loguru import logger
import pytest

from apps.api.middleware import RequestLoggingMiddleware


def test_request_logs_status_duration_and_path_without_query_string():
    output = StringIO()
    sink_id = logger.add(output, level="INFO", serialize=True, enqueue=False)
    request = RequestFactory().get("/api/v1/rooms/?token=do-not-log")
    middleware = RequestLoggingMiddleware(lambda _: HttpResponse(status=200))

    try:
        middleware(request)
    finally:
        logger.remove(sink_id)

    record = json.loads(output.getvalue())["record"]
    assert record["extra"]["method"] == "GET"
    assert record["extra"]["path"] == "/api/v1/rooms/"
    assert record["extra"]["status_code"] == 200
    assert record["extra"]["duration_ms"] >= 0
    assert "do-not-log" not in output.getvalue()


def test_uncaught_middleware_exception_is_logged_and_reraised():
    output = StringIO()
    sink_id = logger.add(output, level="ERROR", serialize=True, enqueue=False)

    def fail_request(_):
        raise RuntimeError("request failed")

    middleware = RequestLoggingMiddleware(fail_request)
    try:
        with pytest.raises(RuntimeError, match="request failed"):
            middleware(RequestFactory().get("/api/v1/rooms/"))
    finally:
        logger.remove(sink_id)

    assert "request failed" in output.getvalue()
