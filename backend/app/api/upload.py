"""
File upload endpoints
"""
import logging
from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from app.services import FileUploadService, PDFProcessorService, LanguageDetectionService
from datetime import datetime
from app.orchestrator import job_manager
from app.models import ocr_repository
from app.websocket import stream_manager

router = APIRouter(prefix="/api", tags=["upload"])
logger = logging.getLogger(__name__)

file_service = FileUploadService()
pdf_service = PDFProcessorService()
language_service = LanguageDetectionService()


@router.post("/upload", response_model=dict)
async def upload_file(file: UploadFile = File(...)):
    """
    Upload PDF or image file
    
    Returns:
        Job ID and file metadata
    """
    try:
        # Read file
        contents = await file.read()
        file_size = len(contents)
        
        # Validate file
        is_valid, error_msg = file_service.validate_file(file.filename, file_size)
        if not is_valid:
            raise HTTPException(status_code=400, detail=error_msg)
        
        # Save file
        job_id, file_path = file_service.save_uploaded_file(contents, file.filename)
        stream_manager.emit(job_id, "upload_started", {"file_name": file.filename, "file_size": file_size})
        
        # Extract metadata
        metadata = {}
        dimensions = []
        total_pages = 0
        
        if file.filename.lower().endswith('.pdf'):
            total_pages = pdf_service.get_page_count(file_path)
            metadata = pdf_service.extract_metadata(file_path)
            dimensions = pdf_service.get_page_dimensions(file_path)
        
        detected_language = language_service.detect_language(file_path)
        job_manager.create_or_update_job(
            job_id=job_id,
            total_pages=total_pages,
            language=detected_language,
        )
        stream_manager.emit(
            job_id,
            "pdf_ready",
            {
                "total_pages": total_pages,
                "language": detected_language,
                "file_name": file.filename,
            },
        )
        ocr_repository.upsert_document(
            document_id=job_id,
            filename=file.filename,
            pages=total_pages,
            detected_language=detected_language,
            status="uploaded",
        )

        return {
            "status": "success",
            "document_id": job_id,
            "job_id": job_id,
            "file_name": file.filename,
            "file_size": file_size,
            "total_pages": total_pages,
            "language": detected_language,
            "detected_language": detected_language,
            "file_url": f"/api/files/{job_id}",
            "page_dimensions": dimensions,
            "metadata": metadata,
            "upload_time": datetime.utcnow().isoformat(),
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error uploading file: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/pdf/metadata/{job_id}")
async def get_pdf_metadata(job_id: str):
    """Get PDF metadata"""
    try:
        file_path = file_service.get_file_path(job_id)
        
        if file_path is None:
            raise HTTPException(status_code=404, detail="File not found")
        
        if not pdf_service.is_pdf(str(file_path)):
            raise HTTPException(status_code=400, detail="File is not a PDF")
        
        metadata = pdf_service.extract_metadata(str(file_path))
        
        return {
            "status": "success",
            "metadata": metadata,
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting PDF metadata: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/files/{job_id}")
async def get_uploaded_file(job_id: str):
    """Stream uploaded source file for in-app preview."""
    file_path = file_service.get_file_path(job_id)
    if file_path is None or not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")

    suffix = file_path.suffix.lower()
    media_type = "application/octet-stream"
    if suffix == ".pdf":
        media_type = "application/pdf"
    elif suffix in {".png"}:
        media_type = "image/png"
    elif suffix in {".jpg", ".jpeg"}:
        media_type = "image/jpeg"
    elif suffix in {".webp"}:
        media_type = "image/webp"
    elif suffix in {".bmp"}:
        media_type = "image/bmp"
    elif suffix in {".tif", ".tiff"}:
        media_type = "image/tiff"

    return FileResponse(
        path=str(file_path),
        media_type=media_type,
        filename=file_path.name,
    )
