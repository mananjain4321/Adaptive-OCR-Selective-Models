"""
Core module for engine dependency initialization.
"""
import json
import os
import shutil
import sys
from importlib.util import find_spec
from pathlib import Path
from typing import Tuple

from app.config import settings
from app.utils.logger import logger
from app.utils.gpu import gpu_manager
from app.engines import (
    ocr_engine_manager,
    PaddleOCREngine,
    TesseractOCREngine,
    EasyOCREngine,
    SuryaOCREngine,
    TrOCREngine,
    DocTREngine,
    MMOCREngine,
    RapidOCREngine,
    NougatOCREngine,
    KerasOCREngine,
    MicrosoftOCREngine,
    GoogleVisionOCREngine,
)
from app.engines.external_python_engine import ExternalPythonOCREngine


ENGINE_RUNTIME_REQUIREMENTS = {
    "paddleocr": {"modules": ["paddleocr", "cv2", "numpy"], "commands": []},
    "tesseract": {"modules": ["pytesseract", "cv2", "numpy"], "commands": ["tesseract"]},
    "easyocr": {"modules": ["easyocr", "cv2", "numpy"], "commands": []},
    "surya": {"modules": ["surya"], "commands": []},
    "trocr": {"modules": ["transformers", "torch", "PIL"], "commands": []},
    "doctr": {"modules": ["doctr"], "commands": []},
}

PLACEHOLDER_ENGINES = {
    "mmocr",
    "rapidocr",
    "nougat",
    "kerasocr",
    "microsoft_ocr",
    "google_vision",
}


def _parse_external_engine_map() -> dict:
    """
    Parse per-engine Python executable mapping from env var.
    Example:
    OCR_ENGINE_PYTHON_EXECUTABLES={"paddleocr":"D:/envs/paddle/Scripts/python.exe"}
    """
    configured = getattr(settings, "OCR_ENGINE_PYTHON_EXECUTABLES", {}) or {}
    if isinstance(configured, dict) and configured:
        return {str(k).lower(): str(v) for k, v in configured.items()}

    raw = os.getenv("OCR_ENGINE_PYTHON_EXECUTABLES", "").strip()
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, dict):
            return {str(k).lower(): str(v) for k, v in parsed.items()}
    except json.JSONDecodeError as exc:
        logger.warning(f"Invalid OCR_ENGINE_PYTHON_EXECUTABLES JSON: {exc}")
    return {}


def _check_local_runtime(engine_name: str) -> Tuple[bool, str]:
    reqs = ENGINE_RUNTIME_REQUIREMENTS.get(engine_name, {})
    missing_modules = [mod for mod in reqs.get("modules", []) if find_spec(mod) is None]
    missing_cmds = [cmd for cmd in reqs.get("commands", []) if shutil.which(cmd) is None]
    issues = []
    if missing_modules:
        issues.append(f"missing python modules: {', '.join(missing_modules)}")
    if missing_cmds:
        issues.append(f"missing system commands: {', '.join(missing_cmds)}")
    if issues:
        return False, "; ".join(issues)
    return True, ""


def _build_external_engine(engine_name: str, engine_class, python_executable: str):
    runner = Path(__file__).resolve().parents[2] / "scripts" / "external_engine_runner.py"
    meta = engine_class(use_gpu=gpu_manager.is_available)
    return ExternalPythonOCREngine(
        engine_key=engine_name,
        display_name=meta.engine_name,
        python_executable=python_executable,
        runner_script=str(runner),
        use_gpu=gpu_manager.is_available,
        supported_languages=list(meta.supported_languages),
        model_size_mb=meta.model_size_mb,
    )


def initialize_engines():
    """Initialize and register OCR engines with runtime compatibility checks."""
    engines_to_register = [
        ("paddleocr", PaddleOCREngine),
        ("tesseract", TesseractOCREngine),
        ("easyocr", EasyOCREngine),
        ("surya", SuryaOCREngine),
        ("trocr", TrOCREngine),
        ("doctr", DocTREngine),
        ("mmocr", MMOCREngine),
        ("rapidocr", RapidOCREngine),
        ("nougat", NougatOCREngine),
        ("kerasocr", KerasOCREngine),
        ("microsoft_ocr", MicrosoftOCREngine),
        ("google_vision", GoogleVisionOCREngine),
    ]

    external_engine_map = _parse_external_engine_map()
    current_python = Path(sys.executable).as_posix()

    for engine_name, engine_class in engines_to_register:
        try:
            if engine_name in PLACEHOLDER_ENGINES:
                meta = engine_class(use_gpu=gpu_manager.is_available)
                ocr_engine_manager.register_unavailable_engine(
                    engine_name,
                    meta.engine_name,
                    "placeholder engine in this build (not production OCR implementation)",
                    gpu_supported=meta.use_gpu,
                    supported_languages=meta.supported_languages,
                    model_size_mb=meta.model_size_mb,
                )
                continue

            external_python = external_engine_map.get(engine_name)

            if external_python:
                meta = engine_class(use_gpu=gpu_manager.is_available)
                if not Path(external_python).exists():
                    ocr_engine_manager.register_unavailable_engine(
                        engine_name,
                        meta.engine_name,
                        f"configured external python does not exist: {external_python}",
                        gpu_supported=meta.use_gpu,
                        supported_languages=meta.supported_languages,
                        model_size_mb=meta.model_size_mb,
                    )
                    continue

                if Path(external_python).as_posix() != current_python:
                    proxy = _build_external_engine(engine_name, engine_class, external_python)
                    ocr_engine_manager.register_engine(engine_name, proxy)
                    logger.info(f"Registered external engine: {engine_name} via {external_python}")
                    continue

            local_ok, reason = _check_local_runtime(engine_name)
            if not local_ok:
                meta = engine_class(use_gpu=gpu_manager.is_available)
                ocr_engine_manager.register_unavailable_engine(
                    engine_name,
                    meta.engine_name,
                    reason,
                    gpu_supported=meta.use_gpu,
                    supported_languages=meta.supported_languages,
                    model_size_mb=meta.model_size_mb,
                )
                continue

            engine_instance = engine_class(use_gpu=gpu_manager.is_available)
            ocr_engine_manager.register_engine(engine_name, engine_instance)
            logger.info(f"Registered engine: {engine_name}")
        except Exception as exc:
            logger.warning(f"Failed to register {engine_name}: {exc}")
