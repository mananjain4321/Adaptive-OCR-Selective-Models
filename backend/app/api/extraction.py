"""
OCR extraction endpoints
"""
import logging
from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from app.services import FileUploadService, OCRExtractionService, DocxExportService, TranslationService
from app.schemas import OCREngineType
from app.engines import ocr_engine_manager
from app.orchestrator import job_manager
from app.models import ocr_repository
from app.websocket import stream_manager
import json
from pathlib import Path

router = APIRouter(prefix="/api", tags=["ocr"])
logger = logging.getLogger(__name__)

file_service = FileUploadService()
ocr_service = OCRExtractionService()
export_service = DocxExportService()
translation_service = TranslationService()


def _resolve_docx_export_path(job_id: str, variant: str = "default") -> Path | None:
    export_dir = Path(f"./storage/uploads/{job_id}/exports")
    if variant == "original":
        original = export_dir / "extracted_document_original.docx"
        if original.exists():
            return original
    if variant == "translated":
        translated = export_dir / "extracted_document_translated.docx"
        if translated.exists():
            return translated
    preferred = export_dir / "extracted_document.docx"
    if preferred.exists():
        return preferred
    matches = sorted(export_dir.glob("*.docx"))
    return matches[0] if matches else None


def _run_extraction(
    job_id: str,
    engine: str,
    language: str,
    preprocess: bool,
    export_format: str,
    output_language: str | None = None,
):
    """Internal shared extraction runner used by multiple routes."""
    file_path = file_service.get_file_path(job_id)
    if file_path is None:
        raise HTTPException(status_code=404, detail="Job not found")

    file_path_str = str(file_path)

    engine_key = engine.lower()
    engine_obj = ocr_engine_manager.get_engine(engine_key)
    if engine_obj is None:
        engine_info = ocr_engine_manager.list_engines().get(engine_key)
        if engine_info and not engine_info.get("available", True):
            raise HTTPException(
                status_code=400,
                detail=f"Engine unavailable in current runtime: {engine}. {engine_info.get('reason', '')}".strip(),
            )
        raise HTTPException(status_code=400, detail=f"Engine not supported: {engine}")
    supported_languages = set(engine_obj.get_supported_languages() or [])
    if language not in supported_languages:
        raise HTTPException(
            status_code=400,
            detail=f"Engine '{engine_key}' does not support language '{language}'. Supported: {sorted(supported_languages)}",
        )

    total_pages = 1
    if file_path_str.lower().endswith(".pdf"):
        from app.services import PDFProcessorService

        total_pages = PDFProcessorService().get_page_count(file_path_str)

    job_manager.create_or_update_job(
        job_id=job_id,
        total_pages=total_pages,
        engine=engine_key,
        language=language,
    )
    job_manager.start_job(job_id)
    ocr_repository.update_document_status(job_id, "processing")
    stream_manager.emit(
        job_id,
        "pdf_ready",
        {
            "engine": engine_key,
            "language": language,
            "total_pages": total_pages,
        },
    )

    def _progress_callback(current_page: int, total: int):
        job_manager.update_progress(job_id, current_page, total)
        percent = int((current_page / total) * 100) if total else 0
        stream_manager.emit(
            job_id,
            "page_progress",
            {
                "page": current_page,
                "total_pages": total,
                "progress_percent": percent,
            },
        )

    def _page_callback(page_payload: dict):
        page_event = page_payload.get("event")
        page_number = int(page_payload.get("page_number", 0))
        total = int(page_payload.get("total_pages", total_pages))
        if page_event == "page_started":
            stream_manager.emit(
                job_id,
                "page_started",
                {"page": page_number, "total_pages": total},
            )
            return
        if page_event == "page_translation_complete":
            stream_manager.emit(
                job_id,
                "page_translation_complete",
                {
                    "page": page_number,
                    "total_pages": total,
                    "text": page_payload.get("text", ""),
                    "output_language": page_payload.get("output_language", language),
                },
            )
            return

        stream_manager.emit(
            job_id,
            "page_text",
            {
                "page": page_number,
                "text": page_payload.get("text", ""),
                "confidence": float(page_payload.get("confidence", 0.0)),
            },
        )
        stream_manager.emit(
            job_id,
            "page_complete",
            {
                "page": page_number,
                "total_pages": total,
                "confidence": float(page_payload.get("confidence", 0.0)),
                "processing_time": float(page_payload.get("processing_time", 0.0)),
            },
        )

    logger.info(f"Starting extraction with {engine_key} for job {job_id}")
    if file_path_str.lower().endswith(".pdf"):
        results = ocr_service.extract_from_pdf(
            file_path_str,
            engine_key,
            language,
            preprocess,
            progress_callback=_progress_callback,
            page_callback=_page_callback,
        )
    else:
        stream_manager.emit(job_id, "page_started", {"page": 1, "total_pages": 1})
        results = ocr_service.extract_from_image(
            file_path_str,
            engine_key,
            language,
            preprocess,
        )
        job_manager.update_progress(job_id, 1, 1)
        stream_manager.emit(job_id, "page_text", {"page": 1, "text": results.get("text", ""), "confidence": float(results.get("confidence", 0.0))})
        stream_manager.emit(job_id, "page_complete", {"page": 1, "total_pages": 1, "confidence": float(results.get("confidence", 0.0))})

    selected_output_language = (output_language or "").strip().lower()
    if selected_output_language and selected_output_language != language:
        results = translation_service.translate_extraction_results(
            results,
            selected_output_language,
            page_callback=_page_callback,
        )

    if "output_full_text" not in results:
        results["output_full_text"] = results.get("full_text", "")
    if "output_language" not in results:
        results["output_language"] = language

    if export_format == "docx":
        docx_path = export_service.create_docx_from_extraction(
            results,
            job_id,
            include_metadata=True,
            include_confidence=True,
            text_mode="output",
        )
        results["export_path"] = docx_path
        results["download_url"] = f"/api/download/{job_id}/docx"
        results["download_urls"] = {"default": results["download_url"]}

        if selected_output_language and selected_output_language != language and results.get("translation_status") == "completed":
            export_dir = Path(f"./storage/uploads/{job_id}/exports")
            export_dir.mkdir(parents=True, exist_ok=True)
            original_path = export_service.create_docx_from_extraction(
                results,
                job_id,
                include_metadata=True,
                include_confidence=True,
                output_path=str(export_dir / "extracted_document_original.docx"),
                text_mode="original",
            )
            translated_path = export_service.create_docx_from_extraction(
                results,
                job_id,
                include_metadata=True,
                include_confidence=True,
                output_path=str(export_dir / "extracted_document_translated.docx"),
                text_mode="output",
            )
            results["original_export_path"] = original_path
            results["translated_export_path"] = translated_path
            results["download_urls"]["original"] = f"/api/download/{job_id}/docx/original"
            results["download_urls"]["translated"] = f"/api/download/{job_id}/docx/translated"
        stream_manager.emit(job_id, "export_ready", {"download_url": results["download_url"]})
    elif export_format == "txt":
        results["export_path"] = f"/storage/uploads/{job_id}/extracted.txt"

    results_path = Path(f"./storage/uploads/{job_id}/extraction_results.json")
    results_path.parent.mkdir(parents=True, exist_ok=True)
    with open(results_path, 'w', encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    for page in results.get("pages", []):
        ocr_repository.save_page_result(
            job_id=job_id,
            page_number=int(page.get("page_number", 0)),
            text=str(page.get("text", "")),
            confidence=float(page.get("confidence", 0.0)),
            processing_time=float(page.get("processing_time", 0.0)),
        )

    job_manager.complete_job(job_id)
    ocr_repository.update_document_status(job_id, "completed")
    stream_manager.emit(
        job_id,
        "ocr_complete",
        {
            "total_pages": int(results.get("total_pages", total_pages)),
            "confidence": float(results.get("confidence_score", 0.0)),
        },
    )
    return results


def _run_extraction_background(
    job_id: str,
    engine: str,
    language: str,
    preprocess: bool,
    export_format: str,
    output_language: str | None = None,
):
    try:
        _run_extraction(job_id, engine, language, preprocess, export_format, output_language)
    except Exception as exc:
        logger.error(f"Background extraction failed for {job_id}: {exc}")
        existing = job_manager.get_job(job_id)
        if existing is not None:
            job_manager.fail_job(job_id, str(exc))
            ocr_repository.update_document_status(job_id, "failed")
        stream_manager.emit(job_id, "ocr_failed", {"message": str(exc)})


@router.post("/ocr/extract")
async def extract_text(
    job_id: str,
    engine: str,
    language: str = "en",
    preprocess: bool = True,
    export_format: str = "json",
    output_language: str | None = None
):
    """
    Extract text from uploaded file using specified engine
    
    Args:
        job_id: Job ID from upload
        engine: OCR engine to use
        language: Language for OCR
        preprocess: Whether to preprocess images
        export_format: Export format (json, docx, txt)
        
    Returns:
        Extraction results
    """
    try:
        results = _run_extraction(job_id, engine, language, preprocess, export_format, output_language)
        
        return {
            "status": "success",
            "results": results,
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error during extraction: {e}")
        existing = job_manager.get_job(job_id)
        if existing is not None:
            job_manager.fail_job(job_id, str(e))
            ocr_repository.update_document_status(job_id, "failed")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/extract")
async def extract_text_runtime(payload: dict):
    """
    Runtime engine route compatible with architecture spec:
    POST /api/extract
    """
    try:
        document_id = payload.get("document_id")
        engine = payload.get("engine", "easyocr")
        language = payload.get("language", "en")

        if not document_id:
            raise HTTPException(status_code=400, detail="document_id is required")

        output_language = payload.get("output_language")
        results = _run_extraction(document_id, engine, language, True, "json", output_language)
        return {"status": "success", "results": results}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error during runtime extraction: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/extract/start")
async def start_extraction_runtime(payload: dict, background_tasks: BackgroundTasks):
    """
    Start extraction asynchronously and return immediately.
    """
    document_id = payload.get("document_id")
    engine = payload.get("engine", "easyocr")
    language = payload.get("language", "en")
    preprocess = bool(payload.get("preprocess", True))
    export_format = str(payload.get("export_format", "json"))
    output_language = payload.get("output_language")

    if not document_id:
        raise HTTPException(status_code=400, detail="document_id is required")

    normalized_engine = str(engine).strip().lower()
    engine_obj = ocr_engine_manager.get_engine(normalized_engine)
    if engine_obj is None:
        engine_info = ocr_engine_manager.list_engines().get(normalized_engine)
        if engine_info and not engine_info.get("available", True):
            raise HTTPException(
                status_code=400,
                detail=f"Engine unavailable: {engine}. {engine_info.get('reason', '')}".strip(),
            )
        raise HTTPException(status_code=400, detail=f"Engine not supported: {engine}")

    file_path = file_service.get_file_path(document_id)
    if file_path is None:
        raise HTTPException(status_code=404, detail="Document not found")

    total_pages = 1
    if str(file_path).lower().endswith(".pdf"):
        from app.services import PDFProcessorService

        total_pages = PDFProcessorService().get_page_count(str(file_path))

    job_manager.create_or_update_job(
        job_id=document_id,
        total_pages=total_pages,
        engine=normalized_engine,
        language=language,
    )
    job_manager.start_job(document_id)
    ocr_repository.update_document_status(document_id, "processing")

    background_tasks.add_task(
        _run_extraction_background,
        document_id,
        normalized_engine,
        language,
        preprocess,
        export_format,
        output_language,
    )
    return {
        "status": "accepted",
        "job_id": document_id,
        "message": "Extraction started",
    }


@router.post("/ocr/extract-batch")
async def extract_batch(
    job_id: str,
    engines: list[str] | str,
    language: str = "en",
    preprocess: bool = True
):
    """
    Extract text using multiple engines (benchmarking)
    """
    try:
        file_path = file_service.get_file_path(job_id)
        if file_path is None:
            raise HTTPException(status_code=404, detail="Job not found")
        
        file_path_str = str(file_path)
        
        if not file_path_str.lower().endswith('.pdf'):
            raise HTTPException(status_code=400, detail="Batch extraction only supports PDF files")
        
        # Benchmark engines
        if isinstance(engines, str):
            engine_list = [e.strip().lower() for e in engines.split(",") if e.strip()]
        else:
            engine_list = [e.lower() for e in engines]

        benchmark_results = ocr_service.benchmark_engines(
            file_path_str,
            engine_list,
            language
        )
        
        return {
            "status": "success",
            "benchmark_results": benchmark_results,
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error during batch extraction: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/export/docx")
async def export_to_docx(
    job_id: str,
    include_metadata: bool = True,
    include_confidence: bool = True
):
    """Export extraction results to DOCX"""
    try:
        # Load results
        results_path = Path(f"./storage/uploads/{job_id}/extraction_results.json")
        if not results_path.exists():
            raise HTTPException(status_code=404, detail="Extraction results not found")
        
        with open(results_path, 'r', encoding="utf-8") as f:
            results = json.load(f)
        
        # Export
        docx_path = export_service.create_docx_from_extraction(
            results,
            job_id,
            include_metadata,
            include_confidence
        )
        
        return {
            "status": "success",
            "download_url": f"/api/download/{job_id}/docx",
            "file_size": Path(docx_path).stat().st_size,
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error exporting to DOCX: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/export/docx/{document_id}")
async def export_to_docx_by_document_id(document_id: str):
    """Architecture-compatible export path."""
    return await export_to_docx(document_id, True, True)


@router.get("/download/{job_id}/docx")
async def download_docx(job_id: str):
    """Download generated DOCX for a job."""
    docx_path = _resolve_docx_export_path(job_id, "default")
    if docx_path is None or not docx_path.exists():
        raise HTTPException(status_code=404, detail="DOCX not found. Run export first.")
    return FileResponse(
        path=str(docx_path),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename=f"{job_id}.docx",
    )


@router.get("/download/{job_id}/docx/{variant}")
async def download_docx_variant(job_id: str, variant: str):
    """Download specific DOCX variant: original|translated."""
    normalized = variant.strip().lower()
    if normalized not in {"original", "translated"}:
        raise HTTPException(status_code=400, detail="variant must be original or translated")
    docx_path = _resolve_docx_export_path(job_id, normalized)
    if docx_path is None or not docx_path.exists():
        raise HTTPException(status_code=404, detail=f"DOCX variant '{normalized}' not found")
    return FileResponse(
        path=str(docx_path),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename=f"{job_id}_{normalized}.docx",
    )


@router.get("/progress/{job_id}")
async def get_job_progress(job_id: str):
    """Architecture-compatible progress API."""
    state = job_manager.get_job(job_id)
    if state is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return {"status": "success", "job": state}


@router.get("/results/{job_id}")
async def get_extraction_results(job_id: str):
    """Fetch persisted extraction results after async completion."""
    results_path = Path(f"./storage/uploads/{job_id}/extraction_results.json")
    if not results_path.exists():
        raise HTTPException(status_code=404, detail="Extraction results not found")

    with open(results_path, "r", encoding="utf-8") as f:
        results = json.load(f)

    return {"status": "success", "results": results}
