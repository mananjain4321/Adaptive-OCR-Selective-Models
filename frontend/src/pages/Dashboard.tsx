import React from 'react';
import axios from 'axios';
import toast from 'react-hot-toast';
import { FileUploadZone } from '../components/FileUploadZone';
import { EngineSelector } from '../components/EngineSelector';
import { ExtractionProgress } from '../components/ExtractionProgress';
import { ExtractionResult } from '../components/ExtractionResult';
import { PDFViewer } from '../viewer/PDFViewer';
import { useAppStore } from '../store/appStore';
import { startExtraction, getExtractionResults, exportToDocx } from '../services/api';
import { connectOCRWebSocket, OCRStreamEvent } from '../services/websocket';

export const Dashboard: React.FC = () => {
  const currentJob = useAppStore((state) => state.currentJob);
  const updateJob = useAppStore((state) => state.updateJob);
  const selectedEngine = useAppStore((state) => state.selectedEngine);
  const selectedLanguage = useAppStore((state) => state.selectedLanguage);
  const setSelectedLanguage = useAppStore((state) => state.setSelectedLanguage);
  const setIsLoading = useAppStore((state) => state.setIsLoading);
  const runtimeLogs = useAppStore((state) => state.runtimeLogs);
  const addRuntimeLog = useAppStore((state) => state.addRuntimeLog);
  const clearRuntimeLogs = useAppStore((state) => state.clearRuntimeLogs);
  const wsConnected = useAppStore((state) => state.wsConnected);
  const setWsConnected = useAppStore((state) => state.setWsConnected);
  const streamJobId = currentJob?.id;
  const streamStatus = currentJob?.extractionStatus;

  React.useEffect(() => {
    if (!streamJobId || streamStatus !== 'processing') {
      return;
    }
    const jobId = streamJobId;

    const disconnect = connectOCRWebSocket(
      jobId,
      (event: OCRStreamEvent) => {
        if (event.event === 'heartbeat') return;
        if (event.event === 'job_state' && event.job) {
          updateJob(jobId, {
            extractionProgress: event.job.progress_percent || 0,
            extractionStatus:
              event.job.status === 'completed'
                ? 'completed'
                : event.job.status === 'failed'
                ? 'error'
                : 'processing',
          });
          if (event.job.error_message) addRuntimeLog(`[job_failed] ${event.job.error_message}`);
          return;
        }

        if (event.event === 'page_progress') {
          updateJob(jobId, { extractionProgress: event.progress_percent || 0 });
        }
        if (event.event === 'page_started') {
          addRuntimeLog(`[page_started] page ${event.page}/${event.total_pages}`);
        }
        if (event.event === 'page_text') {
          const latestJob = useAppStore.getState().currentJob;
          if (!latestJob || latestJob.id !== jobId) return;
          const page = event.page || 0;
          const existing = latestJob.pageTexts || {};
          const pageTexts = { ...existing, [page]: event.text || '' };
          const fullText = Object.keys(pageTexts)
            .map((k) => Number(k))
            .sort((a, b) => a - b)
            .map((k) => pageTexts[k])
            .filter(Boolean)
            .join('\n\n');
          updateJob(jobId, {
            pageTexts,
            extractedText: fullText,
            confidence: typeof event.confidence === 'number' ? event.confidence : latestJob.confidence,
          });
        }
        if (event.event === 'page_complete') {
          addRuntimeLog(`[page_complete] page ${event.page} confidence ${(event.confidence || 0) * 100}%`);
        }
        if (event.event === 'export_ready') {
          addRuntimeLog(`[export_ready] ${event.download_url || ''}`);
        }
        if (event.event === 'ocr_failed') {
          updateJob(jobId, { extractionStatus: 'error' });
          setIsLoading(false);
          toast.error(event.message || 'OCR failed');
        }
        if (event.event === 'ocr_complete') {
          updateJob(jobId, { extractionStatus: 'completed', extractionProgress: 100 });
          setIsLoading(false);
          addRuntimeLog('[ocr_complete] extraction done');
          getExtractionResults(jobId)
            .then((res) => {
              const results = res.results;
              updateJob(jobId, {
                extractedText: results.full_text || '',
                confidence: results.confidence_score || 0,
              });
            })
            .catch(() => null);
          toast.success('Extraction completed');
        }
      },
      () => {
        setWsConnected(false);
      },
      () => {
        setWsConnected(false);
      }
    );

    setWsConnected(true);
    return () => {
      disconnect();
      setWsConnected(false);
    };
  }, [addRuntimeLog, setIsLoading, setWsConnected, streamJobId, streamStatus, updateJob]);

  const handleStartExtraction = async () => {
    if (!currentJob) {
      toast.error('Upload a file first');
      return;
    }
    if (!selectedEngine) {
      toast.error('Select an OCR engine');
      return;
    }
    try {
      clearRuntimeLogs();
      addRuntimeLog(`[ocr_start] engine=${selectedEngine} language=${selectedLanguage}`);
      setIsLoading(true);
      updateJob(currentJob.id, {
        extractionStatus: 'processing',
        extractionProgress: 0,
        extractedText: '',
        confidence: 0,
        pageTexts: {},
      });

      const response = await startExtraction(currentJob.id, selectedEngine, selectedLanguage, true, 'docx');
      if (response.status !== 'accepted') {
        throw new Error('Extraction was not accepted');
      }
    } catch (error) {
      updateJob(currentJob.id, { extractionStatus: 'error' });
      setIsLoading(false);
      const message = axios.isAxiosError(error)
        ? error.response?.data?.detail || error.message
        : 'Extraction failed';
      toast.error(String(message));
      addRuntimeLog(`[ocr_failed] ${message}`);
    }
  };

  const handleExport = async () => {
    if (!currentJob) return;
    try {
      const response = await exportToDocx(currentJob.id, true, true);
      if (response.status === 'success') {
        window.location.href = response.download_url;
        addRuntimeLog('[export] docx download started');
      }
    } catch (error) {
      const message = axios.isAxiosError(error)
        ? error.response?.data?.detail || error.message
        : 'Export failed';
      addRuntimeLog(`[export_failed] ${message}`);
      toast.error(String(message));
    }
  };

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto max-w-[1440px] px-4 py-4">
          <h1 className="text-xl font-semibold text-slate-900">OCR Workspace</h1>
        </div>
      </header>

      <main className="mx-auto max-w-[1440px] px-4 py-4">
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-10">
          <section className="lg:col-span-7">
            <div className="h-[72vh] rounded-md border border-slate-200 bg-white p-3">
              {!currentJob && <FileUploadZone />}
              {currentJob && currentJob.totalPages > 0 && (
                <PDFViewer
                  filePath={currentJob.fileUrl}
                  totalPages={currentJob.totalPages}
                  activePage={Math.max(
                    1,
                    Math.ceil((currentJob.extractionProgress / 100) * Math.max(1, currentJob.totalPages))
                  )}
                />
              )}
            </div>
          </section>

          <section className="lg:col-span-3 space-y-4">
            {currentJob && (
              <div className="rounded-md border border-slate-200 bg-white p-4">
                <p className="text-xs text-slate-500">{currentJob.fileName}</p>
                <p className="text-sm text-slate-700 mt-1">Pages: {currentJob.totalPages}</p>
                <label className="block text-sm font-medium mt-3 mb-1" htmlFor="language-select">
                  Language
                </label>
                <select
                  id="language-select"
                  value={selectedLanguage}
                  onChange={(e) => setSelectedLanguage(e.target.value)}
                  className="w-full rounded border border-slate-300 px-2 py-2 text-sm"
                >
                  <option value="en">English</option>
                  <option value="hi">Hindi</option>
                </select>
              </div>
            )}

            {currentJob && (
              <div className="rounded-md border border-slate-200 bg-white p-4">
                <EngineSelector />
              </div>
            )}

            {currentJob && currentJob.extractionStatus === 'idle' && (
              <button
                onClick={handleStartExtraction}
                className="w-full rounded bg-blue-600 py-2.5 text-sm font-medium text-white hover:bg-blue-700"
              >
                Start OCR
              </button>
            )}

            {currentJob && currentJob.extractionStatus === 'processing' && (
              <ExtractionProgress
                currentPage={Math.max(1, Math.ceil((currentJob.extractionProgress / 100) * Math.max(1, currentJob.totalPages)))}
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
                engine={selectedEngine || 'unknown'}
                processingTime={0}
                onExport={handleExport}
              />
            )}
          </section>
        </div>

        <section className="mt-4 rounded-md border border-slate-200 bg-slate-900 text-slate-100">
          <div className="flex items-center justify-between border-b border-slate-700 px-3 py-2">
            <h3 className="text-sm font-medium">Runtime Logs</h3>
            <div className="text-xs">
              WS: <span className={wsConnected ? 'text-emerald-400' : 'text-amber-400'}>{wsConnected ? 'connected' : 'reconnecting'}</span>
            </div>
          </div>
          <div className="max-h-40 overflow-auto px-3 py-2 text-xs leading-5">
            {runtimeLogs.length === 0 ? <p className="text-slate-400">No logs yet</p> : runtimeLogs.map((line, idx) => <p key={idx}>{line}</p>)}
          </div>
        </section>
      </main>
    </div>
  );
};
