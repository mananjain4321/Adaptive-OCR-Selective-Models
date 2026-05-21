"""
Common data schemas
"""
from typing import Optional, Any, Dict, List
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum


class OCREngineType(str, Enum):
    """Supported OCR engines"""
    PADDLEOCR = "paddleocr"
    EASYOCR = "easyocr"
    TESSERACT = "tesseract"
    SURYA = "surya"
    TROCR = "trocr"
    DOCTR = "doctr"
    MMOCR = "mmocr"
    RAPIDOCR = "rapidocr"
    NOUGAT = "nougat"
    KERASOCR = "kerasocr"
    MICROSOFT_OCR = "microsoft_ocr"
    GOOGLE_VISION = "google_vision"


class FileUploadResponse(BaseModel):
    """Response after file upload"""
    job_id: str
    file_name: str
    file_size: int
    total_pages: int
    page_dimensions: List[Dict[str, int]]
    metadata: Dict[str, Any]
    upload_time: datetime


class OCRExtractionRequest(BaseModel):
    """Request for OCR extraction"""
    job_id: str
    engine: OCREngineType
    language: str = "en"
    confidence_threshold: float = Field(default=0.5, ge=0.0, le=1.0)
    extract_tables: bool = True
    preserve_layout: bool = True
    batch_processing: bool = True


class OCRExtractionResponse(BaseModel):
    """Response from OCR extraction"""
    job_id: str
    engine: str
    pages_processed: int
    total_pages: int
    extracted_text: str
    confidence_score: float
    processing_time_seconds: float
    extracted_data: Dict[str, Any]
    metadata: Dict[str, Any]


class ExtractionResult(BaseModel):
    """Complete extraction result"""
    job_id: str
    engine: str
    status: str  # completed, failed, processing
    total_pages: int
    pages_processed: int
    full_text: str
    pages: List[Dict[str, Any]]
    confidence_scores: List[float]
    extraction_time: float
    created_at: datetime
    completed_at: Optional[datetime] = None


class PageResult(BaseModel):
    """Single page extraction result"""
    page_number: int
    text: str
    confidence: float
    detected_language: str
    tables: List[Dict[str, Any]]
    processing_time: float


class DocumentExportRequest(BaseModel):
    """Request to export extracted data"""
    job_id: str
    format: str = "docx"  # docx, pdf, json, txt
    include_metadata: bool = True
    include_confidence_scores: bool = True


class DocumentExportResponse(BaseModel):
    """Response from document export"""
    file_name: str
    download_url: str
    format: str
    size_bytes: int
    created_at: datetime


class BenchmarkRequest(BaseModel):
    """Request to benchmark OCR engines"""
    job_id: str
    engines: List[OCREngineType]
    language: str = "en"


class BenchmarkResult(BaseModel):
    """Benchmark comparison result"""
    engine: str
    processing_time: float
    accuracy: float
    confidence: float
    memory_usage_mb: float
    gpu_usage_percent: float
    pages_per_second: float


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    version: str
    gpu_available: bool
    models_status: Dict[str, bool]
    timestamp: datetime


class EngineInfo(BaseModel):
    """Information about an OCR engine"""
    name: str
    engine_type: OCREngineType
    version: str
    supported_languages: List[str]
    gpu_supported: bool
    model_size_mb: float
    is_installed: bool
    installation_date: Optional[datetime] = None


class JobStatus(BaseModel):
    """Status of an OCR job"""
    job_id: str
    status: str  # queued, processing, completed, failed
    progress_percent: int
    current_page: int
    total_pages: int
    estimated_remaining_time_seconds: Optional[float] = None
    current_engine: Optional[str] = None
    error_message: Optional[str] = None
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
