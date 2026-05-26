# Adaptive OCR Engine — End-to-End Project Summary

## 1) Project Identity

- **Project Name:** Adaptive OCR Engine
- **Goal:** Intelligent document extraction platform with multi-engine OCR selection, page-wise processing, live progress updates, confidence analytics, and DOCX export.
- **Primary Use Cases:**
  - Upload PDF/image documents
  - Select OCR engine dynamically
  - Extract text page-by-page
  - Track runtime progress/confidence
  - Export editable DOCX (original and translated variants where applicable)

---

## 2) Current Repository Structure (Top Level)

- `backend/` — FastAPI application, OCR engines, services, APIs, websocket, orchestration
- `frontend/` — React + TypeScript UI (workspace, viewer, engine selector, progress, results)
- `storage/` — Uploaded files, generated extraction outputs, DOCX exports
- `documents/` — Project docs and status notes
- `logs/` — Runtime logs
- `docker/`, `nginx/`, `docker-compose.yml` — Optional container/deployment scaffolding
- `run_all.py`, `main.py`, `setup_runtime.py`, `install_all_engines.py` — bootstrap/run helpers

---

## 3) Backend Architecture

### 3.1 Core Stack

- **Framework:** FastAPI
- **Runtime:** Python virtual envs + per-engine external env support
- **Data Persistence:** SQLite (`backend/storage/ocr.db`) for document/job/page result metadata
- **File Storage:** Local filesystem under `backend/storage/uploads/<job_id>/...`
- **WebSocket Streaming:** `/api/ws/progress/{job_id}`

### 3.2 Key Backend Modules

- `backend/main.py`
  - App startup lifecycle
  - Engine initialization/registration
  - Runtime validation on startup (selected engines)
- `backend/app/api/extraction.py`
  - Upload/extract/progress/results/export/download routes
  - Async extraction trigger (`/api/extract/start`)
  - Translation-aware output selection
- `backend/app/services/ocr_service.py`
  - PDF page rendering + OCR loop
  - Page callbacks/events
  - Confidence and extraction aggregation
  - Mojibake repair for corrupted Hindi-encoded text
- `backend/app/services/translation_service.py`
  - Post-OCR translation layer
  - Language support mapping
  - Retry handling for translator failures
  - Indic fallback script conversion for Hindi source → target script
- `backend/app/services/export_service.py`
  - DOCX generation
  - Metadata/confidence inclusion
  - Original vs output-text exports
- `backend/app/engines/*`
  - Individual engine adapters and initialization logic
- `backend/app/websocket/*` and `backend/websocket_manager.py`
  - Runtime event stream for live OCR updates

---

## 4) Frontend Architecture

### 4.1 Core Stack

- **Framework:** React + TypeScript (Vite)
- **State:** Zustand
- **Networking:** Axios + WebSocket client
- **UI:** Tailwind-based custom components

### 4.2 Main UX Surfaces

- PDF upload + viewer workspace
- OCR engine card selector
- OCR language + output language selectors
- Live extraction progress (page, confidence, time)
- Real-time confidence heatmap
- Runtime logs timeline
- Extraction results panel + export actions

### 4.3 Important Frontend Files

- `frontend/src/pages/Dashboard.tsx` — Main workspace orchestration
- `frontend/src/viewer/PDFViewer.tsx` — PDF display/navigation
- `frontend/src/components/EngineSelector.tsx` — engine cards and status
- `frontend/src/components/ExtractionProgress.tsx` — live OCR status block
- `frontend/src/components/ConfidenceAnalytics.tsx` — page confidence heatmap
- `frontend/src/components/ExtractionResult.tsx` — final text + export controls
- `frontend/src/services/api.ts` — REST requests
- `frontend/src/services/websocket.ts` — stream subscription/reconnect
- `frontend/src/store/appStore.ts` — app/job state

---

## 5) End-to-End Runtime Flow

1. User uploads PDF from frontend.
2. Backend stores file under `storage/uploads/<job_id>/document.pdf`.
3. Frontend requests available OCR engines.
4. User selects:
   - OCR input language (`en`/`hi`)
   - Output language (`None` or selected target)
   - OCR engine
5. Frontend calls `/api/extract/start` with payload:
   - `document_id`, `engine`, `language`, `output_language`, etc.
6. Backend creates/updates job and starts background extraction.
7. PDF is rendered to page images.
8. OCR executes page-by-page, emitting websocket events.
9. Frontend updates progress, live text, confidence, elapsed time, and heatmap.
10. If output language differs, backend translation layer runs post-OCR.
11. Backend writes `extraction_results.json` and generates DOCX.
12. Frontend enables export/download actions.

