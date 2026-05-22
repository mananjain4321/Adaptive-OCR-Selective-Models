import os
import subprocess
import sys
from pathlib import Path


def run_backend_script(script_name: str) -> int:
    backend_dir = Path(__file__).resolve().parent / "backend"
    python_exe = sys.executable
    cmd = [python_exe, script_name]
    proc = subprocess.run(cmd, cwd=str(backend_dir), check=False)
    return proc.returncode


if __name__ == "__main__":
    os.environ.setdefault("PYTHONUNBUFFERED", "1")
    rc = run_backend_script("bootstrap_runtimes.py")
    if rc != 0:
        raise SystemExit(rc)
    rc = run_backend_script("model_downloader.py")
    raise SystemExit(rc)
