/**
 * Apple-style loading spinner with optional label.
 */
export default function Spinner({ size = 'md', className = '', label = '' }) {
  const sizeClasses = {
    sm: 'w-4 h-4',
    md: 'w-6 h-6',
    lg: 'w-8 h-8',
  };

  return (
    <div className={`flex flex-col items-center justify-center gap-2 ${className}`}>
      <div className={`${sizeClasses[size]} relative`}>
        {[...Array(8)].map((_, i) => (
          <div
            key={i}
            className="absolute w-[2px] h-[25%] bg-[#86868b] rounded-full left-1/2 top-[10%] origin-[50%_140%]"
            style={{
              transform: `rotate(${i * 45}deg)`,
              opacity: 0.15 + (i / 8) * 0.85,
              animationDelay: `${-((8 - i) / 8)}s`,
            }}
          />
        ))}
      </div>
      {label && <span className="text-xs text-[#86868b]">{label}</span>}
    </div>
  );
}

/**
 * Premium document processing loader with animated stages.
 */
export function DocumentProcessingLoader({ step = '', progress = 0 }) {
  const stages = [
    { label: 'Extracting text', icon: '📄', threshold: 15 },
    { label: 'Analyzing structure', icon: '🔍', threshold: 35 },
    { label: 'Generating embeddings', icon: '🧠', threshold: 60 },
    { label: 'Classifying clauses', icon: '⚖️', threshold: 80 },
    { label: 'Calculating risk', icon: '🛡️', threshold: 95 },
    { label: 'Finalizing', icon: '✨', threshold: 100 },
  ];

  const currentStageIdx = stages.findIndex(s => progress < s.threshold);
  const activeStage = currentStageIdx >= 0 ? currentStageIdx : stages.length - 1;

  return (
    <div className="flex flex-col items-center gap-8 py-10 animate-fade-in">
      {/* Animated orb */}
      <div className="relative w-32 h-32">
        {/* Outer ring */}
        <div className="absolute inset-0 rounded-full border-2 border-[#0071e3]/20 animate-[spin_8s_linear_infinite]" />
        {/* Orbiting dot */}
        <div className="absolute inset-[-4px] animate-orbit">
          <div className="w-2.5 h-2.5 rounded-full bg-[#0071e3] shadow-[0_0_12px_rgba(0,113,227,0.6)]" />
        </div>
        {/* Inner glow */}
        <div className="absolute inset-4 rounded-full bg-gradient-to-br from-[#0071e3]/10 to-[#5ac8fa]/10 animate-pulse-slow" />
        {/* Center icon */}
        <div className="absolute inset-0 flex items-center justify-center text-3xl">
          {stages[activeStage]?.icon || '📄'}
        </div>
        {/* Progress ring */}
        <svg className="absolute inset-0 w-full h-full -rotate-90" viewBox="0 0 100 100">
          <circle cx="50" cy="50" r="45" fill="none" stroke="#e8e8ed" strokeWidth="2" />
          <circle
            cx="50" cy="50" r="45" fill="none"
            stroke="#0071e3" strokeWidth="2.5" strokeLinecap="round"
            strokeDasharray={`${2 * Math.PI * 45}`}
            strokeDashoffset={`${2 * Math.PI * 45 * (1 - (progress || 0) / 100)}`}
            className="transition-all duration-700 ease-out"
          />
        </svg>
      </div>

      {/* Status text */}
      <div className="text-center space-y-1.5">
        <p className="text-lg font-semibold text-[#1d1d1f]">
          {step || stages[activeStage]?.label || 'Processing...'}
        </p>
        <p className="text-sm text-[#86868b]">{Math.round(progress)}% complete</p>
      </div>

      {/* Stage indicators */}
      <div className="flex gap-1.5">
        {stages.map((_, i) => (
          <div
            key={i}
            className={`h-1 rounded-full transition-all duration-500 ${
              i < activeStage
                ? 'w-6 bg-[#0071e3]'
                : i === activeStage
                ? 'w-8 bg-[#0071e3] animate-pulse'
                : 'w-4 bg-[#e8e8ed]'
            }`}
          />
        ))}
      </div>

      {/* Tip */}
      <p className="text-xs text-[#86868b] max-w-xs text-center">
        AI is analyzing your document's structure, clauses, and risk profile.
        This usually takes 30–60 seconds.
      </p>
    </div>
  );
}
