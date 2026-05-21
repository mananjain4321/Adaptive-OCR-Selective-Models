"""
Architecture Documentation and Deployment Guide
"""

# OCR PLATFORM - ARCHITECTURE GUIDE

## System Architecture

### High-Level Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          CLIENT LAYER (Web Browser)                         │
│  ┌────────────────────────────────────────────────────────────────────────┐ │
│  │ React 18 Application (SPA)                                           │ │
│  │ ├─ File Upload Component                                            │ │
│  │ ├─ PDF Viewer (react-pdf)                                           │ │
│  │ ├─ OCR Engine Selector                                              │ │
│  │ ├─ Progress Monitor (Real-time)                                     │ │
│  │ ├─ Result Display                                                   │ │
│  │ └─ Benchmark Comparison (Recharts)                                  │ │
│  └────────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────┘
                                  │
                    ┌─────────────┴──────────────┐
                    │ HTTPS/WebSocket            │
                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                   API GATEWAY (Nginx/Reverse Proxy)                         │
│  ┌────────────────────────────────────────────────────────────────────────┐ │
│  │ ├─ SSL/TLS Termination                                               │ │
│  │ ├─ Load Balancing                                                    │ │
│  │ ├─ CORS Handling                                                     │ │
│  │ ├─ Rate Limiting                                                     │ │
│  │ ├─ Gzip Compression                                                  │ │
│  │ └─ WebSocket Upgrade                                                 │ │
│  └────────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────┘
                                  │
                    ┌─────────────┴──────────────┐
                    │                            │
                    ▼                            ▼
┌────────────────────────────────┐  ┌────────────────────────────────┐
│     BACKEND API                │  │  REALTIME UPDATES              │
│     (FastAPI Server)           │  │  (WebSocket Server)            │
│                                │  │                                │
│ ├─ Health Checks               │  │ ├─ Job Status Updates          │
│ ├─ File Upload Handler         │  │ ├─ Progress Updates            │
│ ├─ OCR Extraction Endpoints    │  │ ├─ Error Notifications         │
│ ├─ Export Endpoints            │  │ └─ Benchmark Results           │
│ ├─ Benchmarking Endpoints      │  └────────────────────────────────┘
│ └─ System Info Endpoints       │
│                                │
│ ┌────────────────────────────┐ │
│ │  Request Processing Layer  │ │
│ │  ├─ Input Validation       │ │
│ │  ├─ Error Handling         │ │
│ │  ├─ Response Formatting    │ │
│ │  └─ Logging                │ │
│ └────────────────────────────┘ │
└────────────────────────────────┘
         │
         ├──────────────────┬─────────────────┬──────────────────┐
         ▼                  ▼                 ▼                  ▼
    ┌─────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
    │   File Svc  │  │  PDF Svc     │  │  Preprocess  │  │  OCR Engines │
    └─────────────┘  └──────────────┘  │  Service     │  └──────────────┘
                                        └──────────────┘        │
                                                    ┌───────────┼───────────────┐
                                                    ▼           ▼               ▼
                                            ┌──────────────────────────────────────┐
                                            │      12+ OCR Engines                 │
                                            │  ├─ PaddleOCR                        │
                                            │  ├─ Tesseract                        │
                                            │  ├─ EasyOCR                          │
                                            │  ├─ Surya                            │
                                            │  ├─ TrOCR                            │
                                            │  ├─ DocTR                            │
                                            │  ├─ MMOCR                            │
                                            │  ├─ RapidOCR                         │
                                            │  └─ etc...                           │
                                            └──────────────────────────────────────┘
         │
         ├──────────────────┬──────────────────┐
         ▼                  ▼                  ▼
    ┌─────────────┐  ┌──────────────┐  ┌──────────────┐
    │ File Storage│  │  Database    │  │   GPU        │
    │ (Local/S3)  │  │  (Redis)     │  │  (Optional)  │
    └─────────────┘  └──────────────┘  └──────────────┘
