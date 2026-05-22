"""
Main FastAPI application
"""
import logging
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from pathlib import Path

from app.config import settings
from app.api import api_router
from app.core import initialize_engines
from app.utils import logger, gpu_manager
from app.engines import ocr_engine_manager
from app.models import ocr_repository

# Configure logging
logging.getLogger("app")


def _probe_image_path() -> Path:
    probe = settings.TEMP_DIR / "startup_probe.png"
    if not probe.exists():
        try:
            import cv2
            import numpy as np

            image = np.ones((180, 720, 3), dtype=np.uint8) * 255
            cv2.putText(image, "OCR STARTUP VALIDATION 123", (20, 100), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 0), 2)
            cv2.imwrite(str(probe), image)
        except Exception:
            probe.touch()
    return probe


def _validate_runtime_inference():
    probe = _probe_image_path()
    for engine_name in ["paddleocr", "easyocr", "tesseract", "rapidocr"]:
        engine = ocr_engine_manager.get_engine(engine_name)
        if engine is None:
            logger.warning(f"[WARN] {engine_name} runtime unavailable")
            continue
        try:
            result = engine.extract(str(probe), "en")
            if result.text.strip():
                logger.info(f"[OK] {engine_name} inference passed")
            else:
                logger.warning(f"[WARN] {engine_name} inference returned empty text")
        except Exception as exc:
            logger.warning(f"[WARN] {engine_name} inference failed: {exc}")

# Initialize engines on startup
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events"""
    logger.info("Starting OCR Platform...")
    logger.info(f"GPU Available: {gpu_manager.is_available}")

    # Initialize persistence schema
    ocr_repository.init_schema()
    
    # Initialize engines
    initialize_engines()
    _validate_runtime_inference()
    
    logger.info("OCR Platform started successfully")
    
    yield
    
    logger.info("Shutting down OCR Platform...")
    # Cleanup
    ocr_engine_manager.shutdown_all()


# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Enterprise-grade multi-engine OCR platform",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routes
app.include_router(api_router)

# Error handlers
@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Global exception handler"""
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={"status": "error", "message": "Internal server error"}
    )


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "docs": "/docs",
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=8000,
        log_level="info",
    )
