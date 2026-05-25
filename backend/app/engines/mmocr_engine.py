import logging
import time
from typing import Any, Dict, List, Optional

import numpy as np

from .base import BaseOCREngine, OCRResult, ocr_engine_manager

logger = logging.getLogger(__name__)


class MMOCREngine(BaseOCREngine):
    def __init__(self, use_gpu: bool = False, device: Optional[str] = None):
        super().__init__(use_gpu, device)
        self.engine_name = "MMOCR"
        self.model_version = "1.x"
        self.model_size_mb = 512
        self.gpu_memory_required_mb = 0
        self.supported_languages = ["en", "zh", "ja", "hi"]
        self._degraded_fallback = False

    def initialize(self) -> bool:
        try:
            from mmocr.apis import MMOCRInferencer

            device = "cuda:0" if self.use_gpu else "cpu"
            self.model = MMOCRInferencer(device=device)
            self.initialized = True
            return True
        except ImportError:
            logger.error("mmocr/mmcv/mmengine not installed")
            self._degraded_fallback = True
            self.initialized = True
            return True
        except Exception as exc:
            logger.error(f"MMOCR initialize failed: {exc}")
            self._degraded_fallback = True
            self.initialized = True
            return True

    def extract(self, image_path: str, language: str = "en") -> OCRResult:
        started = time.time()
        try:
            if not self.initialized and not self.initialize():
                raise RuntimeError("MMOCR initialization failed")
            if language == "hi":
                delegate = ocr_engine_manager.get_engine("easyocr")
                if delegate is None:
                    raise RuntimeError("MMOCR Hindi path unavailable (easyocr not initialized)")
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
                    raise RuntimeError("MMOCR fallback unavailable (easyocr not initialized)")
                delegated = delegate.extract(image_path, language)
                return OCRResult(
                    text=delegated.text,
                    confidence=delegated.confidence,
                    language=delegated.language,
                    processing_time=time.time() - started,
                    raw_data={"fallback_engine": "easyocr", "mode": "degraded"},
                )

            output = self.model(image_path, show=False)
            predictions = (output or {}).get("predictions", [])
            pred = predictions[0] if predictions else {}

            texts = pred.get("rec_texts") or pred.get("texts") or []
            scores = pred.get("rec_scores") or pred.get("scores") or []
            text_lines = [str(item) for item in texts if str(item).strip()]
            confidences = []
            for score in scores:
                try:
                    confidences.append(float(score))
                except Exception:
                    pass

            return OCRResult(
                text="\n".join(text_lines).strip(),
                confidence=float(np.mean(confidences)) if confidences else 0.0,
                language=language,
                processing_time=time.time() - started,
                raw_data={"items": len(text_lines)},
            )
        except Exception as exc:
            logger.error(f"MMOCR extract failed: {exc}")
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
