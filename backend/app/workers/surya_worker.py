from app.engines import SuryaOCREngine
from app.workers.engine_worker_base import EngineWorkerBase


class SuryaOCRWorker(EngineWorkerBase):
    def __init__(self, use_gpu: bool = False):
        super().__init__(SuryaOCREngine, use_gpu=use_gpu)
