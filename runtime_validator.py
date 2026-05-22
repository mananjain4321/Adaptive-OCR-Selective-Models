import subprocess
import sys
from pathlib import Path


if __name__ == "__main__":
    backend_dir = Path(__file__).resolve().parent / "backend"
    raise SystemExit(subprocess.run([sys.executable, "runtime_validator.py"], cwd=str(backend_dir), check=False).returncode)
