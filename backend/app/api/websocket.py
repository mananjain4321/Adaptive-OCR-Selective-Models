"""
WebSocket endpoints for live OCR updates.
"""
import asyncio
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.orchestrator import job_manager

router = APIRouter(prefix="/api", tags=["websocket"])
logger = logging.getLogger(__name__)


@router.websocket("/ws/progress/{job_id}")
async def ws_job_progress(websocket: WebSocket, job_id: str):
    await websocket.accept()
    try:
        while True:
            state = job_manager.get_job(job_id)
            if state is None:
                await websocket.send_json({"status": "error", "message": "job not found"})
                await asyncio.sleep(1.0)
                continue

            await websocket.send_json({"status": "success", "job": state})
            if state.get("status") in {"completed", "failed"}:
                break
            await asyncio.sleep(0.8)
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for job {job_id}")
