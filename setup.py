"""
Production setup script.
"""
import logging
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def check_dependencies():
    """Check base system dependencies."""
    logger.info("Checking dependencies...")
    logger.info(f"Python executable: {sys.executable}")
    logger.info(f"Python version: {platform.python_version()}")

    if sys.version_info >= (3, 13):
        logger.warning(
            "Python 3.13+ detected. Some OCR engines may need dedicated Python envs. "
            "Use OCR_ENGINE_PYTHON_EXECUTABLES in .env for per-engine runtimes."
        )

    required_commands = {
        "python": "python --version",
        "node": "node --version",
        "npm": "npm --version",
    }
    optional_commands = {
        "tesseract": "tesseract --version",
        "poppler": "pdfinfo --version",
        "docker": "docker --version",
        "docker-compose": "docker-compose --version",
    }

    for cmd, check in required_commands.items():
        try:
            subprocess.run(check.split(), capture_output=True, check=True)
            logger.info(f"[OK] {cmd} found")
        except (subprocess.CalledProcessError, FileNotFoundError):
            logger.error(f"[MISSING] {cmd} not found")
            sys.exit(1)

    for cmd, check in optional_commands.items():
        try:
            subprocess.run(check.split(), capture_output=True, check=True)
            logger.info(f"[OK] {cmd} found (optional)")
        except (subprocess.CalledProcessError, FileNotFoundError):
            logger.warning(f"[WARN] {cmd} not found (optional)")


def create_directories():
    """Create required directories."""
    logger.info("Creating directories...")
    directories = [
        "backend/storage",
        "backend/logs",
        "backend/temp",
        "backend/storage/uploads",
        "backend/storage/models",
    ]
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        logger.info(f"[OK] Created {directory}")


def _venv_python_path() -> Path:
    if sys.platform == "win32":
        return Path("venv/Scripts/python.exe")
    return Path("venv/bin/python")


def install_backend_dependencies():
    """Install backend dependencies."""
    logger.info("Installing backend dependencies...")
    os.chdir("backend")
    try:
        if not Path("venv").exists():
            logger.info("Creating backend virtual environment...")
            subprocess.run([sys.executable, "-m", "venv", "venv"], check=True)

        python_exe = _venv_python_path()
        subprocess.run([str(python_exe), "-m", "pip", "install", "--upgrade", "pip"], check=True)
        subprocess.run([str(python_exe), "-m", "pip", "install", "-r", "requirements.txt"], check=True)
        logger.info("[OK] Backend dependencies installed")
    finally:
        os.chdir("..")


def install_frontend_dependencies():
    """Install frontend dependencies."""
    logger.info("Installing frontend dependencies...")
    os.chdir("frontend")
    try:
        subprocess.run(["npm", "install"], check=True)
        logger.info("[OK] Frontend dependencies installed")
    finally:
        os.chdir("..")


def download_models():
    """Download OCR models."""
    logger.info("Downloading OCR models...")
    os.chdir("backend")
    try:
        python_exe = _venv_python_path()
        subprocess.run([str(python_exe), "scripts/download_models.py"], check=True)
        logger.info("[OK] Models downloaded")
    finally:
        os.chdir("..")


def setup_environment():
    """Create .env if missing and print runtime tips."""
    logger.info("Setting up .env...")
    if not Path(".env").exists():
        shutil.copy(".env.example", ".env")
        logger.info("[OK] Created .env from .env.example")
    else:
        logger.info("[OK] .env already exists")

    logger.info(
        "Tip: set OCR_ENGINE_PYTHON_EXECUTABLES in .env to route engines to dedicated envs, "
        "example: "
        "{\"paddleocr\":\"D:/envs/paddle/Scripts/python.exe\",\"surya\":\"D:/envs/surya/Scripts/python.exe\"}"
    )


def main():
    logger.info("=" * 60)
    logger.info("OCR Platform Setup")
    logger.info("=" * 60)
    try:
        check_dependencies()
        create_directories()
        setup_environment()
        install_backend_dependencies()
        install_frontend_dependencies()
        download_models()

        logger.info("=" * 60)
        logger.info("[OK] Setup completed successfully")
        logger.info("=" * 60)
        logger.info("Next steps:")
        logger.info("1. Update .env")
        logger.info("2. Start backend: cd backend && python main.py")
        logger.info("3. Start frontend: cd frontend && npm run dev")
        logger.info("4. Open browser: http://localhost:3000")
    except Exception as exc:
        logger.error(f"Setup failed: {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()
