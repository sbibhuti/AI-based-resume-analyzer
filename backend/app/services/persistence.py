from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Analysis, JobDescription, LearningRoadmap, Resume, ResumeChunk
from app.schemas import AnalysisHistoryItem, AnalysisResult, JobCreate, ResumeSummary
from app.services.scoring import calculate_score
from app.services.skill_matcher import match_skills


async def retrieve_resume_context(session: AsyncSession, resume_id: str, job_embedding: list[float] | None) -> list[str]:
    if not job_embedding:
        return []
    embedded_filter = [ResumeChunk.resume_id == resume_id, ResumeChunk.embedding.is_not(None)]
    if session.sync_session.bind and session.sync_session.bind.dialect.name == "postgresql":
        distance = ResumeChunk.embedding.cosine_distance(job_embedding)
        chunks = (await session.scalars(select(ResumeChunk).where(*embedded_filter).order_by(distance).limit(5))).all()
        return [chunk.content for chunk in chunks]
    chunks = (await session.scalars(select(ResumeChunk).where(*embedded_filter))).all()
    from app.services.embeddings import cosine_similarity
    return [chunk.content for chunk in sorted(chunks, key=lambda item: cosine_similarity(item.embedding or [], job_embedding), reverse=True)[:5]]


async def save_resume(session: AsyncSession, user_id: str, file_name: str, file_type: str, text: str, parsed_data: dict | None = None, chunks: list[str] | None = None, embeddings: list[list[float]] | None = None) -> ResumeSummary:
    record = Resume(user_id=user_id, file_name=file_name, file_type=file_type, raw_text=text, parsed_data=parsed_data)
    session.add(record)
    await session.flush()
    for index, content in enumerate(chunks or []):
        session.add(ResumeChunk(resume_id=record.id, chunk_index=index, content=content, embedding=embeddings[index] if embeddings else None))
    await session.commit()
    return ResumeSummary(id=record.id, file_name=record.file_name, file_type=record.file_type, extracted_text_length=len(text), extraction_status="complete" if parsed_data else "pending")


async def list_resumes(session: AsyncSession, user_id: str) -> list[ResumeSummary]:
    records = (await session.scalars(select(Resume).where(Resume.user_id == user_id).order_by(Resume.created_at.desc()))).all()
    return [ResumeSummary(id=item.id, file_name=item.file_name, file_type=item.file_type, extracted_text_length=len(item.raw_text), extraction_status="complete" if item.parsed_data else "pending") for item in records]


async def save_job(session: AsyncSession, user_id: str, payload: JobCreate, parsed_data: dict | None = None, embedding: list[float] | None = None) -> dict[str, object]:
    record = JobDescription(user_id=user_id, parsed_data=parsed_data, embedding=embedding, **payload.model_dump())
    session.add(record)
    await session.commit()
    return {"id": record.id, **payload.model_dump()}


async def list_jobs(session: AsyncSession, user_id: str) -> list[dict[str, object]]:
    records = (await session.scalars(select(JobDescription).where(JobDescription.user_id == user_id).order_by(JobDescription.created_at.desc()))).all()
    return [{"id": item.id, "title": item.title, "company": item.company, "description": item.description} for item in records]


def to_result(record: Analysis, roadmap: list[LearningRoadmap] | None = None) -> AnalysisResult:
    data = dict(record.analysis_json)
    if roadmap is not None:
        data["roadmap"] = [{"skill": item.skill, "priority": item.priority, "estimated_time": item.estimated_time, "reason": item.reason, "status": item.status} for item in roadmap]
    return AnalysisResult(id=record.id, overall_score=record.overall_score, skills_score=record.skills_score, experience_score=record.experience_score, keyword_score=record.keyword_score, education_score=record.education_score, **data)


async def create_analysis(session: AsyncSession, user_id: str, resume_id: str, job_id: str) -> AnalysisResult | None:
    resume = await session.get(Resume, resume_id)
    job = await session.get(JobDescription, job_id)
    if not resume or not job or resume.user_id != user_id or job.user_id != user_id:
        return None
    retrieved_context = await retrieve_resume_context(session, resume.id, job.embedding)
    requirements = [(item["name"], item.get("importance", "medium")) for item in (job.parsed_data or {}).get("required_skills", [])]
    if not requirements:
        requirements = [(skill, "high") for skill in ["React", "TypeScript", "Next.js", "PostgreSQL", "Docker", "AWS"] if skill.lower() in job.description.lower()]
    matches = match_skills(resume.raw_text, requirements)
    scores = calculate_score(matches, resume.raw_text, job.description)
    payload = {
        "strong_matches": [{"name": m.name, "status": m.status, "importance": "high", "evidence": m.evidence, "score": m.score} for m in matches if m.status in {"strong", "semantic"}],
        "partial_matches": [{"name": m.name, "status": m.status, "importance": "high", "evidence": m.evidence, "score": m.score} for m in matches if m.status == "partial"],
        "missing_skills": [{"name": m.name, "status": m.status, "importance": "high", "evidence": m.evidence, "score": m.score} for m in matches if m.status == "missing"],
        "strengths": ["Clear technical experience" if scores.experience >= 70 else "Transferable experience identified", "Resume structure is readable"],
        "roadmap": [{"skill": m.name, "priority": "High", "estimated_time": "5 days", "reason": "Required by the target role", "status": "Not started"} for m in matches if m.status not in {"strong", "semantic"}],
        "retrieved_context": retrieved_context,
    }
    record = Analysis(resume_id=resume.id, job_description_id=job.id, overall_score=scores.overall, skills_score=scores.skills, experience_score=scores.experience, keyword_score=scores.keywords, education_score=scores.education, analysis_json=payload)
    session.add(record)
    await session.flush()
    for item in payload["roadmap"]:
        session.add(LearningRoadmap(analysis_id=record.id, resources=[], **item))
    await session.commit()
    roadmap = (await session.scalars(select(LearningRoadmap).where(LearningRoadmap.analysis_id == record.id).order_by(LearningRoadmap.created_at))).all()
    return to_result(record, roadmap)


async def get_analysis(session: AsyncSession, user_id: str, analysis_id: str) -> AnalysisResult | None:
    record = await session.get(Analysis, analysis_id)
    if not record:
        return None
    resume = await session.get(Resume, record.resume_id)
    if not resume or resume.user_id != user_id:
        return None
    roadmap = (await session.scalars(select(LearningRoadmap).where(LearningRoadmap.analysis_id == record.id).order_by(LearningRoadmap.created_at))).all()
    return to_result(record, roadmap)


async def list_analysis_history(session: AsyncSession, user_id: str) -> list[AnalysisHistoryItem]:
    rows = (await session.execute(select(Analysis, Resume, JobDescription).join(Resume, Analysis.resume_id == Resume.id).join(JobDescription, Analysis.job_description_id == JobDescription.id).where(Resume.user_id == user_id).order_by(Analysis.created_at.desc()))).all()
    return [AnalysisHistoryItem(id=analysis.id, resume_file_name=resume.file_name, job_title=job.title, company=job.company, overall_score=analysis.overall_score, created_at=analysis.created_at.isoformat()) for analysis, resume, job in rows]