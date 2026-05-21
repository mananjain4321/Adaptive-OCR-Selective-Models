"""
In-memory OCR job state tracker.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from threading import Lock
from typing import Dict, Optional

from app.models import ocr_repository


@dataclass
class JobState:
    job_id: str
    document_id: str
    status: str = "queued"
    progress_percent: int = 0
    current_page: int = 0
    total_pages: int = 0
    current_engine: Optional[str] = None
    language: Optional[str] = None
    error_message: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


class OCRJobManager:
    def __init__(self):
        self._jobs: Dict[str, JobState] = {}
        self._lock = Lock()

    def create_or_update_job(
        self,
        job_id: str,
        total_pages: int = 0,
        engine: Optional[str] = None,
        language: Optional[str] = None,
    ) -> JobState:
        with self._lock:
            state = self._jobs.get(job_id)
            if state is None:
                state = JobState(job_id=job_id, document_id=job_id)
                self._jobs[job_id] = state
            state.total_pages = total_pages or state.total_pages
            state.current_engine = engine or state.current_engine
            state.language = language or state.language
            ocr_repository.upsert_job_state(self._serialize_state(state))
            return state

    def start_job(self, job_id: str):
        with self._lock:
            state = self._jobs[job_id]
            state.status = "processing"
            state.started_at = datetime.utcnow()
            state.error_message = None
            ocr_repository.upsert_job_state(self._serialize_state(state))

    def update_progress(self, job_id: str, current_page: int, total_pages: int):
        with self._lock:
            state = self._jobs[job_id]
            state.current_page = current_page
            state.total_pages = total_pages
            if total_pages > 0:
                state.progress_percent = int((current_page / total_pages) * 100)
            else:
                state.progress_percent = 0
            ocr_repository.upsert_job_state(self._serialize_state(state))

    def complete_job(self, job_id: str):
        with self._lock:
            state = self._jobs[job_id]
            state.status = "completed"
            state.progress_percent = 100
            state.completed_at = datetime.utcnow()
            ocr_repository.upsert_job_state(self._serialize_state(state))

    def fail_job(self, job_id: str, error_message: str):
        with self._lock:
            state = self._jobs[job_id]
            state.status = "failed"
            state.error_message = error_message
            state.completed_at = datetime.utcnow()
            ocr_repository.upsert_job_state(self._serialize_state(state))

    def get_job(self, job_id: str) -> Optional[Dict]:
        with self._lock:
            state = self._jobs.get(job_id)
            if state is None:
                return None
            return self._serialize_state(state)

    @staticmethod
    def _serialize_state(state: JobState) -> Dict:
        return {
            "job_id": state.job_id,
            "document_id": state.document_id,
            "status": state.status,
            "progress_percent": state.progress_percent,
            "current_page": state.current_page,
            "total_pages": state.total_pages,
            "current_engine": state.current_engine,
            "language": state.language,
            "error_message": state.error_message,
            "created_at": state.created_at.isoformat(),
            "started_at": state.started_at.isoformat() if state.started_at else None,
            "completed_at": state.completed_at.isoformat() if state.completed_at else None,
        }


job_manager = OCRJobManager()
