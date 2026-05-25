# OCR Platform Architecture Alignment Status

This project has been aligned toward the requested architecture with a working vertical slice.

## Implemented Now

1. Upload + metadata + language detection
   - `POST /api/upload` now returns `document_id`, `pages`, `language`.
2. Runtime OCR orchestration endpoints
   - `POST /api/extract` (architecture-compatible route)
   - `GET /api/progress/{job_id}`
3. Live updates channel
   - `WS /api/ws/progress/{job_id}`
4. DOCX export routes
   - `POST /api/export/docx`
   - `GET /api/export/docx/{document_id}`
   - `GET /api/download/{job_id}/docx`
5. Orchestrator scaffolding
   - `app/orchestrator/engine_router.py`
   - `app/orchestrator/job_manager.py`
   - `app/orchestrator/queue_manager.py`
6. Service layer additions
   - `language_service.py`
   - `render_service.py`
   - `confidence_service.py`
7. Multi-environment engine compatibility
   - Per-engine runtime mapping via `OCR_ENGINE_PYTHON_EXECUTABLES`
   - External runner bridge for per-engine Python environments
8. Persistence
   - SQLite schema for `documents`, `ocr_jobs`, `ocr_results`
   - Job state and page results persistence wired in API flow
9. Async runtime start endpoint
   - `POST /api/extract/start` (background extraction + `/api/progress`)
10. Frontend live-flow wiring
   - Async extraction start + progress polling in dashboard
   - PDF viewer now renders uploaded document via backend file stream endpoint
   - Engine selector now marks unavailable engines and prevents invalid selection
11. Result retrieval endpoint
   - `GET /api/results/{job_id}` for completed async jobs
12. Local smoke test utility
   - `backend/scripts/smoke_pipeline.py` validates upload → extract → progress → export → download
13. Engine fault tolerance
   - Automatic fallback to `tesseract` when primary engine errors or returns empty text

## Current System Constraints

1. External heavy engines are environment-sensitive:
   - `paddleocr` external runtime initializes, but OCR extraction can fail on some CPU setups (Paddle oneDNN/runtime issue).
   - `surya` requires large model downloads and high memory; startup can fail on constrained hosts.
2. Poppler CLI (`pdftoppm`/`pdfinfo`) is not consistently visible in PATH in every shell session; service uses `pypdfium2` fallback successfully.
3. Distributed Celery worker deployment still requires Redis service and worker processes running outside API process.
4. PostgreSQL persistence is not yet wired; SQLite is currently used for local end-to-end operation.

## Next Recommended Steps (Production Phase)

1. Install system dependencies:
   - Poppler (optional if keeping `pypdfium2` fallback)
   - Redis server
2. Promote database layer from SQLite to PostgreSQL and migrate tables (`documents`, `ocr_jobs`, `ocr_results`).
3. Run Celery workers with Redis and set `QUEUE_BACKEND=celery` for distributed page jobs.
4. Keep heavy-model external envs (`paddle312`, `surya312`) and validate on target hardware (CPU/GPU/RAM profile).
