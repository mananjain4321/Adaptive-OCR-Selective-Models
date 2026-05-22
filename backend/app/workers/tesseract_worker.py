from app.engines import TesseractOCREngine
from app.workers.engine_worker_base import EngineWorkerBase


class TesseractOCRWorker(EngineWorkerBase):
    def __init__(self, use_gpu: bool = False):
        super().__init__(TesseractOCREngine, use_gpu=use_gpu)
