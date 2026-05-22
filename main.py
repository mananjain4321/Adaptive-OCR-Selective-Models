import json
import os
import subprocess
import sys
from pathlib import Path


def run_validator() -> dict:
    backend_dir = Path(__file__).resolve().parent / "backend"
    subprocess.run([sys.executable, "runtime_validator.py"], cwd=str(backend_dir), check=False)
    report_file = backend_dir / "storage" / "models" / "runtime_validation.json"
    if report_file.exists():
        return json.loads(report_file.read_text(encoding="utf-8"))
    return {}


def run_backend() -> int:
    backend_dir = Path(__file__).resolve().parent / "backend"
    env = dict(os.environ)
    return subprocess.run([sys.executable, "main.py"], cwd=str(backend_dir), env=env, check=False).returncode


if __name__ == "__main__":
    statuses = run_validator()
    for engine_name in ["paddleocr", "easyocr", "tesseract", "rapidocr"]:
        info = statuses.get(engine_name, {})
        if info.get("status") == "READY":
            print(f"[OK] {engine_name} inference passed")
        else:
            print(f"[WARN] {engine_name} {info.get('status', 'UNKNOWN')}")
    raise SystemExit(run_backend())
