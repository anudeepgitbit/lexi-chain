import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

export default function ComparisonTable({ results = [], summaryOnly = false }) {
  if (results.length === 0) {
    return (
      <div className="text-center py-12 animate-fade-in">
        <div className="w-12 h-12 mx-auto rounded-2xl bg-[#f5f5f7] flex items-center justify-center mb-3">
          <span className="text-xl">📊</span>
        </div>
        <p className="text-sm text-[#86868b]">Select documents and aspects to compare.</p>
      </div>
    );
  }

  const docNames = results[0]?.doc_results?.map((r) => r.doc_name) || [];

  // When summaryOnly, skip the table and just render AI summaries
  if (summaryOnly) {
    return (
      <div className="space-y-3">
        {results
          .filter((r) => r.summary)
          .map((result, i) => (
            <div
              key={i}
              className="bg-gradient-to-br from-[#0071e3]/5 to-[#0071e3]/[0.02] rounded-apple p-4 border border-[#0071e3]/10"
            >
              <p className="text-[10px] font-semibold text-[#0071e3] uppercase tracking-wider mb-2 flex items-center gap-1.5">
                <span className="w-1 h-1 rounded-full bg-[#0071e3]" />
                AI Analysis
              </p>
              <div className="prose prose-sm max-w-none prose-headings:text-[#1d1d1f] prose-headings:text-sm prose-headings:font-semibold prose-p:text-[#1d1d1f] prose-p:leading-relaxed prose-p:text-[13px] prose-strong:text-[#1d1d1f] prose-code:bg-[#f5f5f7] prose-code:px-1.5 prose-code:py-0.5 prose-code:rounded-md prose-code:text-xs prose-code:text-[#1d1d1f] prose-pre:bg-[#f5f5f7] prose-pre:border prose-pre:border-[#e8e8ed] prose-pre:rounded-apple prose-a:text-[#0071e3] prose-li:text-[#1d1d1f] prose-li:text-[13px] prose-table:text-sm prose-th:text-left prose-th:p-2 prose-th:bg-[#f5f5f7] prose-td:p-2 prose-td:border-t prose-td:border-[#e8e8ed] prose-ul:my-1 prose-ol:my-1 prose-li:my-0.5">
                <ReactMarkdown remarkPlugins={[remarkGfm]}>{result.summary}</ReactMarkdown>
              </div>
            </div>
          ))}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Side-by-side table */}
      <div className="overflow-x-auto rounded-apple-lg border border-[#e8e8ed]">
        <table className="w-full border-collapse">
          <thead>
            <tr className="bg-[#f5f5f7]">
              <th className="text-left p-4 text-[11px] font-semibold text-[#86868b] uppercase tracking-widest min-w-[140px]">Aspect</th>
              {docNames.map((name, i) => (
                <th key={i} className="text-left p-4 text-[11px] font-semibold text-[#86868b] uppercase tracking-widest min-w-[240px]">
                  <div className="flex items-center gap-2">
                    <span className="w-2.5 h-2.5 rounded-full flex-shrink-0" style={{ background: ['#0071e3', '#ff9500', '#34c759'][i] || '#86868b' }} />
                    <span className="truncate">{name}</span>
                  </div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {results.map((result, i) => (
              <tr
                key={i}
                className={`border-t border-[#e8e8ed] hover:bg-[#f5f5f7]/50 transition-colors ${i % 2 === 0 ? '' : 'bg-[#fafafa]'} animate-slide-up`}
                style={{ animationDelay: `${i * 100}ms`, animationFillMode: 'both' }}
              >
                <td className="p-4 text-sm font-semibold text-[#0071e3] capitalize align-top whitespace-normal break-words">
                  {result.aspect?.replace(/_/g, ' ')}
                </td>
                {result.doc_results?.map((doc, j) => (
                  <td key={j} className="p-4 text-sm align-top whitespace-normal break-words">
                    {doc.finding === 'Not mentioned' ? (
                      <span className="inline-flex items-center gap-2 text-[#86868b] italic text-xs bg-[#f5f5f7] px-3 py-2 rounded-full">
                        <span className="w-1.5 h-1.5 rounded-full bg-[#d2d2d7] flex-shrink-0" />
                        Not mentioned
                      </span>
                    ) : (
                        <div className="space-y-2">
                          <p className="text-[#1d1d1f] leading-relaxed text-sm">{doc.finding}</p>
                        {doc.page && (
                            <span className="inline-block text-[10px] text-[#86868b] bg-[#f5f5f7] px-2.5 py-1 rounded-full border border-[#e8e8ed]">
                              Page {doc.page}
                            </span>
                        )}
                      </div>
                    )}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* AI Summaries with Markdown */}
      {results.filter((r) => r.summary).length > 0 && (
        <div className="space-y-4">
          <h4 className="text-sm font-semibold text-[#1d1d1f] flex items-center gap-2">
            <span className="w-5 h-5 rounded-md bg-[#0071e3]/10 flex items-center justify-center text-[10px]">✨</span>
            AI Comparison Summary
          </h4>
          {results
            .filter((r) => r.summary)
            .map((result, i) => (
              <div
                key={i}
                className="bg-gradient-to-br from-[#0071e3]/5 to-[#0071e3]/[0.02] rounded-apple-lg p-5 border border-[#0071e3]/10 animate-slide-up"
                style={{ animationDelay: `${(results.length + i) * 100}ms`, animationFillMode: 'both' }}
              >
                <p className="text-xs font-semibold text-[#0071e3] capitalize mb-3 flex items-center gap-1.5">
                  <span className="w-1.5 h-1.5 rounded-full bg-[#0071e3]" />
                  {result.aspect?.replace(/_/g, ' ')}
                </p>
                <div className="prose prose-sm max-w-none prose-headings:text-[#1d1d1f] prose-headings:text-sm prose-headings:font-semibold prose-p:text-[#1d1d1f] prose-p:leading-relaxed prose-p:whitespace-normal prose-p:break-words prose-strong:text-[#1d1d1f] prose-code:bg-[#f5f5f7] prose-code:px-1.5 prose-code:py-0.5 prose-code:rounded-md prose-code:text-xs prose-code:text-[#1d1d1f] prose-pre:bg-[#f5f5f7] prose-pre:border prose-pre:border-[#e8e8ed] prose-pre:rounded-apple prose-pre:whitespace-pre-wrap prose-pre:word-break prose-pre:overflow-x-auto prose-a:text-[#0071e3] prose-li:text-[#1d1d1f] prose-li:whitespace-normal prose-li:break-words prose-table:text-sm prose-th:text-left prose-th:p-2 prose-th:bg-[#f5f5f7] prose-td:p-2 prose-td:border-t prose-td:border-[#e8e8ed] prose-ul:my-1 prose-ol:my-1 prose-li:my-0.5">
                  <ReactMarkdown remarkPlugins={[remarkGfm]}>{result.summary}</ReactMarkdown>
                </div>
              </div>
            ))}
        </div>
      )}
    </div>
  );
}
