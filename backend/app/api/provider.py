from fastapi import APIRouter

from app.ai.client import provider_configured
from app.config import settings

router = APIRouter()


@router.get("/status")
async def provider_status() -> dict[str, str | bool]:
    return {
        "configured": provider_configured(),
        "base_url": settings.openai_base_url,
        "llm_model": settings.llm_model,
        "embedding_model": settings.embedding_model,
    }