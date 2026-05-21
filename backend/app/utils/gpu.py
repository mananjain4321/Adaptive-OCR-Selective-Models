"""
GPU utilities and CUDA detection
"""
import logging
import torch
import psutil
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class GPUManager:
    """Manages GPU detection and configuration"""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        self.cuda_available = False
        self.cuda_initialized = False
        self.device_count = 0
        self.current_device = None
        self.gpu_memory_mb = 0
        self._initialize()
    
    def _initialize(self):
        """Initialize GPU detection"""
        try:
            self.cuda_available = torch.cuda.is_available()
            if self.cuda_available:
                self.device_count = torch.cuda.device_count()
                self.current_device = torch.cuda.current_device()
                self.gpu_memory_mb = torch.cuda.get_device_properties(0).total_memory // (1024**2)
                self.cuda_initialized = True
                logger.info(f"CUDA Available: {self.device_count} GPU(s)")
                for i in range(self.device_count):
                    gpu_name = torch.cuda.get_device_name(i)
                    gpu_memory = torch.cuda.get_device_properties(i).total_memory // (1024**2)
                    logger.info(f"GPU {i}: {gpu_name} ({gpu_memory}MB)")
            else:
                logger.warning("CUDA not available, using CPU")
        except Exception as e:
            logger.warning(f"GPU initialization error: {e}")
            self.cuda_available = False
    
    @property
    def is_available(self) -> bool:
        """Check if GPU is available"""
        return self.cuda_available
    
    @property
    def device_count(self) -> int:
        """Get number of GPUs"""
        return self._device_count if self.cuda_available else 0
    
    @device_count.setter
    def device_count(self, value: int):
        self._device_count = value
    
    def get_device_string(self) -> str:
        """Get device string for models"""
        return "cuda" if self.cuda_available else "cpu"
    
    def get_gpu_memory_usage(self) -> float:
        """Get GPU memory usage in MB"""
        if not self.cuda_available:
            return 0.0
        
        try:
            return torch.cuda.memory_allocated(0) / (1024**2)
        except Exception as e:
            logger.error(f"Error getting GPU memory: {e}")
            return 0.0
    
    def get_gpu_memory_reserved(self) -> float:
        """Get GPU memory reserved in MB"""
        if not self.cuda_available:
            return 0.0
        
        try:
            return torch.cuda.memory_reserved(0) / (1024**2)
        except Exception as e:
            logger.error(f"Error getting reserved GPU memory: {e}")
            return 0.0
    
    def get_system_stats(self) -> Dict[str, Any]:
        """Get system statistics"""
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        
        stats = {
            "cpu_percent": cpu_percent,
            "memory_percent": memory.percent,
            "memory_available_mb": memory.available // (1024**2),
            "memory_used_mb": memory.used // (1024**2),
            "memory_total_mb": memory.total // (1024**2),
        }
        
        if self.cuda_available:
            stats["gpu_available"] = True
            stats["gpu_count"] = self.device_count
            stats["gpu_memory_used_mb"] = self.get_gpu_memory_usage()
            stats["gpu_memory_reserved_mb"] = self.get_gpu_memory_reserved()
            stats["gpu_memory_total_mb"] = self.gpu_memory_mb
            
            try:
                stats["gpu_utilization_percent"] = (
                    self.get_gpu_memory_usage() / self.gpu_memory_mb * 100
                )
            except:
                stats["gpu_utilization_percent"] = 0.0
        else:
            stats["gpu_available"] = False
            stats["gpu_count"] = 0
        
        return stats
    
    def clear_cache(self):
        """Clear GPU cache"""
        if self.cuda_available:
            try:
                torch.cuda.empty_cache()
                logger.info("GPU cache cleared")
            except Exception as e:
                logger.error(f"Error clearing GPU cache: {e}")


gpu_manager = GPUManager()
