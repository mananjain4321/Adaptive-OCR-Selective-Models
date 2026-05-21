"""
API Router initialization
"""
from fastapi import APIRouter

from .health import router as health_router
from .upload import router as upload_router
from .extraction import router as extraction_router
from .websocket import router as websocket_router

# Create main API router
api_router = APIRouter()

# Include sub-routers
api_router.include_router(health_router)
api_router.include_router(upload_router)
api_router.include_router(extraction_router)
api_router.include_router(websocket_router)

__all__ = ["api_router"]
