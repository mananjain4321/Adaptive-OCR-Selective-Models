import logging
import time
from typing import Any, Dict, List, Optional

import numpy as np

from .base import BaseOCREngine, OCRResult

logger = logging.getLogger(__name__)


class GoogleVisionOCREngine(BaseOCREngine):
    def __init__(self, use_gpu: bool = False, device: Optional[str] = None):
        super().__init__(use_gpu, device)
        self.engine_name = "Google Vision"
        self.model_version = "document_text_detection"
        self.model_size_mb = 0
        self.gpu_memory_required_mb = 0
        self.supported_languages = ["en", "es", "fr", "de", "it", "pt", "nl", "ru", "ja", "ko", "zh", "ar", "hi"]

    def initialize(self) -> bool:
        try:
            from google.cloud import vision

            self.vision = vision
            self.client = vision.ImageAnnotatorClient()
            self.initialized = True
            return True
        except ImportError:
            logger.error("google-cloud-vision not installed")
            return False
        except Exception as exc:
            logger.error(f"Google Vision initialize failed: {exc}")
            return False

    def extract(self, image_path: str, language: str = "en") -> OCRResult:
        started = time.time()
        try:
            if not self.initialized and not self.initialize():
                raise RuntimeError("Google Vision initialization failed")

            with open(image_path, "rb") as f:
                content = f.read()
            image = self.vision.Image(content=content)
            response = self.client.document_text_detection(image=image)
            if response.error.message:
                raise RuntimeError(response.error.message)

            full_text = ""
            confidences: List[float] = []
            annotation = response.full_text_annotation
            if annotation:
                full_text = annotation.text or ""
                for page in annotation.pages or []:
                    for block in page.blocks or []:
                        for paragraph in block.paragraphs or []:
                            for word in paragraph.words or []:
                                if word.confidence is not None:
                                    confidences.append(float(word.confidence))

            return OCRResult(
                text=full_text.strip(),
                confidence=float(np.mean(confidences)) if confidences else 0.0,
                language=language,
                processing_time=time.time() - started,
                raw_data={"has_text": bool(full_text.strip())},
            )
        except Exception as exc:
            logger.error(f"Google Vision extract failed: {exc}")
            return OCRResult(
                text="",
                confidence=0.0,
                language=language,
                processing_time=time.time() - started,
                raw_data={"error": str(exc)},
            )

    def extract_batch(self, image_paths: List[str], language: str = "en") -> List[OCRResult]:
        return [self.extract(path, language) for path in image_paths]

    def get_supported_languages(self) -> List[str]:
        return self.supported_languages

    def get_confidence(self) -> float:
        return getattr(self, "_last_confidence", 0.0)

    def is_gpu_enabled(self) -> bool:
        return False

    def benchmark(self, test_image_path: str, num_iterations: int = 3) -> Dict[str, Any]:
        times: List[float] = []
        for _ in range(num_iterations):
            times.append(self.extract(test_image_path).processing_time)
        if not times:
            return {"engine": self.engine_name, "error": "No benchmark data"}
        return {
            "engine": self.engine_name,
            "avg_time_seconds": float(np.mean(times)),
            "min_time_seconds": float(np.min(times)),
            "max_time_seconds": float(np.max(times)),
            "iterations": num_iterations,
            "gpu_enabled": False,
        }
