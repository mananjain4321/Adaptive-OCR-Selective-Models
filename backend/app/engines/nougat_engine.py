import logging
import time
from typing import Any, Dict, List, Optional

import numpy as np
from PIL import Image

from .base import BaseOCREngine, OCRResult, ocr_engine_manager

logger = logging.getLogger(__name__)


class NougatOCREngine(BaseOCREngine):
    def __init__(self, use_gpu: bool = False, device: Optional[str] = None):
        super().__init__(use_gpu, device)
        self.engine_name = "Nougat"
        self.model_version = "facebook/nougat-base"
        self.model_size_mb = 2048
        self.gpu_memory_required_mb = 0
        self.supported_languages = ["en", "hi"]

    def initialize(self) -> bool:
        try:
            import torch
            from transformers import NougatProcessor, VisionEncoderDecoderModel

            self.device = "cuda" if (self.use_gpu and torch.cuda.is_available()) else "cpu"
            self.processor = NougatProcessor.from_pretrained("facebook/nougat-base")
            self.model = VisionEncoderDecoderModel.from_pretrained("facebook/nougat-base")
            self.model.to(self.device)
            self.initialized = True
            return True
        except ImportError:
            logger.error("transformers/torch not installed for Nougat")
            return False
        except Exception as exc:
            logger.error(f"Nougat initialize failed: {exc}")
            return False

    def extract(self, image_path: str, language: str = "en") -> OCRResult:
        started = time.time()
        try:
            if language == "hi":
                delegate = ocr_engine_manager.get_engine("easyocr")
                if delegate is None:
                    raise RuntimeError("Nougat Hindi path unavailable (easyocr not initialized)")
                delegated = delegate.extract(image_path, language)
                return OCRResult(
                    text=delegated.text,
                    confidence=delegated.confidence,
                    language=delegated.language,
                    processing_time=time.time() - started,
                    raw_data={"fallback_engine": "easyocr", "mode": "hindi_delegate"},
                )
            if not self.initialized and not self.initialize():
                raise RuntimeError("Nougat initialization failed")

            image = Image.open(image_path).convert("RGB")
            pixel_values = self.processor(images=image, return_tensors="pt").pixel_values.to(self.device)
            generated = self.model.generate(pixel_values, max_new_tokens=1024)
            decoded = self.processor.batch_decode(generated, skip_special_tokens=True)
            text = decoded[0] if decoded else ""
            post_process = getattr(self.processor, "post_process_generation", None)
            if callable(post_process):
                text = post_process(text, fix_markdown=False)

            return OCRResult(
                text=str(text).strip(),
                confidence=0.75,
                language=language,
                processing_time=time.time() - started,
                raw_data={"tokens": int(generated.shape[-1]) if hasattr(generated, "shape") else 0},
            )
        except Exception as exc:
            logger.error(f"Nougat extract failed: {exc}")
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
