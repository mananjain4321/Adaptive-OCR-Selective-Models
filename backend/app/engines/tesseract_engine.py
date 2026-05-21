"""
Tesseract OCR engine implementation
"""
import logging
import numpy as np
from typing import List, Dict, Any, Optional
import time
import cv2
from pathlib import Path
import os
import shutil

from .base import BaseOCREngine, OCRResult, PageOCRResult

logger = logging.getLogger(__name__)


class TesseractOCREngine(BaseOCREngine):
    """Tesseract OCR implementation"""
    
    def __init__(self, use_gpu: bool = False, device: Optional[str] = None):
        super().__init__(use_gpu, device)
        self.engine_name = "Tesseract"
        self.model_version = "5.3.0"
        self.model_size_mb = 100
        self.gpu_memory_required_mb = 512
        self.supported_languages = [
            "en", "es", "fr", "de", "it", "pt", "nl", "ru", "ja", "ko", "zh", "ar", "hi", "bn"
        ]
        self.lang_map = {
            "en": "eng",
            "es": "spa",
            "fr": "fra",
            "de": "deu",
            "it": "ita",
            "pt": "por",
            "nl": "nld",
            "ru": "rus",
            "ja": "jpn",
            "ko": "kor",
            "zh": "chi_sim",
            "ar": "ara",
            "hi": "hin",
            "bn": "ben",
        }
    
    def initialize(self) -> bool:
        """Initialize Tesseract"""
        try:
            import pytesseract
            from pytesseract import Output

            if not getattr(pytesseract.pytesseract, "tesseract_cmd", ""):
                discovered = shutil.which("tesseract")
                if discovered:
                    pytesseract.pytesseract.tesseract_cmd = discovered

            tessdata_prefix = os.environ.get("TESSDATA_PREFIX")
            if not tessdata_prefix:
                tessdata_candidate = Path(pytesseract.pytesseract.tesseract_cmd).resolve().parent / "tessdata"
                if tessdata_candidate.exists():
                    os.environ["TESSDATA_PREFIX"] = str(tessdata_candidate)
            
            # Try to get Tesseract version
            version = pytesseract.get_tesseract_version()
            logger.info(f"Tesseract version: {version}")
            
            self.pytesseract = pytesseract
            self.Output = Output
            self.initialized = True
            return True
        
        except ImportError:
            logger.error(
                "pytesseract not installed. Install with: pip install pytesseract\n"
                "Also install Tesseract OCR from: https://github.com/UB-Mannheim/tesseract/wiki"
            )
            return False
        except Exception as e:
            logger.error(f"Error initializing Tesseract: {e}")
            return False
    
    def extract(self, image_path: str, language: str = "en") -> OCRResult:
        """Extract text from image using Tesseract"""
        start_time = time.time()
        
        try:
            if not self.initialized and not self.initialize():
                raise RuntimeError("Tesseract engine is not initialized")

            # Read image
            image = cv2.imread(image_path)
            if image is None:
                raise ValueError(f"Failed to read image: {image_path}")
            
            # Convert to RGB (Tesseract expects RGB)
            image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            
            # Configure language
            lang_config = self.lang_map.get(language, "eng")
            
            # Run OCR with confidence data
            data = self.pytesseract.image_to_data(
                image_rgb,
                lang=lang_config,
                output_type=self.Output.DICT
            )
            
            # Extract text and confidence
            text_lines = []
            confidences = []
            
            for i in range(len(data['text'])):
                text = data['text'][i].strip()
                if text:
                    text_lines.append(text)
                    conf = int(data['conf'][i])
                    if conf > 0:
                        confidences.append(conf / 100.0)
            
            full_text = "\n".join(text_lines)
            avg_confidence = np.mean(confidences) if confidences else 0.0
            
            processing_time = time.time() - start_time
            
            return OCRResult(
                text=full_text,
                confidence=float(avg_confidence),
                language=language,
                processing_time=processing_time,
                raw_data={"data": data}
            )
        
        except Exception as e:
            logger.error(f"Error in Tesseract extraction: {e}")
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
        """Tesseract doesn't support GPU"""
        return False
    
    def benchmark(self, test_image_path: str, num_iterations: int = 3) -> Dict[str, Any]:
        """Benchmark Tesseract"""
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
                "gpu_enabled": False,
            }
        except Exception as e:
            logger.error(f"Error benchmarking Tesseract: {e}")
            return {"error": str(e)}
