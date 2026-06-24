import { useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useDocuments } from '../context/DocumentContext';
import Navbar from '../components/Navbar';
import Spinner, { DocumentProcessingLoader } from '../components/Spinner';
import {
  HiOutlineCloudUpload,
  HiOutlineChatAlt2,
  HiOutlineDocumentDuplicate,
  HiOutlineTrash,
  HiOutlineRefresh,
  HiOutlineShieldCheck,
  HiOutlineDocumentText,
  HiOutlineLightningBolt,
  HiOutlineChartBar,
} from 'react-icons/hi';

export default function Dashboard() {
  const { user } = useAuth();
  const { documents, isLoading, fetchDocuments, deleteDocument, refreshDocument } = useDocuments();

  useEffect(() => { fetchDocuments(); }, [fetchDocuments]);

  // Poll processing docs
  useEffect(() => {
    const processing = documents.filter((d) => d.status === 'processing');
    if (!processing.length) return;
    const interval = setInterval(() => {
      processing.forEach((d) => refreshDocument(d.id));
    }, 3000);
    return () => clearInterval(interval);
  }, [documents, refreshDocument]);

  const readyDocs = documents.filter((d) => d.status === 'ready');
  const processingDocs = documents.filter((d) => d.status === 'processing');
  const errorDocs = documents.filter((d) => d.status === 'error');
  const avgRisk = readyDocs.length
    ? (readyDocs.reduce((sum, d) => sum + (d.risk_score || 0), 0) / readyDocs.length)
    : null;
  const totalClauses = readyDocs.reduce((sum, d) => sum + (d.clauses?.length || 0), 0);
  const totalPages = readyDocs.reduce((sum, d) => sum + (d.page_count || 0), 0);

  const getRiskColor = (score) => {
    if (score > 50) return 'text-[#ff3b30]';
    if (score > 25) return 'text-[#ff9500]';
    return 'text-[#34c759]';
  };

  const greeting = () => {
    const h = new Date().getHours();
    if (h < 12) return 'Good morning';
    if (h < 17) return 'Good afternoon';
    return 'Good evening';
  };

  return (
    <div className="min-h-screen bg-[#f5f5f7]">
      <Navbar />

      <main className="max-w-6xl mx-auto px-6 py-8">
        {/* Hero greeting */}
        <section className="mb-10 animate-fade-in">
          <h1 className="text-[32px] font-semibold tracking-tight text-[#1d1d1f]">
            {greeting()}, {user?.full_name?.split(' ')[0]}.
          </h1>
          <p className="text-[17px] text-[#6e6e73] mt-1">
            {documents.length === 0
              ? 'Upload your first legal document to get started.'
              : `You have ${documents.length} document${documents.length > 1 ? 's' : ''} in your workspace.`
            }
          </p>
        </section>

        {/* Stats Row */}
        <section className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8 animate-slide-up">
          <StatCard
            label="Documents"
            value={documents.length}
            icon={<HiOutlineDocumentText className="w-5 h-5" />}
            color="bg-[#0071e3]/8"
            iconColor="text-[#0071e3]"
          />
          <StatCard
            label="Analyzed"
            value={readyDocs.length}
            icon={<HiOutlineShieldCheck className="w-5 h-5" />}
            color="bg-[#34c759]/8"
            iconColor="text-[#34c759]"
          />
          <StatCard
            label="Clauses Found"
            value={totalClauses}
            icon={<HiOutlineLightningBolt className="w-5 h-5" />}
            color="bg-[#af52de]/8"
            iconColor="text-[#af52de]"
          />
          <StatCard
            label="Avg Risk"
            value={avgRisk !== null ? `${avgRisk.toFixed(1)}%` : '—'}
            icon={<HiOutlineChartBar className="w-5 h-5" />}
            color={avgRisk > 50 ? 'bg-[#ff3b30]/8' : avgRisk > 25 ? 'bg-[#ff9500]/8' : 'bg-[#34c759]/8'}
            iconColor={avgRisk !== null ? getRiskColor(avgRisk) : 'text-[#86868b]'}
          />
        </section>

        {/* Quick Actions */}
        <section className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-10" style={{ animationDelay: '0.1s' }}>
          <QuickAction
            to="/upload"
            icon={<HiOutlineCloudUpload className="w-6 h-6" />}
            title="Upload Document"
            desc="Add a new legal PDF for analysis"
            color="from-[#0071e3] to-[#5ac8fa]"
          />
          <QuickAction
            to="/analysis"
            icon={<HiOutlineChatAlt2 className="w-6 h-6" />}
            title="AI Analysis"
            desc="Chat with your documents using AI"
            color="from-[#af52de] to-[#bf5af2]"
            disabled={readyDocs.length === 0}
          />
          <QuickAction
            to="/comparison"
            icon={<HiOutlineDocumentDuplicate className="w-6 h-6" />}
            title="Compare"
            desc="Side-by-side document comparison"
            color="from-[#ff9500] to-[#ff6723]"
            disabled={readyDocs.length < 2}
          />
        </section>

        {/* Processing documents - show premium loader */}
        {processingDocs.length > 0 && (
          <section className="mb-8">
            <h2 className="text-[21px] font-semibold text-[#1d1d1f] mb-4">Processing</h2>
            <div className="grid grid-cols-1 gap-4">
              {processingDocs.map((doc) => (
                <div key={doc.id} className="card">
                  <div className="flex items-start justify-between mb-4">
                    <div>
                      <h3 className="font-semibold text-[#1d1d1f] text-sm">{doc.original_name}</h3>
                      <p className="text-xs text-[#86868b] mt-0.5">
                        {(doc.file_size / 1024 / 1024).toFixed(2)} MB
                      </p>
                    </div>
                    <button onClick={() => refreshDocument(doc.id)} className="text-[#86868b] hover:text-[#1d1d1f] transition-colors">
                      <HiOutlineRefresh className="w-4 h-4" />
                    </button>
                  </div>
                  <DocumentProcessingLoader
                    step={doc.processing_step}
                    progress={doc.processing_progress || 0}
                  />
                </div>
              ))}
            </div>
          </section>
        )}

        {/* Document List */}
        <section className="animate-slide-up" style={{ animationDelay: '0.15s' }}>
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-[21px] font-semibold text-[#1d1d1f]">Your Documents</h2>
            {readyDocs.length > 0 && (
              <span className="text-xs text-[#86868b]">{totalPages} total pages analyzed</span>
            )}
          </div>

          {isLoading && <Spinner className="py-16" label="Loading documents..." />}

          {!isLoading && documents.length === 0 && (
            <div className="card text-center py-16">
              <div className="w-16 h-16 mx-auto mb-4 rounded-2xl bg-[#f5f5f7] flex items-center justify-center">
                <HiOutlineCloudUpload className="w-8 h-8 text-[#86868b]" />
              </div>
              <h3 className="text-lg font-semibold text-[#1d1d1f]">No documents yet</h3>
              <p className="text-sm text-[#86868b] mt-1 mb-6 max-w-sm mx-auto">
                Upload your first legal document to start analyzing with AI.
              </p>
              <Link to="/upload" className="btn-primary inline-flex items-center gap-2">
                <HiOutlineCloudUpload className="w-4 h-4" />
                Upload Document
              </Link>
            </div>
          )}

          {!isLoading && readyDocs.length > 0 && (
            <div className="space-y-3">
              {readyDocs.map((doc) => (
                <div
                  key={doc.id}
                  className="group card-hover p-4 flex items-center gap-4"
                >
                  {/* Icon */}
                  <div className="w-10 h-10 rounded-apple bg-[#f5f5f7] flex items-center justify-center shrink-0 group-hover:bg-[#0071e3]/8 transition-colors">
                    <HiOutlineDocumentText className="w-5 h-5 text-[#86868b] group-hover:text-[#0071e3] transition-colors" />
                  </div>

                  {/* Info */}
                  <div className="flex-1 min-w-0">
                    <h3 className="text-sm font-semibold text-[#1d1d1f] truncate">{doc.original_name}</h3>
                    <div className="flex items-center gap-2 mt-0.5 flex-wrap">
                      <span className="text-xs text-[#86868b]">{doc.page_count} pages</span>
                      <span className="text-[#d2d2d7]">·</span>
                      <span className="text-xs text-[#86868b]">{doc.clauses?.length || 0} clauses</span>
                      <span className="text-[#d2d2d7]">·</span>
                      <span className="text-xs text-[#86868b]">{doc.total_chunks} chunks</span>
                      <span className="text-[#d2d2d7]">·</span>
                      <span className="text-xs text-[#86868b]">{(doc.file_size / 1024 / 1024).toFixed(1)} MB</span>
                    </div>
                  </div>

                  {/* Risk badge */}
                  <div className="shrink-0 text-right">
                    <span className={`inline-block text-xs font-medium px-2.5 py-1 rounded-full ${
                      doc.risk_level === 'High' ? 'bg-[#ff3b30]/10 text-[#ff3b30]'
                      : doc.risk_level === 'Medium' ? 'bg-[#ff9500]/10 text-[#c93400]'
                      : 'bg-[#34c759]/10 text-[#248a3d]'
                    }`}>
                      {doc.risk_level} · {doc.risk_score?.toFixed(0)}%
                    </span>
                  </div>

                  {/* Actions */}
                  <div className="flex items-center gap-1.5 shrink-0 opacity-0 group-hover:opacity-100 transition-opacity">
                    <Link
                      to={`/analysis?doc=${doc.id}`}
                      className="text-xs font-medium text-[#0071e3] hover:text-[#0077ED] px-3 py-1.5 rounded-full hover:bg-[#0071e3]/8 transition-all"
                    >
                      Analyze
                    </Link>
                    <button
                      onClick={() => deleteDocument(doc.id)}
                      className="p-1.5 rounded-full text-[#86868b] hover:text-[#ff3b30] hover:bg-[#ff3b30]/8 transition-all"
                    >
                      <HiOutlineTrash className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* Error documents */}
          {!isLoading && errorDocs.length > 0 && (
            <div className="mt-4 space-y-2">
              <h3 className="text-sm font-medium text-[#ff3b30]">Failed ({errorDocs.length})</h3>
              {errorDocs.map((doc) => (
                <div key={doc.id} className="flex items-center justify-between p-3 bg-[#ff3b30]/5 rounded-apple text-sm">
                  <span className="text-[#1d1d1f] truncate">{doc.original_name}</span>
                  <button onClick={() => deleteDocument(doc.id)} className="text-[#ff3b30] text-xs font-medium">
                    Remove
                  </button>
                </div>
              ))}
            </div>
          )}
        </section>
      </main>
    </div>
  );
}

/* ── Subcomponents ── */

function StatCard({ label, value, icon, color, iconColor }) {
  return (
    <div className="card p-4">
      <div className="flex items-center justify-between mb-3">
        <div className={`w-8 h-8 rounded-[10px] ${color} flex items-center justify-center ${iconColor}`}>
          {icon}
        </div>
      </div>
      <p className="text-2xl font-semibold text-[#1d1d1f] tracking-tight">{value}</p>
      <p className="text-xs text-[#86868b] mt-0.5">{label}</p>
    </div>
  );
}

function QuickAction({ to, icon, title, desc, color, disabled }) {
  const content = (
    <div className={`relative overflow-hidden rounded-apple-lg p-5 text-white transition-all duration-300 ${
      disabled ? 'opacity-40 cursor-not-allowed' : 'hover:scale-[1.02] hover:shadow-apple-lg cursor-pointer active:scale-[0.98]'
    }`}>
      <div className={`absolute inset-0 bg-gradient-to-br ${color}`} />
      <div className="relative z-10">
        <div className="w-10 h-10 rounded-apple bg-white/20 flex items-center justify-center mb-3">
          {icon}
        </div>
        <h3 className="font-semibold text-[15px]">{title}</h3>
        <p className="text-xs text-white/70 mt-0.5">{desc}</p>
      </div>
      {/* Decorative orb */}
      <div className="absolute -right-6 -bottom-6 w-24 h-24 rounded-full bg-white/10" />
    </div>
  );
  return disabled ? <div>{content}</div> : <Link to={to}>{content}</Link>;
}
