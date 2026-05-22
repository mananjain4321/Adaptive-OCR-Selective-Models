"""
PaddleOCR engine implementation
"""
import logging
import numpy as np
from typing import List, Dict, Any, Optional
import time
import cv2
import os
from pathlib import Path
from collections.abc import Mapping, Sequence

from .base import BaseOCREngine, OCRResult, PageOCRResult, ocr_engine_manager

logger = logging.getLogger(__name__)


class PaddleOCREngine(BaseOCREngine):
    """PaddleOCR implementation"""
    
    def __init__(self, use_gpu: bool = True, device: Optional[str] = None):
        super().__init__(use_gpu, device)
        self.engine_name = "PaddleOCR"
        self.model_version = "2.7.0.3"
        self.model_size_mb = 256
        self.gpu_memory_required_mb = 2048
        self.supported_languages = ["en", "zh", "ja", "ko", "fr", "de", "es", "ru", "ar", "hi"]
        self._model_cache: Dict[str, Any] = {}
        self._lang_alias = {}

    def _paddle_lang(self, language: str) -> str:
        code = (language or "en").strip().lower()
        if code in self.supported_languages:
            return self._lang_alias.get(code, code)
        return "en"

    def _build_model(self, lang: str):
        import paddleocr
        if not self.use_gpu:
            os.environ.setdefault("FLAGS_use_mkldnn", "0")
            os.environ.setdefault("FLAGS_enable_pir_api", "0")

        try:
            return paddleocr.PaddleOCR(
                lang=lang,
                device="gpu:0" if self.use_gpu else "cpu",
                use_textline_orientation=True,
            )
        except TypeError:
            return paddleocr.PaddleOCR(
                lang=lang,
                use_gpu=self.use_gpu,
                use_angle_cls=True,
            )

    def _get_model_for_language(self, language: str):
        lang = self._paddle_lang(language)
        model = self._model_cache.get(lang)
        if model is not None:
            return model
        model = self._build_model(lang)
        self._model_cache[lang] = model
        return model
    
    def initialize(self) -> bool:
        """Initialize PaddleOCR"""
        try:
            self.model = self._get_model_for_language("en")
            
            self.initialized = True
            logger.info("PaddleOCR initialized successfully")
            return True
        
        except ImportError:
            logger.error("paddleocr not installed. Install with: pip install paddleocr")
            return False
        except Exception as e:
            logger.error(f"Error initializing PaddleOCR: {e}")
            return False
    
    def extract(self, image_path: str, language: str = "en") -> OCRResult:
        """Extract text from image using PaddleOCR"""
        start_time = time.time()
        
        try:
            if language == "hi":
                delegate = ocr_engine_manager.get_engine("easyocr")
                if delegate is not None:
                    delegated = delegate.extract(image_path, language)
                    return OCRResult(
                        text=delegated.text,
                        confidence=delegated.confidence,
                        language=delegated.language,
                        processing_time=time.time() - start_time,
                        raw_data={
                            "delegated_from": "paddleocr",
                            "delegate_engine": "easyocr",
                        },
                    )
            if not self.initialized and not self.initialize():
                raise RuntimeError("PaddleOCR initialization failed")

            def _collect_from_any(node: Any, texts: List[str], scores: List[float]) -> None:
                if node is None:
                    return
                if isinstance(node, Mapping):
                    rec_texts = node.get("rec_texts", []) or []
                    rec_scores = node.get("rec_scores", []) or []
                    for idx, txt in enumerate(rec_texts):
                        text_val = str(txt).strip()
                        if text_val:
                            texts.append(text_val)
                            if idx < len(rec_scores):
                                try:
                                    scores.append(float(rec_scores[idx]))
                                except Exception:
                                    pass

                    text_val = node.get("text")
                    score_val = node.get("score")
                    if isinstance(text_val, str) and text_val.strip():
                        texts.append(text_val.strip())
                        if score_val is not None:
                            try:
                                scores.append(float(score_val))
                            except Exception:
                                pass

                    for value in node.values():
                        _collect_from_any(value, texts, scores)
                    return

                if isinstance(node, Sequence) and not isinstance(node, (str, bytes)):
                    # Paddle 2.x line format: [box, (text, score)]
                    if (
                        len(node) >= 2
                        and isinstance(node[1], Sequence)
                        and not isinstance(node[1], (str, bytes))
                        and len(node[1]) >= 1
                        and isinstance(node[1][0], str)
                    ):
                        txt = node[1][0].strip()
                        if txt:
                            texts.append(txt)
                            if len(node[1]) >= 2:
                                try:
                                    scores.append(float(node[1][1]))
                                except Exception:
                                    pass
                        return

                    for value in node:
                        _collect_from_any(value, texts, scores)
                    return

                # Paddle 3.x objects sometimes expose attributes.
                rec_texts = getattr(node, "rec_texts", None)
                rec_scores = getattr(node, "rec_scores", None)
                if rec_texts:
                    for idx, txt in enumerate(rec_texts):
                        text_val = str(txt).strip()
                        if text_val:
                            texts.append(text_val)
                            if rec_scores and idx < len(rec_scores):
                                try:
                                    scores.append(float(rec_scores[idx]))
                                except Exception:
                                    pass

            # Read image once for validation.
            image = cv2.imread(image_path)
            if image is None:
                raise ValueError(f"Failed to read image: {image_path}")
            model = self._get_model_for_language(language)

            # Prefer path-based inference for better compatibility across Paddle versions/builds.
            raw_result = None
            last_err: Optional[Exception] = None
            for call_style in ("path_cls", "path_no_cls", "array_cls", "array_no_cls", "predict_path", "predict_array"):
                try:
                    if call_style == "path_cls":
                        raw_result = model.ocr(image_path, cls=True)
                    elif call_style == "path_no_cls":
                        raw_result = model.ocr(image_path)
                    elif call_style == "array_cls":
                        raw_result = model.ocr(image, cls=True)
                    elif call_style == "array_no_cls":
                        raw_result = model.ocr(image)
                    elif call_style == "predict_path" and hasattr(model, "predict"):
                        raw_result = model.predict(image_path)
                    elif call_style == "predict_array" and hasattr(model, "predict"):
                        raw_result = model.predict(image)
                    else:
                        continue
                    break
                except Exception as exc:
                    last_err = exc
                    continue

            if raw_result is None:
                raise RuntimeError(f"Paddle OCR inference failed: {last_err}")

            # Process results
            text_lines = []
            confidences = []
            _collect_from_any(raw_result, text_lines, confidences)

            text = "\n".join(text_lines)

            # PaddleOCR 3.x can expose better output via predict().
            if not text.strip() and hasattr(model, "predict"):
                try:
                    pred = model.predict(image)
                    _collect_from_any(pred, text_lines, confidences)
                    text = "\n".join(text_lines)
                except Exception:
                    pass
            
            avg_confidence = np.mean(confidences) if confidences else 0.0
            
            processing_time = time.time() - start_time
            
            return OCRResult(
                text=text.strip(),
                confidence=float(avg_confidence),
                language=language,
                processing_time=processing_time,
                raw_data={"result_type": str(type(raw_result))}
            )
        
        except Exception as e:
            logger.error(f"Error in PaddleOCR extraction: {e}")
            if language == "hi":
                for delegate_name in ("easyocr", "tesseract"):
                    try:
                        delegate = ocr_engine_manager.get_engine(delegate_name)
                        if delegate is None:
                            continue
                        delegated = delegate.extract(image_path, language)
                        if (delegated.text or "").strip():
                            return OCRResult(
                                text=delegated.text,
                                confidence=delegated.confidence,
                                language=delegated.language,
                                processing_time=time.time() - start_time,
                                raw_data={
                                    "delegated_from": "paddleocr",
                                    "delegate_engine": delegate_name,
                                    "paddle_error": str(e),
                                },
                            )
                    except Exception:
                        continue
            return OCRResult(
                text="",
                confidence=0.0,
                language=language,
                processing_time=time.time() - start_time,
                raw_data={"error": str(e)}
            )
    
    def extract_batch(self, image_paths: List[str], language: str = "en") -> List[OCRResult]:
        """Extract text from multiple images"""
        results = []
        for image_path in image_paths:
            result = self.extract(image_path, language)
            results.append(result)
        return results
    
    def get_supported_languages(self) -> List[str]:
        """Get supported languages"""
        return self.supported_languages
    
    def get_confidence(self) -> float:
        """Get confidence of last extraction"""
        return getattr(self, '_last_confidence', 0.0)
    
    def is_gpu_enabled(self) -> bool:
        """Check if GPU is enabled"""
        return self.use_gpu and self.initialized
    
    def benchmark(self, test_image_path: str, num_iterations: int = 3) -> Dict[str, Any]:
        """Benchmark PaddleOCR"""
        try:
            times = []
            for _ in range(num_iterations):
                result = self.extract(test_image_path)
                times.append(result.processing_time)
            
            avg_time = np.mean(times)
            
            return {
                "engine": self.engine_name,
                "avg_time_seconds": float(avg_time),
                "min_time_seconds": float(np.min(times)),
                "max_time_seconds": float(np.max(times)),
                "iterations": num_iterations,
                "gpu_enabled": self.is_gpu_enabled(),
            }
        except Exception as e:
            logger.error(f"Error benchmarking PaddleOCR: {e}")
            return {"error": str(e)}
