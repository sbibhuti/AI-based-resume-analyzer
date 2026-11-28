from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas import JobCreate
from app.ai.client import LLMExtractionError, extract_job
from app.db.session import get_session
from app.dependencies import CurrentUser
from app.services.persistence import list_jobs, save_job
from app.services.embeddings import EmbeddingError, embed_texts

router = APIRouter()


@router.post("", status_code=201)
async def create_job(payload: JobCreate, current_user: CurrentUser, session: AsyncSession = Depends(get_session)) -> dict[str, object]:
    try:
        extraction = await extract_job(payload.description)
    except LLMExtractionError as exc:
        raise HTTPException(status_code=502, detail="Job description was saved for retry, but structured extraction is temporarily unavailable.") from exc
    try:
        embeddings = await embed_texts([payload.description])
    except EmbeddingError as exc:
        raise HTTPException(status_code=502, detail="Job description was parsed, but embedding generation is temporarily unavailable.") from exc
    return await save_job(session, current_user.id, payload, extraction.model_dump() if extraction else None, embeddings[0] if embeddings else None)


@router.get("")
async def get_jobs(current_user: CurrentUser, session: AsyncSession = Depends(get_session)) -> list[dict[str, object]]:
    return await list_jobs(session, current_user.id)