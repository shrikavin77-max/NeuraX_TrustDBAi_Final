"""Bound JSON before FastAPI parses it, even without Content-Length."""
from fastapi.responses import JSONResponse


class QueryBodyLimit:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        path = scope.get("path", "")
        if scope["type"] != "http" or scope["method"] != "POST" or not path.startswith(("/api/query", "/api/hallucination")):
            return await self.app(scope, receive, send)
        limit = 8 * 1024 * 1024 if path.rstrip("/").endswith("/evidence/verify") else 128 * 1024
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            if len(body) + len(message["body"]) > limit:
                response = JSONResponse({"code": "TOO_LARGE", "detail": "Request exceeds size limit."}, status_code=413)
                return await response(scope, receive, send)
            body.extend(message["body"])
            if not message.get("more_body"):
                break

        pending = True

        async def replay():
            nonlocal pending
            if not pending:
                return await receive()
            pending = False
            return {"type": "http.request", "body": bytes(body), "more_body": False}

        await self.app(scope, replay, send)
