"""
Base OCR Engine interface
"""
from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional, Tuple
import logging
from dataclasses import dataclass
import time
from enum import Enum

logger = logging.getLogger(__name__)


@dataclass
class OCRResult:
    """OCR extraction result"""
    text: str
    confidence: float
    language: str
    processing_time: float
    raw_data: Dict[str, Any]


@dataclass
class PageOCRResult:
    """Result for a single page"""
    page_number: int
    text: str
    confidence: float
    language: str
    tables: List[Dict[str, Any]]
    processing_time: float


class BaseOCREngine(ABC):
    """Base class for all OCR engines"""
    
    def __init__(self, use_gpu: bool = True, device: Optional[str] = None):
        """
        Initialize OCR engine
        
        Args:
            use_gpu: Whether to use GPU acceleration
            device: Device to use ('cuda', 'cpu', etc.)
        """
        self.use_gpu = use_gpu
        self.device = device
        self.initialized = False
        self.model = None
        self.engine_name = self.__class__.__name__
        self.supported_languages: List[str] = []
        self.model_version = "1.0"
        self.model_size_mb = 0
        self.gpu_memory_required_mb = 0
    
    @abstractmethod
    def initialize(self) -> bool:
        """Initialize the OCR engine and download models if needed"""
        pass
    
    @abstractmethod
    def extract(self, image_path: str, language: str = "en") -> OCRResult:
        """
        Extract text from a single image
        
        Args:
            image_path: Path to the image file
            language: Language for OCR
            
        Returns:
            OCRResult with extracted text and metadata
        """
        pass
    
    @abstractmethod
    def extract_batch(
        self, 
        image_paths: List[str], 
        language: str = "en"
    ) -> List[OCRResult]:
        """
        Extract text from multiple images
        
        Args:
            image_paths: List of image file paths
            language: Language for OCR
            
        Returns:
            List of OCRResult objects
        """
        pass
    
    @abstractmethod
    def get_supported_languages(self) -> List[str]:
        """Get list of supported languages"""
        pass
    
    @abstractmethod
    def get_confidence(self) -> float:
        """Get overall confidence of the last extraction"""
        pass
    
    @abstractmethod
    def is_gpu_enabled(self) -> bool:
        """Check if GPU acceleration is enabled"""
        pass
    
    @abstractmethod
    def benchmark(self, test_image_path: str, num_iterations: int = 3) -> Dict[str, Any]:
        """
        Benchmark the engine performance
        
        Args:
            test_image_path: Path to test image
            num_iterations: Number of iterations for benchmarking
            
        Returns:
            Dictionary with benchmark results
        """
        pass
    
    def preprocess_image(self, image_path: str) -> str:
        """
        Preprocess image for better OCR results
        
        Args:
            image_path: Path to input image
            
        Returns:
            Path to preprocessed image
        """
        # This can be overridden by subclasses
        return image_path
    
    def post_process_text(self, text: str) -> str:
        """
        Post-process extracted text
        
        Args:
            text: Raw extracted text
            
        Returns:
            Post-processed text
        """
        # This can be overridden by subclasses
        return text
    
    def shutdown(self):
        """Cleanup and shutdown the engine"""
        if self.model is not None:
            del self.model
            self.model = None
        self.initialized = False
        logger.info(f"{self.engine_name} engine shutdown")


class OCREngineManager:
    """Manager for OCR engines - Singleton pattern"""
    
    _instance = None
    _engines: Dict[str, BaseOCREngine] = {}
    _heavy_engines = {"trocr", "mmocr", "nougat", "surya", "doctr", "kerasocr"}
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        self._engines = {}
        self._unavailable_engines: Dict[str, Dict[str, Any]] = {}
        self.active_engine: Optional[BaseOCREngine] = None
    
    def register_engine(self, name: str, engine: BaseOCREngine):
        """Register an OCR engine"""
        self._engines[name.lower()] = engine
        self._unavailable_engines.pop(name.lower(), None)
        logger.info(f"Engine registered: {name}")

    def register_unavailable_engine(
        self,
        name: str,
        display_name: str,
        reason: str,
        runtime_status: str = "FAILED",
        gpu_supported: bool = False,
        supported_languages: Optional[List[str]] = None,
        model_size_mb: int = 0,
    ):
        """Track an OCR engine that could not be enabled in current runtime."""
        key = name.lower()
        self._engines.pop(key, None)
        self._unavailable_engines[key] = {
            "name": display_name,
            "initialized": False,
            "available": False,
            "reason": reason,
            "runtime_status": runtime_status,
            "gpu_supported": gpu_supported,
            "supported_languages": supported_languages or [],
            "model_size_mb": model_size_mb,
        }
        logger.warning(f"Engine unavailable: {name} - {reason}")
    
    def get_engine(self, name: str) -> Optional[BaseOCREngine]:
        """Get a registered engine"""
        key = name.lower()
        if key in self._unavailable_engines:
            return None
        engine = self._engines.get(key)
        if engine and not engine.initialized:
            initialized = engine.initialize()
            if not initialized or not engine.initialized:
                self.register_unavailable_engine(
                    key,
                    engine.engine_name,
                    "engine initialization failed (check backend logs)",
                    runtime_status="FAILED",
                    gpu_supported=engine.use_gpu,
                    supported_languages=engine.supported_languages,
                    model_size_mb=engine.model_size_mb,
                )
                return None
        return engine
    
    def set_active_engine(self, name: str) -> bool:
        """Set the active OCR engine"""
        key = name.lower()
        engine = self.get_engine(key)
        if engine is None:
            logger.error(f"Engine not found: {name}")
            return False

        if self.active_engine is not None and self.active_engine is not engine:
            previous_key = None
            for candidate_key, candidate_engine in self._engines.items():
                if candidate_engine is self.active_engine:
                    previous_key = candidate_key
                    break
            if previous_key in self._heavy_engines or key in self._heavy_engines:
                try:
                    self.active_engine.shutdown()
                except Exception as exc:
                    logger.warning(f"Failed to unload inactive heavy engine: {exc}")
        
        self.active_engine = engine
        logger.info(f"Active engine set to: {name}")
        return True
    
    def list_engines(self) -> Dict[str, Dict[str, Any]]:
        """List all available engines"""
        engines_info = {}
        for name, engine in self._engines.items():
            engines_info[name] = {
                "name": engine.engine_name,
                "initialized": engine.initialized,
                "available": True,
                "reason": "",
                "runtime_status": "READY" if engine.initialized else "LOADING",
                "gpu_supported": engine.use_gpu,
                "supported_languages": engine.supported_languages,
                "model_size_mb": engine.model_size_mb,
            }
        for name, info in self._unavailable_engines.items():
            engines_info[name] = info
        return engines_info
    
    def shutdown_all(self):
        """Shutdown all engines"""
        for engine in self._engines.values():
            try:
                engine.shutdown()
            except Exception as e:
                logger.error(f"Error shutting down engine: {e}")
        self._engines.clear()
        self._unavailable_engines.clear()
        self.active_engine = None


ocr_engine_manager = OCREngineManager()
