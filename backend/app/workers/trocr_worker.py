from app.engines import TrOCREngine
from app.workers.engine_worker_base import EngineWorkerBase


class TrOCRWorker(EngineWorkerBase):
    def __init__(self, use_gpu: bool = False):
        super().__init__(TrOCREngine, use_gpu=use_gpu)
