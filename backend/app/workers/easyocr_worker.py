from app.engines import EasyOCREngine
from app.workers.engine_worker_base import EngineWorkerBase


class EasyOCRWorker(EngineWorkerBase):
    def __init__(self, use_gpu: bool = False):
        super().__init__(EasyOCREngine, use_gpu=use_gpu)
