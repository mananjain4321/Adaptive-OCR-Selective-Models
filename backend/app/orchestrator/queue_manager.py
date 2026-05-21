"""
Queue manager abstraction.

Supports:
1) local in-process execution (default)
2) Celery dispatch (when QUEUE_BACKEND=celery and broker is reachable)
"""
from typing import Callable, Any

from app.config import settings
from app.utils.logger import logger


class QueueManager:
    @staticmethod
    def submit(task: Callable[..., Any], *args, **kwargs):
        backend = (settings.QUEUE_BACKEND or "local").strip().lower()
        if backend == "celery":
            return QueueManager.submit_celery(task, *args, **kwargs)
        return task(*args, **kwargs)

    @staticmethod
    def submit_celery(task: Callable[..., Any], *args, **kwargs):
        try:
            async_result = task.delay(*args, **kwargs)
            return {"backend": "celery", "task_id": async_result.id}
        except Exception as exc:
            logger.warning(f"Celery dispatch failed, falling back to local execution: {exc}")
            return task(*args, **kwargs)
