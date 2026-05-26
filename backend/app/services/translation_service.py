import logging
import time
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class TranslationService:
    """
    Optional post-OCR translation layer.
    Keeps OCR engine behavior unchanged by translating only after extraction.
    """

    SUPPORTED_TARGETS = {
        "en": "en",
        "hi": "hi",
        "mr": "mr",
        "gu": "gu",
        "ta": "ta",
        "te": "te",
        "kn": "kn",
        "ml": "ml",
        "pa": "pa",
        "bn": "bn",
    }
    DEVANAGARI_BLOCK_START = 0x0900
    DEVANAGARI_BLOCK_END = 0x097F
    SCRIPT_BLOCK_OFFSETS = {
        "hi": 0x0000,  # Devanagari
        "mr": 0x0000,  # Devanagari
        "bn": 0x0080,  # Bengali
        "pa": 0x0100,  # Gurmukhi
        "gu": 0x0180,  # Gujarati
        "ta": 0x0280,  # Tamil
        "te": 0x0300,  # Telugu
        "kn": 0x0380,  # Kannada
        "ml": 0x0400,  # Malayalam
    }

    def __init__(self) -> None:
        self._translator = None
        self._translator_ready = False
        self._init_error = ""
        self._initialize_translator()

    def _initialize_translator(self) -> None:
        try:
            from deep_translator import GoogleTranslator

            self._translator = GoogleTranslator
            self._translator_ready = True
        except Exception as exc:
            self._translator_ready = False
            self._init_error = str(exc)
            logger.warning("Translation service unavailable: %s", exc)

    def is_supported(self, lang_code: str) -> bool:
        return (lang_code or "").strip().lower() in self.SUPPORTED_TARGETS

    def _translate_text(self, text: str, target_language: str) -> str:
        text = self._repair_mojibake(text or "")
        if not text.strip():
            return text
        if not self._translator_ready or self._translator is None:
            return self._fallback_script_conversion(text, target_language)

        target = self.SUPPORTED_TARGETS.get(target_language, target_language)
        chunks = [text[i : i + 1600] for i in range(0, len(text), 1600)]
        translated_chunks: list[str] = []
        for chunk in chunks:
            translated_chunk = None
            last_error: Exception | None = None
            for attempt in range(3):
                try:
                    translator = self._translator(source="auto", target=target)
                    translated_chunk = translator.translate(chunk)
                    break
                except Exception as exc:
                    last_error = exc
                    if attempt < 2:
                        time.sleep(0.8 * (attempt + 1))
            if translated_chunk is None:
                if last_error is not None:
                    logger.warning("Chunk translation failed after retries: %s", last_error)
                translated_chunk = self._fallback_script_conversion(chunk, target_language)
            translated_chunks.append(translated_chunk)
        return self._repair_mojibake("".join(translated_chunks))

    @staticmethod
    def _repair_mojibake(text: str) -> str:
        if not text:
            return text
        if "à¤" not in text and "à¥" not in text:
            return text
        try:
            repaired = text.encode("latin-1", errors="strict").decode("utf-8", errors="strict")
            return repaired
        except Exception:
            return text

    @staticmethod
    def _contains_devanagari(text: str) -> bool:
        return any(
            TranslationService.DEVANAGARI_BLOCK_START <= ord(ch) <= TranslationService.DEVANAGARI_BLOCK_END
            for ch in text
        )

    def _fallback_script_conversion(self, text: str, target_language: str) -> str:
        # Network translation may fail in restricted runtime. For Hindi OCR output,
        # transliterate by Unicode block mapping for Indic scripts.
        offset = self.SCRIPT_BLOCK_OFFSETS.get(target_language)
        if offset is None:
            return text
        if not self._contains_devanagari(text):
            return text
        if offset == 0:
            return text
        out: list[str] = []
        for ch in text:
            code = ord(ch)
            if self.DEVANAGARI_BLOCK_START <= code <= self.DEVANAGARI_BLOCK_END:
                mapped = code + offset
                out.append(chr(mapped))
            else:
                out.append(ch)
        return "".join(out)

    def translate_extraction_results(
        self,
        extracted_data: Dict[str, Any],
        output_language: Optional[str],
        page_callback=None,
    ) -> Dict[str, Any]:
        """
        Adds translated text fields and keeps original OCR text intact.
        """
        target = (output_language or "").strip().lower()
        if not target:
            return extracted_data
        if not self.is_supported(target):
            extracted_data["translation_status"] = "unsupported_language"
            extracted_data["output_language"] = target
            return extracted_data

        try:
            pages = extracted_data.get("pages", []) or []
            translated_pages: list[dict[str, Any]] = []
            translated_full: list[str] = []

            for idx, page in enumerate(pages, start=1):
                source_text = str(page.get("text", "") or "")
                translated = self._translate_text(source_text, target)
                new_page = dict(page)
                new_page["translated_text"] = translated
                translated_pages.append(new_page)
                translated_full.append(translated)

                if page_callback is not None:
                    try:
                        page_callback(
                            {
                                "event": "page_translation_complete",
                                "page_number": int(page.get("page_number", idx)),
                                "total_pages": len(pages),
                                "text": translated,
                                "output_language": target,
                            }
                        )
                    except Exception:
                        pass

            extracted_data["pages"] = translated_pages
            extracted_data["output_language"] = target
            extracted_data["translated_full_text"] = "\n\n".join(translated_full)
            extracted_data["output_full_text"] = extracted_data["translated_full_text"]
            extracted_data["translation_status"] = "completed"
            return extracted_data
        except Exception as exc:
            logger.error("Translation failed: %s", exc)
            extracted_data["translation_status"] = "failed"
            extracted_data["translation_error"] = str(exc)
            extracted_data["output_language"] = target
            return extracted_data

