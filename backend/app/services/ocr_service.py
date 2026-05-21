"""
OCR extraction service
"""
import logging
from typing import Dict, Any, List, Optional
import time
import json
from pathlib import Path
from app.engines import ocr_engine_manager
from app.services.pdf_service import PDFProcessorService
from app.services.preprocess_service import ImagePreprocessor
from app.config import settings

logger = logging.getLogger(__name__)


class OCRExtractionService:
    """Manage OCR extraction operations"""
    
    def __init__(self):
        self.pdf_service = PDFProcessorService()
        self.preprocessor = ImagePreprocessor()
    
    def extract_from_pdf(
        self,
        pdf_path: str,
        engine_name: str,
        language: str = "en",
        preprocess: bool = True,
        batch_size: int = 5,
        progress_callback=None,
    ) -> Dict[str, Any]:
        """
        Extract text from PDF using specified engine
        
        Args:
            pdf_path: Path to PDF file
            engine_name: Name of OCR engine to use
            language: Language for OCR
            preprocess: Whether to preprocess pages
            batch_size: Number of pages to process in batch
            
        Returns:
            Extraction results dictionary
        """
        start_time = time.time()
        
        try:
            # Get engine
            engine = ocr_engine_manager.get_engine(engine_name)
            if engine is None:
                raise ValueError(f"Engine not found: {engine_name}")
            
            # Set as active engine
            ocr_engine_manager.set_active_engine(engine_name)
            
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
            
            all_text = []
            
            for i, page_image in enumerate(page_images, 1):
                logger.info(f"Processing page {i}/{len(page_images)}")
                
                # Preprocess if enabled
                if preprocess:
                    preprocess_output = str(temp_dir / f"preprocessed_{i}.png")
                    self.preprocessor.preprocess_for_ocr(page_image, preprocess_output)
                    page_image = preprocess_output
                
                # Extract text
                result = engine.extract(page_image, language)
                
                extraction_results["pages"].append({
                    "page_number": i,
                    "text": result.text,
                    "confidence": result.confidence,
                    "language": result.language,
                    "processing_time": result.processing_time,
                })
                
                extraction_results["confidence_scores"].append(result.confidence)
                all_text.append(result.text)

                if progress_callback is not None:
                    try:
                        progress_callback(i, len(page_images))
                    except Exception as callback_error:
                        logger.warning(f"Progress callback failed: {callback_error}")
            
            # Calculate statistics
            extraction_results["full_text"] = "\n\n".join(all_text)
            extraction_results["confidence_score"] = (
                sum(extraction_results["confidence_scores"]) / len(extraction_results["confidence_scores"])
                if extraction_results["confidence_scores"] else 0
            )
            extraction_results["extraction_time"] = time.time() - start_time
            
            # Cleanup
            import shutil
            shutil.rmtree(temp_dir, ignore_errors=True)
            
            logger.info(f"Extraction completed in {extraction_results['extraction_time']:.2f}s")
            
            return extraction_results
        
        except Exception as e:
            logger.error(f"Error during extraction: {e}")
            raise
    
    def extract_from_image(
        self,
        image_path: str,
        engine_name: str,
        language: str = "en",
        preprocess: bool = True
    ) -> Dict[str, Any]:
        """Extract text from single image"""
        start_time = time.time()
        
        try:
            # Get engine
            engine = ocr_engine_manager.get_engine(engine_name)
            if engine is None:
                raise ValueError(f"Engine not found: {engine_name}")
            
            ocr_engine_manager.set_active_engine(engine_name)
            
            # Preprocess if enabled
            if preprocess:
                temp_dir = settings.TEMP_DIR
                temp_dir.mkdir(parents=True, exist_ok=True)
                preprocessed_path = str(temp_dir / "preprocessed_image.png")
                self.preprocessor.preprocess_for_ocr(image_path, preprocessed_path)
                image_path = preprocessed_path
            
            # Extract
            result = engine.extract(image_path, language)
            
            extraction_time = time.time() - start_time
            
            return {
                "engine": engine_name,
                "text": result.text,
                "confidence": result.confidence,
                "language": result.language,
                "processing_time": extraction_time,
                "total_pages": 1,
            }
        
        except Exception as e:
            logger.error(f"Error during image extraction: {e}")
            raise
    
    def benchmark_engines(
        self,
        pdf_path: str,
        engines: List[str],
        language: str = "en"
    ) -> Dict[str, Any]:
        """
        Benchmark multiple OCR engines on same document
        
        Returns:
            Dictionary with benchmark results for each engine
        """
        results = {
            "pdf": pdf_path,
            "language": language,
            "engines": {},
            "benchmark_time": 0,
        }
        
        start_time = time.time()
        
        try:
            for engine_name in engines:
                logger.info(f"Benchmarking {engine_name}...")
                
                try:
                    extraction = self.extract_from_pdf(
                        pdf_path,
                        engine_name,
                        language,
                        preprocess=True
                    )
                    
                    results["engines"][engine_name] = {
                        "success": True,
                        "total_pages": extraction["total_pages"],
                        "extraction_time": extraction["extraction_time"],
                        "confidence": extraction["confidence_score"],
                        "pages_per_second": (
                            extraction["total_pages"] / extraction["extraction_time"]
                            if extraction["extraction_time"] > 0 else 0
                        ),
                    }
                
                except Exception as e:
                    logger.error(f"Error benchmarking {engine_name}: {e}")
                    results["engines"][engine_name] = {
                        "success": False,
                        "error": str(e),
                    }
        
        finally:
            results["benchmark_time"] = time.time() - start_time
        
        return results
