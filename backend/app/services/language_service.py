"""
Language detection utilities for uploaded documents.
"""
import logging
import re
from pathlib import Path

logger = logging.getLogger(__name__)


class LanguageDetectionService:
    """Detect dominant language of a file (focused on English/Hindi)."""

    devanagari_pattern = re.compile(r"[\u0900-\u097F]")

    def detect_language(self, file_path: str) -> str:
        suffix = Path(file_path).suffix.lower()
        text_sample = ""
        try:
            if suffix == ".pdf":
                text_sample = self._extract_pdf_text_sample(file_path)
            else:
                # For images we cannot reliably detect text language without OCR.
                return "en"
        except Exception as exc:
            logger.warning(f"Language detection failed for {file_path}: {exc}")
            return "en"

        return self._detect_from_text(text_sample)

    def _extract_pdf_text_sample(self, pdf_path: str, max_pages: int = 3) -> str:
        import PyPDF2

        chunks = []
        with open(pdf_path, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages[:max_pages]:
                chunks.append(page.extract_text() or "")
        return "\n".join(chunks)

    def _detect_from_text(self, text: str) -> str:
        if not text.strip():
            return "en"
        if self.devanagari_pattern.search(text):
            return "hi"

        try:
            from langdetect import detect

            lang = detect(text)
            if lang in {"hi", "en"}:
                return lang
        except Exception:
            pass
        return "en"
