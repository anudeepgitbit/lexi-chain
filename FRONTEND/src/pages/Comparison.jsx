import { useState, useEffect, useRef, useCallback } from 'react';
import { useDocuments } from '../context/DocumentContext';
import { analysisService } from '../services/analysisService';
import Navbar from '../components/Navbar';
import ComparisonTable from '../components/ComparisonTable';
import TokenDisplay from '../components/TokenDisplay';
import LanguageSelector from '../components/LanguageSelector';
import toast from 'react-hot-toast';
import { HiPlus, HiX, HiScale, HiCheck, HiSparkles, HiCheckCircle } from 'react-icons/hi';

const MAX_ASPECTS = 4;

const DEFAULT_ASPECTS = [
  'termination',
  'renewal',
  'confidentiality',
  'indemnity',
  'governing_law',
  'payment',
  'intellectual_property',
  'non_compete',
  'liability',
  'dispute_resolution',
  'force_majeure',
  'data_protection',
  'warranty',
  'assignment',
  'notice_period',
];

/* ── Animated loading overlay ─────────────────────────────────────── */
function ComparisonLoader({ aspects, completedCount, currentAspect, docCount }) {
  const total = aspects.length;
  const pct = total ? Math.round((completedCount / total) * 100) : 0;

  return (
    <div className="animate-fade-in">
      <div className="relative bg-white/80 backdrop-blur-2xl rounded-apple-lg border border-white/60 shadow-apple-md overflow-hidden">
        {/* Shimmer overlay */}
        <div className="absolute inset-0 bg-gradient-to-r from-transparent via-white/40 to-transparent animate-shimmer bg-[length:200%_100%] pointer-events-none" />

        <div className="relative p-5 sm:p-6">
          {/* Header with spinner */}
          <div className="flex items-center gap-3 mb-4">
            <div className="relative w-9 h-9 flex-shrink-0">
              <div className="absolute inset-0 rounded-full border-2 border-[#0071e3]/20" />
              <div className="absolute inset-0 rounded-full border-2 border-transparent border-t-[#0071e3] animate-spin" />
              <div className="absolute inset-[5px] rounded-full border-2 border-transparent border-b-[#34c759] animate-spin" style={{ animationDirection: 'reverse', animationDuration: '1.5s' }} />
              <div className="absolute inset-0 flex items-center justify-center">
                <HiSparkles className="w-3 h-3 text-[#0071e3] animate-pulse" />
              </div>
            </div>
            <div className="flex-1 min-w-0">
              <h3 className="text-sm font-semibold text-[#1d1d1f]">
                {currentAspect
                  ? <>Analyzing <span className="text-[#0071e3] capitalize">{currentAspect.replace(/_/g, ' ')}</span>…</>
                  : 'Preparing comparison…'}
              </h3>
              <p className="text-xs text-[#86868b] mt-0.5">{completedCount}/{total} aspects complete · {docCount} documents</p>
            </div>
            <span className="text-xl font-bold text-[#0071e3] tabular-nums">{pct}%</span>
          </div>

          {/* Progress bar */}
          <div className="relative h-1.5 bg-[#f5f5f7] rounded-full overflow-hidden mb-4">
            <div
              className="absolute inset-y-0 left-0 bg-gradient-to-r from-[#0071e3] to-[#34c759] rounded-full transition-all duration-700 ease-out"
              style={{ width: `${pct}%` }}
            />
            <div
              className="absolute inset-y-0 left-0 bg-gradient-to-r from-white/0 via-white/50 to-white/0 rounded-full animate-shimmer bg-[length:200%_100%]"
              style={{ width: `${pct}%` }}
            />
          </div>

          {/* Aspect chips */}
          <div className="flex flex-wrap gap-1.5">
            {aspects.map((aspect, i) => {
              const done = i < completedCount;
              const active = i === completedCount;
              return (
                <div
                  key={aspect}
                  className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-medium transition-all duration-500 ${
                    done
                      ? 'bg-[#34c759]/10 text-[#34c759] ring-1 ring-[#34c759]/20'
                      : active
                      ? 'bg-[#0071e3]/10 text-[#0071e3] ring-1 ring-[#0071e3]/30 animate-pulse'
                      : 'bg-[#f5f5f7] text-[#86868b]'
                  }`}
                >
                  {done ? (
                    <HiCheck className="w-2.5 h-2.5" />
                  ) : active ? (
                    <div className="w-2.5 h-2.5 border-[1.5px] border-[#0071e3] border-t-transparent rounded-full animate-spin" />
                  ) : (
                    <span className="w-1.5 h-1.5 rounded-full bg-[#d2d2d7]" />
                  )}
                  {aspect.replace(/_/g, ' ')}
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
}

export default function Comparison() {
  const { documents, fetchDocuments } = useDocuments();
  const [selectedDocIds, setSelectedDocIds] = useState([]);
  const [selectedAspects, setSelectedAspects] = useState(DEFAULT_ASPECTS.slice(0, 4));
  const [customAspect, setCustomAspect] = useState('');
  const [results, setResults] = useState([]);           // grows as each aspect completes
  const [loading, setLoading] = useState(false);
  const [completedAspects, setCompletedAspects] = useState(0);
  const [currentAspect, setCurrentAspect] = useState('');
  const [selectedLanguages, setSelectedLanguages] = useState(['en']);
  const [requireVerification, setRequireVerification] = useState(false);
  const [tokenInfo, setTokenInfo] = useState({
    total_context_limit: 1000000,
    safe_window: 750000,
    used_tokens: 2416,
    remaining_tokens: 747584,
    expected_output: 1024,
    available_for_output: 746560,
    status: 'HEALTHY',
    total_before_generation: 6141,
    answer_generated: 1015,
    total_tokens_used: 7156,
    window_remaining: 742844,
  });
  const cancelledRef = useRef(false);
  const resultsEndRef = useRef(null);

  const readyDocs = documents.filter((d) => d.status === 'ready');
  const atLimit = selectedAspects.length >= MAX_ASPECTS;

  useEffect(() => {
    fetchDocuments();
  }, [fetchDocuments]);

  // Auto-scroll to newest result
  useEffect(() => {
    if (results.length > 0 && loading) {
      resultsEndRef.current?.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
  }, [results.length, loading]);

  const toggleDoc = (docId) => {
    setSelectedDocIds((prev) => {
      if (prev.includes(docId)) return prev.filter((id) => id !== docId);
      if (prev.length >= 3) return prev;
      return [...prev, docId];
    });
  };

  const toggleAspect = (aspect) => {
    setSelectedAspects((prev) => {
      if (prev.includes(aspect)) return prev.filter((a) => a !== aspect);
      if (prev.length >= MAX_ASPECTS) {
        toast.error(`Maximum ${MAX_ASPECTS} aspects allowed at a time`);
        return prev;
      }
      return [...prev, aspect];
    });
  };

  const addCustomAspect = () => {
    const trimmed = customAspect.trim().toLowerCase().replace(/\s+/g, '_');
    if (!trimmed) return;
    if (selectedAspects.length >= MAX_ASPECTS) {
      toast.error(`Maximum ${MAX_ASPECTS} aspects allowed at a time`);
      return;
    }
    if (selectedAspects.includes(trimmed) || DEFAULT_ASPECTS.includes(trimmed)) {
      toast.error('Aspect already exists');
      return;
    }
    setSelectedAspects((prev) => [...prev, trimmed]);
    setCustomAspect('');
  };

  const handleCustomKeyDown = (e) => {
    if (e.key === 'Enter') { e.preventDefault(); addCustomAspect(); }
  };

  const isCustom = (aspect) => !DEFAULT_ASPECTS.includes(aspect);

  const handleCompare = useCallback(async () => {
    if (selectedDocIds.length < 2) {
      toast.error('Select at least 2 documents to compare');
      return;
    }
    if (selectedAspects.length === 0) {
      toast.error('Select at least one aspect to compare');
      return;
    }
    if (selectedAspects.length > MAX_ASPECTS) {
      toast.error(`Please select at most ${MAX_ASPECTS} aspects`);
      return;
    }

    setLoading(true);
    setResults([]);
    setCompletedAspects(0);
    setCurrentAspect('');
    cancelledRef.current = false;

    // Call each aspect sequentially — display results as they arrive
    for (let i = 0; i < selectedAspects.length; i++) {
      if (cancelledRef.current) break;

      const aspect = selectedAspects[i];
      setCurrentAspect(aspect);

      try {
        const data = await analysisService.compareOneAspect(selectedDocIds, aspect, {
          response_languages: selectedLanguages,
          require_human_verification: requireVerification,
        });
        if (cancelledRef.current) break;

        setResults((prev) => [...prev, data]);
        if (data.token_info) {
          setTokenInfo(data.token_info);
        }
        setCompletedAspects(i + 1);
      } catch (err) {
        console.error(`Comparison failed for ${aspect}:`, err);
        // Add a failed placeholder so the user can still see partial results
        setResults((prev) => [
          ...prev,
          {
            aspect,
            doc_results: selectedDocIds.map((id) => ({
              doc_id: id,
              doc_name: `Document`,
              finding: 'Error',
              page: null,
              clause_text: '',
            })),
            summary: `⚠️ Failed to analyze "${aspect.replace(/_/g, ' ')}". Rate limit may have been reached.`,
          },
        ]);
        setCompletedAspects(i + 1);
      }
    }

    setCurrentAspect('');
    setLoading(false);
  }, [selectedDocIds, selectedAspects]);

  const handleCancel = () => {
    cancelledRef.current = true;
    setLoading(false);
    setCurrentAspect('');
    toast('Comparison stopped', { icon: '⏹️' });
  };

  return (
    <div className="min-h-screen bg-[#f5f5f7]">
      <Navbar />

      <main className="max-w-7xl mx-auto px-4 sm:px-6 py-8 animate-fade-in">
        <div className="mb-6 flex items-start justify-between">
          <div>
            <h1 className="text-2xl font-bold text-[#1d1d1f] tracking-tight">Compare Documents</h1>
            <p className="text-sm text-[#86868b] mt-1">Select 2–3 documents and aspects to compare side-by-side.</p>
          </div>
        </div>

        {/* Header Controls - Language, Verification, Tokens */}
        <div className="border-b border-[#e8e8ed] pb-4 mb-6 flex justify-between items-start gap-4">
          <div className="flex flex-col gap-3">
            <div className="flex items-center gap-2 flex-wrap">
              <LanguageSelector
                selectedLanguages={selectedLanguages}
                onLanguageChange={setSelectedLanguages}
              />
              <label className="flex items-center gap-2 px-3 py-2 rounded-full bg-white border border-[#d2d2d7] text-xs font-medium text-[#1d1d1f] hover:bg-[#f5f5f7] cursor-pointer transition-all">
                <HiCheckCircle className="w-4 h-4" />
                <input
                  type="checkbox"
                  checked={requireVerification}
                  onChange={(e) => setRequireVerification(e.target.checked)}
                  className="w-4 h-4 cursor-pointer"
                />
                Require Verification
              </label>
            </div>
          </div>

          {tokenInfo && (
            <div className="shrink-0">
              <TokenDisplay tokenInfo={tokenInfo} />
            </div>
          )}
        </div>

        {/* Document Selection */}
        <div className="bg-white/80 backdrop-blur-xl rounded-apple-lg border border-white/60 shadow-apple p-5 mb-4">
          <h2 className="text-xs font-semibold text-[#86868b] uppercase tracking-widest mb-3">Documents (2–3)</h2>
          <div className="flex flex-wrap gap-2">
            {readyDocs.map((doc) => (
              <button
                key={doc.id}
                onClick={() => toggleDoc(doc.id)}
                disabled={loading}
                className={`px-3.5 py-1.5 rounded-full text-sm font-medium transition-all ${
                  selectedDocIds.includes(doc.id)
                    ? 'bg-[#1d1d1f] text-white shadow-sm'
                    : 'bg-[#f5f5f7] text-[#1d1d1f] hover:bg-[#e8e8ed]'
                } disabled:opacity-50`}
              >
                {doc.original_name}
              </button>
            ))}
            {readyDocs.length === 0 && <p className="text-sm text-[#86868b]">No processed documents available.</p>}
          </div>
        </div>

        {/* Aspect Selection */}
        <div className="bg-white/80 backdrop-blur-xl rounded-apple-lg border border-white/60 shadow-apple p-5 mb-6">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-xs font-semibold text-[#86868b] uppercase tracking-widest">Comparison Aspects</h2>
            <span className={`text-xs font-semibold tabular-nums px-2.5 py-1 rounded-full transition-colors ${
              atLimit ? 'bg-[#ff3b30]/10 text-[#ff3b30]' : 'bg-[#0071e3]/10 text-[#0071e3]'
            }`}>
              {selectedAspects.length}/{MAX_ASPECTS}
            </span>
          </div>

          {atLimit && (
            <div className="flex items-center gap-2 mb-3 px-3 py-2 rounded-apple bg-[#ff9500]/5 border border-[#ff9500]/15">
              <span className="text-xs">⚡</span>
              <p className="text-xs text-[#ff9500] font-medium">Maximum {MAX_ASPECTS} aspects per comparison to ensure fast, accurate AI responses.</p>
            </div>
          )}

          <div className="flex flex-wrap gap-2 mb-3">
            {DEFAULT_ASPECTS.map((aspect) => {
              const selected = selectedAspects.includes(aspect);
              const disabled = loading || (!selected && atLimit);
              return (
                <button
                  key={aspect}
                  onClick={() => toggleAspect(aspect)}
                  disabled={disabled}
                  className={`px-3.5 py-1.5 rounded-full text-sm font-medium capitalize transition-all duration-200 ${
                    selected
                      ? 'bg-[#0071e3] text-white shadow-sm scale-[1.02]'
                      : disabled
                      ? 'bg-[#f5f5f7] text-[#c7c7cc] cursor-not-allowed'
                      : 'bg-[#f5f5f7] text-[#1d1d1f] hover:bg-[#e8e8ed] hover:scale-[1.02]'
                  }`}
                >
                  {selected && <span className="mr-1">✓</span>}
                  {aspect.replace(/_/g, ' ')}
                </button>
              );
            })}
            {/* Custom aspects (removable) */}
            {selectedAspects.filter(isCustom).map((aspect) => (
              <span
                key={aspect}
                className="inline-flex items-center gap-1 px-3.5 py-1.5 rounded-full text-sm font-medium bg-[#34c759] text-white shadow-sm"
              >
                ✓ {aspect.replace(/_/g, ' ')}
                <button
                  onClick={() => toggleAspect(aspect)}
                  className="hover:bg-white/20 rounded-full p-0.5 transition-colors"
                >
                  <HiX className="w-3 h-3" />
                </button>
              </span>
            ))}
          </div>

          {/* Custom aspect input */}
          <div className="flex items-center gap-2">
            <input
              type="text"
              value={customAspect}
              onChange={(e) => setCustomAspect(e.target.value)}
              onKeyDown={handleCustomKeyDown}
              placeholder={atLimit ? `Remove an aspect first (${MAX_ASPECTS} max)` : 'Add custom aspect (e.g., penalty clause)'}
              disabled={loading || atLimit}
              className="flex-1 max-w-xs px-3 py-2 text-sm bg-[#f5f5f7] rounded-apple border border-transparent focus:border-[#0071e3] focus:ring-2 focus:ring-[#0071e3]/10 outline-none transition-all placeholder:text-[#86868b] disabled:opacity-50"
            />
            <button
              onClick={addCustomAspect}
              disabled={!customAspect.trim() || loading || atLimit}
              className="flex items-center gap-1.5 px-3 py-2 text-sm font-medium text-[#0071e3] bg-[#0071e3]/5 hover:bg-[#0071e3]/10 rounded-apple transition-colors disabled:opacity-30"
            >
              <HiPlus className="w-4 h-4" />
              Add
            </button>
          </div>
        </div>

        <div className="flex items-center gap-3 mb-8">
          <button
            onClick={handleCompare}
            disabled={selectedDocIds.length < 2 || selectedAspects.length === 0 || loading}
            className="btn-primary flex items-center gap-2"
          >
            {loading ? (
              <>
                <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                Comparing…
              </>
            ) : (
              <>
                <HiScale className="w-4 h-4" />
                Compare Documents
              </>
            )}
          </button>
          {loading && (
            <button
              onClick={handleCancel}
              className="px-4 py-2 text-sm font-medium text-[#ff3b30] bg-[#ff3b30]/5 hover:bg-[#ff3b30]/10 rounded-apple transition-colors"
            >
              Stop
            </button>
          )}
        </div>

        {/* Loader — show while loading and still has pending aspects */}
        {loading && (
          <div className="mb-6">
            <ComparisonLoader
              aspects={selectedAspects}
              completedCount={completedAspects}
              currentAspect={currentAspect}
              docCount={selectedDocIds.length}
            />
          </div>
        )}

        {/* Results — rendered progressively as each aspect completes */}
        {results.length > 0 && (
          <div className="space-y-4">
            {results.map((result, i) => (
              <div
                key={result.aspect}
                className="bg-white/80 backdrop-blur-xl rounded-apple-lg border border-white/60 shadow-apple overflow-hidden animate-slide-up"
                style={{ animationDelay: '0ms', animationFillMode: 'both' }}
              >
                {/* Aspect header */}
                <div className="flex items-center gap-2 px-5 pt-4 pb-2">
                  <span className="w-2 h-2 rounded-full bg-[#0071e3]" />
                  <h3 className="text-sm font-semibold text-[#0071e3] capitalize">{result.aspect?.replace(/_/g, ' ')}</h3>
                  <span className="text-[10px] text-[#86868b] ml-auto">{i + 1}/{selectedAspects.length}</span>
                </div>

                {/* Table for this aspect */}
                <div className="px-5 pb-2">
                  <div className="overflow-x-auto rounded-apple border border-[#e8e8ed]">
                    <table className="w-full border-collapse">
                      <thead>
                        <tr className="bg-[#f5f5f7]">
                          {result.doc_results?.map((doc, j) => (
                            <th key={j} className="text-left p-2.5 text-[11px] font-semibold text-[#86868b] uppercase tracking-widest min-w-[200px]">
                              <div className="flex items-center gap-1.5">
                                <span className="w-2 h-2 rounded-full" style={{ background: ['#0071e3', '#ff9500', '#34c759'][j] || '#86868b' }} />
                                {doc.doc_name}
                              </div>
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        <tr>
                          {result.doc_results?.map((doc, j) => (
                            <td key={j} className="p-2.5 text-sm align-top border-t border-[#e8e8ed]">
                              {doc.finding === 'Not mentioned' || doc.finding === 'Error' ? (
                                <span className="inline-flex items-center gap-1 text-[#86868b] italic text-xs bg-[#f5f5f7] px-2 py-1 rounded-full">
                                  <span className="w-1.5 h-1.5 rounded-full bg-[#d2d2d7]" />
                                  {doc.finding}
                                </span>
                              ) : (
                                <div>
                                  <p className="text-[#1d1d1f] leading-relaxed text-[13px]">{doc.finding}</p>
                                  {doc.page && (
                                    <span className="inline-flex items-center text-[10px] text-[#86868b] mt-1.5 bg-[#f5f5f7] px-1.5 py-0.5 rounded">p.{doc.page}</span>
                                  )}
                                </div>
                              )}
                            </td>
                          ))}
                        </tr>
                      </tbody>
                    </table>
                  </div>
                </div>

                {/* AI Summary */}
                {result.summary && (
                  <div className="px-5 pb-4">
                    <ComparisonTable results={[result]} summaryOnly />
                  </div>
                )}
              </div>
            ))}
            <div ref={resultsEndRef} />
          </div>
        )}
      </main>
    </div>
  );
}
