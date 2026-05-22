import json
import os
import shutil
import sys
from importlib.util import find_spec
from pathlib import Path
from typing import Tuple

from app.config import settings
from app.engines import (
    DocTREngine,
    EasyOCREngine,
    GoogleVisionOCREngine,
    KerasOCREngine,
    MMOCREngine,
    MicrosoftOCREngine,
    NougatOCREngine,
    PaddleOCREngine,
    RapidOCREngine,
    SuryaOCREngine,
    TesseractOCREngine,
    TrOCREngine,
    ocr_engine_manager,
)
from app.engines.external_python_engine import ExternalPythonOCREngine
from app.utils.gpu import gpu_manager
from app.utils.logger import logger

ENGINE_RUNTIME_REQUIREMENTS = {
    "tesseract": {
        "modules": ["pytesseract", "cv2", "numpy"],
        "commands": ["tesseract"],
        "python_min": (3, 10),
    },
    "paddleocr": {
        "modules": ["paddleocr", "cv2", "numpy"],
        "commands": [],
        "python_min": (3, 10),
        "python_max_exclusive": (3, 13),
    },
    "easyocr": {
        "modules": ["easyocr", "torch", "torchvision", "cv2", "numpy"],
        "commands": [],
        "python_min": (3, 10),
    },
    "rapidocr": {
        "modules": ["rapidocr_onnxruntime", "cv2", "numpy"],
        "commands": [],
        "python_min": (3, 10),
    },
    "trocr": {
        "modules": ["transformers", "torch", "PIL"],
        "commands": [],
        "python_min": (3, 10),
    },
    "mmocr": {
        "modules": ["mmocr", "mmengine", "cv2", "numpy"],
        "commands": [],
        "python_min": (3, 10),
        "python_max_exclusive": (3, 13),
    },
    "nougat": {
        "modules": ["transformers", "torch", "PIL"],
        "commands": [],
        "python_min": (3, 10),
    },
    "surya": {
        "modules": ["surya", "torch", "cv2", "numpy"],
        "commands": [],
        "python_min": (3, 10),
    },
    "doctr": {
        "modules": ["doctr", "cv2", "numpy"],
        "commands": [],
        "python_min": (3, 10),
    },
    "kerasocr": {
        "modules": ["keras_ocr", "tensorflow", "cv2", "numpy"],
        "commands": [],
        "python_min": (3, 10),
    },
    "microsoft_ocr": {
        "modules": ["requests"],
        "commands": [],
        "python_min": (3, 10),
    },
    "google_vision": {
        "modules": ["google.cloud.vision", "numpy"],
        "commands": [],
        "python_min": (3, 10),
    },
}


def _parse_external_engine_map() -> dict:
    configured = getattr(settings, "OCR_ENGINE_PYTHON_EXECUTABLES", {}) or {}
    if isinstance(configured, dict) and configured:
        return {str(k).lower(): str(v) for k, v in configured.items()}

    raw = os.getenv("OCR_ENGINE_PYTHON_EXECUTABLES", "").strip()
    if not raw:
        runtime_map_file = Path("./storage/models/runtime_map.json")
        if runtime_map_file.exists():
            try:
                parsed_file = json.loads(runtime_map_file.read_text(encoding="utf-8"))
                if isinstance(parsed_file, dict):
                    return {str(k).lower(): str(v) for k, v in parsed_file.items()}
            except Exception as exc:
                logger.warning(f"Invalid runtime_map.json: {exc}")
        return {}
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, dict):
            return {str(k).lower(): str(v) for k, v in parsed.items()}
    except json.JSONDecodeError as exc:
        logger.warning(f"Invalid OCR_ENGINE_PYTHON_EXECUTABLES JSON: {exc}")
    return {}


def _version_ok(current: tuple[int, int], min_v: tuple[int, int] | None, max_v: tuple[int, int] | None) -> bool:
    if min_v and current < min_v:
        return False
    if max_v and current >= max_v:
        return False
    return True


def _check_python_compat(engine_name: str) -> Tuple[bool, str]:
    reqs = ENGINE_RUNTIME_REQUIREMENTS.get(engine_name, {})
    current = (sys.version_info.major, sys.version_info.minor)
    min_v = reqs.get("python_min")
    max_v = reqs.get("python_max_exclusive")
    if _version_ok(current, min_v, max_v):
        return True, ""
    parts = []
    if min_v:
        parts.append(f">={min_v[0]}.{min_v[1]}")
    if max_v:
        parts.append(f"<{max_v[0]}.{max_v[1]}")
    rule = " and ".join(parts) if parts else "compatible version required"
    return False, f"incompatible python {current[0]}.{current[1]} (requires {rule})"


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


