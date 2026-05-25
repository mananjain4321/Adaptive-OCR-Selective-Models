import React from 'react';
import axios from 'axios';
import toast from 'react-hot-toast';
import { FileUploadZone } from '../components/FileUploadZone';
import { EngineSelector } from '../components/EngineSelector';
import { ExtractionProgress } from '../components/ExtractionProgress';
import { ExtractionResult } from '../components/ExtractionResult';
import { PDFViewer } from '../viewer/PDFViewer';
import { NeuralBackground } from '../components/NeuralBackground';
import { StatusTimeline } from '../components/StatusTimeline';
import { ConfidenceAnalytics } from '../components/ConfidenceAnalytics';
import { GlassSkeleton } from '../components/GlassSkeleton';
import { useAppStore } from '../store/appStore';
import { startExtraction, getExtractionResults, exportToDocx } from '../services/api';
import { connectOCRWebSocket, OCRStreamEvent } from '../services/websocket';
import { FileText, Languages, Play, Activity, Sparkles } from 'lucide-react';

export const Dashboard: React.FC = () => {
  const currentJob = useAppStore((state) => state.currentJob);
  const updateJob = useAppStore((state) => state.updateJob);
  const selectedEngine = useAppStore((state) => state.selectedEngine);
  const selectedLanguage = useAppStore((state) => state.selectedLanguage);
  const setSelectedLanguage = useAppStore((state) => state.setSelectedLanguage);
  const [outputLanguage, setOutputLanguage] = React.useState('');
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
        if (event.event === 'page_translation_complete') {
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
          updateJob(jobId, { pageTexts, extractedText: fullText });
          addRuntimeLog(`[page_translated] page ${event.page}/${event.total_pages} -> ${event.output_language || outputLanguage}`);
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
                extractedText: results.output_full_text || results.translated_full_text || results.full_text || '',
                confidence: results.confidence_score || 0,
                downloadUrls: results.download_urls || { default: `/api/download/${jobId}/docx` },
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
        downloadUrls: {},
      });

      const response = await startExtraction(
        currentJob.id,
        selectedEngine,
        selectedLanguage,
        true,
        'docx',
        outputLanguage
      );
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

  const handleExportOriginal = () => {
    if (!currentJob?.id) return;
    window.location.href = `/api/download/${currentJob.id}/docx/original`;
    addRuntimeLog('[export] original docx download started');
  };

  const handleExportTranslated = () => {
    if (!currentJob?.id) return;
    window.location.href = `/api/download/${currentJob.id}/docx/translated`;
    addRuntimeLog('[export] translated docx download started');
  };

  return (
    <div className="relative min-h-screen overflow-hidden bg-slate-950">
      <NeuralBackground />
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_top,_rgba(30,41,59,0.55),_rgba(2,6,23,0.96))]" />
      <header className="relative border-b border-slate-800/70 bg-slate-900/70 backdrop-blur">
        <div className="mx-auto flex max-w-[1500px] items-center justify-between px-4 py-4">
          <div className="flex items-center gap-2">
            <Sparkles className="h-5 w-5 text-cyan-300" />
            <h1 className="text-xl font-semibold tracking-tight text-slate-100">OCR Workspace</h1>
          </div>
          <div className="flex items-center gap-2 rounded-md border border-slate-700 bg-slate-900/70 px-3 py-1.5 text-xs text-slate-300">
            <Activity className="h-3.5 w-3.5 text-emerald-400" />
            <span>{wsConnected ? 'Realtime Connected' : 'Reconnecting'}</span>
          </div>
        </div>
      </header>

      <main className="relative mx-auto max-w-[1500px] px-4 py-4">
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-10">
          <section className="lg:col-span-7">
            <div className="h-[72vh] rounded-md border border-slate-800 bg-slate-900/70 p-3 shadow-2xl shadow-slate-950/70 backdrop-blur">
              {!currentJob && <FileUploadZone />}
              {!currentJob && (
                <div className="mt-3 grid grid-cols-2 gap-3">
                  <GlassSkeleton className="h-20" />
                  <GlassSkeleton className="h-20" />
                </div>
              )}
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
              <div className="rounded-md border border-slate-800 bg-slate-900/70 p-4 backdrop-blur">
                <div className="mb-3 flex items-start gap-2">
                  <FileText className="mt-0.5 h-4 w-4 text-sky-400" />
                  <div>
                    <p className="line-clamp-1 text-xs text-slate-400">{currentJob.fileName}</p>
                    <p className="mt-1 text-sm text-slate-200">Pages: {currentJob.totalPages}</p>
                  </div>
                </div>
                <label className="mb-1 block text-sm font-medium text-slate-200" htmlFor="language-select">
                  OCR Language
                </label>
                <div className="relative">
                  <Languages className="pointer-events-none absolute left-2.5 top-2.5 h-4 w-4 text-slate-400" />
                  <select
                    id="language-select"
                    value={selectedLanguage}
                    onChange={(e) => setSelectedLanguage(e.target.value)}
                    className="w-full rounded-md border border-slate-700 bg-slate-950 px-9 py-2 text-sm text-slate-100 outline-none ring-sky-500 focus:ring-1"
                  >
                    <option value="en">English</option>
                    <option value="hi">Hindi</option>
                  </select>
                </div>
                <label className="mb-1 mt-3 block text-sm font-medium text-slate-200" htmlFor="output-language-select">
                  Output Language
                </label>
                <div className="relative">
                  <Languages className="pointer-events-none absolute left-2.5 top-2.5 h-4 w-4 text-slate-400" />
                  <select
                    id="output-language-select"
                    value={outputLanguage}
                    onChange={(e) => setOutputLanguage(e.target.value)}
                    className="w-full rounded-md border border-slate-700 bg-slate-950 px-9 py-2 text-sm text-slate-100 outline-none ring-sky-500 focus:ring-1"
                  >
                    <option value="">None (Original OCR)</option>
                    <option value="en">English</option>
                    <option value="hi">Hindi</option>
                    <option value="mr">Marathi</option>
                    <option value="gu">Gujarati</option>
                    <option value="ta">Tamil</option>
                    <option value="te">Telugu</option>
                    <option value="kn">Kannada</option>
                    <option value="ml">Malayalam</option>
                    <option value="pa">Punjabi</option>
                    <option value="bn">Bengali</option>
                  </select>
                </div>
              </div>
            )}

            {currentJob && (
              <div className="rounded-md border border-slate-800 bg-slate-900/70 p-4 backdrop-blur">
                <EngineSelector />
              </div>
            )}

            {currentJob && <StatusTimeline status={currentJob.extractionStatus} />}

            {currentJob && currentJob.extractionStatus === 'idle' && (
              <button
                onClick={handleStartExtraction}
                className="inline-flex w-full items-center justify-center gap-2 rounded-md bg-sky-500 py-2.5 text-sm font-medium text-slate-950 transition hover:bg-sky-400"
              >
                <Play className="h-4 w-4" />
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
              <>
                <ConfidenceAnalytics pageTexts={currentJob.pageTexts} confidence={currentJob.confidence} />
                <ExtractionResult
                  text={currentJob.extractedText}
                  confidence={currentJob.confidence}
                  engine={selectedEngine || 'unknown'}
                  processingTime={0}
                  onExport={handleExport}
                  onExportOriginal={currentJob.downloadUrls?.original ? handleExportOriginal : undefined}
                  onExportTranslated={currentJob.downloadUrls?.translated ? handleExportTranslated : undefined}
                />
              </>
            )}
          </section>
        </div>

        <section className="mt-4 rounded-md border border-slate-800 bg-slate-900/90 text-slate-100 backdrop-blur">
          <div className="flex items-center justify-between border-b border-slate-800 px-3 py-2">
            <h3 className="text-sm font-medium text-slate-200">Runtime Logs</h3>
            <div className="text-xs">
              WS: <span className={wsConnected ? 'text-emerald-400' : 'text-amber-400'}>{wsConnected ? 'connected' : 'reconnecting'}</span>
            </div>
          </div>
          <div className="max-h-40 overflow-auto px-3 py-2 text-xs leading-5 text-slate-300">
            {runtimeLogs.length === 0 ? <p className="text-slate-500">No logs yet</p> : runtimeLogs.map((line, idx) => <p key={idx}>{line}</p>)}
          </div>
        </section>
      </main>
    </div>
  );
};
