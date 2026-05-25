"""
DOCX export service
"""
import logging
from pathlib import Path
from typing import Dict, Any, Optional, List
from docx import Document
from docx.document import Document as DocxDocument
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
from datetime import datetime
import json
import unicodedata

logger = logging.getLogger(__name__)


class DocxExportService:
    """Generate editable DOCX documents from OCR results"""

    @staticmethod
    def _normalize_text(value: Any) -> str:
        text = str(value or "")
        return unicodedata.normalize("NFC", text)

    @staticmethod
    def _contains_devanagari(text: str) -> bool:
        for ch in text:
            code = ord(ch)
            if 0x0900 <= code <= 0x097F:
                return True
        return False

    @staticmethod
    def _add_text_with_script_font(doc: DocxDocument, text: str) -> None:
        para = doc.add_paragraph()
        run = para.add_run(text)
        if DocxExportService._contains_devanagari(text):
            run.font.name = "Nirmala UI"
    
    @staticmethod
    def create_docx_from_extraction(
        extracted_data: Dict[str, Any],
        job_id: str,
        include_metadata: bool = True,
        include_confidence: bool = True,
        output_path: Optional[str] = None,
        text_mode: str = "output",
    ) -> str:
        """
        Create DOCX document from OCR extraction
        
        Args:
            extracted_data: OCR extraction results
            job_id: Job ID
            include_metadata: Include OCR metadata
            include_confidence: Include confidence scores
            output_path: Output file path
            
        Returns:
            Path to created DOCX file
        """
        try:
            # Create document
            doc = Document()
            
            # Add title
            title = doc.add_heading('Extracted Document', 0)
            title.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
            
            # Add metadata section
            if include_metadata:
                doc.add_heading('Document Information', level=1)
                
                metadata_table = doc.add_table(rows=6, cols=2)
                metadata_table.style = 'Light Grid Accent 1'
                
                cells = metadata_table.rows[0].cells
                cells[0].text = 'Job ID'
                cells[1].text = job_id
                
                cells = metadata_table.rows[1].cells
                cells[0].text = 'Engine'
                cells[1].text = extracted_data.get('engine', 'Unknown')
                
                cells = metadata_table.rows[2].cells
                cells[0].text = 'Total Pages'
                cells[1].text = str(extracted_data.get('total_pages', 0))
                
                cells = metadata_table.rows[3].cells
                cells[0].text = 'Processing Time'
                cells[1].text = f"{extracted_data.get('extraction_time', 0):.2f}s"
                
                cells = metadata_table.rows[4].cells
                cells[0].text = 'Overall Confidence'
                confidence = float(extracted_data.get('confidence_score', 0) or 0)
                confidence_percent = confidence * 100.0 if confidence <= 1.0 else confidence
                cells[1].text = f"{confidence_percent:.1f}%"
                
                cells = metadata_table.rows[5].cells
                cells[0].text = 'Generated'
                cells[1].text = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                
                doc.add_paragraph()
            
            # Add extracted content
            doc.add_heading('Extracted Text', level=1)
            
            # Add full text
            use_translated = text_mode == "output"
            full_text = DocxExportService._normalize_text(
                extracted_data.get('output_full_text', extracted_data.get('full_text', ''))
                if use_translated
                else extracted_data.get('full_text', '')
            )
            if not full_text.strip():
                page_texts = [
                    DocxExportService._normalize_text(page.get("text", ""))
                    for page in extracted_data.get("pages", [])
                ]
                full_text = "\n\n".join([t for t in page_texts if t.strip()])
            if full_text.strip():
                DocxExportService._add_text_with_script_font(doc, full_text)
            
            # Add per-page content if available
            if 'pages' in extracted_data and include_confidence:
                doc.add_heading('Page Details', level=2)
                
                for page_data in extracted_data['pages']:
                    page_num = page_data.get('page_number', 0)
                    page_text = DocxExportService._normalize_text(
                        page_data.get('translated_text', page_data.get('text', ''))
                        if use_translated
                        else page_data.get('text', '')
                    )
                    page_confidence = float(page_data.get('confidence', 0) or 0)
                    
                    doc.add_heading(f'Page {page_num}', level=3)
                    
                    if include_confidence:
                        conf_para = doc.add_paragraph()
                        conf_para.add_run(f'Confidence: ').bold = True
                        page_conf_percent = page_confidence * 100.0 if page_confidence <= 1.0 else page_confidence
                        conf_para.add_run(f'{page_conf_percent:.1f}%')
                    
                    if page_text.strip():
                        DocxExportService._add_text_with_script_font(doc, page_text)
            
            # Add confidence heatmap section if available
            if include_confidence and 'confidence_scores' in extracted_data:
                doc.add_heading('Confidence Scores', level=2)
                
                scores = extracted_data['confidence_scores']
                avg_conf = sum(float(s or 0) for s in scores) / len(scores) if scores else 0
                avg_conf_percent = avg_conf * 100.0 if avg_conf <= 1.0 else avg_conf
                
                p = doc.add_paragraph()
                p.add_run('Average Confidence: ').bold = True
                p.add_run(f'{avg_conf_percent:.1f}%')
                
                if len(scores) <= 10:
                    for i, score in enumerate(scores, 1):
                        score_val = float(score or 0)
                        score_percent = score_val * 100.0 if score_val <= 1.0 else score_val
                        p = doc.add_paragraph(
                            f'Page {i}: {score_percent:.1f}%',
                            style='List Bullet'
                        )
            
            # Save document
            if output_path is None:
                from app.config import settings
                export_dir = settings.UPLOAD_DIR / job_id / "exports"
                export_dir.mkdir(parents=True, exist_ok=True)
                output_path = str(export_dir / "extracted_document.docx")
            
            doc.save(output_path)
            logger.info(f"DOCX saved: {output_path}")
            
            return output_path
        
        except Exception as e:
            logger.error(f"Error creating DOCX: {e}")
            raise
    
    @staticmethod
    def create_docx_with_tables(
        extracted_data: Dict[str, Any],
        job_id: str,
        output_path: Optional[str] = None
    ) -> str:
        """Create DOCX with table preservation"""
        try:
            doc = Document()
            
            # Title
            title = doc.add_heading('OCR Extraction with Tables', 0)
            title.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
            
            # Process pages
            for page_data in extracted_data.get('pages', []):
                page_num = page_data.get('page_number', 0)
                doc.add_heading(f'Page {page_num}', level=1)
                
                # Add tables if detected
                if 'tables' in page_data:
                    for table_data in page_data['tables']:
                        rows = len(table_data)
                        cols = len(table_data[0]) if rows > 0 else 1
                        
                        table = doc.add_table(rows=rows, cols=cols)
                        table.style = 'Light Grid Accent 1'
                        
                        for i, row_data in enumerate(table_data):
                            for j, cell_data in enumerate(row_data):
                                table.rows[i].cells[j].text = str(cell_data)
                
                # Add text content
                text_content = page_data.get('text', '')
                if text_content:
                    doc.add_paragraph(text_content)
            
            # Save
            if output_path is None:
                from app.config import settings
                export_dir = settings.UPLOAD_DIR / job_id / "exports"
                export_dir.mkdir(parents=True, exist_ok=True)
                output_path = str(export_dir / "extracted_with_tables.docx")
            
            doc.save(output_path)
            logger.info(f"DOCX with tables saved: {output_path}")
            
            return output_path
        
        except Exception as e:
            logger.error(f"Error creating DOCX with tables: {e}")
            raise
