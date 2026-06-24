import { HiDocumentText, HiCheckCircle, HiTag } from 'react-icons/hi';

export default function ClausePanel({ clauses = [] }) {
  const clauseTypes = [...new Set(clauses.map((c) => c.type))];

  const typeColors = {
    Termination: 'bg-red-500/10 text-red-600',
    'Auto-Renewal': 'bg-orange-500/10 text-orange-600',
    Confidentiality: 'bg-purple-500/10 text-purple-600',
    Indemnity: 'bg-amber-500/10 text-amber-600',
    'Intellectual Property': 'bg-[#0071e3]/10 text-[#0071e3]',
    'Governing Law': 'bg-green-500/10 text-green-600',
    'Non-Compete': 'bg-pink-500/10 text-pink-600',
    Payment: 'bg-emerald-500/10 text-emerald-600',
    'Limitation of Liability': 'bg-amber-500/10 text-amber-700',
    'Force Majeure': 'bg-teal-500/10 text-teal-600',
    'Dispute Resolution': 'bg-indigo-500/10 text-indigo-600',
    Warranty: 'bg-cyan-500/10 text-cyan-600',
    Assignment: 'bg-violet-500/10 text-violet-600',
    'Data Protection': 'bg-blue-500/10 text-blue-600',
    Insurance: 'bg-lime-500/10 text-lime-700',
    Other: 'bg-[#f5f5f7] text-[#6e6e73]',
  };

  if (clauses.length === 0) {
    return (
      <div className="text-center py-12 animate-fade-in">
        <div className="w-12 h-12 mx-auto rounded-2xl bg-[#f5f5f7] flex items-center justify-center mb-3">
          <HiDocumentText className="w-6 h-6 text-[#86868b]" />
        </div>
        <p className="text-sm text-[#86868b]">No clauses extracted yet</p>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <h3 className="text-sm font-semibold text-[#1d1d1f] flex items-center gap-2">
        <HiTag className="w-4 h-4 text-[#0071e3]" />
        Detected Clauses ({clauses.length})
      </h3>

      {/* Clause type summary */}
      <div className="flex flex-wrap gap-1.5">
        {clauseTypes.map((type) => (
          <span
            key={type}
            className={`text-[11px] px-2.5 py-1 rounded-full font-medium ${typeColors[type] || typeColors.Other}`}
          >
            {type} ({clauses.filter((c) => c.type === type).length})
          </span>
        ))}
      </div>

      {/* Clause cards */}
      <div className="space-y-2 max-h-[400px] overflow-y-auto pr-1">
        {clauses.map((clause, i) => (
          <div key={i} className="bg-[#f5f5f7] rounded-apple p-3 hover:bg-[#ececf0] transition-colors">
            <div className="flex items-center justify-between mb-1.5">
              <span className={`text-[11px] px-2 py-0.5 rounded-full font-medium ${typeColors[clause.type] || typeColors.Other}`}>
                {clause.type}
              </span>
              <span className="text-[11px] text-[#86868b]">p.{clause.page_number || '?'}</span>
            </div>
            <p className="text-xs text-[#6e6e73] leading-relaxed line-clamp-3">{clause.text}</p>
            <div className="flex items-center justify-between mt-2">
              <span className="text-[10px] text-[#86868b] capitalize">via {clause.source}</span>
              <span className="text-[10px] text-[#86868b]">{Math.round((clause.confidence || 0) * 100)}%</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
