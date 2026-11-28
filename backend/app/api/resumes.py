from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.ai.client import LLMExtractionError, extract_resume
from app.db.session import get_session
from app.dependencies import CurrentUser
from app.schemas import ResumeSummary
from app.services.document_parser import DocumentError, extract_text
from app.services.embeddings import EmbeddingError, chunk_text, embed_texts
from app.services.persistence import list_resumes, save_resume

router = APIRouter()


@router.post("/upload", response_model=ResumeSummary, status_code=201)
async def upload_resume(current_user: CurrentUser, file: UploadFile = File(...), session: AsyncSession = Depends(get_session)) -> ResumeSummary:
    content = await file.read()
    if len(content) > settings.max_upload_size:
        raise HTTPException(status_code=413, detail="Resume must be smaller than 5 MB.")
    try:
        text = await extract_text(file.filename or "resume", content)
    except DocumentError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    try:
        extraction = await extract_resume(text)
    except LLMExtractionError as exc:
        raise HTTPException(status_code=502, detail="Resume text was read, but structured extraction is temporarily unavailable.") from exc
    chunks = chunk_text(text)
    try:
        embeddings = await embed_texts(chunks)
    except EmbeddingError as exc:
        raise HTTPException(status_code=502, detail="Resume text was extracted, but embedding generation is temporarily unavailable.") from exc
    return await save_resume(session, current_user.id, file.filename or "resume", file.content_type or "unknown", text, extraction.model_dump() if extraction else None, chunks, embeddings)


@router.get("", response_model=list[ResumeSummary])
async def get_resumes(current_user: CurrentUser, session: AsyncSession = Depends(get_session)) -> list[ResumeSummary]:
    return await list_resumes(session, current_user.id)