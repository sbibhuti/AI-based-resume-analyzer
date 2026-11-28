from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import LearningRoadmap, Resume
from app.db.session import get_session
from app.dependencies import CurrentUser
from app.schemas import RoadmapItemResponse, RoadmapUpdate

router = APIRouter()


async def owned_item(item_id: str, user_id: str, session: AsyncSession) -> LearningRoadmap:
    item = await session.get(LearningRoadmap, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Roadmap item not found.")
    from app.db.models import Analysis
    analysis = await session.get(Analysis, item.analysis_id)
    resume = await session.get(Resume, analysis.resume_id) if analysis else None
    if not resume or resume.user_id != user_id:
        raise HTTPException(status_code=404, detail="Roadmap item not found.")
    return item


def response(item: LearningRoadmap) -> RoadmapItemResponse:
    return RoadmapItemResponse(id=item.id, analysis_id=item.analysis_id, skill=item.skill, priority=item.priority, estimated_time=item.estimated_time, reason=item.reason, resources=item.resources, status=item.status)


@router.get("/{analysis_id}", response_model=list[RoadmapItemResponse])
async def get_roadmap(analysis_id: str, current_user: CurrentUser, session: AsyncSession = Depends(get_session)) -> list[RoadmapItemResponse]:
    from app.db.models import Analysis
    analysis = await session.get(Analysis, analysis_id)
    resume = await session.get(Resume, analysis.resume_id) if analysis else None
    if not resume or resume.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    items = (await session.scalars(select(LearningRoadmap).where(LearningRoadmap.analysis_id == analysis_id).order_by(LearningRoadmap.created_at))).all()
    return [response(item) for item in items]


@router.patch("/{item_id}", response_model=RoadmapItemResponse)
async def update_roadmap(item_id: str, payload: RoadmapUpdate, current_user: CurrentUser, session: AsyncSession = Depends(get_session)) -> RoadmapItemResponse:
    item = await owned_item(item_id, current_user.id, session)
    item.status = payload.status
    await session.commit()
    return response(item)