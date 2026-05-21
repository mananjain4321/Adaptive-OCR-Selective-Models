"""
QUICK START GUIDE
"""

# === Windows Users ===

# 1. Install Python 3.11
#    Download from: https://www.python.org/downloads/
#    ✓ Check "Add Python to PATH"

# 2. Install Node.js 18
#    Download from: https://nodejs.org/

# 3. Install Tesseract OCR
#    Download installer: https://github.com/UB-Mannheim/tesseract/wiki
#    Run installer (default path: C:\Program Files\Tesseract-OCR)

# 4. Run setup
#    python setup.py

# 5. Update .env file
#    Edit .env and set your configuration

# 6. Start backend (Terminal 1)
#    cd backend
#    venv\Scripts\activate
#    python main.py

# 7. Start frontend (Terminal 2)
#    cd frontend
#    npm run dev

# 8. Open browser
#    http://localhost:3000


# === Linux/macOS Users ===

# 1. Install dependencies (Linux)
#    sudo apt-get update
#    sudo apt-get install python3.11 python3.11-venv nodejs npm tesseract-ocr poppler-utils

# 2. Run setup
#    python3 setup.py

# 3. Update .env file
#    Edit .env and set your configuration

# 4. Start backend (Terminal 1)
#    cd backend
#    source venv/bin/activate
#    python main.py

# 5. Start frontend (Terminal 2)
#    cd frontend
#    npm run dev

# 6. Open browser
#    http://localhost:3000


# === Docker Users ===

# 1. Install Docker & Docker Compose
#    https://docs.docker.com/get-docker/

# 2. Build and run
#    docker-compose up --build

# 3. Open browser
#    http://localhost


# === GPU Support (NVIDIA) ===

# 1. Install NVIDIA Docker
#    https://github.com/NVIDIA/nvidia-docker

# 2. Update docker-compose.yml
#    Uncomment GPU runtime settings

# 3. Run with GPU
#    docker-compose up --build


# === Troubleshooting ===

# Port 8000 already in use?
#   lsof -i :8000 && kill -9 <PID>

# GPU not detected?
#   nvidia-smi
#   python -c "import torch; print(torch.cuda.is_available())"

# Tesseract not found?
#   Windows: Add to PATH or set in .env: PYTESSERACT_PATH=C:\\Program Files\\Tesseract-OCR\\tesseract.exe
#   Linux: sudo apt-get install tesseract-ocr
#   macOS: brew install tesseract

# Out of memory?
#   Reduce MAX_BATCH_SIZE in .env
#   Use CPU instead of GPU

# Models not downloading?
#   Check internet connection
#   Run manually: python backend/scripts/download_models.py
#   Check model directories: backend/storage/models/

