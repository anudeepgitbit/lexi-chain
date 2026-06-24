# Context Window Status - Frontend Implementation Guide

## Quick Start

Every API response now includes real-time context window status. Use these fields to:
- Display system health indicators
- Show token usage breakdown
- Warn users when capacity is low
- Optimize user experience

---

## Response Structure

### Chat Response (`/api/analysis/chat`)

```typescript
interface ChatResponse {
  // Original fields
  answer: string;
  citations: Citation[];
  session_id: string;
  translations?: Record<string, TranslationDetail>;
  detected_language?: string;
  verification_id?: string;
  requires_verification: boolean;
  
  // NEW: Context window tracking
  context_window_status: ContextWindowStatus;
  token_metrics: TokenMetrics;
  retrieval_quality: RetrievalQuality;
  chat_history_summarized?: boolean;
  context_summary?: string;
}

interface ContextWindowStatus {
  model: string;                  // "gemini-2.5-flash-lite"
  context_window: number;         // 1000000
  safe_window: number;            // 750000 (75% limit)
  used_tokens: number;            // Tokens used in this request
  remaining_tokens: number;       // Available tokens
  expected_output: number;        // 1024
  available_for_output: number;   // Remaining for answer
  window_fill_percentage: number; // 0-100%
  status: "HEALTHY" | "WARNING" | "CRITICAL";
  timestamp: string;              // ISO datetime
}

interface TokenMetrics {
  system_prompt: number;          // System instructions: ~200
  chat_history: number;           // Previous messages: ~150
  query: number;                  // User query: ~45
  context_chunks: number;         // Retrieved docs: ~620
  query_template: number;         // Structure overhead: ~750
  answer: number;                 // Generated response: ~340
  total: number;                  // Sum of all: ~2105
}

interface RetrievalQuality {
  chunks_retrieved: number;           // 5 chunks from vector store
  chunks_used_for_generation: number; // 3 actually used
  retrieval_method: "semantic" | "keyword" | "mmr" | "hybrid";
  query_complexity?: "simple" | "moderate" | "complex";
}
```

---

## Display Status Indicator

### Simple Status Badge

```jsx
function ContextWindowBadge({ status }) {
  const statusConfig = {
    HEALTHY: { 
      icon: "✅", 
      color: "green", 
      label: "Healthy",
      tooltip: "All systems nominal"
    },
    WARNING: { 
      icon: "⚠️", 
      color: "yellow", 
      label: "Warning",
      tooltip: "Moderate load - consider wrapping up"
    },
    CRITICAL: { 
      icon: "🔴", 
      color: "red", 
      label: "Critical",
      tooltip: "High load - operation may be slow"
    }
  };

  const config = statusConfig[status.status];
  
  return (
    <div className={`status-badge ${config.color}`}>
      {config.icon} {config.label}
      <span className="tooltip">{config.tooltip}</span>
    </div>
  );
}
```

---

## Display Token Breakdown

### Token Usage Details