---

## 6) WebSocket Events in Use

- `pdf_ready`
- `page_started`
- `page_progress`
- `page_text`
- `page_complete`
- `page_translation_complete`
- `export_ready`
- `ocr_complete`
- `ocr_failed`
- `job_state`

---

## 7) OCR Engines in Pipeline

### 7.1 Commonly Working Core Engines

- Tesseract
- EasyOCR
- PaddleOCR (external runtime)
- RapidOCR

### 7.2 Additional Engines Present

- TrOCR
- MMOCR (external runtime)
- Nougat
- Surya (external runtime)
- DocTR
- KerasOCR (external runtime)

> Cloud engines Google Vision/Microsoft OCR were intentionally removed from active pipeline per latest direction.

---

## 8) Hindi + Output Language Pipeline Notes

### 8.1 Real Issues Encountered

- Hindi OCR output occasionally persisted as mojibake (`à¤...`) for some engines/files.
- Translation could fail due network/runtime issues and return source text unchanged.

### 8.2 Implemented Fixes

- Added Hindi text encoding repair in OCR service before storing/streaming.
- Added translation retries with backoff.
- Added fallback script conversion path for Hindi-source to Indic target scripts:
  - `bn`, `pa`, `gu`, `ta`, `te`, `kn`, `ml` (+ `hi/mr` mapping behavior)

### 8.3 Important Behavior

- English OCR pipeline logic is preserved.
- Hindi OCR extraction logic is preserved; fixes are post-processing/translation robustness.

---

## 9) Export Behavior

- Default export: `/api/download/{job_id}/docx`
- Variant exports (when translation completed):
  - Original OCR text: `/api/download/{job_id}/docx/original`
  - Translated/output text: `/api/download/{job_id}/docx/translated`

DOCX includes:
- Title
- Document metadata table
- Full extracted text
- Per-page text + confidence (optional)

---

## 10) Frontend Improvements Completed

- Real-time extraction elapsed time (no hardcoded zero)
- Real-time page confidence tracking from websocket
- Heatmap now uses true page confidence values
- Heatmap visible and updating during processing
- Reset extraction action added:
  - Keeps same uploaded PDF
  - Clears extraction state
  - Allows re-run with different engine

---

## 11) API Overview (Key Routes)

- `POST /api/upload`
- `POST /api/extract/start`
- `POST /api/extract`
- `GET /api/progress/{job_id}`
- `GET /api/results/{job_id}`
- `POST /api/export/docx`
- `GET /api/download/{job_id}/docx`
- `GET /api/download/{job_id}/docx/{variant}`
- `GET /api/ocr/engines`
- `WS /api/ws/progress/{job_id}`

---

## 12) Storage Layout Per Job

Under `backend/storage/uploads/<job_id>/`:

- `document.pdf`
- `extraction_results.json`
- `exports/`
  - `extracted_document.docx`
  - `extracted_document_original.docx` (if generated)
  - `extracted_document_translated.docx` (if generated)

---

## 13) Current Constraints / Operational Notes

- Heavy models can be slow on CPU-only machines.
- Translation quality/availability depends on translator connectivity unless fallback conversion path is used.
- Different engines vary in Hindi quality significantly by document scan quality.
- Some external engines require dedicated env dependencies and warm-up time.

---

## 14) Recommended Operating Procedure

1. Start backend in venv.
2. Start frontend dev server.
3. Upload document.
4. Select OCR engine and language.
5. Select output language (`None` for original OCR only).
6. Start OCR.
7. Monitor live progress/events.
8. Export DOCX (default/original/translated as needed).
9. Use **Reset** to test same PDF on another engine quickly.

---

## 15) Quick Troubleshooting

- If output language text remains source language:
  - Check `extraction_results.json` for:
    - `translation_status`
    - `translation_error`
    - `output_language`
- If text appears as `à¤...`:
  - Verify latest backend code is running (mojibake repair present).
- If model initializes but fails on extraction:
  - Check backend logs for missing dependency in that model env.
- If UI progress seems stale:
  - Confirm websocket status is connected and events are arriving in runtime logs panel.

---

## 16) Final Status Snapshot

- Multi-engine OCR pipeline is active.
- Real-time frontend telemetry is connected to websocket events.
- DOCX export workflow is active.
- Hindi + selected output-language handling has robustness fixes added.
- English pipeline logic remains unchanged.

