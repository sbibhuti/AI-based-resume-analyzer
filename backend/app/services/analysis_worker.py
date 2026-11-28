from app.db.models import AnalysisJob
from app.db.session import SessionFactory
from app.services.persistence import create_analysis


async def process_analysis_job(job_id: str) -> None:
    async with SessionFactory() as session:
        job = await session.get(AnalysisJob, job_id)
        if not job:
            return
        job.status = "processing"
        await session.commit()
        try:
            result = await create_analysis(session, job.user_id, job.resume_id, job.job_description_id)
            if not result:
                raise ValueError("Resume or job description was not found.")
            job.status = "completed"
            job.analysis_id = result.id
        except Exception:
            job.status = "failed"
            job.error = "Analysis could not be completed. Please try again."
        await session.commit()