```jsx
function TokenMetricsPanel({ metrics, windowStatus }) {
  // Calculate percentages for visualization
  const totalUsed = windowStatus.used_tokens;
  const safeLimit = windowStatus.safe_window;
  const fillPercent = (totalUsed / safeLimit * 100).toFixed(1);

  const items = [
    { label: "System Prompt", tokens: metrics.system_prompt, color: "#4CAF50" },
    { label: "Chat History", tokens: metrics.chat_history, color: "#2196F3" },
    { label: "User Query", tokens: metrics.query, color: "#FF9800" },
    { label: "Document Context", tokens: metrics.context_chunks, color: "#9C27B0" },
    { label: "Overhead", tokens: metrics.query_template, color: "#795548" },
    { label: "Answer", tokens: metrics.answer, color: "#F44336" },
  ];

  return (
    <div className="token-metrics">
      <div className="header">
        <h3>Token Usage</h3>
        <span className="usage-stat">
          {windowStatus.used_tokens.toLocaleString()} / {safeLimit.toLocaleString()} tokens
          <strong>{fillPercent}%</strong>
        </span>
      </div>

      {/* Progress bar */}
      <div className="progress-bar">
        <div 
          className="fill" 
          style={{
            width: `${fillPercent}%`,
            backgroundColor: getColorByFill(fillPercent)
          }}
        />
      </div>

      {/* Token breakdown */}
      <div className="breakdown">
        {items.map(item => (
          <div key={item.label} className="item">
            <span className="label">{item.label}</span>
            <div className="bar-small" style={{ backgroundColor: item.color }}>
              <span className="value">{item.tokens}</span>
            </div>
          </div>
        ))}
      </div>

      {/* Remaining capacity */}
      <div className="footer">
        <span>Remaining: {windowStatus.remaining_tokens.toLocaleString()} tokens</span>
        <span>Available for output: {windowStatus.available_for_output.toLocaleString()}</span>
      </div>
    </div>
  );
}

function getColorByFill(percent) {
  if (percent <= 70) return "#4CAF50"; // Green
  if (percent <= 90) return "#FF9800"; // Orange
  return "#F44336"; // Red
}
```

---

## Display Retrieval Quality

### Retrieval Metrics

```jsx
function RetrievalQualityPanel({ quality }) {
  const usageRatio = (
    quality.chunks_used_for_generation / 
    quality.chunks_retrieved * 100
  ).toFixed(1);

  return (
    <div className="retrieval-quality">
      <div className="metric">
        <label>Chunks Retrieved</label>
        <value>{quality.chunks_retrieved}</value>
      </div>
      
      <div className="metric">
        <label>Chunks Used</label>
        <value>{quality.chunks_used_for_generation}</value>
      </div>

      <div className="metric">
        <label>Efficiency</label>
        <value>{usageRatio}%</value>
        <mini-bar width={usageRatio} />
      </div>

      <div className="metric">
        <label>Method</label>
        <value className={`method-${quality.retrieval_method}`}>
          {quality.retrieval_method}
        </value>
      </div>

      {quality.query_complexity && (
        <div className="metric">
          <label>Query Complexity</label>
          <value className={`complexity-${quality.query_complexity}`}>
            {quality.query_complexity}
          </value>
        </div>
      )}
    </div>
  );
}
```

---

## Handle Status Changes

### Warn Before Critical

```jsx
function ChatMessage({ response, onWarning }) {
  useEffect(() => {
    const status = response.context_window_status;

    if (status.status === "WARNING") {
      onWarning({
        type: "moderate_load",
        message: `System load is moderate (${status.window_fill_percentage.toFixed(1)}% capacity). Consider wrapping up soon.`,
      });
    } else if (status.status === "CRITICAL") {
      onWarning({
        type: "high_load",
        message: `System is at high capacity (${status.window_fill_percentage.toFixed(1)}%). New operations may be slow or fail.`,
        severity: "error",
      });
    }
  }, [response.context_window_status]);

  return (
    <div className="message-response">
      {response.answer}
      <ContextWindowBadge status={response.context_window_status} />
    </div>
  );
}
```

---

## Monitor System Health

### Before Large Operations

```jsx
async function checkSystemHealth() {
  const response = await fetch('/api/analysis/context-window/status', {
    headers: { 'Authorization': `Bearer ${token}` }
  });
  
  const health = await response.json();
  const { status, available_models, system_health } = health;

  // Decide whether to proceed
  if (status.status === "HEALTHY") {
    return true; // Proceed
  } else if (status.status === "WARNING") {
    // Warn but allow
    showWarning(system_health.recommendation);
    return confirm("Proceed anyway?");
  } else {
    // Block operation
    showError(system_health.recommendation);
    return false;
  }
}

// Usage
async function startComparison() {
  const canProceed = await checkSystemHealth();
  if (canProceed) {
    performComparison();
  }
}
```

---

## Store Metrics (Optional)

### Track Usage Over Time

