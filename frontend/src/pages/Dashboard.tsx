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
import { ErrorBoundary } from '../components/ErrorBoundary';
import { useAppStore } from '../store/appStore';
import { startExtraction, getExtractionResults, exportToDocx } from '../services/api';
import { connectOCRWebSocket, OCRStreamEvent } from '../services/websocket';
import {
  Activity,
  Bell,
  ChevronLeft,
  ChevronRight,
  Moon,
  Sun,
  Cpu,
  Download,
  FileText,
  Gauge,
  Languages,
  LayoutDashboard,
  Play,
  Keyboard,
  RefreshCw,
  Settings,
  Sparkles,
  Workflow,
  Wrench,
  Trash2,
  Upload,
  X,
} from 'lucide-react';

export const Dashboard: React.FC = () => {
  const currentJob = useAppStore((state) => state.currentJob);
  const updateJob = useAppStore((state) => state.updateJob);
  const selectedEngine = useAppStore((state) => state.selectedEngine);
  const selectedLanguage = useAppStore((state) => state.selectedLanguage);
  const setSelectedLanguage = useAppStore((state) => state.setSelectedLanguage);
  const [outputLanguage, setOutputLanguage] = React.useState('');
  const setIsLoading = useAppStore((state) => state.setIsLoading);
  const setCurrentJob = useAppStore((state) => state.setCurrentJob);
  const runtimeLogs = useAppStore((state) => state.runtimeLogs);
  const addRuntimeLog = useAppStore((state) => state.addRuntimeLog);
  const clearRuntimeLogs = useAppStore((state) => state.clearRuntimeLogs);
  const wsConnected = useAppStore((state) => state.wsConnected);
  const setWsConnected = useAppStore((state) => state.setWsConnected);
  const streamJobId = currentJob?.id;
  const streamStatus = currentJob?.extractionStatus;
  const [sidebarExpanded, setSidebarExpanded] = React.useState(true);
  const [logsExpanded, setLogsExpanded] = React.useState(true);
  const [isLightTheme, setIsLightTheme] = React.useState(false);
  const [showNotifications, setShowNotifications] = React.useState(false);
  const [showSettings, setShowSettings] = React.useState(false);
  const workspaceRef = React.useRef<HTMLElement | null>(null);
  const enginesRef = React.useRef<HTMLDivElement | null>(null);
  const timelineRef = React.useRef<HTMLDivElement | null>(null);
  const logsRef = React.useRef<HTMLElement | null>(null);
  const extractionStartedAtRef = React.useRef<number | null>(null);
  const [liveElapsedSec, setLiveElapsedSec] = React.useState(0);

  React.useEffect(() => {
    if (!currentJob || currentJob.extractionStatus !== 'processing') {
      extractionStartedAtRef.current = null;
      setLiveElapsedSec(currentJob?.extractionTimeSec || 0);
      return;
    }

    if (!extractionStartedAtRef.current) {
      extractionStartedAtRef.current = Date.now() - ((currentJob.extractionTimeSec || 0) * 1000);
    }

    const tick = () => {
      const startedAt = extractionStartedAtRef.current;
      if (!startedAt) return;
      setLiveElapsedSec((Date.now() - startedAt) / 1000);
    };

    tick();
    const timer = window.setInterval(tick, 250);
    return () => window.clearInterval(timer);
  }, [currentJob?.extractionStatus, currentJob?.id, currentJob?.extractionTimeSec]);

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
          const latestJob = useAppStore.getState().currentJob;
          if (latestJob && latestJob.id === jobId) {
            const page = event.page || 0;
            const rawConfidence = typeof event.confidence === 'number' ? event.confidence : 0;
            const pageConfidences = { ...(latestJob.pageConfidences || {}), [page]: rawConfidence };
            const values = Object.values(pageConfidences);
            const avgConfidence =
              values.length > 0 ? values.reduce((sum, v) => sum + v, 0) / values.length : latestJob.confidence || 0;
            const extractionTimeSec =
              typeof event.processing_time === 'number'
                ? event.processing_time
                : extractionStartedAtRef.current
                ? (Date.now() - extractionStartedAtRef.current) / 1000
                : latestJob.extractionTimeSec || 0;
            updateJob(jobId, {
              pageConfidences,
              confidence: avgConfidence,
              extractionTimeSec,
            });
          }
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
          const extractionTimeSec = extractionStartedAtRef.current
            ? (Date.now() - extractionStartedAtRef.current) / 1000
            : 0;
          updateJob(jobId, { extractionStatus: 'completed', extractionProgress: 100, extractionTimeSec });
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
        pageConfidences: {},
        extractionTimeSec: 0,
        downloadUrls: {},
      });
      extractionStartedAtRef.current = Date.now();
      setLiveElapsedSec(0);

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

  const handleResetExtraction = () => {
    if (!currentJob) return;
    updateJob(currentJob.id, {
      extractionStatus: 'idle',
      extractionProgress: 0,
      extractedText: '',
      confidence: 0,
      pageTexts: {},
      pageConfidences: {},
      extractionTimeSec: 0,
      downloadUrls: {},
    });
    extractionStartedAtRef.current = null;
    setLiveElapsedSec(0);
    addRuntimeLog('[reset] extraction state reset for current document');
    toast.success('Extraction reset. You can run another engine now.');
  };

  const scrollToRef = (ref: React.RefObject<HTMLElement | HTMLDivElement>) => {
    ref.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  };

  const navItems: Array<{
    icon: React.ComponentType<{ className?: string }>;
    label: string;
    action: () => void;
  }> = [
    { icon: LayoutDashboard, label: 'Dashboard', action: () => scrollToRef(workspaceRef) },
    { icon: Workflow, label: 'OCR Jobs', action: () => scrollToRef(workspaceRef) },
    { icon: Gauge, label: 'Benchmarks', action: () => scrollToRef(timelineRef) },
    { icon: Wrench, label: 'Models', action: () => scrollToRef(enginesRef) },
    { icon: Download, label: 'Exports', action: () => scrollToRef(timelineRef) },
    { icon: Settings, label: 'Settings', action: () => scrollToRef(logsRef) },
  ];

  const activePage = currentJob
    ? Math.max(1, Math.ceil((currentJob.extractionProgress / 100) * Math.max(1, currentJob.totalPages)))
    : 0;

  React.useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const meta = e.ctrlKey || e.metaKey;
      if (!meta) return;
      if (e.key === 'Enter' && currentJob && selectedEngine && currentJob.extractionStatus === 'idle') {
        e.preventDefault();
        handleStartExtraction();
      }
      if (
        (e.key === 'R' || e.key === 'r') &&
        e.shiftKey &&
        currentJob &&
        (currentJob.extractionStatus === 'completed' || currentJob.extractionStatus === 'idle')
      ) {
        e.preventDefault();
        handleResetExtraction();
      }
    };

    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [currentJob, selectedEngine]);

  return (
    <div className={`relative min-h-screen overflow-hidden ${isLightTheme ? 'bg-slate-100 text-slate-900' : 'bg-[#0f1115] text-[#f3f6fb]'}`}>
      <NeuralBackground />
      <div className={`absolute inset-0 ${isLightTheme ? 'bg-[radial-gradient(circle_at_top,rgba(14,165,233,0.12),transparent_40%)]' : 'bg-[radial-gradient(circle_at_top,rgba(22,199,197,0.08),transparent_40%)]'}`} />
      <header className={`relative sticky top-0 z-40 backdrop-blur-xl ${isLightTheme ? 'border-b border-slate-200 bg-slate-50/80' : 'border-b border-white/5 bg-[#161b22]/80'}`}>
        <div className="mx-auto flex max-w-[1700px] items-center justify-between px-4 py-3">
          <div className="flex items-center gap-2">
            <Sparkles className="h-5 w-5 text-cyan-300" />
            <h1 className="text-xl font-semibold tracking-tight">Adaptive OCR Workspace</h1>
          </div>
          <div className="flex items-center gap-2">
            <div className={`hidden items-center gap-2 rounded-xl px-3 py-1.5 text-xs md:flex ${isLightTheme ? 'border border-slate-200 bg-white text-slate-600' : 'border border-white/10 bg-white/[0.03] text-[#9aa4b2]'}`}>
              <Cpu className="h-3.5 w-3.5 text-[#16c7c5]" />
              Runtime healthy
            </div>
            <div className={`flex items-center gap-2 rounded-xl px-3 py-1.5 text-xs ${isLightTheme ? 'border border-slate-200 bg-white text-slate-600' : 'border border-white/10 bg-white/[0.03] text-[#9aa4b2]'}`}>
              <Activity className="h-3.5 w-3.5 text-[#2dd4bf]" />
              <span>{wsConnected ? 'WebSocket Live' : 'Reconnecting'}</span>
            </div>
            <button
              onClick={() => setIsLightTheme((v) => !v)}
              className={`rounded-xl p-2 ${isLightTheme ? 'border border-slate-200 bg-white text-slate-600 hover:bg-slate-100' : 'border border-white/10 bg-white/[0.03] text-[#9aa4b2] hover:bg-white/[0.06]'}`}
              title="Toggle theme"
            >
              {isLightTheme ? <Moon className="h-4 w-4" /> : <Sun className="h-4 w-4" />}
            </button>
            <button
              onClick={() => setShowNotifications((v) => !v)}
              className={`rounded-xl p-2 ${isLightTheme ? 'border border-slate-200 bg-white text-slate-600 hover:bg-slate-100' : 'border border-white/10 bg-white/[0.03] text-[#9aa4b2] hover:bg-white/[0.06]'}`}
              title="Notifications"
            >
              <Bell className="h-4 w-4" />
            </button>
            <button
              onClick={() => setShowSettings((v) => !v)}
              className={`rounded-xl p-2 ${isLightTheme ? 'border border-slate-200 bg-white text-slate-600 hover:bg-slate-100' : 'border border-white/10 bg-white/[0.03] text-[#9aa4b2] hover:bg-white/[0.06]'}`}
              title="Settings"
            >
              <Settings className="h-4 w-4" />
            </button>
          </div>
        </div>
      </header>

      <ErrorBoundary>
      <main className="relative mx-auto max-w-[1700px] px-4 py-4">
        <section className="mb-4 grid grid-cols-1 gap-3 md:grid-cols-4">
          <div className="rounded-xl border border-white/10 bg-[#161b22]/70 px-3 py-2">
            <p className="text-[11px] text-slate-400">Active Engine</p>
            <p className="text-sm font-semibold text-slate-100">{selectedEngine || 'Not selected'}</p>
          </div>
          <div className="rounded-xl border border-white/10 bg-[#161b22]/70 px-3 py-2">
            <p className="text-[11px] text-slate-400">Document Pages</p>
            <p className="text-sm font-semibold text-slate-100">{currentJob?.totalPages || 0}</p>
          </div>
          <div className="rounded-xl border border-white/10 bg-[#161b22]/70 px-3 py-2">
            <p className="text-[11px] text-slate-400">Current Page</p>
            <p className="text-sm font-semibold text-slate-100">{activePage || '-'}</p>
          </div>
          <div className="rounded-xl border border-white/10 bg-[#161b22]/70 px-3 py-2">
            <p className="text-[11px] text-slate-400">Quick Shortcuts</p>
            <p className="inline-flex items-center gap-1 text-xs text-cyan-300">
              <Keyboard className="h-3.5 w-3.5" /> Start: Ctrl/Cmd+Enter
            </p>
            <p className="inline-flex items-center gap-1 text-xs text-amber-300">
              <RefreshCw className="h-3.5 w-3.5" /> Reset: Ctrl/Cmd+Shift+R
            </p>
          </div>
        </section>

        <div className="grid grid-cols-12 items-start gap-4">
          <aside
            className={`col-span-12 h-fit rounded-2xl p-2 backdrop-blur transition-all ${
              sidebarExpanded ? 'lg:col-span-2' : 'lg:col-span-1'
            } ${isLightTheme ? 'border border-slate-200 bg-white/90' : 'border border-white/10 bg-[#161b22]/80'}`}
          >
            <div className="mb-2 flex items-center justify-between">
              {sidebarExpanded && <p className={`px-2 text-xs ${isLightTheme ? 'text-slate-500' : 'text-[#9aa4b2]'}`}>Navigation</p>}
              <button
                onClick={() => setSidebarExpanded((v) => !v)}
                className={`rounded-lg p-1.5 ${isLightTheme ? 'text-slate-500 hover:bg-slate-100' : 'text-[#9aa4b2] hover:bg-white/5'}`}
              >
                {sidebarExpanded ? <ChevronLeft className="h-4 w-4" /> : <ChevronRight className="h-4 w-4" />}
              </button>
            </div>
            <div className="space-y-1">
              {navItems.map(({ icon: Icon, label, action }) => (
                <button
                  key={label}
                  onClick={action}
                  className={`group flex w-full items-center gap-3 rounded-xl border border-transparent px-2 py-2 text-left ${
                    isLightTheme ? 'hover:border-slate-200 hover:bg-slate-50' : 'hover:border-white/10 hover:bg-white/[0.03]'
                  }`}
                >
                  <Icon className="h-4 w-4 text-[#16c7c5]" />
                  {sidebarExpanded && <span className={`text-sm ${isLightTheme ? 'text-slate-800' : 'text-[#f3f6fb]'}`}>{label}</span>}
                </button>
              ))}
            </div>
          </aside>

          <section ref={workspaceRef} className="col-span-12 lg:col-span-7">
            <div className={`h-[72vh] rounded-2xl p-3 shadow-[0_20px_60px_rgba(0,0,0,0.35)] backdrop-blur ${isLightTheme ? 'border border-slate-200 bg-white/90' : 'border border-white/10 bg-[#161b22]/80'}`}>
              {!currentJob && <FileUploadZone />}
              {!currentJob && (
                <div className="mt-3 grid grid-cols-2 gap-3">
                  <GlassSkeleton className="h-20" />
                  <GlassSkeleton className="h-20" />
                </div>
              )}
              {currentJob && currentJob.totalPages > 0 && (
                <ErrorBoundary>
                  <PDFViewer
                    filePath={currentJob.fileUrl}
                    totalPages={currentJob.totalPages}
                    activePage={Math.max(
                      1,
                      Math.ceil((currentJob.extractionProgress / 100) * Math.max(1, currentJob.totalPages))
                    )}
                  />
                </ErrorBoundary>
              )}
            </div>
          </section>

          <section className="col-span-12 space-y-4 lg:col-span-3 lg:sticky lg:top-[84px] lg:max-h-[calc(100vh-104px)] lg:overflow-y-auto lg:pr-1">
            {currentJob && (
              <div className={`rounded-2xl p-4 backdrop-blur ${isLightTheme ? 'border border-slate-200 bg-white/90' : 'border border-white/10 bg-[#1c2330]/80'}`}>
                <div className="mb-3 flex items-start gap-2">
                  <FileText className="mt-0.5 h-4 w-4 text-sky-400" />
                  <div>
                    <p className={`line-clamp-1 text-xs ${isLightTheme ? 'text-slate-500' : 'text-[#9aa4b2]'}`}>{currentJob.fileName}</p>
                    <p className={`mt-1 text-sm ${isLightTheme ? 'text-slate-900' : 'text-[#f3f6fb]'}`}>Pages: {currentJob.totalPages}</p>
                  </div>
                </div>
                <button
                  onClick={() => setCurrentJob(null)}
                  className={`mb-3 inline-flex items-center gap-2 rounded-lg px-3 py-1.5 text-xs ${isLightTheme ? 'border border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100' : 'border border-white/15 bg-white/[0.03] text-slate-200 hover:bg-white/[0.08]'}`}
                >
                  <Upload className="h-3.5 w-3.5" />
                  Upload Another Document
                </button>
                <label className="mb-1 block text-sm font-medium text-[#f3f6fb]" htmlFor="language-select">
                  OCR Language
                </label>
                <div className="relative">
                  <Languages className="pointer-events-none absolute left-2.5 top-2.5 h-4 w-4 text-[#9aa4b2]" />
                  <select
                    id="language-select"
                    value={selectedLanguage}
                    onChange={(e) => setSelectedLanguage(e.target.value)}
                    className="w-full rounded-xl border border-white/10 bg-[#161b22] px-9 py-2 text-sm text-[#f3f6fb] outline-none ring-[#16c7c5] focus:ring-1"
                  >
                    <option value="en">English</option>
                    <option value="hi">Hindi</option>
                  </select>
                </div>
                <label className="mb-1 mt-3 block text-sm font-medium text-[#f3f6fb]" htmlFor="output-language-select">
                  Output Language
                </label>
                <div className="relative">
                  <Languages className="pointer-events-none absolute left-2.5 top-2.5 h-4 w-4 text-[#9aa4b2]" />
                  <select
                    id="output-language-select"
                    value={outputLanguage}
                    onChange={(e) => setOutputLanguage(e.target.value)}
                    className="w-full rounded-xl border border-white/10 bg-[#161b22] px-9 py-2 text-sm text-[#f3f6fb] outline-none ring-[#16c7c5] focus:ring-1"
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
              <div ref={enginesRef} className={`rounded-2xl p-4 backdrop-blur ${isLightTheme ? 'border border-slate-200 bg-white/90' : 'border border-white/10 bg-[#1c2330]/80'}`}>
                <EngineSelector />
              </div>
            )}

            {currentJob && (
              <div ref={timelineRef}>
                <StatusTimeline status={currentJob.extractionStatus} />
              </div>
            )}

            {currentJob && currentJob.extractionStatus === 'idle' && (
              <div className="grid grid-cols-2 gap-2">
                <button
                  onClick={handleStartExtraction}
                  className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-[#16c7c5] py-2.5 text-sm font-semibold text-[#0f1115] transition hover:brightness-110"
                >
                  <Play className="h-4 w-4" />
                  Start OCR
                </button>
                <button
                  onClick={handleResetExtraction}
                  className="inline-flex w-full items-center justify-center gap-2 rounded-xl border border-white/15 bg-white/[0.03] py-2.5 text-sm font-semibold text-[#f3f6fb] transition hover:bg-white/[0.06]"
                >
                  Reset
                </button>
              </div>
            )}

            {currentJob && currentJob.extractionStatus === 'processing' && (
              <>
                <ExtractionProgress
                  currentPage={Math.max(1, Math.ceil((currentJob.extractionProgress / 100) * Math.max(1, currentJob.totalPages)))}
                  totalPages={Math.max(1, currentJob.totalPages)}
                  confidence={currentJob.confidence}
                  processingTime={liveElapsedSec}
                  gpuUsage={0}
                />
                <ConfidenceAnalytics pageConfidences={currentJob.pageConfidences} confidence={currentJob.confidence} />
              </>
            )}

            {currentJob && currentJob.extractionStatus === 'completed' && (
              <>
                <button
                  onClick={handleResetExtraction}
                  className="inline-flex w-full items-center justify-center gap-2 rounded-xl border border-white/15 bg-white/[0.03] py-2.5 text-sm font-semibold text-[#f3f6fb] transition hover:bg-white/[0.06]"
                >
                  Reset For New Engine
                </button>
                <ConfidenceAnalytics pageConfidences={currentJob.pageConfidences} confidence={currentJob.confidence} />
                <ExtractionResult
                  text={currentJob.extractedText}
                  confidence={currentJob.confidence}
                  engine={selectedEngine || 'unknown'}
                  processingTime={currentJob.extractionTimeSec || liveElapsedSec}
                  onExport={handleExport}
                  onExportOriginal={currentJob.downloadUrls?.original ? handleExportOriginal : undefined}
                  onExportTranslated={currentJob.downloadUrls?.translated ? handleExportTranslated : undefined}
                />
              </>
            )}
          </section>
        </div>

        <section ref={logsRef} className={`mt-4 overflow-hidden rounded-2xl backdrop-blur ${isLightTheme ? 'border border-slate-200 bg-white/90 text-slate-800' : 'border border-white/10 bg-[#161b22]/90 text-slate-100'}`}>
          <div className={`flex items-center justify-between px-3 py-2 ${isLightTheme ? 'border-b border-slate-200' : 'border-b border-white/10'}`}>
            <h3 className={`text-sm font-medium ${isLightTheme ? 'text-slate-900' : 'text-[#f3f6fb]'}`}>AI Activity Timeline</h3>
            <div className="text-xs">
              <div className="flex items-center gap-2">
                <button
                  onClick={clearRuntimeLogs}
                  className={`rounded-md px-2 py-1 ${isLightTheme ? 'border border-slate-200 text-slate-600 hover:bg-slate-100' : 'border border-white/10 text-[#9aa4b2] hover:bg-white/5'}`}
                >
                  <span className="inline-flex items-center gap-1"><Trash2 className="h-3.5 w-3.5" />Clear</span>
                </button>
                <button
                  onClick={() => setLogsExpanded((v) => !v)}
                  className={`rounded-md px-2 py-1 ${isLightTheme ? 'border border-slate-200 text-slate-600 hover:bg-slate-100' : 'border border-white/10 text-[#9aa4b2] hover:bg-white/5'}`}
                >
                  {logsExpanded ? 'Collapse' : 'Expand'}
                </button>
              </div>
            </div>
          </div>
          {logsExpanded && (
            <div className={`max-h-44 overflow-auto px-3 py-2 text-xs leading-5 ${isLightTheme ? 'text-slate-500' : 'text-[#9aa4b2]'}`}>
              {runtimeLogs.length === 0 ? (
                <p className={isLightTheme ? 'text-slate-400' : 'text-[#9aa4b2]/70'}>No logs yet</p>
              ) : (
                runtimeLogs.map((line, idx) => (
                  <p key={idx} className={`mb-1 rounded-lg px-2 py-1 ${isLightTheme ? 'border border-slate-200 bg-slate-50' : 'border border-white/5 bg-white/[0.02]'}`}>
                    {line}
                  </p>
                ))
              )}
            </div>
          )}
        </section>
        {currentJob && (
          <section className="mt-4 rounded-2xl border border-white/10 bg-[#161b22]/70 p-3 backdrop-blur">
            <div className="flex flex-wrap items-center gap-2">
              <button
                onClick={handleStartExtraction}
                disabled={currentJob.extractionStatus !== 'idle' || !selectedEngine}
                className="rounded-lg bg-cyan-500 px-3 py-1.5 text-xs font-semibold text-slate-950 disabled:opacity-40"
              >
                Start OCR
              </button>
              <button
                onClick={handleResetExtraction}
                className="rounded-lg border border-white/15 bg-white/[0.03] px-3 py-1.5 text-xs font-semibold text-slate-200 hover:bg-white/[0.08]"
              >
                Reset
              </button>
              <button
                onClick={handleExport}
                disabled={currentJob.extractionStatus !== 'completed'}
                className="rounded-lg border border-emerald-400/30 bg-emerald-500/15 px-3 py-1.5 text-xs font-semibold text-emerald-300 disabled:opacity-40"
              >
                Export DOCX
              </button>
            </div>
          </section>
        )}
      </main>
      </ErrorBoundary>
      {showNotifications && (
        <div className="fixed right-4 top-20 z-50 w-80 rounded-xl border border-white/10 bg-[#161b22] p-3 shadow-2xl">
          <div className="mb-2 flex items-center justify-between">
            <p className="text-sm font-semibold text-slate-100">Notifications</p>
            <button onClick={() => setShowNotifications(false)} className="rounded p-1 text-slate-400 hover:bg-white/10"><X className="h-4 w-4" /></button>
          </div>
          <p className="text-xs text-slate-400">WebSocket: {wsConnected ? 'connected' : 'reconnecting'}</p>
          <p className="mt-1 text-xs text-slate-400">Current job: {currentJob?.id ? 'active' : 'none'}</p>
        </div>
      )}
      {showSettings && (
        <div className="fixed right-4 top-20 z-50 w-80 rounded-xl border border-white/10 bg-[#161b22] p-3 shadow-2xl">
          <div className="mb-2 flex items-center justify-between">
            <p className="text-sm font-semibold text-slate-100">Workspace Settings</p>
            <button onClick={() => setShowSettings(false)} className="rounded p-1 text-slate-400 hover:bg-white/10"><X className="h-4 w-4" /></button>
          </div>
          <button
            onClick={() => setLogsExpanded(true)}
            className="mb-2 w-full rounded-lg border border-white/10 bg-white/[0.03] px-3 py-2 text-left text-xs text-slate-200 hover:bg-white/[0.08]"
          >
            Expand runtime timeline
          </button>
          <button
            onClick={clearRuntimeLogs}
            className="w-full rounded-lg border border-white/10 bg-white/[0.03] px-3 py-2 text-left text-xs text-slate-200 hover:bg-white/[0.08]"
          >
            Clear runtime logs
          </button>
        </div>
      )}
    </div>
  );
};
