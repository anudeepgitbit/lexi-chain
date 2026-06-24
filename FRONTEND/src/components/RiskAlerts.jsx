import { useState } from 'react';
import { HiExclamationTriangle, HiShieldCheck, HiShieldExclamation, HiChevronDown, HiDocumentText } from 'react-icons/hi2';

export default function RiskAlerts({ riskScore, riskLevel, riskFlags = [], onPageClick = null }) {
  const [expandedIndex, setExpandedIndex] = useState(null);

  const levelConfig = {
    Low: { color: 'text-green-600', accent: '#34c759', icon: HiShieldCheck },
    Medium: { color: 'text-amber-600', accent: '#ff9f0a', icon: HiExclamationTriangle },
    High: { color: 'text-red-600', accent: '#ff3b30', icon: HiShieldExclamation },
  };

  const config = levelConfig[riskLevel] || levelConfig.Medium;
  const Icon = config.icon;

  const severityStyles = {
    high: 'border-l-red-500 bg-red-500/5',
    medium: 'border-l-amber-500 bg-amber-500/5',
    low: 'border-l-green-500 bg-green-500/5',
  };

  const toggleExpand = (index) => {
    setExpandedIndex(expandedIndex === index ? null : index);
  };

  const handlePageClick = (pageNum) => {
    if (onPageClick) {
      onPageClick(pageNum);
    }
  };

  return (
    <div className="space-y-4">
      {/* Score Header */}
      <div className="bg-[#f5f5f7] rounded-apple-lg p-5">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-2xl flex items-center justify-center" style={{ backgroundColor: `${config.accent}15` }}>
              <Icon className={`w-5 h-5 ${config.color}`} />
            </div>
            <div>
              <p className="text-[11px] text-[#86868b] uppercase tracking-widest font-medium">Risk Level</p>
              <p className={`text-lg font-bold ${config.color}`}>{riskLevel || 'N/A'}</p>
            </div>
          </div>
          <div className="text-right">
            <p className={`text-3xl font-bold tracking-tight ${config.color}`}>{riskScore?.toFixed(1) ?? '—'}<span className="text-lg">%</span></p>
          </div>
        </div>

        {/* Progress bar */}
        <div className="mt-4 h-1.5 bg-white rounded-full overflow-hidden">
          <div
            className="h-full rounded-full transition-all duration-700 ease-out"
            style={{ width: `${Math.min(riskScore || 0, 100)}%`, backgroundColor: config.accent }}
          />
        </div>
      </div>

      {/* Risk Flags */}
      {riskFlags.length > 0 && (
        <div className="space-y-2">
          <h4 className="text-sm font-semibold text-[#1d1d1f]">Risk Details ({riskFlags.length})</h4>
          {riskFlags.map((flag, i) => {
            const isExpanded = expandedIndex === i;
            const pages = flag.page_numbers || flag.pages || [];

            return (
              <div
                key={i}
                className={`border-l-[3px] ${severityStyles[flag.severity] || severityStyles.medium} rounded-r-apple transition-all duration-200 overflow-hidden`}
              >
                {/* Main Risk Item */}
                <button
                  onClick={() => toggleExpand(i)}
                  className="w-full px-3 py-3 text-left hover:bg-black/2 active:bg-black/3 transition-colors flex items-start justify-between gap-2"
                >
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center justify-between gap-2 mb-1">
                      <p className="text-sm font-medium text-[#1d1d1f] truncate">{flag.description}</p>
                      <span className={`text-[10px] font-semibold uppercase tracking-wider whitespace-nowrap ${
                        flag.severity === 'high' ? 'text-red-600' : flag.severity === 'medium' ? 'text-amber-600' : 'text-green-600'
                      }`}>
                        {flag.severity}
                      </span>
                    </div>
                    <p className="text-xs text-[#6e6e73] line-clamp-2">{flag.suggestion}</p>

                    {/* Page citations */}
                    {pages.length > 0 && (
                      <div className="mt-2 flex flex-wrap gap-1.5">
                        {pages.map((pageNum, idx) => (
                          <button
                            key={idx}
                            onClick={(e) => {
                              e.stopPropagation();
                              handlePageClick(pageNum);
                            }}
                            className="inline-flex items-center gap-1 px-2 py-1 rounded-md bg-black/5 hover:bg-black/10 active:bg-black/15 transition-colors text-[11px] font-medium text-[#1d1d1f]"
                            title={`Navigate to page ${pageNum}`}
                          >
                            <HiDocumentText className="w-3.5 h-3.5" />
                            <span>Page {pageNum}</span>
                          </button>
                        ))}
                      </div>
                    )}
                  </div>

                  <HiChevronDown
                    className={`w-4 h-4 text-[#6e6e73] flex-shrink-0 transition-transform duration-200 ${
                      isExpanded ? 'rotate-180' : ''
                    }`}
                  />
                </button>

                {/* Expanded Details */}
                {isExpanded && flag.affected_clauses && flag.affected_clauses.length > 0 && (
                  <div className="px-3 pb-3 pt-0 border-t border-black/5 space-y-2">
                    <p className="text-xs font-semibold text-[#86868b] uppercase tracking-wide">Affected Clauses</p>
                    {flag.affected_clauses.map((clause, cidx) => (
                      <div key={cidx} className="flex items-start justify-between gap-2 p-2 rounded-md bg-black/3">
                        <div className="flex-1 min-w-0">
                          <p className="text-xs font-medium text-[#1d1d1f] truncate">{clause.type || 'Clause'}</p>
                          {clause.text && <p className="text-xs text-[#6e6e73] line-clamp-2 mt-0.5">{clause.text}</p>}
                        </div>
                        {clause.page_number && (
                          <button
                            onClick={() => handlePageClick(clause.page_number)}
                            className="px-2 py-1 rounded text-[10px] font-medium bg-white/80 hover:bg-white text-[#1d1d1f] whitespace-nowrap transition-colors"
                            title={`View on page ${clause.page_number}`}
                          >
                            Page {clause.page_number}
                          </button>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}

      {riskFlags.length === 0 && riskLevel && (
        <div className="text-center py-6 animate-fade-in">
          <div className="w-10 h-10 mx-auto rounded-2xl bg-green-500/10 flex items-center justify-center mb-2">
            <HiShieldCheck className="w-5 h-5 text-green-600" />
          </div>
          <p className="text-sm text-[#86868b]">No risk flags detected</p>
        </div>
      )}
    </div>
  );
}
