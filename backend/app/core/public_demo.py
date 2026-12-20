"""Public surface for the hosted synthetic demonstration."""
import re
from time import monotonic

from fastapi.responses import JSONResponse


POST_PATHS = {
    "/api/query",
    "/api/query/evidence/verify",
    "/api/query/semantic-audit",
    "/api/query/verify",
    "/api/hallucination/test-candidate",
}
GET_PATHS = {
    "/", "/health", "/api/databases", "/api/history", "/api/settings",
    "/api/query/evidence/key", "/api/hallucination/benchmarks",
    "/api/hallucination/telemetry",
}


class PublicDemo:
    def __init__(self, app):
        self.app = app
        self.tokens = 30
        self.updated = monotonic()

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        path = scope["path"]
        method = scope["method"]
        if method == "GET" and (
            path in GET_PATHS or path.startswith("/static/")
            or re.fullmatch(r"/api/databases/[a-z_]+/schema", path)
        ):
            return await self.app(scope, receive, send)
        if method != "POST" or path not in POST_PATHS:
            response = JSONResponse({"detail": "Unavailable in the public demo."}, status_code=404)
            return await response(scope, receive, send)
        now = monotonic()
        self.tokens = min(30, self.tokens + (now - self.updated))
        self.updated = now
        if self.tokens < 1:
            response = JSONResponse(
                {"detail": "The demo is busy. Try again shortly."},
                status_code=429,
                headers={"Retry-After": "1"},
            )
            return await response(scope, receive, send)
        self.tokens -= 1
        return await self.app(scope, receive, send)
