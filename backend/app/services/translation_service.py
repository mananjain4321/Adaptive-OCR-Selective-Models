import logging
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
        if not text.strip():
            return text
        if not self._translator_ready or self._translator is None:
            return text

        target = self.SUPPORTED_TARGETS.get(target_language, target_language)
        chunks = [text[i : i + 4000] for i in range(0, len(text), 4000)]
        translated_chunks: list[str] = []
        for chunk in chunks:
            translator = self._translator(source="auto", target=target)
            translated_chunks.append(translator.translate(chunk))
        return "".join(translated_chunks)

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

