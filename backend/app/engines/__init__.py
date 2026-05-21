"""
OCR Engines module initialization
"""
from .base import BaseOCREngine, OCREngineManager, ocr_engine_manager
from .paddleocr_engine import PaddleOCREngine
from .tesseract_engine import TesseractOCREngine
from .easyocr_engine import EasyOCREngine
from .surya_engine import SuryaOCREngine
from .trocr_engine import TrOCREngine
from .doctr_engine import DocTREngine
from .stub_engines import (
    MMOCREngine,
    RapidOCREngine,
    NougatOCREngine,
    KerasOCREngine,
    MicrosoftOCREngine,
    GoogleVisionOCREngine,
)

__all__ = [
    "BaseOCREngine",
    "OCREngineManager",
    "ocr_engine_manager",
    "PaddleOCREngine",
    "TesseractOCREngine",
    "EasyOCREngine",
    "SuryaOCREngine",
    "TrOCREngine",
    "DocTREngine",
    "MMOCREngine",
    "RapidOCREngine",
    "NougatOCREngine",
    "KerasOCREngine",
    "MicrosoftOCREngine",
    "GoogleVisionOCREngine",
]
