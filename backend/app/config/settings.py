"""
Application configuration and settings
"""
import os
from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import field_validator

_BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Main application settings"""
    
    # App info
    APP_NAME: str = "OCR Document Intelligence Platform"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    
    # API settings
    API_PREFIX: str = "/api"
    CORS_ORIGINS: list = ["*"]
    
    # File upload settings
    UPLOAD_DIR: Path = _BACKEND_ROOT / "storage" / "uploads"
    TEMP_DIR: Path = _BACKEND_ROOT / "temp"
    MAX_UPLOAD_SIZE: int = 500 * 1024 * 1024  # 500MB
    ALLOWED_EXTENSIONS: set = {"pdf", "png", "jpg", "jpeg", "tiff", "bmp", "webp"}
    
    # OCR settings
    OCR_ENGINES: list = [
        "paddleocr",
        "easyocr",
        "tesseract",
        "surya",
        "trocr",
        "doctr",
        "mmocr",
        "rapidocr",
        "nougat",
        "kerasocr",
        "microsoft_ocr",
        "google_vision"
    ]
    OCR_ENGINE_PYTHON_EXECUTABLES: dict[str, str] = {}
    
    # Model download settings
    MODELS_DIR: Path = _BACKEND_ROOT / "storage" / "models"
    HUGGINGFACE_CACHE: Optional[str] = None
    AUTO_DOWNLOAD_MODELS: bool = True
    MODEL_CACHE_ENABLED: bool = True
    
    # GPU settings
    USE_GPU: bool = True
    CUDA_VISIBLE_DEVICES: Optional[str] = None
    GPU_MEMORY_FRACTION: float = 0.8
    MAX_BATCH_SIZE: int = 32
    
    # Processing settings
    PREPROCESSING_ENABLED: bool = True
    POST_PROCESSING_ENABLED: bool = True
    LANGUAGE_DETECTION_ENABLED: bool = True
    SUPPORTED_LANGUAGES: list = [
        "en", "hi", "ar", "ur", "zh", "ja", 
        "ko", "ru", "de", "fr", "es"
    ]
    
    # Redis settings
    REDIS_URL: str = "redis://localhost:6379"
    SQLITE_DB_PATH: str = str(_BACKEND_ROOT / "storage" / "ocr.db")
    
    # Celery settings
    CELERY_BROKER: str = "redis://localhost:6379/0"
    CELERY_BACKEND: str = "redis://localhost:6379/1"
    CELERY_TASK_TIME_LIMIT: int = 3600  # 1 hour
    QUEUE_BACKEND: str = "local"
    
    # WebSocket settings
    WS_HEARTBEAT_INTERVAL: int = 30  # seconds
    WS_TIMEOUT: int = 300  # seconds
    
    # Export settings
    EXPORT_FORMAT_DOCX: bool = True
    EXPORT_FORMAT_PDF: bool = True
    EXPORT_FORMAT_JSON: bool = True
    EXPORT_FORMAT_TXT: bool = True
    PRESERVE_LAYOUT: bool = True
    PRESERVE_TABLES: bool = True
    
    # Logging settings
    LOG_LEVEL: str = "INFO"
    LOG_DIR: Path = _BACKEND_ROOT / "logs"
    STRUCTURED_LOGGING: bool = True
    
    # Monitoring settings
    PROMETHEUS_ENABLED: bool = True
    METRICS_REFRESH_INTERVAL: int = 60  # seconds
    
    # Security settings
    SECURE_FILE_UPLOAD: bool = True
    ENABLE_ANTIVIRUS_SCAN: bool = False
    TEMP_FILE_CLEANUP_ENABLED: bool = True
    TEMP_FILE_TTL: int = 86400  # 24 hours
    
    # PDF settings
    PDF_RENDER_QUALITY: int = 150  # DPI
    MAX_PAGES_PER_JOB: int = 1000
    PAGE_BATCH_SIZE: int = 5
    
    # Performance
    THREAD_POOL_SIZE: int = 1
    PROCESS_POOL_SIZE: int = 1
    
    class Config:
        env_file = str(Path(__file__).resolve().parents[3] / ".env")
        case_sensitive = True

    @field_validator("DEBUG", mode="before")
    @classmethod
    def parse_debug_bool(cls, value):
        """Accept broad DEBUG values and avoid hard-fail on unknown strings."""
        if isinstance(value, bool):
            return value
        if value is None:
            return False
        val = str(value).strip().lower()
        if val in {"1", "true", "yes", "on", "debug"}:
            return True
        if val in {"0", "false", "no", "off", "release", "prod", "production"}:
            return False
        return False

    @field_validator("OCR_ENGINE_PYTHON_EXECUTABLES", mode="before")
    @classmethod
    def parse_engine_python_executables(cls, value):
        """Allow JSON string or dict for per-engine Python runtime mapping."""
        if value is None or value == "":
            return {}
        if isinstance(value, dict):
            return {str(k).lower(): str(v) for k, v in value.items()}
        if isinstance(value, str):
            try:
                import json

                parsed = json.loads(value)
                if isinstance(parsed, dict):
                    return {str(k).lower(): str(v) for k, v in parsed.items()}
            except Exception:
                return {}
        return {}

    @field_validator("UPLOAD_DIR", "TEMP_DIR", "MODELS_DIR", "LOG_DIR", mode="before")
    @classmethod
    def normalize_path_fields(cls, value):
        if value is None or value == "":
            return value
        p = Path(value)
        if not p.is_absolute():
            p = (_BACKEND_ROOT / p).resolve()
        return p

    @field_validator("SQLITE_DB_PATH", mode="before")
    @classmethod
    def normalize_sqlite_path(cls, value):
        if value is None or value == "":
            return str(_BACKEND_ROOT / "storage" / "ocr.db")
        p = Path(value)
        if not p.is_absolute():
            p = (_BACKEND_ROOT / p).resolve()
        return str(p)


settings = Settings()

# Ensure directories exist
settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
settings.TEMP_DIR.mkdir(parents=True, exist_ok=True)
settings.MODELS_DIR.mkdir(parents=True, exist_ok=True)
settings.LOG_DIR.mkdir(parents=True, exist_ok=True)

# Force OCR/model caches into project-local storage to avoid user-home permission issues.
_cache_root = settings.MODELS_DIR / "cache"
_cache_root.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("PADDLE_PDX_CACHE_HOME", str(_cache_root / "paddlex"))
os.environ.setdefault("PADDLE_HOME", str(_cache_root / "paddle"))
os.environ.setdefault("EASYOCR_MODULE_PATH", str(_cache_root / "easyocr"))
os.environ.setdefault("DOCTR_CACHE_DIR", str(_cache_root / "doctr"))
os.environ.setdefault("HF_HOME", str(_cache_root / "huggingface"))
os.environ.setdefault("HUGGINGFACE_HUB_CACHE", str(_cache_root / "huggingface" / "hub"))
os.environ.setdefault("TRANSFORMERS_CACHE", str(_cache_root / "huggingface" / "transformers"))
os.environ.setdefault("TORCH_HOME", str(_cache_root / "torch"))

# Try to discover and expose common Windows OCR binaries (tesseract, poppler) on PATH.
_extra_bin_dirs: list[str] = []
_local_appdata = Path(os.environ.get("LOCALAPPDATA", ""))
_program_files = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))

for candidate in [
    _local_appdata / "Programs" / "Tesseract-OCR",
    _program_files / "Tesseract-OCR",
]:
    if candidate.exists():
        _extra_bin_dirs.append(str(candidate))
        tessdata_dir = candidate / "tessdata"
        if tessdata_dir.exists():
            os.environ.setdefault("TESSDATA_PREFIX", str(tessdata_dir))

_winget_packages = _local_appdata / "Microsoft" / "WinGet" / "Packages"
if _winget_packages.exists():
    for poppler_dir in _winget_packages.glob("*Poppler*"):
        for bin_dir in poppler_dir.glob("*/Library/bin"):
            if bin_dir.exists():
                _extra_bin_dirs.append(str(bin_dir))

if _extra_bin_dirs:
    existing_path = os.environ.get("PATH", "")
    path_parts = [p for p in existing_path.split(os.pathsep) if p]
    for bin_dir in _extra_bin_dirs:
        if bin_dir not in path_parts:
            path_parts.append(bin_dir)
    os.environ["PATH"] = os.pathsep.join(path_parts)