```

## Components

### 1. Frontend Components

#### FileUploadZone
- Drag-and-drop file upload
- File validation
- Progress tracking
- Error handling

#### EngineSelector
- Lists available OCR engines
- Shows engine details (speed, accuracy, GPU support)
- Engine selection UI

#### ExtractionProgress
- Real-time progress bar
- Current page indicator
- Confidence score display
- GPU usage monitoring
- Processing time tracking

#### ExtractionResult
- Displays extracted text
- Editable text area
- Metadata display
- Copy-to-clipboard functionality
- Export options

#### BenchmarkComparison
- Multi-engine benchmark results
- Speed comparison charts
- Accuracy visualization
- Pages-per-second metrics
- Summary table

### 2. Backend Services

#### FileUploadService
- File validation (MIME type, size)
- Secure file storage
- Job ID generation
- Temporary file management

#### PDFProcessorService
- PDF page counting
- Metadata extraction
- Page rendering
- Dimension detection
- Page separation

#### ImagePreprocessor
- Image deskewing
- Noise removal
- Contrast enhancement
- Sharpening
- Thresholding
- Border removal

#### OCRExtractionService
- Engine selection and loading
- Page-by-page extraction
- Confidence analysis
- Result aggregation
- Benchmarking

#### DocxExportService
- DOCX document generation
- Layout preservation
- Table reconstruction
- Metadata inclusion
- Confidence annotations

### 3. OCR Engines

All OCR engines implement BaseOCREngine interface:

```python
class BaseOCREngine(ABC):
    @abstractmethod
    def initialize(self) -> bool: pass
    
    @abstractmethod
    def extract(self, image_path: str, language: str = "en") -> OCRResult: pass
    
    @abstractmethod
    def extract_batch(self, image_paths: List[str], language: str = "en") -> List[OCRResult]: pass
    
    @abstractmethod
    def get_supported_languages(self) -> List[str]: pass
    
    @abstractmethod
    def get_confidence(self) -> float: pass
    
    @abstractmethod
    def is_gpu_enabled(self) -> bool: pass
    
    @abstractmethod
    def benchmark(self, test_image_path: str, num_iterations: int = 3) -> Dict[str, Any]: pass
```

## Data Flow

### OCR Extraction Flow

1. **Upload**
   ```
   Client → Upload File → FileUploadService → Storage
                                          ↓
                                    PDF Processing
                                    (metadata, pages)
   ```

2. **Initialization**
   ```
   Client → Select Engine → OCREngineManager → Load Engine Models
                                            ↓
                                      Model Cache Check
   ```

3. **Processing**
   ```
   Backend → Render Pages → Preprocess Images → Extract Text
                                            ↓
                                    Confidence Analysis
                                    ↓
                                    Result Aggregation
   ```

4. **Export**
   ```
   Results → DocxExportService → Generate DOCX → Storage → Download
   ```

## Deployment Scenarios

### 1. Development (Single Machine)

```
Frontend (React Dev Server) → Backend (FastAPI) → Services
Port 3000                    Port 8000
```

Setup:
```bash
cd backend && python main.py
cd frontend && npm run dev
```

### 2. Production (Docker)

```
Client → Nginx (Port 80/443)
         ├─ Frontend (Static)
         └─ API Proxy → Backend (Internal Port 8000)
            ├─ Redis Cache
            ├─ Celery Workers
            └─ OCR Engines
```

Setup:
```bash
docker-compose up -d
```

### 3. Kubernetes

```
Ingress → Frontend Service
       ├─ Backend Service (Replicas)
       ├─ Redis StatefulSet
       ├─ Celery StatefulSet
       └─ GPU Node Pool
```

### 4. Distributed (Enterprise)

```
Load Balancer
├─ Frontend Nodes (CDN)
├─ API Nodes (Multiple instances)
├─ OCR Worker Nodes (GPU-enabled)
├─ Cache Layer (Redis Cluster)
├─ Database Layer (PostgreSQL)
└─ Storage Layer (S3/MinIO)
```

## Performance Optimization

### Frontend Optimization
- Code splitting
- Lazy loading components
- Image optimization
- Caching strategies
- Gzip compression

### Backend Optimization
- Connection pooling
- Query optimization
- Caching layers
- Async processing
- Batch operations

### OCR Optimization
- Model quantization
- Batch processing
- GPU acceleration
- Memory management
- Preprocessing optimization

## Security Measures

1. **Input Validation**
   - File type verification
   - Size limits
   - Malware scanning

2. **Access Control**
   - CORS configuration
   - API key management
   - Rate limiting

3. **Data Protection**
   - HTTPS/TLS
   - Encrypted storage
   - Temporary file cleanup

4. **Error Handling**
   - Secure error messages
   - Logging without sensitive data
   - Exception handling

## Monitoring & Observability

### Metrics
- Request latency
- Error rates
- GPU utilization
- Memory usage
- Extraction accuracy

### Logging
- Structured logging (JSON)
- Log aggregation
- Error tracking
- Performance profiling

### Alerting
- High error rates
- Resource exhaustion
- Service health
- Performance degradation

## Scalability

### Horizontal Scaling
- Multiple API server instances
- Load balancing
- Worker pool scaling
- Database read replicas

### Vertical Scaling
- Increased GPU memory
- More CPU cores
- Larger cache sizes
- Faster storage

### Auto-scaling
- Based on queue depth
- Based on CPU/Memory
- Based on response time
- Based on GPU utilization

