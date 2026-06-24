import { useState, useEffect, useRef } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useDocuments } from '../context/DocumentContext';
import { ChatProvider } from '../context/ChatContext';
import { analysisService } from '../services/analysisService';
import Navbar from '../components/Navbar';
import ChatInterface from '../components/ChatInterface';
import ChatHistoryPanel from '../components/ChatHistoryPanel';
import ClausePanel from '../components/ClausePanel';
import RiskAlerts from '../components/RiskAlerts';
import PDFViewer from '../components/PDFViewer';
import Spinner from '../components/Spinner';

export default function Analysis() {
  const { documents, fetchDocuments } = useDocuments();
  const [searchParams] = useSearchParams();
  const preSelectedDoc = searchParams.get('doc');

  const [selectedDocIds, setSelectedDocIds] = useState(preSelectedDoc ? [preSelectedDoc] : []);
  const [activeTab, setActiveTab] = useState('history');
  const [summaryData, setSummaryData] = useState(null);
  const [loadingSummary, setLoadingSummary] = useState(false);
  const [highlightedPage, setHighlightedPage] = useState(null);
  const pdfViewerRef = useRef(null);

  const readyDocs = documents.filter((d) => d.status === 'ready');
  const selectedDoc = readyDocs.find((d) => selectedDocIds.includes(d.id));
  const fileUrl = selectedDoc ? `/api/documents/${selectedDoc.id}/file` : null;

  useEffect(() => { fetchDocuments(); }, [fetchDocuments]);

  useEffect(() => {
    if (selectedDocIds.length === 1) {
      setLoadingSummary(true);
      analysisService.getSummary(selectedDocIds[0])
        .then(setSummaryData)
        .catch(() => setSummaryData(null))
        .finally(() => setLoadingSummary(false));
    } else {
      setSummaryData(null);
    }
  }, [selectedDocIds]);

  const toggleDoc = (docId) => {
    setSelectedDocIds((prev) => {
      if (prev.includes(docId)) return prev.filter((id) => id !== docId);
      if (prev.length >= 3) return prev;
      return [...prev, docId];
    });
  };

  const handlePageClick = (pageNum) => {
    setHighlightedPage(pageNum);
    // Give the viewer time to re-render with the new page
    setTimeout(() => {
      if (pdfViewerRef.current) {
        pdfViewerRef.current.scrollIntoView({ behavior: 'smooth', block: 'center' });
      }
    }, 100);
  };

  const tabs = [
    { key: 'history', label: 'History' },
    { key: 'clauses', label: 'Clauses' },
    { key: 'risk', label: 'Risk' },
  ];

  return (
    <div className="min-h-screen bg-[#f5f5f7] flex flex-col">
      <Navbar />

      <main className="flex-1 max-w-7xl w-full mx-auto px-6 py-6 flex flex-col animate-fade-in">
        {/* Header */}
        <div className="mb-5">
          <h1 className="text-[21px] font-semibold text-[#1d1d1f] tracking-tight">Document Analysis</h1>
          <div className="flex flex-wrap gap-2 mt-3">
            {readyDocs.map((doc) => (
              <button
                key={doc.id}
                onClick={() => toggleDoc(doc.id)}
                className={`px-3 py-1.5 rounded-full text-xs font-medium transition-all duration-200 border ${
                  selectedDocIds.includes(doc.id)
                    ? 'bg-[#1d1d1f] text-white border-[#1d1d1f]'
                    : 'bg-white text-[#6e6e73] border-[#d2d2d7] hover:border-[#86868b]'
                }`}
              >
                {doc.original_name}
              </button>
            ))}
            {readyDocs.length === 0 && (
              <p className="text-xs text-[#86868b]">No documents ready for analysis.</p>
            )}
          </div>
        </div>

        {/* Content grid - Full width chat with optional sidebar */}
        <ChatProvider>
          <div className="flex-1 grid grid-cols-1 lg:grid-cols-4 gap-4 min-h-0">
            {/* Chat column - Takes 3 columns on large screens, full width on small */}
            <div className="lg:col-span-3 card p-0 flex flex-col min-h-[500px] overflow-hidden">
              <ChatInterface docIds={selectedDocIds} />
            </div>

            {/* Side panel - Takes 1 column, shown on large screens */}
            <div className="hidden lg:flex card p-0 overflow-hidden flex-col max-h-[600px]">
              {/* Tab pills */}
              <div className="flex gap-1 p-3 border-b border-[#e8e8ed]">
                {tabs.map(({ key, label }) => (
                  <button
                    key={key}
                    onClick={() => setActiveTab(key)}
                    className={`flex-1 py-1.5 rounded-full text-xs font-medium transition-all duration-200 ${activeTab === key
                        ? 'bg-[#1d1d1f] text-white shadow-apple-sm'
                        : 'text-[#6e6e73] hover:bg-[#f5f5f7]'
                      }`}
                  >
                    {label}
                  </button>
                ))}
              </div>

              <div className="flex-1 overflow-y-auto p-4">
                {activeTab === 'history' && (
                  <ChatHistoryPanel docIds={selectedDocIds} />
                )}

                {loadingSummary && activeTab !== 'history' && <Spinner className="py-10" label="Loading analysis..." />}

                {!loadingSummary && activeTab === 'clauses' && (
                  <ClausePanel clauses={summaryData?.clauses || []} />
                )}

                {!loadingSummary && activeTab === 'risk' && (
                  <RiskAlerts
                    riskScore={summaryData?.risk_score}
                    riskLevel={summaryData?.risk_level}
                    riskFlags={summaryData?.risk_flags || []}
                    onPageClick={handlePageClick}
                  />
                )}

                {!loadingSummary && !summaryData && selectedDocIds.length === 0 && activeTab !== 'history' && (
                  <div className="text-center py-12">
                    <p className="text-xs text-[#86868b]">Select a document to view analysis</p>
                  </div>
                )}
              </div>
            </div>
          </div>
        </ChatProvider>
      </main>
    </div>
  );
}
