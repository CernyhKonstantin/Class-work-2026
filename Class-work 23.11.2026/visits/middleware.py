import logging
import time

logger = logging.getLogger("request_logger")

class LoggingMiddleware:
    """Log elapsed time, HTTP method, URL, and cookies except CSRF cookies."""
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        started = time.perf_counter()
        method = request.method
        url = request.get_full_path()
        safe_cookies = {key: value for key, value in request.COOKIES.items()
                         if key.lower() not in {"csrftoken", "csrf"}}
        logger.info("Request started | method=%s | url=%s | cookies=%s", method, url, safe_cookies)
        try:
            response = self.get_response(request)
            return response
        finally:
            elapsed_ms = (time.perf_counter() - started) * 1000
            logger.info("Request finished | method=%s | url=%s | duration=%.2f ms", method, url, elapsed_ms)
