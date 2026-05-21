# OCR Document Intelligence Platform

<div align="center">

![Python](https://img.shields.io/badge/Python-3.11-blue?style=for-the-badge)
![React](https://img.shields.io/badge/React-18.2-blue?style=for-the-badge)
![FastAPI](https://img.shields.io/badge/FastAPI-0.104-green?style=for-the-badge)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

**Enterprise-grade multi-engine OCR platform with real-time processing, GPU acceleration, and production-ready architecture**

[Features](#features) • [Installation](#installation) • [Usage](#usage) • [Architecture](#architecture) • [API Reference](#api-reference)

</div>

## 🚀 Features

### Core Capabilities
- ✅ **12+ OCR Engines**: PaddleOCR, Tesseract, EasyOCR, Surya, TrOCR, DocTR, MMOCR, RapidOCR, Nougat, KerasOCR, Microsoft OCR, Google Vision
- ⚡ **GPU Acceleration**: CUDA support with automatic GPU detection and optimization
- 🎯 **Multi-language Support**: English, Hindi, Arabic, Urdu, Chinese, Japanese, Korean, Russian, German, French, Spanish
- 📊 **Real-time Progress**: Live extraction metrics with confidence scores and processing time
- 📄 **Document Export**: Editable DOCX files with preserved layout and formatting
- 🔄 **Benchmarking**: Compare OCR engines for speed, accuracy, and reliability
- 🧠 **Smart Preprocessing**: Automatic image deskewing, denoising, contrast enhancement
- 🔐 **Enterprise Security**: File validation, secure upload handling, path traversal prevention
- 📈 **Monitoring**: Prometheus metrics, structured logging, performance tracking

### Technical Highlights
- Production-grade FastAPI backend with async/await support
- Modern React 18 frontend with Framer Motion animations
- Celery/Redis for async job processing
- Docker support with GPU runtime
- WebSocket real-time updates
- Comprehensive error handling and logging
- Modular, scalable architecture

## 📋 System Requirements

### Minimum
- **CPU**: 4 cores
- **RAM**: 8GB
- **Storage**: 50GB
- **OS**: Windows 10+, macOS 10.15+, Linux (Ubuntu 20.04+)
- **Python**: 3.9+
- **Node.js**: 16+

### Recommended
- **CPU**: 8+ cores
- **RAM**: 16GB+
- **GPU**: NVIDIA GPU with CUDA 12.1+
- **Storage**: 100GB+ SSD

## 🔧 Installation

### 1. Windows Setup

#### Prerequisites
```bash
# Install Python 3.11
# Download from: https://www.python.org/downloads/

# Install Node.js 18
# Download from: https://nodejs.org/

# Install Git
# Download from: https://git-scm.com/

# Install Tesseract OCR
# Download installer from: https://github.com/UB-Mannheim/tesseract/wiki
# Default location: C:\Program Files\Tesseract-OCR
```

#### Backend Setup
```bash
# Clone repository
git clone https://github.com/your-repo/ocr-platform.git
cd ocr-platform

# Create Python virtual environment
python -m venv venv
venv\Scripts\activate

# Install dependencies
cd backend
pip install -r requirements.txt

# Set environment variables
copy .env.example .env
# Edit .env with your configuration

# Download OCR models
python scripts/download_models.py

# Run backend
python main.py
# Backend will start at http://localhost:8000
```

#### Frontend Setup
```bash
# In new terminal
cd frontend
npm install
npm run dev
# Frontend will start at http://localhost:3000
```

#### Access Application
- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

### 2. Linux Setup (Ubuntu 20.04+)

```bash
# Install system dependencies
sudo apt-get update
sudo apt-get install -y \
    python3.11 \
    python3.11-venv \
    python3.11-dev \
    nodejs \
    npm \
    tesseract-ocr \
    tesseract-ocr-eng \
    libsm6 \
    libxext6 \
    poppler-utils \
    build-essential

# Clone and setup
git clone https://github.com/your-repo/ocr-platform.git
cd ocr-platform

# Backend
cd backend
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python scripts/download_models.py
python main.py

# Frontend (new terminal)
cd frontend
npm install
npm run dev
```

### 3. macOS Setup

```bash
# Install Homebrew (if not installed)
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Install dependencies
brew install python@3.11 node tesseract poppler

# Clone and setup
git clone https://github.com/your-repo/ocr-platform.git
cd ocr-platform

# Backend
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python scripts/download_models.py
python main.py

# Frontend
cd frontend
npm install
npm run dev
```

### 4. Docker Setup (Recommended)

```bash
# Install Docker & Docker Compose
# https://docs.docker.com/get-docker/

# Clone repository
git clone https://github.com/your-repo/ocr-platform.git
cd ocr-platform

# Build and run with Docker Compose
docker-compose up --build

# For GPU support, install NVIDIA Docker
# https://github.com/NVIDIA/nvidia-docker

# Run with GPU
docker-compose -f docker-compose.yml up --build
```

## 🎯 Usage

### Web Interface

1. **Upload Document**
   - Drag and drop PDF/image file
   - Or click to browse and select file
   - System detects total pages and dimensions

2. **Select OCR Engine**
   - Choose from available engines
   - View engine specs (speed, accuracy, GPU support)
   - Engines auto-download required models

3. **Start Extraction**
   - Monitor real-time progress
   - View current page, confidence scores
   - Track GPU usage and processing time

4. **View Results**
   - Editable text panel
   - View extracted text with confidence highlights
   - Side-by-side PDF comparison

5. **Export**
   - Download editable DOCX file
   - File opens perfectly in Microsoft Word
   - Preserves layout and formatting

### API Usage

#### Upload File
```bash
curl -X POST http://localhost:8000/api/upload \
  -F "file=@document.pdf"

# Response:
{
  "status": "success",
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "file_name": "document.pdf",
  "total_pages": 5,
  "file_size": 1048576
}
```

#### Extract Text
```bash
curl -X POST "http://localhost:8000/api/ocr/extract?job_id=550e8400-e29b-41d4-a716-446655440000&engine=paddleocr&language=en"

# Response:
{
  "status": "success",
  "results": {
    "engine": "paddleocr",
    "total_pages": 5,
    "confidence_score": 0.92,
    "extraction_time": 25.3,
    "full_text": "...",
    "pages": [...]
  }
}
```

#### Export to DOCX
```bash
curl -X POST "http://localhost:8000/api/export/docx?job_id=550e8400-e29b-41d4-a716-446655440000"

# Response:
{
  "status": "success",
  "download_url": "/api/download/550e8400-e29b-41d4-a716-446655440000/extracted.docx",
  "file_size": 2097152
}
```

#### Get OCR Engines
```bash
curl http://localhost:8000/api/ocr/engines

# Response:
{
  "status": "success",
  "engines": [
    {
      "name": "paddleocr",
      "display_name": "PaddleOCR",
      "initialized": true,
      "gpu_supported": true,
      "supported_languages": ["en", "zh", "ja", "ko", ...]
    },
    ...
  ]
}
```

#### Health Check
```bash
curl http://localhost:8000/health

# Response:
{
  "status": "healthy",
  "version": "1.0.0",
  "gpu_available": true,
  "models_status": {...}
}
```

## 🏗️ Architecture

### System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     Frontend (React 18)                         │
│  - Landing Page  - Dashboard  - PDF Viewer  - Benchmark UI      │
│  - File Upload   - Engine Selector  - Live Progress             │
└────────────┬────────────────────────────────────────────────────┘
             │ (HTTP/WebSocket)
             ▼
┌─────────────────────────────────────────────────────────────────┐
│                 API Gateway (Nginx/Reverse Proxy)               │
└────────────┬────────────────────────────────────────────────────┘
             │
    ┌────────┴────────┐
    ▼                 ▼
┌──────────────┐  ┌──────────────────────┐
│ Backend API  │  │  Real-time Updates   │
│  (FastAPI)   │  │   (WebSocket)        │
└──────────────┘  └──────────────────────┘
    │
    ├─── File Upload Service ───────┐
    ├─── PDF Processor ──────────────┤
    ├─── Image Preprocessor ─────────┤
    ├─── OCR Engine Manager ────────→ 12+ OCR Engines
    ├─── DOCX Export Service ───────┤
    ├─── Benchmark System ──────────┤
    └─── GPU Manager ───────────────┘
        │
        ▼
    ┌─────────────────┐
    │  GPU (CUDA)     │
    │  (Optional)     │
    └─────────────────┘
```

### Directory Structure

```
project-root/
├── backend/
│   ├── app/
│   │   ├── api/                 # API endpoints
│   │   │   ├── health.py       # Health checks
│   │   │   ├── upload.py       # File upload endpoints
│   │   │   └── extraction.py   # OCR extraction endpoints
│   │   ├── engines/             # OCR engine implementations
│   │   │   ├── base.py         # Base engine interface
│   │   │   ├── paddleocr_engine.py
│   │   │   ├── tesseract_engine.py
│   │   │   ├── easyocr_engine.py
│   │   │   ├── surya_engine.py
│   │   │   ├── trocr_engine.py
│   │   │   ├── doctr_engine.py
│   │   │   └── stub_engines.py
│   │   ├── services/            # Business logic
│   │   │   ├── file_service.py
│   │   │   ├── pdf_service.py
│   │   │   ├── preprocess_service.py
│   │   │   ├── export_service.py
│   │   │   └── ocr_service.py
│   │   ├── schemas/             # Data models
│   │   ├── config/              # Configuration
│   │   ├── utils/               # Utilities
│   │   │   ├── logger.py
│   │   │   ├── gpu.py
│   │   │   └── __init__.py
│   │   └── core/                # Core setup
│   ├── scripts/
│   │   └── download_models.py  # Model downloader
│   ├── storage/                 # File storage
│   ├── logs/                    # Application logs
│   ├── main.py                  # Application entry point
│   └── requirements.txt         # Dependencies
├── frontend/
│   ├── src/
│   │   ├── components/          # React components
│   │   ├── pages/               # Pages (Landing, Dashboard)
│   │   ├── services/            # API services
│   │   ├── store/               # Zustand store
│   │   ├── animations/          # Framer Motion animations
│   │   ├── viewer/              # PDF viewer
│   │   ├── benchmark/           # Benchmark UI
│   │   ├── App.tsx
│   │   ├── main.tsx
│   │   └── index.css
│   ├── package.json
│   ├── vite.config.ts
│   ├── tsconfig.json
│   └── tailwind.config.js
├── docker/
│   ├── Dockerfile.backend
│   └── Dockerfile.frontend
├── nginx/
│   └── nginx.conf
├── docker-compose.yml
└── README.md
```

### Data Flow

1. **File Upload**
   - Browser → Upload endpoint
   - File validation & storage
   - PDF metadata extraction
   - Page counting & rendering

2. **OCR Processing**
   - Engine selection → Initialize engine
   - Image preprocessing
   - OCR extraction
   - Confidence analysis
   - Text post-processing

3. **Result Generation**
   - Text aggregation
   - Layout preservation
   - DOCX generation
   - Result caching

4. **Export & Download**
   - DOCX document creation
   - File storage
   - Download link generation

## 📚 API Reference

### Endpoints

#### POST /api/upload
Upload PDF or image file.

**Parameters:**
- `file`: PDF or image file (multipart/form-data)

**Response:**
```json
{
  "status": "success",
  "job_id": "uuid",
  "file_name": "document.pdf",
  "file_size": 1048576,
  "total_pages": 5,
  "page_dimensions": [{"width": 612, "height": 792}, ...],
  "metadata": {...}
}
```

#### POST /api/ocr/extract
Extract text from uploaded file.

**Query Parameters:**
- `job_id`: Job ID from upload
- `engine`: OCR engine (paddleocr, tesseract, easyocr, etc.)
- `language`: Language code (en, hi, ar, etc.)
- `preprocess`: Apply preprocessing (true/false)
- `export_format`: Export format (json, docx, txt)

**Response:**
```json
{
  "status": "success",
  "results": {
    "engine": "paddleocr",
    "total_pages": 5,
    "full_text": "...",
    "confidence_score": 0.92,
    "extraction_time": 25.3,
    "pages": [...]
  }
}
```

#### POST /api/ocr/extract-batch
Benchmark multiple OCR engines.

**Query Parameters:**
- `job_id`: Job ID
- `engines`: Comma-separated engine names
- `language`: Language code

**Response:**
```json
{
  "status": "success",
  "benchmark_results": {
    "engines": {
      "paddleocr": {"success": true, ...},
      "tesseract": {"success": true, ...}
    }
  }
}
```

#### POST /api/export/docx
Export extraction results to DOCX.

**Query Parameters:**
- `job_id`: Job ID
- `include_metadata`: Include OCR metadata
- `include_confidence`: Include confidence scores

**Response:**
```json
{
  "status": "success",
  "download_url": "/api/download/...",
  "file_size": 2097152
}
```

#### GET /api/ocr/engines
Get available OCR engines.

**Response:**
```json
{
  "status": "success",
  "engines": [
    {
      "name": "paddleocr",
      "display_name": "PaddleOCR",
      "initialized": true,
      "gpu_supported": true,
      "supported_languages": [...]
    }
  ]
}
```

#### GET /health
Health check.

**Response:**
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "gpu_available": true,
  "models_status": {...}
}
```

## 🔍 Troubleshooting

### Common Issues

#### Port Already in Use
```bash
# Backend (port 8000)
lsof -i :8000
kill -9 <PID>

# Frontend (port 3000)
lsof -i :3000
kill -9 <PID>
```

#### GPU Not Detected
```bash
# Check CUDA installation
nvidia-smi

# Verify PyTorch GPU support
python -c "import torch; print(torch.cuda.is_available())"
```

#### PDF Rendering Issues
```bash
# Ensure poppler is installed
# Windows: choco install poppler
# Linux: sudo apt-get install poppler-utils
# macOS: brew install poppler
```

#### Tesseract Not Found
```bash
# Windows: Set environment variable
# Add Tesseract path to system PATH

# Linux
sudo apt-get install tesseract-ocr

# macOS
brew install tesseract
```

#### Out of Memory
```bash
# Reduce batch size in settings
# or use CPU instead of GPU
# Adjust MAX_BATCH_SIZE in config/settings.py
```

## 📊 Performance Tuning

### GPU Optimization
```python
# In backend/app/config/settings.py

USE_GPU = True
GPU_MEMORY_FRACTION = 0.8  # Use 80% of GPU memory
MAX_BATCH_SIZE = 32        # Adjust based on GPU memory
```

### CPU Optimization
```python
THREAD_POOL_SIZE = 8
PROCESS_POOL_SIZE = 4
```

### Database Optimization (optional)
```python
# Use Redis for caching
REDIS_URL = "redis://localhost:6379"
```

## 🔐 Security

### File Upload Security
- MIME type validation
- File size limits (500MB default)
- Path traversal prevention
- Antivirus scanning (optional)
- Automatic cleanup of temp files

### API Security
- CORS configuration
- Rate limiting (optional)
- Input validation
- Error handling
- Structured logging

## 📝 Configuration

### Environment Variables (.env)
```bash
# Debug mode
DEBUG=False

# Database
DATABASE_URL=postgresql://user:password@localhost/ocr_db

# Redis
REDIS_URL=redis://localhost:6379

# GPU
USE_GPU=True
CUDA_VISIBLE_DEVICES=0

# File upload
MAX_UPLOAD_SIZE=524288000  # 500MB
UPLOAD_DIR=./storage/uploads

# Logging
LOG_LEVEL=INFO
STRUCTURED_LOGGING=True

# Frontend API URL (Vite)
VITE_API_URL=/api

# Optional: route specific OCR engines to dedicated Python runtimes
OCR_ENGINE_PYTHON_EXECUTABLES={"paddleocr":"D:/envs/paddle/Scripts/python.exe","surya":"D:/envs/surya/Scripts/python.exe"}
```

## 🚀 Deployment

### Production Checklist
- [ ] Set DEBUG=False
- [ ] Configure database
- [ ] Set up Redis cache
- [ ] Configure Celery workers
- [ ] Set up monitoring (Prometheus)
- [ ] Configure logging aggregation
- [ ] Set up SSL/TLS
- [ ] Configure CORS properly
- [ ] Set up rate limiting
- [ ] Configure backups
- [ ] Test disaster recovery
- [ ] Load testing

### Docker Deployment
```bash
# Build images
docker-compose build

# Start services
docker-compose up -d

# Check logs
docker-compose logs -f

# Scale workers
docker-compose up -d --scale celery=3

# Stop services
docker-compose down
```

### Kubernetes Deployment
```bash
# Create namespace
kubectl create namespace ocr-platform

# Deploy backend
kubectl apply -f k8s/backend-deployment.yaml -n ocr-platform

# Deploy frontend
kubectl apply -f k8s/frontend-deployment.yaml -n ocr-platform

# Deploy services
kubectl apply -f k8s/services.yaml -n ocr-platform
```

## 📈 Monitoring

### Prometheus Metrics
- `ocr_extraction_time_seconds`
- `ocr_confidence_score`
- `gpu_memory_usage_bytes`
- `gpu_utilization_percent`
- `api_request_duration_seconds`
- `api_request_count`

### Logs
- Application logs: `./logs/app.log`
- OCR logs: `./logs/ocr.log`
- Structured logging enabled by default

## 🤝 Contributing

Contributions are welcome! Please feel free to submit pull requests.

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- PaddleOCR
- Tesseract OCR
- EasyOCR
- FastAPI
- React
- Framer Motion
- All other open-source contributors

## 📞 Support

For support, please:
- Open an issue on GitHub
- Check the troubleshooting section
- Review API documentation
- Check logs for errors

## 🔗 Links

- [GitHub Repository](https://github.com/your-repo/ocr-platform)
- [API Documentation](http://localhost:8000/docs)
- [Live Demo](https://ocr-platform.example.com)
- [Documentation](https://docs.example.com)

---

**Version**: 1.0.0  
**Last Updated**: May 20, 2024  
**Maintainer**: Your Name

