import hashlib
import json
from pathlib import Path
from typing import Dict

from scripts.download_models import download_ocr_models


MODEL_FOLDERS = {
    "paddleocr": "paddle",
    "trocr": "trocr",
    "nougat": "nougat",
    "mmocr": "mmocr",
    "doctr": "doctr",
    "easyocr": "easyocr",
    "surya": "surya",
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def ensure_model_folders(base: Path) -> Dict[str, str]:
    created = {}
    for engine, folder in MODEL_FOLDERS.items():
        target = base / folder
        target.mkdir(parents=True, exist_ok=True)
        created[engine] = str(target)
    return created


def download_and_validate_models() -> dict:
    root = Path(__file__).resolve().parent / "storage" / "models"
    ensure_model_folders(root)
    status = download_ocr_models()

    checksum_manifest = {}
    for path in root.rglob("*"):
        if path.is_file() and path.suffix in {".bin", ".onnx", ".pt", ".json", ".yaml", ".model"}:
            checksum_manifest[str(path.relative_to(root))] = sha256_file(path)

    checksum_file = root / "checksums.json"
    checksum_file.write_text(json.dumps(checksum_manifest, indent=2), encoding="utf-8")
    return {"downloads": status, "checksums": str(checksum_file)}


if __name__ == "__main__":
    result = download_and_validate_models()
    print(json.dumps(result, indent=2))
