from app.engines import RapidOCREngine
from app.workers.engine_worker_base import EngineWorkerBase


class RapidOCRWorker(EngineWorkerBase):
    def __init__(self, use_gpu: bool = False):
        super().__init__(RapidOCREngine, use_gpu=use_gpu)
