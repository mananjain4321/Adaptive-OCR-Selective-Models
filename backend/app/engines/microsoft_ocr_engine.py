import logging
import os
import time
from typing import Any, Dict, List, Optional

import numpy as np
import requests

from .base import BaseOCREngine, OCRResult

logger = logging.getLogger(__name__)


class MicrosoftOCREngine(BaseOCREngine):
    def __init__(self, use_gpu: bool = False, device: Optional[str] = None):
        super().__init__(use_gpu, device)
        self.engine_name = "Microsoft OCR"
        self.model_version = "azure-read-v3.2"
        self.model_size_mb = 0
        self.gpu_memory_required_mb = 0
        self.supported_languages = ["en", "es", "fr", "de", "it", "pt", "nl", "ru", "ja", "ko", "zh", "ar", "hi"]
        self.endpoint = ""
        self.api_key = ""

    def initialize(self) -> bool:
        self.endpoint = os.getenv("AZURE_OCR_ENDPOINT", "").strip()
        self.api_key = os.getenv("AZURE_OCR_KEY", "").strip()
        if not self.endpoint or not self.api_key:
            logger.error("AZURE_OCR_ENDPOINT/AZURE_OCR_KEY missing")
            return False
        self.initialized = True
        return True

    def _submit(self, image_bytes: bytes) -> str:
        submit_url = f"{self.endpoint.rstrip('/')}/vision/v3.2/read/analyze"
        headers = {
            "Ocp-Apim-Subscription-Key": self.api_key,
            "Content-Type": "application/octet-stream",
        }
        response = requests.post(submit_url, headers=headers, data=image_bytes, timeout=45)
        response.raise_for_status()
        operation_url = response.headers.get("Operation-Location", "")
        if not operation_url:
            raise RuntimeError("Azure OCR operation URL missing")
        return operation_url

    def _poll(self, operation_url: str) -> Dict[str, Any]:
        headers = {"Ocp-Apim-Subscription-Key": self.api_key}
        for _ in range(40):
            response = requests.get(operation_url, headers=headers, timeout=30)
            response.raise_for_status()
            payload = response.json()
            status = str(payload.get("status", "")).lower()
            if status in {"succeeded", "failed"}:
                return payload
            time.sleep(0.6)
        raise TimeoutError("Azure OCR poll timeout")

    def extract(self, image_path: str, language: str = "en") -> OCRResult:
        started = time.time()
        try:
            if not self.initialized and not self.initialize():
                raise RuntimeError("Microsoft OCR initialization failed")

            with open(image_path, "rb") as f:
                image_bytes = f.read()
            operation_url = self._submit(image_bytes)
            payload = self._poll(operation_url)
            if str(payload.get("status", "")).lower() != "succeeded":
                raise RuntimeError(f"Azure OCR failed: {payload}")

            lines = []
            confidences = []
            read_results = payload.get("analyzeResult", {}).get("readResults", [])
            for page in read_results:
                for line in page.get("lines", []) or []:
                    text = str(line.get("text", "")).strip()
                    if text:
                        lines.append(text)
                    for word in line.get("words", []) or []:
                        try:
                            confidences.append(float(word.get("confidence", 0.0)))
                        except Exception:
                            pass

            return OCRResult(
                text="\n".join(lines).strip(),
                confidence=float(np.mean(confidences)) if confidences else 0.0,
                language=language,
                processing_time=time.time() - started,
                raw_data={"pages": len(read_results)},
            )
        except Exception as exc:
            logger.error(f"Microsoft OCR extract failed: {exc}")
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
