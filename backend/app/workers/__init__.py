from .doctr_worker import DocTROCRWorker
from .easyocr_worker import EasyOCRWorker
from .kerasocr_worker import KerasOCRWorker
from .mmocr_worker import MMOCRWorker
from .nougat_worker import NougatOCRWorker
from .paddle_worker import PaddleOCRWorker
from .rapidocr_worker import RapidOCRWorker
from .surya_worker import SuryaOCRWorker
from .tesseract_worker import TesseractOCRWorker
from .trocr_worker import TrOCRWorker

__all__ = [
    "PaddleOCRWorker",
    "TesseractOCRWorker",
    "EasyOCRWorker",
    "RapidOCRWorker",
    "TrOCRWorker",
    "MMOCRWorker",
    "NougatOCRWorker",
    "SuryaOCRWorker",
    "DocTROCRWorker",
    "KerasOCRWorker",
]
