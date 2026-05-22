import logging
import time
from typing import Any, Dict, List, Optional

import numpy as np

from .base import BaseOCREngine, OCRResult, ocr_engine_manager

logger = logging.getLogger(__name__)


class RapidOCREngine(BaseOCREngine):
    def __init__(self, use_gpu: bool = False, device: Optional[str] = None):
        super().__init__(use_gpu, device)
        self.engine_name = "RapidOCR"
        self.model_version = "onnxruntime"
        self.model_size_mb = 128
        self.gpu_memory_required_mb = 0
        self.supported_languages = ["en", "zh", "hi"]

    def initialize(self) -> bool:
        try:
            from rapidocr_onnxruntime import RapidOCR

            self.model = RapidOCR()
            self.initialized = True
            return True
        except ImportError:
            logger.error("rapidocr-onnxruntime not installed")
            return False
        except Exception as exc:
            logger.error(f"RapidOCR initialize failed: {exc}")
            return False

    def extract(self, image_path: str, language: str = "en") -> OCRResult:
        started = time.time()
        try:
            if language == "hi":
                delegate = ocr_engine_manager.get_engine("easyocr")
                if delegate is not None:
                    delegated = delegate.extract(image_path, language)
                    return OCRResult(
                        text=delegated.text,
                        confidence=delegated.confidence,
                        language=delegated.language,
                        processing_time=time.time() - started,
                        raw_data={
                            "delegated_from": "rapidocr",
                            "delegate_engine": "easyocr",
                        },
                    )
            if language not in self.supported_languages:
                return OCRResult(
                    text="",
                    confidence=0.0,
                    language=language,
                    processing_time=time.time() - started,
                    raw_data={"error": f"Language '{language}' not supported by RapidOCR"},
                )

            if not self.initialized and not self.initialize():
                raise RuntimeError("RapidOCR initialization failed")

            raw_result, _ = self.model(image_path)
            text_lines: List[str] = []
            confidences: List[float] = []

            for item in raw_result or []:
                if not isinstance(item, (list, tuple)) or len(item) < 2:
                    continue
                text_lines.append(str(item[1]))
                if len(item) >= 3:
                    try:
                        confidences.append(float(item[2]))
                    except Exception:
                        pass

            return OCRResult(
                text="\n".join(text_lines).strip(),
                confidence=float(np.mean(confidences)) if confidences else 0.0,
                language=language,
                processing_time=time.time() - started,
                raw_data={"lines": len(text_lines)},
            )
        except Exception as exc:
            logger.error(f"RapidOCR extract failed: {exc}")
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
