"""
End-to-end smoke test for local OCR pipeline.

Flow:
1) upload document
2) start async extraction
3) poll progress
4) fetch results
5) export DOCX + download
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from main import app


def run(engine: str = "tesseract", language: str = "en", timeout_seconds: int = 240) -> int:
    sample_pdf = Path("test_upload.pdf")
    if not sample_pdf.exists():
        print(f"[ERROR] Sample file not found: {sample_pdf.resolve()}")
        return 1

    with TestClient(app) as client:
        with sample_pdf.open("rb") as f:
            upload_resp = client.post(
                "/api/upload",
                files={"file": (sample_pdf.name, f, "application/pdf")},
            )
        if upload_resp.status_code != 200:
            print(f"[ERROR] Upload failed: {upload_resp.status_code} {upload_resp.text}")
            return 1

        upload_data = upload_resp.json()
        job_id = upload_data.get("job_id")
        if not job_id:
            print(f"[ERROR] Upload response missing job_id: {upload_data}")
            return 1

        print(f"[OK] Uploaded job_id={job_id} pages={upload_data.get('total_pages')}")

        start_resp = client.post(
            "/api/extract/start",
            json={
                "document_id": job_id,
                "engine": engine,
                "language": language,
                "preprocess": True,
                "export_format": "docx",
            },
        )
        if start_resp.status_code != 200:
            print(f"[ERROR] Start extraction failed: {start_resp.status_code} {start_resp.text}")
            return 1

        print(f"[OK] Extraction accepted with engine={engine}, language={language}")

        deadline = time.time() + timeout_seconds
        last_status = "processing"
        while time.time() < deadline:
            progress_resp = client.get(f"/api/progress/{job_id}")
            if progress_resp.status_code != 200:
                print(f"[ERROR] Progress read failed: {progress_resp.status_code} {progress_resp.text}")
                return 1
            job = progress_resp.json().get("job", {})
            status = job.get("status")
            progress = job.get("progress_percent")
            current_page = job.get("current_page")
            total_pages = job.get("total_pages")

            if status != last_status or progress in {0, 50, 100}:
                print(
                    f"[INFO] status={status} progress={progress}% page={current_page}/{total_pages}"
                )
                last_status = status

            if status == "completed":
                break
            if status == "failed":
                print(f"[ERROR] Extraction failed: {job.get('error_message')}")
                return 1

            time.sleep(1.0)
        else:
            print("[ERROR] Timed out waiting for extraction completion")
            return 1

        results_resp = client.get(f"/api/results/{job_id}")
        if results_resp.status_code != 200:
            print(f"[ERROR] Results fetch failed: {results_resp.status_code} {results_resp.text}")
            return 1
        results = results_resp.json().get("results", {})
        text_len = len(results.get("full_text", ""))
        avg_conf = float(results.get("confidence_score", 0.0))
        print(f"[OK] Results fetched text_length={text_len} confidence={avg_conf:.4f}")

        export_resp = client.post("/api/export/docx", params={"job_id": job_id})
        if export_resp.status_code != 200:
            print(f"[ERROR] Export failed: {export_resp.status_code} {export_resp.text}")
            return 1
        export_data = export_resp.json()
        download_url = export_data.get("download_url")
        if not download_url:
            print(f"[ERROR] Export response missing download_url: {export_data}")
            return 1
        print(f"[OK] DOCX export ready: {download_url}")

        download_resp = client.get(download_url)
        if download_resp.status_code != 200:
            print(
                f"[ERROR] DOCX download failed: {download_resp.status_code} {download_resp.text[:200]}"
            )
            return 1
        print(f"[OK] DOCX downloaded bytes={len(download_resp.content)}")

        summary = {
            "job_id": job_id,
            "engine": engine,
            "language": language,
            "text_length": text_len,
            "confidence": avg_conf,
            "docx_bytes": len(download_resp.content),
        }
        print("[SUMMARY]")
        print(json.dumps(summary, indent=2))
        return 0


if __name__ == "__main__":
    chosen_engine = sys.argv[1] if len(sys.argv) > 1 else "tesseract"
    chosen_language = sys.argv[2] if len(sys.argv) > 2 else "en"
    raise SystemExit(run(chosen_engine, chosen_language))
