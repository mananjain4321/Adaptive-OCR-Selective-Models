"""
Render service wrapper (architecture-aligned alias around PDF rendering).
"""
from typing import List

from .pdf_service import PDFProcessorService


class PageRenderService:
    def __init__(self):
        self.pdf_service = PDFProcessorService()

    def render_pages(self, pdf_path: str, output_dir: str, dpi: int = 150) -> List[str]:
        return self.pdf_service.render_pdf_pages(pdf_path, output_dir, dpi=dpi)
