"""
Celery tasks for async processing
"""
from app.services.ocr_service import OCRExtractionService
from app.services.export_service import DocxExportService
from app.workers.celery_app import celery_app
import logging

logger = logging.getLogger(__name__)

ocr_service = OCRExtractionService()
export_service = DocxExportService()


@celery_app.task(bind=True)
def extract_text_task(self, job_id: str, file_path: str, engine: str, language: str = 'en'):
    """
    Async task to extract text from file
    """
    try:
        self.update_state(state='PROGRESS', meta={'current': 0, 'total': 100})
        
        if file_path.lower().endswith('.pdf'):
            results = ocr_service.extract_from_pdf(file_path, engine, language)
        else:
            results = ocr_service.extract_from_image(file_path, engine, language)
        
        return {
            'status': 'completed',
            'job_id': job_id,
            'results': results
        }
    
    except Exception as e:
        logger.error(f"Task failed: {e}")
        self.update_state(state='FAILURE', meta={'error': str(e)})
        raise


@celery_app.task(bind=True)
def export_to_docx_task(self, job_id: str, results: dict, include_metadata: bool = True):
    """
    Async task to export results to DOCX
    """
    try:
        docx_path = export_service.create_docx_from_extraction(
            results,
            job_id,
            include_metadata=include_metadata,
            include_confidence=True
        )
        
        return {
            'status': 'completed',
            'job_id': job_id,
            'docx_path': docx_path
        }
    
    except Exception as e:
        logger.error(f"Export task failed: {e}")
        self.update_state(state='FAILURE', meta={'error': str(e)})
        raise


@celery_app.task
def benchmark_engines_task(job_id: str, file_path: str, engines: list):
    """
    Async task to benchmark OCR engines
    """
    try:
        results = ocr_service.benchmark_engines(file_path, engines)
        
        return {
            'status': 'completed',
            'job_id': job_id,
            'benchmark_results': results
        }
    
    except Exception as e:
        logger.error(f"Benchmark task failed: {e}")
        raise