```jsx
function storeMetrics(chatId, response) {
  const metrics = {
    chatId,
    timestamp: new Date(response.context_window_status.timestamp),
    tokens: {
      used: response.context_window_status.used_tokens,
      remaining: response.context_window_status.remaining_tokens,
      fillPercent: response.context_window_status.window_fill_percentage,
    },
    breakdown: response.token_metrics,
    retrieval: response.retrieval_quality,
  };

  // Store in database or local storage
  db.metrics.insert(metrics);
}

// Later: Generate analytics
async function getTokenUsageStats(userId) {
  const metrics = await db.metrics
    .find({ userId })
    .sort({ timestamp: -1 });

  return {
    averageTokensPerRequest: avg(metrics.map(m => m.tokens.used)),
    maxFillPercentage: max(metrics.map(m => m.tokens.fillPercent)),
    totalRequests: metrics.length,
  };
}
```

---

## Handle History Summarization

### When Chat History Gets Compressed

```jsx
function ChatHistory({ chat, response }) {
  if (response.chat_history_summarized) {
    return (
      <div className="chat-history">
        <div className="notice">
          ℹ️ Chat history was summarized due to capacity constraints
        </div>
        
        {response.context_summary && (
          <details className="summary">
            <summary>View conversation summary</summary>
            <pre>{response.context_summary}</pre>
          </details>
        )}

        <div className="messages">
          {chat.messages.map(msg => (
            <Message key={msg.id} message={msg} />
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="chat-history">
      {chat.messages.map(msg => (
        <Message key={msg.id} message={msg} />
      ))}
    </div>
  );
}
```

---

## CSS Classes Reference

```css
/* Status badge colors */
.status-badge.green {
  background-color: #4CAF50;
  color: white;
}

.status-badge.yellow {
  background-color: #FF9800;
  color: white;
}

.status-badge.red {
  background-color: #F44336;
  color: white;
}

/* Token metrics */
.token-metrics {
  padding: 16px;
  border: 1px solid #ddd;
  border-radius: 4px;
  background: #f9f9f9;
}

.progress-bar {
  height: 24px;
  background: #eee;
  border-radius: 12px;
  overflow: hidden;
  margin: 12px 0;
}

.progress-bar .fill {
  height: 100%;
  transition: width 0.3s ease;
}

/* Method badges */
.method-semantic { background: #E3F2FD; color: #1976D2; }
.method-keyword { background: #F3E5F5; color: #7B1FA2; }
.method-mmr { background: #E8F5E9; color: #388E3C; }
.method-hybrid { background: #FFF3E0; color: #F57C00; }

.complexity-simple { background: #C8E6C9; color: #2E7D32; }
.complexity-moderate { background: #FFE0B2; color: #F57F17; }
.complexity-complex { background: #FFCDD2; color: #C62828; }
```

---

## API Response Examples

### Healthy Response
```json
{
  "context_window_status": {
    "status": "HEALTHY",
    "window_fill_percentage": 18.5,
    "used_tokens": 138750,
    "remaining_tokens": 611250
  }
}
```

### Warning Response
```json
{
  "context_window_status": {
    "status": "WARNING",
    "window_fill_percentage": 75.3,
    "used_tokens": 564750,
    "remaining_tokens": 185250,
    "chat_history_summarized": true
  }
}
```

### Critical Response
```json
{
  "context_window_status": {
    "status": "CRITICAL",
    "window_fill_percentage": 92.1,
    "used_tokens": 690750,
    "remaining_tokens": 59250
  }
}
```

---

## Summary

- 📊 **Always have context metrics** in response
- 🎨 **Display status visually** with colors
- 📈 **Show token breakdown** for transparency
- ⚠️ **Warn at WARNING level** (70-90%)
- 🚫 **Block at CRITICAL level** (>90%)
- 💾 **Optionally store metrics** for analytics
- 📋 **Handle summarization** gracefully

Everything is automatic - no additional API calls needed!
