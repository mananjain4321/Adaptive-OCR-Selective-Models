from app.engines import KerasOCREngine
from app.workers.engine_worker_base import EngineWorkerBase


class KerasOCRWorker(EngineWorkerBase):
    def __init__(self, use_gpu: bool = False):
        super().__init__(KerasOCREngine, use_gpu=use_gpu)
