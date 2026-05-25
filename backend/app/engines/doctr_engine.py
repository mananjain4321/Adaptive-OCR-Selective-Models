"""
DocTR engine implementation
"""
import logging
import numpy as np
from typing import List, Dict, Any, Optional, cast
import time

from .base import BaseOCREngine, OCRResult, ocr_engine_manager

logger = logging.getLogger(__name__)


class DocTREngine(BaseOCREngine):
    """DocTR implementation"""
    
    def __init__(self, use_gpu: bool = True, device: Optional[str] = None):
        super().__init__(use_gpu, device)
        self.engine_name = "DocTR"
        self.model_version = "0.5.0"
        self.model_size_mb = 256
        self.gpu_memory_required_mb = 2048
        self.supported_languages = ["en", "fr", "de", "es", "hi"]
    
    def initialize(self) -> bool:
        """Initialize DocTR"""
        try:
            from doctr.io import DocumentFile
            from doctr.models import ocr_predictor
            
            device = "cuda" if self.use_gpu else "cpu"
            
            self.predictor = ocr_predictor(
                pretrained=True,
                assume_straight_pages=True,
            )
            
            self.DocumentFile = cast(Any, DocumentFile)
            self.initialized = True
            logger.info("DocTR initialized successfully")
            return True
        
        except ImportError:
            logger.error(
                "doctr not installed. Install with: pip install python-doctr"
            )
            return False
        except Exception as e:
            logger.error(f"Error initializing DocTR: {e}")
            return False
    
    def extract(self, image_path: str, language: str = "en") -> OCRResult:
        """Extract text from image using DocTR"""
        start_time = time.time()
        
        try:
            if language == "hi":
                delegate = ocr_engine_manager.get_engine("easyocr")
                if delegate is None:
                    raise RuntimeError("DocTR Hindi path unavailable (easyocr not initialized)")
                delegated = delegate.extract(image_path, language)
                return OCRResult(
                    text=delegated.text,
                    confidence=delegated.confidence,
                    language=delegated.language,
                    processing_time=time.time() - start_time,
                    raw_data={"fallback_engine": "easyocr", "mode": "hindi_delegate"},
                )
            # Load document
            doc = self.DocumentFile.from_pdf(image_path) if image_path.endswith('.pdf') else \
                  self.DocumentFile.from_image(image_path)
            
            # Run OCR
            result = self.predictor(doc)
            
            # Extract text
            text_lines = []
            confidences = []
            
            for page in result.pages:
                for block in page.blocks:
                    for line in block.lines:
                        for word in line.words:
                            text_lines.append(word.value)
                            confidences.append(word.confidence)
            
            full_text = " ".join(text_lines)
            avg_confidence = np.mean(confidences) if confidences else 0.0
            
            processing_time = time.time() - start_time
            
            return OCRResult(
                text=full_text,
                confidence=float(avg_confidence),
                language=language,
                processing_time=processing_time,
                raw_data={"result": str(result)}
            )
        
        except Exception as e:
            logger.error(f"Error in DocTR extraction: {e}")
            return OCRResult(
                text="",
                confidence=0.0,
                language=language,
                processing_time=time.time() - start_time,
                raw_data={"error": str(e)}
            )
    
    def extract_batch(self, image_paths: List[str], language: str = "en") -> List[OCRResult]:
        """Extract text from multiple images"""
        results = []
        for image_path in image_paths:
            result = self.extract(image_path, language)
            results.append(result)
        return results
    
    def get_supported_languages(self) -> List[str]:
        return self.supported_languages
    
    def get_confidence(self) -> float:
        return getattr(self, '_last_confidence', 0.0)
    
    def is_gpu_enabled(self) -> bool:
        return self.use_gpu and self.initialized
    
    def benchmark(self, test_image_path: str, num_iterations: int = 3) -> Dict[str, Any]:
        """Benchmark DocTR"""
        try:
            times = []
            for _ in range(num_iterations):
                result = self.extract(test_image_path)
                times.append(result.processing_time)
            
            avg_time = np.mean(times)
            return {
                "engine": self.engine_name,
                "avg_time_seconds": float(avg_time),
                "min_time_seconds": float(np.min(times)),
                "max_time_seconds": float(np.max(times)),
                "iterations": num_iterations,
                "gpu_enabled": self.is_gpu_enabled(),
            }
        except Exception as e:
            logger.error(f"Error benchmarking DocTR: {e}")
            return {"error": str(e)}
