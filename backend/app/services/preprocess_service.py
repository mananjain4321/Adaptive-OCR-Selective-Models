"""
Image preprocessing service
"""
import logging
import cv2
import numpy as np
from pathlib import Path
from typing import Optional, Tuple

logger = logging.getLogger(__name__)


class ImagePreprocessor:
    """Image preprocessing for better OCR results"""
    
    @staticmethod
    def deskew(image: np.ndarray, angle_threshold: float = 10.0) -> np.ndarray:
        """Deskew image"""
        try:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            coords = np.column_stack(np.where(gray > 0))
            
            if len(coords) == 0:
                return image
            
            angle = cv2.minAreaRect(coords)[2]
            if angle < -45:
                angle = 90 + angle
            
            if abs(angle) > angle_threshold:
                h, w = image.shape[:2]
                center = (w // 2, h // 2)
                rotation_matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
                image = cv2.warpAffine(
                    image,
                    rotation_matrix,
                    (w, h),
                    borderMode=cv2.BORDER_REPLICATE
                )
            
            return image
        except Exception as e:
            logger.error(f"Error deskewing image: {e}")
            return image
    
    @staticmethod
    def denoise(image: np.ndarray) -> np.ndarray:
        """Denoise image"""
        try:
            return cv2.fastNlMeansDenoising(image, h=10, templateWindowSize=7, searchWindowSize=21)
        except Exception as e:
            logger.error(f"Error denoising image: {e}")
            return image
    
    @staticmethod
    def enhance_contrast(image: np.ndarray) -> np.ndarray:
        """Enhance image contrast using CLAHE"""
        try:
            if len(image.shape) == 3:
                lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
                l_channel = lab[:, :, 0]
                
                clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
                l_channel = clahe.apply(l_channel)
                
                lab[:, :, 0] = l_channel
                return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
            else:
                clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
                return clahe.apply(image)
        except Exception as e:
            logger.error(f"Error enhancing contrast: {e}")
            return image
    
    @staticmethod
    def sharpen(image: np.ndarray) -> np.ndarray:
        """Sharpen image"""
        try:
            kernel = np.array([[-1, -1, -1],
                               [-1,  9, -1],
                               [-1, -1, -1]])
            return cv2.filter2D(image, -1, kernel)
        except Exception as e:
            logger.error(f"Error sharpening image: {e}")
            return image
    
    @staticmethod
    def threshold(image: np.ndarray) -> np.ndarray:
        """Apply adaptive thresholding"""
        try:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            return cv2.adaptiveThreshold(
                gray,
                255,
                cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                cv2.THRESH_BINARY,
                11,
                2
            )
        except Exception as e:
            logger.error(f"Error thresholding image: {e}")
            return image
    
    @staticmethod
    def remove_borders(image: np.ndarray) -> np.ndarray:
        """Remove borders from image"""
        try:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            _, binary = cv2.threshold(gray, 127, 255, cv2.THRESH_BINARY)
            
            contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            if contours:
                largest_contour = max(contours, key=cv2.contourArea)
                x, y, w, h = cv2.boundingRect(largest_contour)
                return image[y:y+h, x:x+w]
            
            return image
        except Exception as e:
            logger.error(f"Error removing borders: {e}")
            return image
    
    @staticmethod
    def preprocess_for_ocr(image_path: str, output_path: Optional[str] = None) -> np.ndarray:
        """Apply full preprocessing pipeline"""
        try:
            image = cv2.imread(image_path)
            
            if image is None:
                raise ValueError(f"Could not read image: {image_path}")
            
            # Conservative preprocessing for document OCR:
            # avoid aggressive border-cropping/sharpening that can destroy text blocks.
            image = ImagePreprocessor.deskew(image, angle_threshold=7.0)
            image = ImagePreprocessor.denoise(image)
            image = ImagePreprocessor.enhance_contrast(image)

            if output_path:
                cv2.imwrite(output_path, image)
            
            return image
        except Exception as e:
            logger.error(f"Error in preprocessing pipeline: {e}")
            return cv2.imread(image_path)
