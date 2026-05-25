"""
Run a single OCR extraction in a target Python environment.

This script is executed by ExternalPythonOCREngine.
"""
import argparse
import importlib
import json
import os
import sys
import traceback
from pathlib import Path
from typing import Dict, Tuple

# Ensure "app" package is importable when script is executed directly.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Keep model/cache paths project-local for all external runtimes.
_cache_root = ROOT / "storage" / "models" / "cache"
_cache_root.mkdir(parents=True, exist_ok=True)
_user_root = _cache_root / "user_profile"
_user_root.mkdir(parents=True, exist_ok=True)
(_user_root / "AppData" / "Local").mkdir(parents=True, exist_ok=True)
(_user_root / "AppData" / "Roaming").mkdir(parents=True, exist_ok=True)
os.environ.setdefault("HOME", str(_user_root))
os.environ.setdefault("USERPROFILE", str(_user_root))
os.environ.setdefault("LOCALAPPDATA", str(_user_root / "AppData" / "Local"))
os.environ.setdefault("APPDATA", str(_user_root / "AppData" / "Roaming"))
os.environ["HOME"] = str(_user_root)
os.environ["USERPROFILE"] = str(_user_root)
os.environ["LOCALAPPDATA"] = str(_user_root / "AppData" / "Local")
os.environ["APPDATA"] = str(_user_root / "AppData" / "Roaming")
os.environ.setdefault("PADDLE_PDX_CACHE_HOME", str(_cache_root / "paddlex"))
os.environ.setdefault("PADDLE_HOME", str(_cache_root / "paddle"))
os.environ.setdefault("EASYOCR_MODULE_PATH", str(_cache_root / "easyocr"))
os.environ.setdefault("DOCTR_CACHE_DIR", str(_cache_root / "doctr"))
os.environ.setdefault("HF_HOME", str(_cache_root / "huggingface"))
os.environ.setdefault("HUGGINGFACE_HUB_CACHE", str(_cache_root / "huggingface" / "hub"))
os.environ.setdefault("TRANSFORMERS_CACHE", str(_cache_root / "huggingface" / "transformers"))
os.environ.setdefault("TORCH_HOME", str(_cache_root / "torch"))
os.environ.setdefault("MODEL_CACHE_DIR", str(_cache_root / "surya_models"))
os.environ.setdefault("KERAS_OCR_CACHE_DIR", str(_cache_root / "keras_ocr"))

ENGINE_CLASS_MAP: Dict[str, Tuple[str, str]] = {
    "paddleocr": ("app.engines.paddleocr_engine", "PaddleOCREngine"),
    "tesseract": ("app.engines.tesseract_engine", "TesseractOCREngine"),
    "easyocr": ("app.engines.easyocr_engine", "EasyOCREngine"),
    "surya": ("app.engines.surya_engine", "SuryaOCREngine"),
    "trocr": ("app.engines.trocr_engine", "TrOCREngine"),
    "doctr": ("app.engines.doctr_engine", "DocTREngine"),
    "mmocr": ("app.engines.mmocr_engine", "MMOCREngine"),
    "rapidocr": ("app.engines.rapidocr_engine", "RapidOCREngine"),
    "nougat": ("app.engines.nougat_engine", "NougatOCREngine"),
    "kerasocr": ("app.engines.kerasocr_engine", "KerasOCREngine"),
    "microsoft_ocr": ("app.engines.microsoft_ocr_engine", "MicrosoftOCREngine"),
    "google_vision": ("app.engines.google_vision_engine", "GoogleVisionOCREngine"),
}


def _load_engine_class(engine_key: str):
    module_name, class_name = ENGINE_CLASS_MAP[engine_key]
    module = importlib.import_module(module_name)
    return getattr(module, class_name)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--engine", required=True)
    parser.add_argument("--image", required=True)
    parser.add_argument("--language", default="en")
    parser.add_argument("--use-gpu", default="true")
    args = parser.parse_args()

    engine_key = args.engine.lower()
    if engine_key not in ENGINE_CLASS_MAP:
        print(json.dumps({"ok": False, "error": f"Unsupported engine: {engine_key}"}))
        return 1

    use_gpu = str(args.use_gpu).lower() in {"1", "true", "yes", "on"}

    try:
        engine_cls = _load_engine_class(engine_key)
        engine = engine_cls(use_gpu=use_gpu)
        if not engine.initialize():
            print(json.dumps({"ok": False, "error": f"Initialization failed for {engine_key}"}))
            return 1

        result = engine.extract(args.image, args.language)
        payload = {
            "ok": True,
            "text": result.text,
            "confidence": result.confidence,
            "language": result.language,
            "processing_time": result.processing_time,
            "raw_data": {"engine": engine_key},
        }
        print(json.dumps(payload))
        return 0
    except Exception as exc:
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": str(exc),
                    "traceback": traceback.format_exc(limit=5),
                }
            )
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
