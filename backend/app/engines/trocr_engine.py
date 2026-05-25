"""
TrOCR engine implementation
"""
import logging
import numpy as np
from typing import List, Dict, Any, Optional
import time
import cv2
from PIL import Image

from .base import BaseOCREngine, OCRResult, ocr_engine_manager

logger = logging.getLogger(__name__)


class TrOCREngine(BaseOCREngine):
    """TrOCR (Transformer-based OCR) implementation"""
    
    def __init__(self, use_gpu: bool = True, device: Optional[str] = None):
        super().__init__(use_gpu, device)
        self.engine_name = "TrOCR"
        self.model_version = "1.0.0"
        self.model_size_mb = 1024
        self.gpu_memory_required_mb = 4096
        self.supported_languages = ["en", "ja", "zh", "ko", "hi"]
    
    def initialize(self) -> bool:
        """Initialize TrOCR"""
        try:
            from transformers import TrOCRProcessor, VisionEncoderDecoderModel
            import torch
            
            device = "cuda" if (self.use_gpu and torch.cuda.is_available()) else "cpu"
            
            self.processor = TrOCRProcessor.from_pretrained("microsoft/trocr-base-printed")
            self.model = VisionEncoderDecoderModel.from_pretrained("microsoft/trocr-base-printed")
            self.model.to(device)
            self.device = device
            
            self.initialized = True
            logger.info("TrOCR initialized successfully")
            return True
        
        except ImportError:
            logger.error(
                "transformers not installed. Install with: pip install transformers torch pillow"
            )
            return False
        except Exception as e:
            logger.error(f"Error initializing TrOCR: {e}")
            return False
    
    def extract(self, image_path: str, language: str = "en") -> OCRResult:
        """Extract text from image using TrOCR"""
        start_time = time.time()
        
        try:
            if language == "hi":
                delegate = ocr_engine_manager.get_engine("easyocr")
                if delegate is None:
                    raise RuntimeError("TrOCR Hindi path unavailable (easyocr not initialized)")
                delegated = delegate.extract(image_path, language)
                return OCRResult(
                    text=delegated.text,
                    confidence=delegated.confidence,
                    language=delegated.language,
                    processing_time=time.time() - start_time,
                    raw_data={"fallback_engine": "easyocr", "mode": "hindi_delegate"},
                )
            import torch
            
            # Read and preprocess image
            image = Image.open(image_path).convert("RGB")
            pixel_values = self.processor(image, return_tensors="pt").pixel_values
            pixel_values = pixel_values.to(self.device)
            
            # Generate text
            generated_ids = self.model.generate(pixel_values)
            generated_text = self.processor.batch_decode(generated_ids, skip_special_tokens=True)
            
            text = generated_text[0] if generated_text else ""
            confidence = 0.85  # TrOCR doesn't provide per-token confidence
            
            processing_time = time.time() - start_time
            
            return OCRResult(
                text=text,
                confidence=float(confidence),
                language=language,
                processing_time=processing_time,
                raw_data={"generated_ids": generated_ids.tolist()}
            )
        
        except Exception as e:
            logger.error(f"Error in TrOCR extraction: {e}")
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
        """Benchmark TrOCR"""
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
            logger.error(f"Error benchmarking TrOCR: {e}")
            return {"error": str(e)}
