import subprocess
import sys
from pathlib import Path


if __name__ == "__main__":
    backend_dir = Path(__file__).resolve().parent / "backend"
    raise SystemExit(subprocess.run([sys.executable, "install_engines.py"], cwd=str(backend_dir), check=False).returncode)
