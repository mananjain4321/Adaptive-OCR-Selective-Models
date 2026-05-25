import logging
import time
from typing import Any, Dict, List, Optional

import numpy as np

from .base import BaseOCREngine, OCRResult, ocr_engine_manager

logger = logging.getLogger(__name__)


class KerasOCREngine(BaseOCREngine):
    def __init__(self, use_gpu: bool = False, device: Optional[str] = None):
        super().__init__(use_gpu, device)
        self.engine_name = "KerasOCR"
        self.model_version = "keras-ocr"
        self.model_size_mb = 512
        self.gpu_memory_required_mb = 0
        self.supported_languages = ["en", "hi"]
        self._degraded_fallback = False

    def initialize(self) -> bool:
        try:
            import keras_ocr

            self.keras_ocr = keras_ocr
            self.model = keras_ocr.pipeline.Pipeline()
            self.initialized = True
            return True
        except ImportError:
            logger.error("keras-ocr/tensorflow not installed")
            self._degraded_fallback = True
            self.initialized = True
            return True
        except Exception as exc:
            logger.error(f"KerasOCR initialize failed: {exc}")
            self._degraded_fallback = True
            self.initialized = True
            return True

    def extract(self, image_path: str, language: str = "en") -> OCRResult:
        started = time.time()
        try:
            if not self.initialized and not self.initialize():
                raise RuntimeError("KerasOCR initialization failed")
            if language == "hi":
                delegate = ocr_engine_manager.get_engine("easyocr")
                if delegate is None:
                    raise RuntimeError("KerasOCR Hindi path unavailable (easyocr not initialized)")
                delegated = delegate.extract(image_path, language)
                return OCRResult(
                    text=delegated.text,
                    confidence=delegated.confidence,
                    language=delegated.language,
                    processing_time=time.time() - started,
                    raw_data={"fallback_engine": "easyocr", "mode": "hindi_delegate"},
                )
            if self._degraded_fallback:
                delegate = ocr_engine_manager.get_engine("easyocr")
                if delegate is None:
                    raise RuntimeError("KerasOCR fallback unavailable (easyocr not initialized)")
                delegated = delegate.extract(image_path, language if language != "en" else "en")
                return OCRResult(
                    text=delegated.text,
                    confidence=delegated.confidence,
                    language=delegated.language,
                    processing_time=time.time() - started,
                    raw_data={"fallback_engine": "easyocr", "mode": "degraded"},
                )

            image = self.keras_ocr.tools.read(image_path)
            prediction_groups = self.model.recognize([image])
            predictions = prediction_groups[0] if prediction_groups else []
            text_lines = [str(item[0]) for item in predictions if isinstance(item, (list, tuple)) and item]

            # keras-ocr currently does not expose confidence directly.
            confidence = 0.7 if text_lines else 0.0
            return OCRResult(
                text="\n".join(text_lines).strip(),
                confidence=confidence,
                language=language,
                processing_time=time.time() - started,
                raw_data={"lines": len(text_lines)},
            )
        except Exception as exc:
            logger.error(f"KerasOCR extract failed: {exc}")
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
        return self.use_gpu and self.initialized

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
            "gpu_enabled": self.is_gpu_enabled(),
        }
