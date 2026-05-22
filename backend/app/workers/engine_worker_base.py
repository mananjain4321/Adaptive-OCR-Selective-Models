from typing import Dict, Type

from app.engines.base import BaseOCREngine


class EngineWorkerBase:
    def __init__(self, engine_cls: Type[BaseOCREngine], use_gpu: bool = False):
        self.engine = engine_cls(use_gpu=use_gpu)

    def extract_page(self, image_path: str, language: str = "en") -> Dict:
        if not self.engine.initialized:
            ok = self.engine.initialize()
            if not ok:
                raise RuntimeError(f"{self.engine.engine_name} initialization failed")
        result = self.engine.extract(image_path, language)
        return {
            "text": result.text,
            "confidence": float(result.confidence),
            "language": result.language,
            "processing_time": float(result.processing_time),
            "raw_data": result.raw_data,
        }
