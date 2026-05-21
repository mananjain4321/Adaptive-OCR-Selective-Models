"""
Celery app configuration for distributed OCR processing.
"""
from celery import Celery

from app.config import settings


celery_app = Celery(
    "ocr_platform",
    broker=settings.CELERY_BROKER,
    backend=settings.CELERY_BACKEND,
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=settings.CELERY_TASK_TIME_LIMIT,
)

celery_app.autodiscover_tasks(["app.workers"])

