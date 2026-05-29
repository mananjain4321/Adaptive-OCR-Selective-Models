import React from 'react';
import { Document, Page, pdfjs } from 'react-pdf';
import 'react-pdf/dist/esm/Page/AnnotationLayer.css';
import 'react-pdf/dist/esm/Page/TextLayer.css';
import { ChevronLeft, ChevronRight, Maximize2, Minimize2, Search, ZoomIn, ZoomOut } from 'lucide-react';

pdfjs.GlobalWorkerOptions.workerSrc = `//cdnjs.cloudflare.com/ajax/libs/pdf.js/${pdfjs.version}/pdf.worker.min.js`;

interface PDFViewerProps {
  filePath: string;
  totalPages: number;
  activePage?: number;
}

export const PDFViewer: React.FC<PDFViewerProps> = ({ filePath, totalPages, activePage }) => {
  const [pageNumber, setPageNumber] = React.useState(1);
  const [scale, setScale] = React.useState(1.1);
  const [isFullscreen, setIsFullscreen] = React.useState(false);
  const [pdfError, setPdfError] = React.useState<string>('');

  React.useEffect(() => {
    if (activePage && activePage >= 1 && activePage <= totalPages) {
      setPageNumber(activePage);
    }
  }, [activePage, totalPages]);

  React.useEffect(() => {
    setPdfError('');
  }, [filePath]);

  const goToPreviousPage = () => setPageNumber((prev) => Math.max(1, prev - 1));
  const goToNextPage = () => setPageNumber((prev) => Math.min(totalPages, prev + 1));
  const zoomIn = () => setScale((prev) => Math.min(2.5, prev + 0.1));
  const zoomOut = () => setScale((prev) => Math.max(0.7, prev - 0.1));

  return (
    <div className={`space-y-3 ${isFullscreen ? 'fixed inset-2 z-50 rounded-xl border border-slate-700 bg-slate-950 p-3' : ''}`}>
      <div className="flex items-center justify-between rounded-xl border border-slate-800 bg-slate-900/80 px-3 py-2">
        <div className="flex items-center gap-2">
          <button onClick={zoomOut} className="rounded-md bg-slate-800 p-2 text-slate-200 hover:bg-slate-700">
            <ZoomOut className="h-4 w-4" />
          </button>
          <span className="w-14 text-center text-xs text-slate-300">{Math.round(scale * 100)}%</span>
          <button onClick={zoomIn} className="rounded-md bg-slate-800 p-2 text-slate-200 hover:bg-slate-700">
            <ZoomIn className="h-4 w-4" />
          </button>
          <div className="ml-2 hidden items-center gap-2 rounded-md border border-slate-700 bg-slate-950 px-2 py-1 text-xs text-slate-400 md:flex">
            <Search className="h-3.5 w-3.5" />
            PDF Viewer
          </div>
        </div>
        <button
          onClick={() => setIsFullscreen((v) => !v)}
          className="rounded-md bg-slate-800 p-2 text-slate-200 hover:bg-slate-700"
        >
          {isFullscreen ? <Minimize2 className="h-4 w-4" /> : <Maximize2 className="h-4 w-4" />}
        </button>
      </div>

      <div className="grid h-[62vh] grid-cols-12 gap-3">
        <div className="col-span-2 hidden overflow-auto rounded-xl border border-slate-800 bg-slate-900/70 p-2 lg:block">
          <div className="space-y-2">
            {Array.from({ length: totalPages }).map((_, idx) => {
              const n = idx + 1;
              const active = n === pageNumber;
              return (
                <button
                  key={n}
                  onClick={() => setPageNumber(n)}
                  className={`w-full rounded-lg border p-1 text-xs transition ${
                    active
                      ? 'border-cyan-400 bg-slate-800 text-cyan-300'
                      : 'border-slate-700 bg-slate-950 text-slate-400 hover:border-slate-500'
                  }`}
                >
                  <div className="overflow-hidden rounded bg-slate-900 p-1">
                    <Document
                      file={filePath}
                      loading={<span className="text-[10px]">...</span>}
                      onLoadError={(err) => setPdfError(err?.message || 'Failed to load PDF')}
                    >
                      <Page pageNumber={n} width={120} renderTextLayer={false} renderAnnotationLayer={false} />
                    </Document>
                  </div>
                  <div className="mt-1">Page {n}</div>
                </button>
              );
            })}
          </div>
        </div>

        <div className="col-span-12 overflow-auto rounded-xl border border-slate-800 bg-slate-950/70 p-2 lg:col-span-10">
          {pdfError ? (
            <div className="flex h-full min-h-[360px] items-center justify-center">
              <div className="max-w-md rounded-xl border border-rose-400/30 bg-rose-500/10 p-4 text-center">
                <p className="text-sm font-semibold text-rose-300">PDF preview unavailable</p>
                <p className="mt-1 text-xs text-rose-200/90">
                  {pdfError}. Ensure backend is running at <span className="font-mono">http://localhost:8000</span>.
                </p>
              </div>
            </div>
          ) : (
            <div className="flex justify-center">
              <Document
                file={filePath}
                loading={<p className="animate-pulse text-sm text-slate-400">Loading PDF...</p>}
                onLoadError={(err) => setPdfError(err?.message || 'Failed to load PDF')}
              >
                <Page pageNumber={pageNumber} scale={scale} />
              </Document>
            </div>
          )}
        </div>
      </div>

      <div className="flex items-center justify-between">
        <button
          onClick={goToPreviousPage}
          disabled={pageNumber === 1}
          className="inline-flex items-center gap-2 rounded-md bg-slate-800 px-4 py-2 text-slate-200 disabled:opacity-50"
        >
          <ChevronLeft className="h-4 w-4" />
          Previous
        </button>

        <p className="text-sm text-slate-300">
          Page {pageNumber} of {totalPages}
        </p>

        <button
          onClick={goToNextPage}
          disabled={pageNumber === totalPages}
          className="inline-flex items-center gap-2 rounded-md bg-slate-800 px-4 py-2 text-slate-200 disabled:opacity-50"
        >
          Next
          <ChevronRight className="h-4 w-4" />
        </button>
      </div>
    </div>
  );
};
