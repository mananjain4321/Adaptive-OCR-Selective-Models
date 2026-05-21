"""
PDF processing service
"""
import logging
from pathlib import Path
from typing import List, Dict, Any, Tuple
import tempfile
import json
from app.config import settings

logger = logging.getLogger(__name__)


class PDFProcessorService:
    """Handle PDF processing and metadata extraction"""
    
    @staticmethod
    def get_page_count(pdf_path: str) -> int:
        """Get total number of pages in PDF"""
        try:
            import PyPDF2
            
            with open(pdf_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                return len(pdf_reader.pages)
        
        except ImportError:
            logger.error("PyPDF2 not installed. Install with: pip install PyPDF2")
            return 0
        except Exception as e:
            logger.error(f"Error getting page count: {e}")
            return 0
    
    @staticmethod
    def extract_metadata(pdf_path: str) -> Dict[str, Any]:
        """Extract PDF metadata"""
        try:
            import PyPDF2
            
            with open(pdf_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                metadata = pdf_reader.metadata
                
                return {
                    "title": metadata.get("/Title", ""),
                    "author": metadata.get("/Author", ""),
                    "subject": metadata.get("/Subject", ""),
                    "creator": metadata.get("/Creator", ""),
                    "producer": metadata.get("/Producer", ""),
                    "creation_date": str(metadata.get("/CreationDate", "")),
                    "modification_date": str(metadata.get("/ModDate", "")),
                    "pages": len(pdf_reader.pages),
                }
        
        except Exception as e:
            logger.error(f"Error extracting metadata: {e}")
            return {}
    
    @staticmethod
    def render_pdf_pages(pdf_path: str, output_dir: str, dpi: int = 150) -> List[str]:
        """
        Render PDF pages to images
        
        Returns:
            List of rendered image paths
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        # Primary path: pdf2image (requires poppler binary)
        try:
            from pdf2image import convert_from_path

            images = convert_from_path(pdf_path, dpi=dpi)
            image_paths = []
            for i, image in enumerate(images, 1):
                image_file = output_path / f"page_{i:04d}.png"
                image.save(image_file, "PNG")
                image_paths.append(str(image_file))
            logger.info(f"Rendered {len(images)} pages from PDF via pdf2image")
            return image_paths
        except Exception as e:
            logger.warning(f"pdf2image rendering failed, trying pypdfium2 fallback: {e}")

        # Fallback: pypdfium2 (no poppler dependency)
        try:
            import pypdfium2 as pdfium

            pdf = pdfium.PdfDocument(pdf_path)
            image_paths: List[str] = []
            scale = dpi / 72.0
            for i in range(len(pdf)):
                page = pdf[i]
                bitmap = page.render(scale=scale)
                pil_image = bitmap.to_pil()
                image_file = output_path / f"page_{i+1:04d}.png"
                pil_image.save(image_file, "PNG")
                image_paths.append(str(image_file))
                page.close()
            pdf.close()
            logger.info(f"Rendered {len(image_paths)} pages from PDF via pypdfium2 fallback")
            return image_paths
        except Exception as e:
            logger.error(f"Error rendering PDF with fallback renderer: {e}")
            return []
    
    @staticmethod
    def get_page_dimensions(pdf_path: str) -> List[Dict[str, int]]:
        """Get dimensions of each page"""
        try:
            import PyPDF2
            
            with open(pdf_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                dimensions = []
                
                for page in pdf_reader.pages:
                    width = int(page.mediabox.width)
                    height = int(page.mediabox.height)
                    dimensions.append({
                        "width": width,
                        "height": height,
                    })
                
                return dimensions
        
        except Exception as e:
            logger.error(f"Error getting page dimensions: {e}")
            return []
    
    @staticmethod
    def is_pdf(file_path: str) -> bool:
        """Check if file is PDF"""
        return file_path.lower().endswith('.pdf')
    
    @staticmethod
    def is_image(file_path: str) -> bool:
        """Check if file is image"""
        image_extensions = {'.png', '.jpg', '.jpeg', '.tiff', '.bmp', '.webp'}
        return Path(file_path).suffix.lower() in image_extensions
