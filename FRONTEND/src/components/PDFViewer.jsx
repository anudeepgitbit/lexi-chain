import { useState } from 'react';
import { Document, Page, pdfjs } from 'react-pdf';
import { HiChevronLeft, HiChevronRight } from 'react-icons/hi';

pdfjs.GlobalWorkerOptions.workerSrc = `//unpkg.com/pdfjs-dist@${pdfjs.version}/build/pdf.worker.min.js`;

export default function PDFViewer({ fileUrl, highlightPage = null }) {
  const [numPages, setNumPages] = useState(null);
  const [currentPage, setCurrentPage] = useState(highlightPage || 1);

  const onDocumentLoadSuccess = ({ numPages: total }) => setNumPages(total);
  const goTo = (page) => { if (page >= 1 && page <= numPages) setCurrentPage(page); };

  if (!fileUrl) {
    return (
      <div className="flex items-center justify-center h-full">
        <p className="text-sm text-[#86868b]">No document selected</p>
      </div>
    );
  }

  return (
    <div className="flex flex-col h-full bg-[#f5f5f7] rounded-apple-lg overflow-hidden">
      {/* Toolbar */}
      <div className="flex items-center justify-between px-4 py-2 bg-white/80 backdrop-blur-xl border-b border-[#e8e8ed]">
        <button
          onClick={() => goTo(currentPage - 1)}
          disabled={currentPage <= 1}
          className="w-7 h-7 rounded-full flex items-center justify-center hover:bg-[#f5f5f7] disabled:opacity-30 transition-colors"
        >
          <HiChevronLeft className="w-4 h-4 text-[#1d1d1f]" />
        </button>
        <span className="text-xs font-medium text-[#6e6e73]">
          {currentPage} / {numPages || '—'}
        </span>
        <button
          onClick={() => goTo(currentPage + 1)}
          disabled={currentPage >= numPages}
          className="w-7 h-7 rounded-full flex items-center justify-center hover:bg-[#f5f5f7] disabled:opacity-30 transition-colors"
        >
          <HiChevronRight className="w-4 h-4 text-[#1d1d1f]" />
        </button>
      </div>

      {/* PDF Content */}
      <div className="flex-1 overflow-auto flex justify-center p-4">
        <Document file={fileUrl} onLoadSuccess={onDocumentLoadSuccess} loading={<LoadSpinner />} error={<PDFError />}>
          <Page pageNumber={currentPage} width={600} renderTextLayer={false} renderAnnotationLayer={false} />
        </Document>
      </div>
    </div>
  );
}

function LoadSpinner() {
  return (
    <div className="flex items-center justify-center py-20">
      <div className="w-8 h-8 border-[3px] border-[#e8e8ed] border-t-[#0071e3] rounded-full animate-spin" />
    </div>
  );
}

function PDFError() {
  return (
    <div className="flex items-center justify-center py-20">
      <p className="text-sm text-[#86868b]">Failed to load PDF</p>
    </div>
  );
}
