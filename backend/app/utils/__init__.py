"""
Utility functions
"""
from .logger import logger, setup_logging
from .gpu import gpu_manager

__all__ = ["logger", "setup_logging", "gpu_manager"]