def _engine_runtime_status(engine_name: str, reason: str) -> str:
    lowered = reason.lower()
    if "incompatible python" in lowered:
        return "INCOMPATIBLE_PYTHON"
    if "missing python modules" in lowered or "missing system commands" in lowered:
        return "INSTALLING"
    if engine_name in {"microsoft_ocr", "google_vision"} and "missing" in lowered:
        return "FAILED"
    return "FAILED"


def initialize_engines():
    engines_to_register = [
        ("paddleocr", PaddleOCREngine),
        ("tesseract", TesseractOCREngine),
        ("easyocr", EasyOCREngine),
        ("rapidocr", RapidOCREngine),
        ("trocr", TrOCREngine),
        ("mmocr", MMOCREngine),
        ("nougat", NougatOCREngine),
        ("surya", SuryaOCREngine),
        ("doctr", DocTREngine),
        ("kerasocr", KerasOCREngine),
        ("microsoft_ocr", MicrosoftOCREngine),
        ("google_vision", GoogleVisionOCREngine),
    ]

    external_engine_map = _parse_external_engine_map()
    current_python = Path(sys.executable).as_posix()

    for engine_name, engine_class in engines_to_register:
        meta = engine_class(use_gpu=gpu_manager.is_available)
        try:
            external_python = external_engine_map.get(engine_name)
            if external_python:
                if not Path(external_python).exists():
                    ocr_engine_manager.register_unavailable_engine(
                        engine_name,
                        meta.engine_name,
                        f"configured external python does not exist: {external_python}",
                        runtime_status="FAILED",
                        gpu_supported=meta.use_gpu,
                        supported_languages=meta.supported_languages,
                        model_size_mb=meta.model_size_mb,
                    )
                    continue
                if Path(external_python).as_posix() != current_python:
                    proxy = _build_external_engine(engine_name, engine_class, external_python)
                    ocr_engine_manager.register_engine(engine_name, proxy)
                    logger.info(f"Registered external runtime: {engine_name} -> {external_python}")
                    continue

            py_ok, py_reason = _check_python_compat(engine_name)
            if not py_ok:
                ocr_engine_manager.register_unavailable_engine(
                    engine_name,
                    meta.engine_name,
                    py_reason,
                    runtime_status="INCOMPATIBLE_PYTHON",
                    gpu_supported=meta.use_gpu,
                    supported_languages=meta.supported_languages,
                    model_size_mb=meta.model_size_mb,
                )
                continue

            local_ok, reason = _check_local_runtime(engine_name)
            if not local_ok:
                ocr_engine_manager.register_unavailable_engine(
                    engine_name,
                    meta.engine_name,
                    reason,
                    runtime_status=_engine_runtime_status(engine_name, reason),
                    gpu_supported=meta.use_gpu,
                    supported_languages=meta.supported_languages,
                    model_size_mb=meta.model_size_mb,
                )
                continue

            if engine_name == "microsoft_ocr":
                endpoint = os.getenv("AZURE_OCR_ENDPOINT", "").strip()
                key = os.getenv("AZURE_OCR_KEY", "").strip()
                if not endpoint or not key:
                    ocr_engine_manager.register_unavailable_engine(
                        engine_name,
                        meta.engine_name,
                        "missing AZURE_OCR_ENDPOINT/AZURE_OCR_KEY",
                        runtime_status="FAILED",
                        gpu_supported=meta.use_gpu,
                        supported_languages=meta.supported_languages,
                        model_size_mb=meta.model_size_mb,
                    )
                    continue

            if engine_name == "google_vision":
                creds = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "").strip()
                if creds and not Path(creds).exists():
                    ocr_engine_manager.register_unavailable_engine(
                        engine_name,
                        meta.engine_name,
                        f"google credentials file not found: {creds}",
                        runtime_status="FAILED",
                        gpu_supported=meta.use_gpu,
                        supported_languages=meta.supported_languages,
                        model_size_mb=meta.model_size_mb,
                    )
                    continue

            ocr_engine_manager.register_engine(engine_name, meta)
            logger.info(f"Registered engine: {engine_name}")
        except Exception as exc:
            logger.warning(f"Failed to register {engine_name}: {exc}")
            ocr_engine_manager.register_unavailable_engine(
                engine_name,
                meta.engine_name,
                str(exc),
                runtime_status="FAILED",
                gpu_supported=meta.use_gpu,
                supported_languages=meta.supported_languages,
                model_size_mb=meta.model_size_mb,
            )
