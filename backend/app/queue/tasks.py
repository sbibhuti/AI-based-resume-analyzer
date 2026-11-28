import asyncio

from app.queue.celery_app import celery_app
from app.services.analysis_worker import process_analysis_job


@celery_app.task(bind=True, name="careerforge.process_analysis", acks_late=True)
def process_analysis(self, analysis_job_id: str) -> str:
    asyncio.run(process_analysis_job(analysis_job_id))
    return analysis_job_id