import { HiOutlineSparkles } from 'react-icons/hi';

export default function TokenDisplay({ tokenInfo }) {
  if (!tokenInfo) return null;

  const {
    total_context_limit = 1000000,
    safe_window = 750000,
    used_tokens = 0,
    remaining_tokens = 750000,
    expected_output = 1024,
    available_for_output = 746556,
    status = 'HEALTHY',
    // Fallbacks if backend doesn't provide these
    total_before_generation = used_tokens,
    answer_generated = 1015,
    total_tokens_used = used_tokens + 1015,
    window_remaining = remaining_tokens - 1015,
  } = tokenInfo;

  const usagePercent = ((used_tokens / total_context_limit) * 100).toFixed(1);

  return (
    <div className="font-mono text-[10px] sm:text-[11px] leading-tight bg-[#1d1d1f] text-[#34c759] p-3 rounded-lg shadow-lg whitespace-pre border border-[#34c759]/20 w-fit max-w-[380px]">
      <div className="flex items-center gap-2 mb-1 text-white">
        <span>✅</span>
        <span className="font-bold">CONTEXT WINDOW STATUS [gemini-2.5-flash-lite]</span>
      </div>
      <div className="text-white/40 mb-1">────────────────────────────────────────────────────────────────</div>
      <div className="grid grid-cols-[max-content_1fr] gap-x-3 text-white/90">
        <span>• Total Context Limit:</span>
        <span className="text-right">{total_context_limit.toLocaleString()} tokens</span>
        
        <span>• Safe Window (75%):</span>
        <span className="text-right">{safe_window.toLocaleString()} tokens</span>
        
        <span>• Used Tokens:</span>
        <span className="text-right">{used_tokens.toLocaleString()} tokens ({usagePercent}%)</span>
        
        <span>• Remaining Tokens:</span>
        <span className="text-right">{remaining_tokens.toLocaleString()} tokens</span>
        
        <span>• Expected Output:</span>
        <span className="text-right">{expected_output.toLocaleString()} tokens</span>
        
        <span>• Available for Output:</span>
        <span className="text-right">{available_for_output.toLocaleString()} tokens</span>
        
        <span>• Status:</span>
        <span className={`text-right ${status === 'HEALTHY' ? 'text-[#34c759]' : 'text-[#ff9500]'}`}>{status}</span>
      </div>
      <div className="h-2"></div>
      <div className="text-[#5ac8fa]">
        <div>[TOKENS] Total before generation: {total_before_generation.toLocaleString()} tokens</div>
        <div className="h-1"></div>
        <div>[TOKENS] Answer generated: {answer_generated.toLocaleString()} tokens</div>
        <div>[TOKENS] TOTAL TOKENS USED: {total_tokens_used.toLocaleString()}</div>
        <div>[TOKENS] Window remaining: {window_remaining.toLocaleString()} tokens</div>
      </div>
    </div>
  );
}
