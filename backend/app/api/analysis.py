from celery.exceptions import CeleryError
from fastapi import APIRouter, Depends, HTTPException
from kombu.exceptions import KombuError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Analysis, AnalysisJob, JobDescription, Resume
from app.db.session import get_session
from app.dependencies import CurrentUser
from app.schemas import AnalysisCreate, AnalysisHistoryItem, AnalysisJobResponse, AnalysisResult
from app.services.persistence import create_analysis, get_analysis, list_analysis_history
from app.queue.tasks import process_analysis

router = APIRouter()


@router.post("/jobs", response_model=AnalysisJobResponse, status_code=202)
async def queue_analysis(payload: AnalysisCreate, current_user: CurrentUser, session: AsyncSession = Depends(get_session)) -> AnalysisJobResponse:
    resume = await session.get(Resume, payload.resume_id)
    job = await session.get(JobDescription, payload.job_id)
    if not resume or not job or resume.user_id != current_user.id or job.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Resume or job description not found.")
    queued = AnalysisJob(user_id=current_user.id, resume_id=resume.id, job_description_id=job.id)
    session.add(queued)
    await session.commit()
    try:
        process_analysis.delay(queued.id)
    except (CeleryError, KombuError) as exc:
        queued.status = "failed"
        queued.error = "The analysis queue is temporarily unavailable. Please try again."
        await session.commit()
        raise HTTPException(status_code=503, detail=queued.error) from exc
    return AnalysisJobResponse(id=queued.id, status=queued.status)


@router.get("/jobs/{job_id}", response_model=AnalysisJobResponse)
async def get_analysis_job(job_id: str, current_user: CurrentUser, session: AsyncSession = Depends(get_session)) -> AnalysisJobResponse:
    job = await session.get(AnalysisJob, job_id)
    if not job or job.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Analysis job not found.")
    return AnalysisJobResponse(id=job.id, status=job.status, analysis_id=job.analysis_id, error=job.error)


@router.get("", response_model=list[AnalysisHistoryItem])
async def history(current_user: CurrentUser, session: AsyncSession = Depends(get_session)) -> list[AnalysisHistoryItem]:
    return await list_analysis_history(session, current_user.id)


@router.post("", response_model=AnalysisResult, status_code=201)
async def run_analysis(payload: AnalysisCreate, current_user: CurrentUser, session: AsyncSession = Depends(get_session)) -> AnalysisResult:
    result = await create_analysis(session, current_user.id, payload.resume_id, payload.job_id)
    if not result:
        raise HTTPException(status_code=404, detail="Resume or job description not found.")
    return result


@router.get("/{analysis_id}", response_model=AnalysisResult)
async def read_analysis(analysis_id: str, current_user: CurrentUser, session: AsyncSession = Depends(get_session)) -> AnalysisResult:
    result = await get_analysis(session, current_user.id, analysis_id)
    if not result:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    return result