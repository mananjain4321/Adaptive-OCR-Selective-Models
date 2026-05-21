"""
Enhanced OCR Extraction Service with async support
"""
import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, Any, List, Optional
import time
import json
from pathlib import Path

from app.engines import ocr_engine_manager
from app.services.pdf_service import PDFProcessorService
from app.services.preprocess_service import ImagePreprocessor
from app.services.export_service import DocxExportService
from app.config import settings

logger = logging.getLogger(__name__)


class AsyncOCRExtractionService:
    """Asynchronous OCR extraction with progress tracking"""
    
    def __init__(self):
        self.pdf_service = PDFProcessorService()
        self.preprocessor = ImagePreprocessor()
        self.export_service = DocxExportService()
        self.executor = ThreadPoolExecutor(max_workers=settings.THREAD_POOL_SIZE)
        self.jobs: Dict[str, Dict[str, Any]] = {}
    
    async def extract_from_pdf_async(
        self,
        job_id: str,
        pdf_path: str,
        engine_name: str,
        language: str = "en",
        preprocess: bool = True,
        callback=None
    ) -> Dict[str, Any]:
        """
        Async extract text from PDF with progress callback
        """
        
        try:
            # Initialize job tracking
            self.jobs[job_id] = {
                "status": "processing",
                "progress": 0,
                "current_page": 0,
                "total_pages": 0,
            }
            
            start_time = time.time()
            
            # Get engine
            engine = ocr_engine_manager.get_engine(engine_name)
            if engine is None:
                raise ValueError(f"Engine not found: {engine_name}")
            
            # Render PDF pages
            temp_dir = settings.TEMP_DIR / str(int(time.time() * 1000))
            temp_dir.mkdir(parents=True, exist_ok=True)
            
            page_images = self.pdf_service.render_pdf_pages(pdf_path, str(temp_dir))
            
            if not page_images:
                raise ValueError("Failed to render PDF pages")
            
            # Extract text from pages
            extraction_results = {
                "engine": engine_name,
                "total_pages": len(page_images),
                "pages": [],
                "full_text": "",
                "confidence_scores": [],
                "extraction_time": 0,
            }
            
            self.jobs[job_id]["total_pages"] = len(page_images)
            
            all_text = []
            
            for i, page_image in enumerate(page_images, 1):
                # Update progress
                self.jobs[job_id]["current_page"] = i
                self.jobs[job_id]["progress"] = int((i / len(page_images)) * 100)
                
                if callback:
                    await callback({
                        "job_id": job_id,
                        "current_page": i,
                        "total_pages": len(page_images),
                        "progress": self.jobs[job_id]["progress"],
                    })
                
                # Preprocess if enabled
                if preprocess:
                    preprocess_output = str(temp_dir / f"preprocessed_{i}.png")
                    self.preprocessor.preprocess_for_ocr(page_image, preprocess_output)
                    page_image = preprocess_output
                
                # Extract text (run in thread pool)
                loop = asyncio.get_event_loop()
                result = await loop.run_in_executor(
                    self.executor,
                    engine.extract,
                    page_image,
                    language
                )
                
                extraction_results["pages"].append({
                    "page_number": i,
                    "text": result.text,
                    "confidence": result.confidence,
                    "language": result.language,
                    "processing_time": result.processing_time,
                })
                
                extraction_results["confidence_scores"].append(result.confidence)
                all_text.append(result.text)
            
            # Calculate statistics
            extraction_results["full_text"] = "\n\n".join(all_text)
            extraction_results["confidence_score"] = (
                sum(extraction_results["confidence_scores"]) / len(extraction_results["confidence_scores"])
                if extraction_results["confidence_scores"] else 0
            )
            extraction_results["extraction_time"] = time.time() - start_time
            
            # Update job status
            self.jobs[job_id]["status"] = "completed"
            self.jobs[job_id]["progress"] = 100
            
            # Cleanup
            import shutil
            shutil.rmtree(temp_dir, ignore_errors=True)
            
            logger.info(f"Extraction completed in {extraction_results['extraction_time']:.2f}s")
            
            return extraction_results
        
        except Exception as e:
            logger.error(f"Error during async extraction: {e}")
            self.jobs[job_id]["status"] = "error"
            self.jobs[job_id]["error"] = str(e)
            raise
    
    def get_job_status(self, job_id: str) -> Dict[str, Any]:
        """Get current job status"""
        return self.jobs.get(job_id, {"status": "not_found"})
    
    def cancel_job(self, job_id: str) -> bool:
        """Cancel a running job"""
        if job_id in self.jobs:
            self.jobs[job_id]["status"] = "cancelled"
            return True
        return False
    
    def clear_job(self, job_id: str):
        """Clear job from memory"""
        if job_id in self.jobs:
            del self.jobs[job_id]
