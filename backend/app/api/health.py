"""
Health and status endpoints
"""
import logging
from fastapi import APIRouter, status
from datetime import datetime
from pathlib import Path
import json
from app.utils.gpu import gpu_manager
from app.config import settings
from app.schemas import HealthResponse, EngineInfo, OCREngineType
from app.engines import ocr_engine_manager

router = APIRouter(prefix="/api", tags=["health"])
logger = logging.getLogger(__name__)


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    
    # Get models status
    engines_info = ocr_engine_manager.list_engines()
    models_status = {
        name: engine.get('initialized', False)
        for name, engine in engines_info.items()
    }
    
    # Get GPU info
    sys_stats = gpu_manager.get_system_stats()
    
    return HealthResponse(
        status="healthy",
        version=settings.APP_VERSION,
        gpu_available=sys_stats.get("gpu_available", False),
        models_status=models_status,
        timestamp=datetime.utcnow(),
    )


@router.get("/ocr/engines", response_model=dict)
async def list_ocr_engines():
    """List available OCR engines"""
    try:
        engines = ocr_engine_manager.list_engines()
        allowed_engine_keys = {item.value for item in OCREngineType}
        
        engine_list = []
        for name, info in engines.items():
            if name not in allowed_engine_keys:
                continue
            engine_list.append({
                "name": name,
                "display_name": info["name"],
                "initialized": info["initialized"],
                "available": info.get("available", True),
                "reason": info.get("reason", ""),
                "runtime_status": info.get("runtime_status", "READY"),
                "gpu_supported": info["gpu_supported"],
                "supported_languages": info["supported_languages"],
                "model_size_mb": info["model_size_mb"],
            })
        
        return {
            "status": "success",
            "engines": engine_list,
            "total": len(engine_list),
        }
    
    except Exception as e:
        logger.error(f"Error listing engines: {e}")
        return {
            "status": "error",
            "message": str(e),
            "engines": [],
        }


@router.get("/system-stats")
async def get_system_stats():
    """Get system statistics"""
    try:
        stats = gpu_manager.get_system_stats()
        return {
            "status": "success",
            "stats": stats,
        }
    except Exception as e:
        logger.error(f"Error getting system stats: {e}")
        return {
            "status": "error",
            "message": str(e),
        }


@router.get("/runtime/health")
async def runtime_health():
    runtime_report = Path("./storage/models/runtime_validation.json")
    report_data = {}
    if runtime_report.exists():
        try:
            report_data = json.loads(runtime_report.read_text(encoding="utf-8"))
        except Exception:
            report_data = {}

    return {
        "status": "success",
        "runtime_report_exists": runtime_report.exists(),
        "runtime_report": report_data,
        "engines": ocr_engine_manager.list_engines(),
    }
