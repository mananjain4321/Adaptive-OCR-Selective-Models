"""
EasyOCR engine implementation
"""
import logging
import numpy as np
from typing import List, Dict, Any, Optional
import time
import cv2
import os
from pathlib import Path

from .base import BaseOCREngine, OCRResult, PageOCRResult

logger = logging.getLogger(__name__)


class EasyOCREngine(BaseOCREngine):
    """EasyOCR implementation"""
    
    def __init__(self, use_gpu: bool = True, device: Optional[str] = None):
        super().__init__(use_gpu, device)
        self.engine_name = "EasyOCR"
        self.model_version = "1.6.2"
        self.model_size_mb = 512
        self.gpu_memory_required_mb = 2048
        self.supported_languages = [
            "en", "es", "fr", "de", "it", "pt", "nl", "ru", "ja", "ko", "zh", 
            "ar", "hi", "bn", "te", "ur", "fa", "he", "th", "vi", "my"
        ]
    
    def initialize(self) -> bool:
        """Initialize EasyOCR"""
        try:
            import easyocr
            from PIL import Image

            # EasyOCR versions that still access Image.ANTIALIAS need this alias on newer Pillow.
            if not hasattr(Image, "ANTIALIAS") and hasattr(Image, "Resampling"):
                Image.ANTIALIAS = Image.Resampling.LANCZOS  # type: ignore[attr-defined]

            cache_root = Path(
                os.getenv("EASYOCR_MODULE_PATH")
                or "./storage/models/cache/easyocr"
            )
            cache_root.mkdir(parents=True, exist_ok=True)

            try:
                self.model = easyocr.Reader(
                    lang_list=["en"],
                    gpu=self.use_gpu,
                    model_storage_directory=str(cache_root),
                    user_network_directory=str(cache_root),
                    verbose=False,
                )
            except TypeError:
                # Compatibility fallback for older/newer EasyOCR signatures.
                self.model = easyocr.Reader(
                    lang_list=["en"],
                    gpu=self.use_gpu,
                    verbose=False,
                )
            
            self.easyocr = easyocr
            self.initialized = True
            logger.info("EasyOCR initialized successfully")
            return True
        
        except ImportError:
            logger.error("easyocr not installed. Install with: pip install easyocr")
            return False
        except Exception as e:
            logger.error(f"Error initializing EasyOCR: {e}")
            return False
    
    def extract(self, image_path: str, language: str = "en") -> OCRResult:
        """Extract text from image using EasyOCR"""
        start_time = time.time()
        
        try:
            if not self.initialized and not self.initialize():
                raise RuntimeError("EasyOCR initialization failed")

            # Read image
            image = cv2.imread(image_path)
            if image is None:
                raise ValueError(f"Failed to read image: {image_path}")
            
            # Reinitialize reader with correct language if needed
            if language not in self.supported_languages:
                language = "en"
            
            if language != "en":
                reader = self.easyocr.Reader(
                    lang_list=[language, "en"],
                    gpu=self.use_gpu,
                    verbose=False,
                )
            else:
                reader = self.model
            
            # Run OCR
            result = reader.readtext(image_path)
            
            # Process results
            text_lines = []
            confidences = []
            
            for detection in result:
                text = detection[1]
                confidence = detection[2]
                text_lines.append(text)
                confidences.append(confidence)
            
            full_text = "\n".join(text_lines)
            avg_confidence = np.mean(confidences) if confidences else 0.0
            
            processing_time = time.time() - start_time
            
            return OCRResult(
                text=full_text,
                confidence=float(avg_confidence),
                language=language,
                processing_time=processing_time,
                raw_data={"result": result}
            )
        
        except Exception as e:
            logger.error(f"Error in EasyOCR extraction: {e}")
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
        """Benchmark EasyOCR"""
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
            logger.error(f"Error benchmarking EasyOCR: {e}")
            return {"error": str(e)}
