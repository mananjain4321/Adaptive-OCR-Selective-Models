from app.engines import NougatOCREngine
from app.workers.engine_worker_base import EngineWorkerBase


class NougatOCRWorker(EngineWorkerBase):
    def __init__(self, use_gpu: bool = False):
        super().__init__(NougatOCREngine, use_gpu=use_gpu)
