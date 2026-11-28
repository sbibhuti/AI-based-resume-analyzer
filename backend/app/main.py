from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from redis.asyncio import Redis

from app.api import analysis, auth, interviews, jobs, provider, roadmap, resumes
from app.config import settings
from app.middleware.rate_limit import RateLimitMiddleware


rate_limit_redis = Redis.from_url(settings.redis_url, decode_responses=True)


@asynccontextmanager
async def lifespan(application: FastAPI):
    application.state.redis = rate_limit_redis
    yield
    await rate_limit_redis.aclose()


app = FastAPI(title="CareerForge API", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RateLimitMiddleware, redis=rate_limit_redis)

app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(resumes.router, prefix="/api/resumes", tags=["resumes"])
app.include_router(jobs.router, prefix="/api/jobs", tags=["jobs"])
app.include_router(analysis.router, prefix="/api/analysis", tags=["analysis"])
app.include_router(interviews.router, prefix="/api/interviews", tags=["interviews"])
app.include_router(roadmap.router, prefix="/api/roadmaps", tags=["roadmaps"])
app.include_router(provider.router, prefix="/api/provider", tags=["provider"])


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}