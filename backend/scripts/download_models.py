"""
Model downloader and validator for OCR engines.
"""
import json
import logging
import os
import shutil
from pathlib import Path
from typing import Callable, Dict, Tuple

logger = logging.getLogger(__name__)


def _prepare_cache_dirs() -> Path:
    base = Path("./storage/models/cache").resolve()
    base.mkdir(parents=True, exist_ok=True)

    cache_map = {
        "PADDLE_PDX_CACHE_HOME": base / "paddlex",
        "PADDLE_HOME": base / "paddle",
        "EASYOCR_MODULE_PATH": base / "easyocr",
        "DOCTR_CACHE_DIR": base / "doctr",
        "HF_HOME": base / "huggingface",
        "HUGGINGFACE_HUB_CACHE": base / "huggingface" / "hub",
        "TRANSFORMERS_CACHE": base / "huggingface" / "transformers",
        "TORCH_HOME": base / "torch",
    }
    for key, path in cache_map.items():
        path.mkdir(parents=True, exist_ok=True)
        os.environ[key] = str(path)
    logger.info(f"Using model cache root: {base}")
    return base


def download_ocr_models():
    """Download all OCR models and report per-engine status."""
    _prepare_cache_dirs()
    logger.info("Starting model downloads...")

    models_to_download: Dict[str, Callable[[], Tuple[bool, str]]] = {
        "paddleocr": download_paddleocr_models,
        "tesseract": download_tesseract_models,
        "easyocr": download_easyocr_models,
        "surya": download_surya_models,
        "trocr": download_trocr_models,
        "doctr": download_doctr_models,
    }

    results = {}
    for engine_name, download_func in models_to_download.items():
        try:
            logger.info(f"Preparing {engine_name} models...")
            ok, message = download_func()
            if ok:
                logger.info(f"[OK] {engine_name}: {message}")
                results[engine_name] = {"status": "success", "message": message}
            else:
                logger.warning(f"[FAIL] {engine_name}: {message}")
                results[engine_name] = {"status": "failed", "message": message}
        except Exception as exc:
            logger.error(f"[ERROR] {engine_name}: {exc}")
            results[engine_name] = {"status": "error", "error": str(exc)}

    results_path = Path("./storage/models/download_results.json")
    results_path.parent.mkdir(parents=True, exist_ok=True)
    with open(results_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    logger.info(f"Model download complete. Results saved to {results_path}")
    return results


def download_paddleocr_models() -> Tuple[bool, str]:
    try:
        import paddleocr
        try:
            paddleocr.PaddleOCR(use_textline_orientation=True, lang="en")
        except TypeError:
            paddleocr.PaddleOCR(use_angle_cls=True, lang="en")
        return True, "PaddleOCR initialized and model cache verified"
    except ImportError:
        return False, "paddleocr package not installed"
    except Exception as exc:
        return False, str(exc)


def download_tesseract_models() -> Tuple[bool, str]:
    exe = shutil.which("tesseract")
    if exe:
        return True, f"tesseract binary found at {exe}"
    return False, "tesseract binary not found on PATH"


def download_easyocr_models() -> Tuple[bool, str]:
    try:
        import easyocr

        storage_dir = os.environ["EASYOCR_MODULE_PATH"]
        easyocr.Reader(["en"], model_storage_directory=storage_dir, gpu=False, verbose=False)
        return True, "EasyOCR reader initialized and model cache verified"
    except ImportError:
        return False, "easyocr package not installed"
    except Exception as exc:
        return False, str(exc)


def download_surya_models() -> Tuple[bool, str]:
    try:
        from surya.model import load_model

        load_model("surya")
        load_model("surya_recognition")
        return True, "Surya models downloaded"
    except ImportError:
        return False, "surya-ocr package not installed (requires Python environment compatible with surya dependencies)"
    except Exception as exc:
        return False, str(exc)


def download_trocr_models() -> Tuple[bool, str]:
    try:
        from transformers import TrOCRProcessor, VisionEncoderDecoderModel

        TrOCRProcessor.from_pretrained("microsoft/trocr-base-printed")
        VisionEncoderDecoderModel.from_pretrained("microsoft/trocr-base-printed")
        return True, "TrOCR model and processor downloaded"
    except ImportError:
        return False, "transformers package not installed"
    except Exception as exc:
        return False, str(exc)


def download_doctr_models() -> Tuple[bool, str]:
    try:
        from doctr.models import ocr_predictor

        ocr_predictor(pretrained=True, assume_straight_pages=True)
        return True, "DocTR models downloaded"
    except ImportError:
        return False, "python-doctr package not installed"
    except Exception as exc:
        return False, str(exc)


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    summary = download_ocr_models()
    print("\n" + "=" * 50)
    print("MODEL DOWNLOAD SUMMARY")
    print("=" * 50)
    for engine, result in summary.items():
        status = result.get("status", "unknown").upper()
        print(f"[{status}] {engine.upper()}")
        if "message" in result:
            print(f"  {result['message']}")
        if "error" in result:
            print(f"  {result['error']}")
    print("=" * 50)
