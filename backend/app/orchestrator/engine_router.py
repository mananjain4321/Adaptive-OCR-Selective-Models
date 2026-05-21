"""
Runtime OCR engine router.
"""
from typing import Optional

from app.engines import ocr_engine_manager


class OCREngineRouter:
    @staticmethod
    def get_engine(engine_name: str):
        return ocr_engine_manager.get_engine(engine_name.lower())

    @staticmethod
    def list_engines():
        return ocr_engine_manager.list_engines()
