"""
OCR extraction service
"""
import logging
from typing import Dict, Any, List, Optional
import time
import json
from pathlib import Path
from app.engines import ocr_engine_manager
from app.engines.base import OCRResult
from app.services.pdf_service import PDFProcessorService
from app.services.preprocess_service import ImagePreprocessor
from app.config import settings

logger = logging.getLogger(__name__)


class OCRExtractionService:
    """Manage OCR extraction operations"""
    
    def __init__(self):
        self.pdf_service = PDFProcessorService()
        self.preprocessor = ImagePreprocessor()

    @staticmethod
    def _text_quality_score(text: str) -> float:
        cleaned = (text or "").strip()
        if not cleaned:
            return 0.0
        letters = sum(1 for ch in cleaned if ch.isalpha())
        digits = sum(1 for ch in cleaned if ch.isdigit())
        total = len(cleaned)
        alpha_ratio = letters / max(total, 1)
        digit_penalty = 0.3 if digits > letters else 0.0
        return float(total * (0.5 + alpha_ratio) - (digit_penalty * total))

    @staticmethod
    def _repair_mojibake(text: str) -> str:
        if not text:
            return text
        if "à¤" not in text and "à¥" not in text:
            return text
        try:
            return text.encode("latin-1", errors="strict").decode("utf-8", errors="strict")
        except Exception:
            return text

    def _extract_best_result(
        self,
        engine,
        page_image: str,
        language: str,
        preprocess: bool,
        temp_dir: Path,
        page_number: int,
    ) -> OCRResult:
        # Run on original page first.
        original_result = engine.extract(page_image, language)
        best = original_result
        best_score = self._text_quality_score(original_result.text) + float(original_result.confidence) * 100.0

        if preprocess:
            preprocessed_path = str(temp_dir / f"preprocessed_{page_number}.png")
            self.preprocessor.preprocess_for_ocr(page_image, preprocessed_path)
            preprocessed_result = engine.extract(preprocessed_path, language)
            pre_score = self._text_quality_score(preprocessed_result.text) + float(preprocessed_result.confidence) * 100.0
            if pre_score > best_score:
                best = preprocessed_result
                best_score = pre_score
        return best

    def _is_usable_result(self, result: OCRResult) -> bool:
        text = (result.text or "").strip()
        if not text:
            return False
        if self._text_quality_score(text) < 20:
            return False
        return True

    def _rescue_result_with_backups(
        self,
        primary_result: OCRResult,
        current_engine_name: str,
        page_image: str,
        language: str,
        preprocess: bool,
        temp_dir: Path,
        page_number: int,
    ) -> OCRResult:
        if self._is_usable_result(primary_result):
            return primary_result

        backup_order = ["rapidocr", "tesseract", "easyocr"]
        for backup_name in backup_order:
            if backup_name == current_engine_name:
                continue
            backup_engine = ocr_engine_manager.get_engine(backup_name)
            if backup_engine is None:
                continue
            supported = set((backup_engine.get_supported_languages() or []))
            if language not in supported and "en" not in supported:
                continue
            if language not in supported and language != "en":
                logger.info(
                    "Skipping backup engine '%s' for language '%s' (unsupported)",
                    backup_name,
                    language,
                )
                continue
            try:
                backup_result = self._extract_best_result(
                    engine=backup_engine,
                    page_image=page_image,
                    language=language,
                    preprocess=preprocess,
                    temp_dir=temp_dir,
                    page_number=page_number,
                )
                if self._is_usable_result(backup_result):
                    logger.warning(
                        "Recovered low-quality OCR page %s from engine '%s' using backup '%s'",
                        page_number,
                        current_engine_name,
                        backup_name,
                    )
                    return OCRResult(
                        text=backup_result.text,
                        confidence=backup_result.confidence,
                        language=backup_result.language,
                        processing_time=primary_result.processing_time + backup_result.processing_time,
                        raw_data={
                            "fallback_engine": backup_name,
                            "primary_confidence": primary_result.confidence,
                            "backup_confidence": backup_result.confidence,
                        },
                    )
            except Exception as exc:
                logger.warning("Backup OCR engine '%s' failed for page %s: %s", backup_name, page_number, exc)
                continue
        return primary_result
    
    def extract_from_pdf(
        self,
        pdf_path: str,
        engine_name: str,
        language: str = "en",
        preprocess: bool = True,
        batch_size: int = 5,
        progress_callback=None,
        page_callback=None,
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
                if page_callback is not None:
                    try:
                        page_callback(
                            {
                                "event": "page_started",
                                "page_number": i,
                                "total_pages": len(page_images),
                            }
                        )
                    except Exception as callback_error:
                        logger.warning(f"Page callback failed: {callback_error}")
                
                # Extract text using best-of(original, preprocessed) strategy.
                result = self._extract_best_result(
                    engine=engine,
                    page_image=page_image,
                    language=language,
                    preprocess=preprocess,
                    temp_dir=temp_dir,
                    page_number=i,
                )
                result = self._rescue_result_with_backups(
                    primary_result=result,
                    current_engine_name=engine_name,
                    page_image=page_image,
                    language=language,
                    preprocess=preprocess,
                    temp_dir=temp_dir,
                    page_number=i,
                )
                
                extraction_results["pages"].append({
                    "page_number": i,
                    "text": self._repair_mojibake(result.text),
                    "confidence": result.confidence,
                    "language": result.language,
                    "processing_time": result.processing_time,
                })
                
                extraction_results["confidence_scores"].append(result.confidence)
                all_text.append(self._repair_mojibake(result.text))

                if progress_callback is not None:
                    try:
                        progress_callback(i, len(page_images))
                    except Exception as callback_error:
                        logger.warning(f"Progress callback failed: {callback_error}")
                if page_callback is not None:
                    try:
                        cleaned_text = self._repair_mojibake(result.text)
                        page_callback(
                            {
                                "event": "page_complete",
                                "page_number": i,
                                "total_pages": len(page_images),
                                "text": cleaned_text,
                                "confidence": result.confidence,
                                "language": result.language,
                                "processing_time": result.processing_time,
                            }
                        )
                    except Exception as callback_error:
                        logger.warning(f"Page callback failed: {callback_error}")
            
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
            
            temp_dir = settings.TEMP_DIR
            temp_dir.mkdir(parents=True, exist_ok=True)
            result = self._extract_best_result(
                engine=engine,
                page_image=image_path,
                language=language,
                preprocess=preprocess,
                temp_dir=temp_dir,
                page_number=1,
            )
            result = self._rescue_result_with_backups(
                primary_result=result,
                current_engine_name=engine_name,
                page_image=image_path,
                language=language,
                preprocess=preprocess,
                temp_dir=temp_dir,
                page_number=1,
            )
            
            extraction_time = time.time() - start_time
            
            return {
                "engine": engine_name,
                "text": self._repair_mojibake(result.text),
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
