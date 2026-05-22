import React from 'react';
import { Document, Page, pdfjs } from 'react-pdf';
import 'react-pdf/dist/esm/Page/AnnotationLayer.css';
import 'react-pdf/dist/esm/Page/TextLayer.css';

pdfjs.GlobalWorkerOptions.workerSrc = `//cdnjs.cloudflare.com/ajax/libs/pdf.js/${pdfjs.version}/pdf.worker.min.js`;

interface PDFViewerProps {
  filePath: string;
  totalPages: number;
  activePage?: number;
}

export const PDFViewer: React.FC<PDFViewerProps> = ({ filePath, totalPages, activePage }) => {
  const [pageNumber, setPageNumber] = React.useState(1);

  React.useEffect(() => {
    if (activePage && activePage >= 1 && activePage <= totalPages) {
      setPageNumber(activePage);
    }
  }, [activePage, totalPages]);

  const goToPreviousPage = () => setPageNumber((prev) => Math.max(1, prev - 1));
  const goToNextPage = () => setPageNumber((prev) => Math.min(totalPages, prev + 1));

  return (
    <div className="space-y-4">
      <div className="border border-gray-300 rounded-lg overflow-hidden bg-gray-50">
        <div className="overflow-auto h-[62vh] flex justify-center p-2">
          <Document file={filePath} loading={<p className="text-sm text-gray-600">Loading PDF...</p>}>
            <Page pageNumber={pageNumber} />
          </Document>
        </div>
      </div>

      <div className="flex items-center justify-between">
        <button
          onClick={goToPreviousPage}
          disabled={pageNumber === 1}
          className="px-4 py-2 bg-gray-200 text-gray-900 rounded disabled:opacity-50"
        >
          Previous
        </button>

        <p className="text-sm text-gray-600">
          Page {pageNumber} of {totalPages}
        </p>

        <button
          onClick={goToNextPage}
          disabled={pageNumber === totalPages}
          className="px-4 py-2 bg-gray-200 text-gray-900 rounded disabled:opacity-50"
        >
          Next
        </button>
      </div>
    </div>
  );
};
