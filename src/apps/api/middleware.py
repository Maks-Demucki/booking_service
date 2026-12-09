from collections.abc import Callable
import time

from django.http import HttpRequest, HttpResponse
from loguru import logger


class RequestLoggingMiddleware:
    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    @logger.catch(reraise=True)
    def __call__(self, request: HttpRequest) -> HttpResponse:
        started_at = time.perf_counter()
        response = self.get_response(request)
        duration_ms = round((time.perf_counter() - started_at) * 1000, 2)

        if response.status_code >= 500:
            level = "ERROR"
        elif response.status_code >= 400:
            level = "WARNING"
        else:
            level = "INFO"

        logger.bind(
            method=request.method,
            path=request.path,
            status_code=response.status_code,
            duration_ms=duration_ms,
        ).log(level, "HTTP request completed")
        return response

    def process_exception(self, request: HttpRequest, exception: Exception) -> None:
        logger.bind(method=request.method, path=request.path).opt(exception=exception).error(
            "Unhandled request exception"
        )
