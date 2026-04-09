"""
Celery application — for production async job processing.

For MVP you can skip Celery and use FastAPI BackgroundTasks (already implemented).
Celery is recommended once you have >10 concurrent users or jobs taking >60s.

Usage:
  Start worker:  celery -A app.celery_app worker --loglevel=info
  Monitor:       celery -A app.celery_app flower
"""
from celery import Celery
from app.config import settings

celery_app = Celery(
    "jewel_bot",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Kolkata",
    enable_utc=True,
    task_soft_time_limit=120,   # 2 min soft limit
    task_time_limit=180,        # 3 min hard limit
    worker_prefetch_multiplier=1,  # fair job distribution
    task_acks_late=True,
)

# Auto-discover tasks in workers/ folder
celery_app.autodiscover_tasks(["app.workers"])
