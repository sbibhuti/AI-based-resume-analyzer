import logging
from collections.abc import Awaitable, Callable

from redis.asyncio import Redis
from redis.exceptions import RedisError
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.config import settings

logger = logging.getLogger(__name__)
ASGIApp = Callable[[dict, Callable[[], Awaitable[dict]], Callable[[dict], Awaitable[None]]], Awaitable[None]]


class RateLimitMiddleware:
    def __init__(self, app: ASGIApp, redis: Redis) -> None:
        self.app = app
        self.redis = redis
        self.increment_script = self.redis.register_script(
            "local count = redis.call('incr', KEYS[1]); "
            "if count == 1 then redis.call('expire', KEYS[1], ARGV[1]); end; "
            "return count"
        )

    def limit_for(self, path: str) -> int:
        if path in {"/api/auth/login", "/api/auth/register"}:
            return settings.rate_limit_auth_per_window
        if path == "/api/resumes/upload":
            return settings.rate_limit_upload_per_window
        if path.startswith("/api/analysis"):
            return settings.rate_limit_analysis_per_window
        if path.startswith("/api/interviews"):
            return settings.rate_limit_interview_per_window
        return settings.rate_limit_default_per_window

    async def __call__(self, scope: dict, receive: Callable[[], Awaitable[dict]], send: Callable[[dict], Awaitable[None]]) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        request = Request(scope, receive=receive)
        path = request.url.path
        if not settings.rate_limit_enabled or request.method == "OPTIONS" or path in {"/health", "/docs", "/openapi.json", "/redoc"}:
            await self.app(scope, receive, send)
            return
        client_host = request.client.host if request.client else "unknown"
        limit = self.limit_for(path)
        key = f"careerforge:rate:{client_host}:{path}"
        try:
            count = int(await self.increment_script(keys=[key], args=[settings.rate_limit_window_seconds]))
            ttl = max(1, int(await self.redis.ttl(key)))
        except RedisError:
            logger.warning("Rate limiter unavailable; allowing request", extra={"path": path, "client_host": client_host})
            await self.app(scope, receive, send)
            return
        remaining = max(0, limit - count)
        if count > limit:
            response = JSONResponse({"detail": "Too many requests. Please try again shortly."}, status_code=429, headers={"Retry-After": str(ttl), "X-RateLimit-Limit": str(limit), "X-RateLimit-Remaining": "0"})
            await response(scope, receive, send)
            return

        async def send_with_headers(message: dict) -> None:
            if message["type"] == "http.response.start":
                headers = list(message.get("headers", []))
                headers.extend([(b"x-ratelimit-limit", str(limit).encode()), (b"x-ratelimit-remaining", str(remaining).encode()), (b"x-ratelimit-reset", str(ttl).encode())])
                message = {**message, "headers": headers}
            await send(message)

        await self.app(scope, receive, send_with_headers)