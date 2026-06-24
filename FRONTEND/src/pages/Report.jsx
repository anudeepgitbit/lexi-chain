import { useEffect, useState } from 'react';
import { useDocuments } from '../context/DocumentContext';
import { analysisService } from '../services/analysisService';
import Navbar from '../components/Navbar';
import Spinner from '../components/Spinner';
import { HiDownload, HiDocument } from 'react-icons/hi';
import jsPDF from 'jspdf';
import 'jspdf-autotable';

export default function Report() {
  const { documents, fetchDocuments } = useDocuments();
  const [selectedDocId, setSelectedDocId] = useState(null);
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(false);

  const readyDocs = documents.filter((d) => d.status === 'ready');

  useEffect(() => {
    fetchDocuments();
  }, [fetchDocuments]);

  const loadReport = async (docId) => {
    setSelectedDocId(docId);
    setLoading(true);
    try {
      const data = await analysisService.getSummary(docId);
      setSummary(data);
    } catch {
      setSummary(null);
    } finally {
      setLoading(false);
    }
  };

  const handleDownloadTxt = () => {
    if (!summary) return;
    const lines = [
      `LexiChain Analysis Report`,
      `Document: ${summary.doc_name}`,
      `Pages: ${summary.page_count}`,
      `Risk Score: ${summary.risk_score}%`,
      `Risk Level: ${summary.risk_level}`,
      ``,
      `=== Detected Clauses (${summary.clauses.length}) ===`,
      ...summary.clauses.map((c, i) => `${i + 1}. [${c.type}] (Page ${c.page_number}) ${c.text?.substring(0, 200) || ''}`),
      ``,
      `=== Risk Flags (${summary.risk_flags.length}) ===`,
      ...summary.risk_flags.map((f, i) => `${i + 1}. [${f.severity.toUpperCase()}] ${f.description}\n   Suggestion: ${f.suggestion}`),
    ];

    const blob = new Blob([lines.join('\n')], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `lexichain_report_${summary.doc_name.replace(/\s/g, '_')}.txt`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleDownloadPdf = () => {
    if (!summary) return;
    const doc = new jsPDF();
    const pageW = doc.internal.pageSize.getWidth();
    let y = 20;

    // ── Header ──
    doc.setFillColor(0, 113, 227);
    doc.rect(0, 0, pageW, 38, 'F');
    doc.setTextColor(255, 255, 255);
    doc.setFontSize(22);
    doc.setFont('helvetica', 'bold');
    doc.text('LexiChain Analysis Report', 14, 18);
    doc.setFontSize(11);
    doc.setFont('helvetica', 'normal');
    doc.text(`Document: ${summary.doc_name}`, 14, 28);
    doc.text(`Generated: ${new Date().toLocaleDateString()}`, 14, 34);

    // ── Summary box ──
    y = 48;
    doc.setTextColor(29, 29, 31);
    doc.setFontSize(12);
    doc.setFont('helvetica', 'bold');
    doc.text('Summary', 14, y);
    y += 8;
    doc.setFontSize(10);
    doc.setFont('helvetica', 'normal');

    const riskColor = summary.risk_level === 'High' ? [255, 59, 48] : summary.risk_level === 'Medium' ? [255, 159, 10] : [52, 199, 89];
    doc.setTextColor(...riskColor);
    doc.text(`Risk Level: ${summary.risk_level}  (${summary.risk_score}%)`, 14, y);
    y += 6;
    doc.setTextColor(29, 29, 31);
    doc.text(`Pages: ${summary.page_count}   |   Clauses: ${summary.clauses.length}   |   Risk Flags: ${summary.risk_flags.length}`, 14, y);
    y += 12;

    // ── Clauses table ──
    if (summary.clauses.length > 0) {
      doc.setFontSize(12);
      doc.setFont('helvetica', 'bold');
      doc.text(`Detected Clauses (${summary.clauses.length})`, 14, y);
      y += 4;

      doc.autoTable({
        startY: y,
        head: [['#', 'Type', 'Page', 'Excerpt']],
        body: summary.clauses.map((c, i) => [
          i + 1,
          c.type,
          c.page_number ?? '—',
          (c.text || '').substring(0, 120) + ((c.text?.length || 0) > 120 ? '…' : ''),
        ]),
        styles: { fontSize: 8, cellPadding: 2.5 },
        headStyles: { fillColor: [0, 113, 227], textColor: 255, fontStyle: 'bold' },
        alternateRowStyles: { fillColor: [245, 245, 247] },
        columnStyles: { 0: { cellWidth: 10 }, 1: { cellWidth: 32 }, 2: { cellWidth: 14 }, 3: { cellWidth: 'auto' } },
        margin: { left: 14, right: 14 },
      });

      y = doc.lastAutoTable.finalY + 10;
    }

    // ── Risk flags table ──
    if (summary.risk_flags.length > 0) {
      if (y > 250) { doc.addPage(); y = 20; }
      doc.setFontSize(12);
      doc.setFont('helvetica', 'bold');
      doc.setTextColor(29, 29, 31);
      doc.text(`Risk Flags (${summary.risk_flags.length})`, 14, y);
      y += 4;

      doc.autoTable({
        startY: y,
        head: [['Severity', 'Description', 'Suggestion']],
        body: summary.risk_flags.map((f) => [
          (f.severity || '').toUpperCase(),
          f.description || '',
          f.suggestion || '',
        ]),
        styles: { fontSize: 8, cellPadding: 2.5 },
        headStyles: { fillColor: [255, 59, 48], textColor: 255, fontStyle: 'bold' },
        alternateRowStyles: { fillColor: [255, 245, 245] },
        columnStyles: { 0: { cellWidth: 22 }, 1: { cellWidth: 'auto' }, 2: { cellWidth: 'auto' } },
        margin: { left: 14, right: 14 },
        didParseCell: (data) => {
          if (data.section === 'body' && data.column.index === 0) {
            const sev = data.cell.raw;
            if (sev === 'HIGH') data.cell.styles.textColor = [255, 59, 48];
            else if (sev === 'MEDIUM') data.cell.styles.textColor = [255, 159, 10];
            else data.cell.styles.textColor = [52, 199, 89];
            data.cell.styles.fontStyle = 'bold';
          }
        },
      });
    }

    // ── Footer on every page ──
    const totalPages = doc.internal.getNumberOfPages();
    for (let i = 1; i <= totalPages; i++) {
      doc.setPage(i);
      doc.setFontSize(8);
      doc.setTextColor(134, 134, 139);
      doc.text(
        `LexiChain  ·  Page ${i} of ${totalPages}`,
        pageW / 2,
        doc.internal.pageSize.getHeight() - 8,
        { align: 'center' }
      );
    }

    doc.save(`lexichain_report_${summary.doc_name.replace(/\s/g, '_')}.pdf`);
  };

  return (
    <div className="min-h-screen bg-[#f5f5f7]">
      <Navbar />

      <main className="max-w-4xl mx-auto px-4 sm:px-6 py-8 animate-fade-in">
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-[#1d1d1f] tracking-tight">Report</h1>
          <p className="text-sm text-[#86868b] mt-1">Generate and download an analysis report for any processed document.</p>
        </div>

        <div className="bg-white/80 backdrop-blur-xl rounded-apple-lg border border-white/60 shadow-apple p-5 mb-6">
          <h2 className="text-xs font-semibold text-[#86868b] uppercase tracking-widest mb-3">Select Document</h2>
          <div className="flex flex-wrap gap-2">
            {readyDocs.map((doc) => (
              <button
                key={doc.id}
                onClick={() => loadReport(doc.id)}
                className={`px-3.5 py-1.5 rounded-full text-sm font-medium transition-all ${
                  selectedDocId === doc.id
                    ? 'bg-[#1d1d1f] text-white shadow-sm'
                    : 'bg-[#f5f5f7] text-[#1d1d1f] hover:bg-[#e8e8ed]'
                }`}
              >
                {doc.original_name}
              </button>
            ))}
            {readyDocs.length === 0 && <p className="text-sm text-[#86868b]">No processed documents available.</p>}
          </div>
        </div>

        {loading && <Spinner className="py-20" />}

        {!loading && summary && (
          <div className="bg-white/80 backdrop-blur-xl rounded-apple-lg border border-white/60 shadow-apple p-6 animate-slide-up">
            {/* Report Header */}
            <div className="flex items-center justify-between mb-6 pb-5 border-b border-[#e8e8ed]">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-2xl bg-[#0071e3]/10 flex items-center justify-center">
                  <HiDocument className="w-5 h-5 text-[#0071e3]" />
                </div>
                <div>
                  <h2 className="text-base font-semibold text-[#1d1d1f]">{summary.doc_name}</h2>
                  <p className="text-xs text-[#86868b]">{summary.page_count} pages  ·  Risk: {summary.risk_level} ({summary.risk_score}%)</p>
                </div>
              </div>
              <button onClick={handleDownloadPdf} className="btn-primary flex items-center gap-2 text-sm">
                <HiDownload className="w-4 h-4" /> PDF
              </button>
              <button onClick={handleDownloadTxt} className="flex items-center gap-2 text-sm px-4 py-2 rounded-full bg-[#f5f5f7] text-[#1d1d1f] hover:bg-[#e8e8ed] font-medium transition-all">
                <HiDownload className="w-4 h-4" /> TXT
              </button>
            </div>

            {/* Clauses */}
            <div className="mb-6">
              <h3 className="text-sm font-semibold text-[#1d1d1f] mb-3">Clauses Found ({summary.clauses.length})</h3>
              <div className="space-y-2">
                {summary.clauses.map((c, i) => (
                  <div key={i} className="bg-[#f5f5f7] rounded-apple p-3">
                    <div className="flex items-center justify-between mb-1">
                      <span className="text-xs font-semibold text-[#0071e3]">{c.type}</span>
                      <span className="text-[10px] text-[#86868b]">p.{c.page_number}</span>
                    </div>
                    <p className="text-xs text-[#6e6e73] leading-relaxed line-clamp-2">{c.text}</p>
                  </div>
                ))}
              </div>
            </div>

            {/* Risk Flags */}
            <div>
              <h3 className="text-sm font-semibold text-[#1d1d1f] mb-3">Risk Flags ({summary.risk_flags.length})</h3>
              {summary.risk_flags.length === 0 ? (
                <p className="text-sm text-[#86868b]">No risk flags detected.</p>
              ) : (
                <div className="space-y-2">
                  {summary.risk_flags.map((f, i) => (
                    <div key={i} className="border-l-[3px] border-l-red-500 bg-red-500/5 p-3 rounded-r-apple">
                      <p className="text-sm font-medium text-[#1d1d1f]">{f.description}</p>
                      <p className="text-xs text-[#6e6e73] mt-1">{f.suggestion}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
