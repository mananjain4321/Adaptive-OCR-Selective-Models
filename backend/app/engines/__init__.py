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
from .mmocr_engine import MMOCREngine
from .rapidocr_engine import RapidOCREngine
from .nougat_engine import NougatOCREngine
from .kerasocr_engine import KerasOCREngine
from .microsoft_ocr_engine import MicrosoftOCREngine
from .google_vision_engine import GoogleVisionOCREngine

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
