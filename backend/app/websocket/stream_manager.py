from __future__ import annotations

import threading
import time
from collections import defaultdict
from typing import Any, Dict, List


class OCRStreamManager:
    def __init__(self) -> None:
        self._events: dict[str, List[Dict[str, Any]]] = defaultdict(list)
        self._seq: dict[str, int] = defaultdict(int)
        self._lock = threading.Lock()

    def emit(self, job_id: str, event: str, payload: Dict[str, Any] | None = None) -> Dict[str, Any]:
        data = payload or {}
        with self._lock:
            self._seq[job_id] += 1
            message = {
                "seq": self._seq[job_id],
                "event": event,
                "job_id": job_id,
                "timestamp": time.time(),
                **data,
            }
            self._events[job_id].append(message)
            if len(self._events[job_id]) > 1000:
                self._events[job_id] = self._events[job_id][-1000:]
            return message

    def get_events_since(self, job_id: str, last_seq: int) -> List[Dict[str, Any]]:
        with self._lock:
            events = self._events.get(job_id, [])
            return [evt for evt in events if int(evt.get("seq", 0)) > last_seq]


stream_manager = OCRStreamManager()
