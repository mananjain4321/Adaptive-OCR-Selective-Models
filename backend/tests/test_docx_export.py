from pathlib import Path

from app.services.export_service import DocxExportService


def test_docx_export_creates_file(tmp_path: Path):
    payload = {
        "engine": "tesseract",
        "total_pages": 1,
        "full_text": "hello world",
        "confidence_score": 0.9,
        "extraction_time": 1.2,
        "pages": [{"page_number": 1, "text": "hello world", "confidence": 0.9}],
        "confidence_scores": [0.9],
    }
    output = tmp_path / "out.docx"
    result = DocxExportService.create_docx_from_extraction(
        extracted_data=payload,
        job_id="job-test",
        include_metadata=True,
        include_confidence=True,
        output_path=str(output),
    )
    assert result == str(output)
    assert output.exists()
