from celery import Celery

from app.config import settings

celery_app = Celery(
    "careerforge",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["app.queue.tasks"],
)
celery_app.conf.update(
    task_track_started=True,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    task_default_retry_delay=10,
    task_max_retries=3,
    result_expires=settings.celery_result_expires_seconds,
    broker_transport_options={"visibility_timeout": 3600},
)