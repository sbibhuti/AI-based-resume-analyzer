import asyncio

import httpx
from starlette.responses import JSONResponse

from app.middleware.rate_limit import RateLimitMiddleware


class FakeScript:
    def __init__(self) -> None:
        self.count = 0

    async def __call__(self, *, keys: list[str], args: list[int]) -> int:
        self.count += 1
        return self.count


class FakeRedis:
    def __init__(self) -> None:
        self.script = FakeScript()

    def register_script(self, _: str) -> FakeScript:
        return self.script

    async def ttl(self, _: str) -> int:
        return 60


async def app(scope: dict, receive, send) -> None:
    response = JSONResponse({"ok": True})
    await response(scope, receive, send)


def test_auth_bucket_returns_429_and_headers() -> None:
    limiter = RateLimitMiddleware(app, FakeRedis())

    async def exercise() -> list[httpx.Response]:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=limiter), base_url="http://test") as client:
            return [await client.post("/api/auth/login") for _ in range(11)]

    responses = asyncio.run(exercise())
    assert responses[0].headers["x-ratelimit-limit"] == "10"
    assert responses[0].headers["x-ratelimit-remaining"] == "9"
    assert responses[-1].status_code == 429
    assert responses[-1].headers["retry-after"] == "60"
