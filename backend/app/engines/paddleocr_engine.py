"""
PaddleOCR engine implementation
"""
import logging
import numpy as np
from typing import List, Dict, Any, Optional
import time
import cv2
from pathlib import Path

from .base import BaseOCREngine, OCRResult, PageOCRResult

logger = logging.getLogger(__name__)


class PaddleOCREngine(BaseOCREngine):
    """PaddleOCR implementation"""
    
    def __init__(self, use_gpu: bool = True, device: Optional[str] = None):
        super().__init__(use_gpu, device)
        self.engine_name = "PaddleOCR"
        self.model_version = "2.7.0.3"
        self.model_size_mb = 256
        self.gpu_memory_required_mb = 2048
        self.supported_languages = ["en", "zh", "ja", "ko", "fr", "de", "es", "ru", "ar", "hi"]
    
    def initialize(self) -> bool:
        """Initialize PaddleOCR"""
        try:
            import paddleocr

            lang = "en"
            try:
                # PaddleOCR 3.x API
                self.model = paddleocr.PaddleOCR(
                    lang=lang,
                    device="gpu:0" if self.use_gpu else "cpu",
                    use_textline_orientation=True,
                )
            except TypeError:
                # PaddleOCR 2.x API fallback
                self.model = paddleocr.PaddleOCR(
                    lang=lang,
                    use_gpu=self.use_gpu,
                    use_angle_cls=True,
                )
            
            self.initialized = True
            logger.info("PaddleOCR initialized successfully")
            return True
        
        except ImportError:
            logger.error("paddleocr not installed. Install with: pip install paddleocr")
            return False
        except Exception as e:
            logger.error(f"Error initializing PaddleOCR: {e}")
            return False
    
    def extract(self, image_path: str, language: str = "en") -> OCRResult:
        """Extract text from image using PaddleOCR"""
        start_time = time.time()
        
        try:
            # Read image
            image = cv2.imread(image_path)
            if image is None:
                raise ValueError(f"Failed to read image: {image_path}")
            
            # Run OCR (supports both PaddleOCR 2.x and 3.x)
            try:
                raw_result = self.model.ocr(image, cls=True)
            except TypeError:
                raw_result = self.model.ocr(image)

            # Process results
            text_lines = []
            confidences = []

            if isinstance(raw_result, list) and raw_result:
                first = raw_result[0]
                # PaddleOCR 2.x style: [ [box, (text, conf)], ... ]
                if isinstance(first, list):
                    for line in first:
                        if (
                            isinstance(line, (list, tuple))
                            and len(line) >= 2
                            and isinstance(line[1], (list, tuple))
                            and len(line[1]) >= 2
                        ):
                            text_line = str(line[1][0])
                            conf = float(line[1][1])
                            text_lines.append(text_line)
                            confidences.append(conf)
                # PaddleOCR 3.x style: list of dict/object results
                elif isinstance(first, dict):
                    rec_texts = first.get("rec_texts", []) or []
                    rec_scores = first.get("rec_scores", []) or []
                    for idx, text_line in enumerate(rec_texts):
                        text_lines.append(str(text_line))
                        if idx < len(rec_scores):
                            confidences.append(float(rec_scores[idx]))
                else:
                    # Best-effort object parsing
                    rec_texts = getattr(first, "rec_texts", []) or []
                    rec_scores = getattr(first, "rec_scores", []) or []
                    for idx, text_line in enumerate(rec_texts):
                        text_lines.append(str(text_line))
                        if idx < len(rec_scores):
                            confidences.append(float(rec_scores[idx]))

            text = "\n".join(text_lines)
            
            avg_confidence = np.mean(confidences) if confidences else 0.0
            
            processing_time = time.time() - start_time
            
            return OCRResult(
                text=text.strip(),
                confidence=float(avg_confidence),
                language=language,
                processing_time=processing_time,
                raw_data={"result_type": str(type(raw_result))}
            )
        
        except Exception as e:
            logger.error(f"Error in PaddleOCR extraction: {e}")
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
        """Get supported languages"""
        return self.supported_languages
    
    def get_confidence(self) -> float:
        """Get confidence of last extraction"""
        return getattr(self, '_last_confidence', 0.0)
    
    def is_gpu_enabled(self) -> bool:
        """Check if GPU is enabled"""
        return self.use_gpu and self.initialized
    
    def benchmark(self, test_image_path: str, num_iterations: int = 3) -> Dict[str, Any]:
        """Benchmark PaddleOCR"""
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
            logger.error(f"Error benchmarking PaddleOCR: {e}")
            return {"error": str(e)}
