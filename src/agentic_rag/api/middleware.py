"""Request identifiers and one completion log per HTTP request."""

import logging
import time
from uuid import uuid4

from starlette.types import ASGIApp, Message, Receive, Scope, Send

logger = logging.getLogger(__name__)


class RequestLoggingMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = str(uuid4())
        path = scope.get("path", "")
        segments = path.strip("/").split("/")
        thread_id = segments[1] if len(segments) > 1 and segments[0] == "threads" else "-"
        started = time.perf_counter()
        status_code = 500
        logged = False

        async def send_with_request_id(message: Message) -> None:
            nonlocal status_code, logged
            if message["type"] == "http.response.start":
                status_code = message["status"]
                headers = list(message.get("headers", []))
                headers.append((b"x-request-id", request_id.encode("ascii")))
                message = {**message, "headers": headers}

            await send(message)
            if message["type"] == "http.response.body" and not message.get("more_body", False):
                duration_ms = (time.perf_counter() - started) * 1000
                logger.info(
                    "HTTP request request_id=%s thread_id=%s path=%s status=%s duration_ms=%.2f",
                    request_id,
                    thread_id,
                    path,
                    status_code,
                    duration_ms,
                )
                logged = True

        try:
            await self.app(scope, receive, send_with_request_id)
        finally:
            if not logged:
                duration_ms = (time.perf_counter() - started) * 1000
                logger.info(
                    "HTTP request request_id=%s thread_id=%s path=%s status=%s duration_ms=%.2f",
                    request_id,
                    thread_id,
                    path,
                    status_code,
                    duration_ms,
                )
