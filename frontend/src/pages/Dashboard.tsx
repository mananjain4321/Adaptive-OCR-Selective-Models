import React from 'react';
import { motion } from 'framer-motion';
import axios from 'axios';
import { FileUploadZone } from '../components/FileUploadZone';
import { EngineSelector } from '../components/EngineSelector';
import { ExtractionProgress } from '../components/ExtractionProgress';
import { ExtractionResult } from '../components/ExtractionResult';
import { PDFViewer } from '../viewer/PDFViewer';
import { useAppStore } from '../store/appStore';
import {
  startExtraction,
  getExtractionProgress,
  getExtractionResults,
  exportToDocx,
} from '../services/api';
import toast from 'react-hot-toast';

const POLL_INTERVAL_MS = 1500;

export const Dashboard: React.FC = () => {
  const currentJob = useAppStore((state) => state.currentJob);
  const updateJob = useAppStore((state) => state.updateJob);
  const selectedEngine = useAppStore((state) => state.selectedEngine);
  const selectedLanguage = useAppStore((state) => state.selectedLanguage);
  const setSelectedLanguage = useAppStore((state) => state.setSelectedLanguage);
  const setIsLoading = useAppStore((state) => state.setIsLoading);
  const pollRef = React.useRef<number | null>(null);

  React.useEffect(() => {
    if (currentJob?.language) {
      setSelectedLanguage(currentJob.language);
    }
  }, [currentJob?.id, currentJob?.language, setSelectedLanguage]);

  React.useEffect(() => {
    return () => {
      if (pollRef.current !== null) {
        window.clearInterval(pollRef.current);
      }
    };
  }, []);

  const stopPolling = () => {
    if (pollRef.current !== null) {
      window.clearInterval(pollRef.current);
      pollRef.current = null;
    }
  };

  const handleStartExtraction = async () => {
    if (!currentJob) {
      toast.error('Please upload a file first');
      return;
    }

    if (!selectedEngine) {
      toast.error('Please select an OCR engine');
      return;
    }

    try {
      setIsLoading(true);
      updateJob(currentJob.id, { extractionStatus: 'processing', extractionProgress: 0 });

      const response = await startExtraction(
        currentJob.id,
        selectedEngine,
        selectedLanguage,
        true,
        'docx'
      );

      if (response.status !== 'accepted') {
        throw new Error('Extraction start request was not accepted');
      }

      stopPolling();
      pollRef.current = window.setInterval(async () => {
        try {
          const progressResponse = await getExtractionProgress(currentJob.id);
          const job = progressResponse?.job;
          if (!job) {
            return;
          }

          updateJob(currentJob.id, {
            extractionProgress: job.progress_percent || 0,
            extractionStatus: job.status === 'failed' ? 'error' : 'processing',
          });

          if (job.status === 'completed') {
            stopPolling();
            const resultsResponse = await getExtractionResults(currentJob.id);
            const results = resultsResponse.results;
            updateJob(currentJob.id, {
              extractionStatus: 'completed',
              extractionProgress: 100,
              extractedText: results.full_text || '',
              confidence: results.confidence_score || 0,
            });
            setIsLoading(false);
            toast.success('Extraction completed successfully');
          } else if (job.status === 'failed') {
            stopPolling();
            updateJob(currentJob.id, { extractionStatus: 'error' });
            setIsLoading(false);
            toast.error(job.error_message || 'Extraction failed');
          }
        } catch (pollError) {
          console.error('Progress polling failed:', pollError);
        }
      }, POLL_INTERVAL_MS);
    } catch (error) {
      console.error('Extraction failed:', error);
      updateJob(currentJob.id, { extractionStatus: 'error' });
      setIsLoading(false);
      stopPolling();
      const message = axios.isAxiosError(error)
        ? error.response?.data?.detail || error.message
        : 'Extraction failed';
      toast.error(String(message));
    }
  };

  const handleExport = async () => {
    if (!currentJob) {
      return;
    }

    try {
      const response = await exportToDocx(currentJob.id, true, true);
      if (response.status === 'success') {
        window.location.href = response.download_url;
        toast.success('Document exported successfully');
      }
    } catch (error) {
      const message = axios.isAxiosError(error)
        ? error.response?.data?.detail || error.message
        : 'Export failed';
      toast.error(String(message));
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-slate-100">
      <div className="bg-white border-b border-gray-200 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 py-6">
          <h1 className="text-3xl font-bold text-gray-900">OCR Document Intelligence</h1>
          <p className="text-gray-600 mt-1">Upload, extract, review, and export in one workflow</p>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-4 py-8">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          <div className="lg:col-span-2 space-y-6">
            {!currentJob && <FileUploadZone />}

            {currentJob && (
              <motion.div
                className="p-6 bg-white rounded-lg border border-gray-200"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
              >
                <h3 className="text-lg font-semibold text-gray-900 mb-4">Document Information</h3>
                <div className="space-y-2">
                  <p className="text-sm">
                    <span className="font-semibold text-gray-700">File:</span> {currentJob.fileName}
                  </p>
                  <p className="text-sm">
                    <span className="font-semibold text-gray-700">Size:</span>{' '}
                    {(currentJob.fileSize / 1024 / 1024).toFixed(2)} MB
                  </p>
                  <p className="text-sm">
                    <span className="font-semibold text-gray-700">Pages:</span> {currentJob.totalPages}
                  </p>
                </div>
              </motion.div>
            )}

            {currentJob && currentJob.totalPages > 0 && (
              <motion.div
                className="p-6 bg-white rounded-lg border border-gray-200"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
              >
                <h3 className="text-lg font-semibold text-gray-900 mb-4">PDF Preview</h3>
                <PDFViewer filePath={currentJob.fileUrl} totalPages={currentJob.totalPages} />
              </motion.div>
            )}

            {currentJob && (
              <motion.div
                className="p-6 bg-white rounded-lg border border-gray-200"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
              >
                <label className="block text-sm font-semibold text-gray-900 mb-2" htmlFor="language-select">
                  Extraction Language
                </label>
                <select
                  id="language-select"
                  value={selectedLanguage}
                  onChange={(e) => setSelectedLanguage(e.target.value)}
                  className="w-full max-w-sm px-3 py-2 border border-gray-300 rounded-lg bg-white"
                >
                  <option value="en">English</option>
                  <option value="hi">Hindi</option>
                </select>
              </motion.div>
            )}

            {currentJob && <EngineSelector />}

            {currentJob && currentJob.extractionStatus === 'idle' && (
              <button
                onClick={handleStartExtraction}
                className="w-full py-3 bg-gradient-to-r from-blue-600 to-purple-600 text-white font-semibold rounded-lg hover:from-blue-700 hover:to-purple-700 transition-all"
              >
                Start Extraction
              </button>
            )}

            {currentJob && currentJob.extractionStatus === 'processing' && (
              <ExtractionProgress
                currentPage={Math.max(
                  1,
                  Math.ceil((currentJob.extractionProgress / 100) * Math.max(1, currentJob.totalPages))
                )}
                totalPages={Math.max(1, currentJob.totalPages)}
                confidence={currentJob.confidence}
                processingTime={0}
                gpuUsage={0}
              />
            )}

            {currentJob && currentJob.extractionStatus === 'completed' && (
              <ExtractionResult
                text={currentJob.extractedText}
                confidence={currentJob.confidence}
                engine={selectedEngine || 'Unknown'}
                processingTime={0}
                onExport={handleExport}
              />
            )}
          </div>

          <div className="space-y-6">
            <motion.div
              className="p-6 bg-blue-50 border border-blue-200 rounded-lg"
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
            >
              <h3 className="font-semibold text-blue-900 mb-3">Quick Tips</h3>
              <ul className="text-sm text-blue-800 space-y-2">
                <li>Upload PDF or image files</li>
                <li>Select an available OCR engine</li>
                <li>Choose English or Hindi extraction</li>
                <li>Download editable DOCX output</li>
              </ul>
            </motion.div>

            <motion.div
              className="p-6 bg-white rounded-lg border border-gray-200"
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
            >
              <h3 className="font-semibold text-gray-900 mb-3">System Status</h3>
              <div className="space-y-2 text-sm">
                <p className="text-gray-600">GPU: <span className="text-green-600 font-semibold">Available</span></p>
                <p className="text-gray-600">Status: <span className="text-green-600 font-semibold">Ready</span></p>
              </div>
            </motion.div>
          </div>
        </div>
      </div>
    </div>
  );
};
