"""
OCR Engines module initialization
"""
import logging
from importlib import import_module

from .base import BaseOCREngine, OCREngineManager, ocr_engine_manager

logger = logging.getLogger(__name__)


def _optional_import(module_name: str, class_name: str):
    try:
        module = import_module(f".{module_name}", __name__)
        return getattr(module, class_name)
    except Exception as exc:
        logger.warning("Engine module unavailable: %s.%s (%s)", module_name, class_name, exc)
        return None


PaddleOCREngine = _optional_import("paddleocr_engine", "PaddleOCREngine")
TesseractOCREngine = _optional_import("tesseract_engine", "TesseractOCREngine")
EasyOCREngine = _optional_import("easyocr_engine", "EasyOCREngine")
SuryaOCREngine = _optional_import("surya_engine", "SuryaOCREngine")
TrOCREngine = _optional_import("trocr_engine", "TrOCREngine")
DocTREngine = _optional_import("doctr_engine", "DocTREngine")
MMOCREngine = _optional_import("mmocr_engine", "MMOCREngine")
RapidOCREngine = _optional_import("rapidocr_engine", "RapidOCREngine")
NougatOCREngine = _optional_import("nougat_engine", "NougatOCREngine")
KerasOCREngine = _optional_import("kerasocr_engine", "KerasOCREngine")
MicrosoftOCREngine = _optional_import("microsoft_ocr_engine", "MicrosoftOCREngine")
GoogleVisionOCREngine = _optional_import("google_vision_engine", "GoogleVisionOCREngine")

__all__ = [
    "BaseOCREngine",
    "OCREngineManager",
    "ocr_engine_manager",
]

for _name in [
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
]:
    if globals().get(_name) is not None:
        __all__.append(_name)
