import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || '/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// File upload
export const uploadFile = async (file: File) => {
  const formData = new FormData();
  formData.append('file', file);
  
  const response = await api.post('/upload', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
  return response.data;
};

export const getUploadedFileUrl = (jobId: string) => `${API_BASE_URL}/files/${jobId}`;

// Get PDF metadata
export const getPDFMetadata = async (jobId: string) => {
  const response = await api.get(`/pdf/metadata/${jobId}`);
  return response.data;
};

// Extract text
export const extractText = async (
  jobId: string,
  engine: string,
  language: string = 'en',
  preprocess: boolean = true,
  exportFormat: string = 'json'
) => {
  const response = await api.post('/ocr/extract', null, {
    params: {
      job_id: jobId,
      engine,
      language,
      preprocess,
      export_format: exportFormat,
    },
  });
  return response.data;
};

export const startExtraction = async (
  documentId: string,
  engine: string,
  language: string = 'en',
  preprocess: boolean = true,
  exportFormat: string = 'json',
  outputLanguage?: string
) => {
  const response = await api.post('/extract/start', {
    document_id: documentId,
    engine,
    language,
    preprocess,
    export_format: exportFormat,
    output_language: outputLanguage ?? "",
  });
  return response.data;
};

export const getExtractionProgress = async (jobId: string) => {
  const response = await api.get(`/progress/${jobId}`);
  return response.data;
};

export const getExtractionResults = async (jobId: string) => {
  const response = await api.get(`/results/${jobId}`);
  return response.data;
};

// Batch extraction (benchmark)
export const extractBatch = async (
  jobId: string,
  engines: string[],
  language: string = 'en'
) => {
  const response = await api.post('/ocr/extract-batch', null, {
    params: {
      job_id: jobId,
      engines: engines.join(','),
      language,
    },
  });
  return response.data;
};

// Export to DOCX
export const exportToDocx = async (
  jobId: string,
  includeMetadata: boolean = true,
  includeConfidence: boolean = true
) => {
  const response = await api.post('/export/docx', null, {
    params: {
      job_id: jobId,
      include_metadata: includeMetadata,
      include_confidence: includeConfidence,
    },
  });
  return response.data;
};

// Get OCR engines
export const getOCREngines = async () => {
  const response = await api.get('/ocr/engines');
  return response.data;
};

// Health check
export const healthCheck = async () => {
  const response = await api.get('/health');
  return response.data;
};

// System stats
export const getSystemStats = async () => {
  const response = await api.get('/system-stats');
  return response.data;
};

export default api;
