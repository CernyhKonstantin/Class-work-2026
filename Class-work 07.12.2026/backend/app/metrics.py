import time
from fastapi import Request, Response
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from starlette.middleware.base import BaseHTTPMiddleware

HTTP_REQUESTS_TOTAL = Counter(
    "lms_http_requests_total",
    "Total HTTP requests received by the LMS API",
    ["method", "path", "status_code"],
)

HTTP_REQUEST_DURATION_SECONDS = Histogram(
    "lms_http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "path"],
)

AUTH_FAILURES_TOTAL = Counter(
    "lms_auth_failures_total",
    "Total failed authentication attempts",
    ["reason"],
)


class PrometheusMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start = time.perf_counter()
        response: Response = await call_next(request)
        elapsed = time.perf_counter() - start
        path = request.url.path
        status_code = str(response.status_code)

        HTTP_REQUESTS_TOTAL.labels(method=request.method, path=path, status_code=status_code).inc()
        HTTP_REQUEST_DURATION_SECONDS.labels(method=request.method, path=path).observe(elapsed)
        return response


def metrics_response() -> Response:
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
