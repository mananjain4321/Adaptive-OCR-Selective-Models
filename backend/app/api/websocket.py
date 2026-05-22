import asyncio
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.orchestrator import job_manager
from app.websocket import stream_manager

router = APIRouter(prefix="/api", tags=["websocket"])
logger = logging.getLogger(__name__)


@router.websocket("/ws/progress/{job_id}")
async def ws_job_progress(websocket: WebSocket, job_id: str):
    await websocket.accept()
    last_seq = 0
    try:
        while True:
            pushed = False
            events = stream_manager.get_events_since(job_id, last_seq)
            for evt in events:
                await websocket.send_json(evt)
                last_seq = max(last_seq, int(evt.get("seq", 0)))
                pushed = True

            state = job_manager.get_job(job_id)
            if state is not None:
                await websocket.send_json({"event": "job_state", "job_id": job_id, "job": state})
                pushed = True
                if state.get("status") in {"completed", "failed"}:
                    break

            if not pushed:
                await websocket.send_json({"event": "heartbeat", "job_id": job_id})
            await asyncio.sleep(0.6)
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for job {job_id}")
