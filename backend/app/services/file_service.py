"""
File upload and validation service
"""
import logging
import os
from pathlib import Path
from typing import Tuple, Dict, Any
import uuid
from app.config import settings

logger = logging.getLogger(__name__)


class FileUploadService:
    """Handle file uploads and validation"""
    
    @staticmethod
    def validate_file(filename: str, file_size: int) -> Tuple[bool, str]:
        """
        Validate uploaded file
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        # Check file size
        if file_size > settings.MAX_UPLOAD_SIZE:
            return False, f"File size exceeds maximum of {settings.MAX_UPLOAD_SIZE / 1024 / 1024}MB"
        
        # Check file extension
        file_ext = Path(filename).suffix.lstrip('.').lower()
        if file_ext not in settings.ALLOWED_EXTENSIONS:
            return False, f"File type .{file_ext} not allowed. Allowed: {', '.join(settings.ALLOWED_EXTENSIONS)}"
        
        return True, ""
    
    @staticmethod
    def save_uploaded_file(file_bytes: bytes, original_filename: str) -> Tuple[str, str]:
        """
        Save uploaded file to storage
        
        Returns:
            Tuple of (job_id, file_path)
        """
        # Generate unique job ID
        job_id = str(uuid.uuid4())
        
        # Create job directory
        job_dir = settings.UPLOAD_DIR / job_id
        job_dir.mkdir(parents=True, exist_ok=True)
        
        # Save file
        file_ext = Path(original_filename).suffix
        file_path = job_dir / f"document{file_ext}"
        
        with open(file_path, 'wb') as f:
            f.write(file_bytes)
        
        logger.info(f"File saved: {file_path} (Job ID: {job_id})")
        
        return job_id, str(file_path)
    
    @staticmethod
    def get_file_path(job_id: str) -> Path:
        """Get the file path for a job"""
        job_dir = settings.UPLOAD_DIR / job_id
        files = list(job_dir.glob('document.*'))
        return files[0] if files else None
    
    @staticmethod
    def cleanup_job(job_id: str):
        """Clean up job files"""
        try:
            job_dir = settings.UPLOAD_DIR / job_id
            import shutil
            if job_dir.exists():
                shutil.rmtree(job_dir)
                logger.info(f"Cleaned up job: {job_id}")
        except Exception as e:
            logger.error(f"Error cleaning up job {job_id}: {e}")
