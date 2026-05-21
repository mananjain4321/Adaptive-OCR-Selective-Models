"""
Surya OCR engine implementation
"""
import logging
import numpy as np
from typing import List, Dict, Any, Optional
import time

from .base import BaseOCREngine, OCRResult, PageOCRResult

logger = logging.getLogger(__name__)


class SuryaOCREngine(BaseOCREngine):
    """Surya OCR implementation"""
    
    def __init__(self, use_gpu: bool = True, device: Optional[str] = None):
        super().__init__(use_gpu, device)
        self.engine_name = "Surya"
        self.model_version = "1.0.0"
        self.model_size_mb = 768
        self.gpu_memory_required_mb = 4096
        self.supported_languages = [
            "en", "es", "fr", "de", "it", "pt", "nl", "ru", "ja", "ko", "zh",
            "ar", "hi", "bn", "th", "vi", "id", "fil"
        ]
    
    def initialize(self) -> bool:
        """Initialize Surya"""
        try:
            from surya.foundation import FoundationPredictor
            from surya.detection import DetectionPredictor
            from surya.recognition import RecognitionPredictor

            device = "cuda" if self.use_gpu else "cpu"
            self.foundation_predictor = FoundationPredictor(device=device)
            self.detector_predictor = DetectionPredictor(device=device)
            self.recognition_predictor = RecognitionPredictor(self.foundation_predictor)
            
            self.initialized = True
            logger.info("Surya OCR initialized successfully")
            return True
        
        except ImportError:
            logger.error(
                "surya not installed. Install with: pip install surya-ocr"
            )
            return False
        except Exception as e:
            logger.error(f"Error initializing Surya: {e}")
            return False
    
    def extract(self, image_path: str, language: str = "en") -> OCRResult:
        """Extract text from image using Surya"""
        start_time = time.time()
        
        try:
            if not self.initialized:
                if not self.initialize():
                    raise RuntimeError("Surya initialization failed")

            from PIL import Image
            
            # Read image
            image = Image.open(image_path).convert("RGB")

            # Detect + recognize text
            results = self.recognition_predictor(
                [image],
                det_predictor=self.detector_predictor,
                sort_lines=True,
            )
            
            # Process results
            text_lines = []
            confidences = []
            
            if results and len(results) > 0:
                for line in results[0].text_lines:
                    line_text = getattr(line, "text", "") or ""
                    text_lines.append(line_text)
                    line_confidence = getattr(line, "confidence", None)
                    if line_confidence is not None:
                        confidences.append(float(line_confidence))
            
            full_text = "\n".join(text_lines)
            avg_confidence = np.mean(confidences) if confidences else 0.0
            
            processing_time = time.time() - start_time
            
            return OCRResult(
                text=full_text,
                confidence=float(avg_confidence),
                language=language,
                processing_time=processing_time,
                raw_data={"results": str(results)}
            )
        
        except Exception as e:
            logger.error(f"Error in Surya extraction: {e}")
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
        """Benchmark Surya"""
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
            logger.error(f"Error benchmarking Surya: {e}")
            return {"error": str(e)}
