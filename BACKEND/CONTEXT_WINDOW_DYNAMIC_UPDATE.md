# Dynamic Context Window Status Updates

## Overview

Updated LexiChain system to include **real-time, dynamic context window status tracking** for every user request and response. This ensures complete transparency into token usage, remaining capacity, and system health across all operations.

---

## What Changed

### 1. **New Schema Models** (`app/schemas/schemas.py`)

#### `ContextWindowStatus` Model
Tracks real-time context window metrics for every request:

```python
class ContextWindowStatus(BaseModel):
    model: str                              # Current LLM model
    context_window: int                     # Total context limit
    safe_window: int                        # 75% safety threshold
    used_tokens: int                        # Tokens used in request
    remaining_tokens: int                   # Available in safe window
    expected_output: int                    # Output tokens budget
    available_for_output: int               # Ready for generation
    window_fill_percentage: float           # % of safe window used
    status: str                             # HEALTHY|WARNING|CRITICAL
    timestamp: str                          # ISO timestamp
```

**Status Levels:**
- 🟢 **HEALTHY**: 0-70% utilization → Normal operations
- 🟡 **WARNING**: 70-90% utilization → Optimize inputs
- 🔴 **CRITICAL**: >90% utilization → Emergency compression

#### `TokenMetrics` Model
Detailed breakdown of all token categories:

```python
class TokenMetrics(BaseModel):
    system_prompt: int          # System instructions
    chat_history: int           # Conversation history
    query: int                  # User query
    context_chunks: int         # Retrieved document chunks
    query_template: int         # Structural overhead
    answer: int                 # Generated response
    total: int                  # Sum of all tokens
```

#### `RetrievalQuality` Model
Metadata about retrieval performance:

```python
class RetrievalQuality(BaseModel):
    chunks_retrieved: int           # Total from vector store
    chunks_used_for_generation: int # Actually used in LLM prompt
    retrieval_method: str           # semantic|keyword|mmr|hybrid
    query_complexity: str           # simple|moderate|complex
```

---

### 2. **Enhanced ChatResponse** (`app/schemas/schemas.py`)

Updated to include comprehensive context window tracking:

```python
class ChatResponse(BaseModel):
    # Original fields
    answer: str
    citations: List[Citation]
    session_id: str
    translations: Optional[Dict[str, TranslationDetail]]
    detected_language: Optional[str]
    verification_id: Optional[str]
    requires_verification: bool
    verification_status: Optional[str]
    
    # NEW: Dynamic context window tracking
    context_window_status: ContextWindowStatus  # Real-time window status
    token_metrics: TokenMetrics                 # Detailed token breakdown
    retrieval_quality: RetrievalQuality         # Retrieval performance
    chat_history_summarized: Optional[bool]     # Was history compressed?
    context_summary: Optional[str]              # Summary if compressed
```

**Every chat response now includes:**
- Exact tokens used (query, context, answer)
- Remaining capacity for future requests
- Status indicators for system health
- Retrieval efficiency metrics

---

### 3. **Enhanced ComparisonResponse** (`app/schemas/schemas.py`)

Added context window tracking to comparison operations:

```python
class ComparisonResponse(BaseModel):
    results: List[ComparisonResult]
    # NEW: Context window and token tracking
    context_window_status: Optional[ContextWindowStatus]
    token_metrics: Optional[TokenMetrics]
    retrieval_quality: Optional[RetrievalQuality]
```

---

### 4. **Updated API Endpoints**

#### **POST /api/analysis/chat**
Returns `ChatResponse` with dynamic context window status:

**Response includes:**
```json
{
  "answer": "...",
  "citations": [...],
  "context_window_status": {
    "model": "gemini-2.5-flash-lite",
    "context_window": 1000000,
    "safe_window": 750000,
    "used_tokens": 145230,
    "remaining_tokens": 604770,
    "window_fill_percentage": 19.4,
    "status": "HEALTHY",
    "timestamp": "2025-05-15T10:30:00Z"
  },
  "token_metrics": {
    "system_prompt": 200,
    "chat_history": 150,
    "query": 45,
    "context_chunks": 620,
    "query_template": 750,
    "answer": 340,
    "total": 2105
  },
  "retrieval_quality": {
    "chunks_retrieved": 5,
    "chunks_used_for_generation": 3,
    "retrieval_method": "hybrid",
    "query_complexity": "moderate"
  }
}
```

#### **NEW: GET /api/analysis/context-window/status**
Real-time context window monitoring endpoint:

**Purpose:** Monitor system health and plan operations

**Returns:**
```json
{
  "status": {
    "model": "gemini-2.5-flash-lite",
    "status": "HEALTHY",
    "window_fill_percentage": 19.4,
    "remaining_tokens": 604770
  },
  "available_models": [
    {
      "name": "gemini-2.5-flash-lite",
      "type": "gemini",
      "priority": 0
    },
    {
      "name": "gemini-2.0-flash",
      "type": "gemini",
      "priority": 1
    }
  ],
  "system_health": {
    "primary_model": "gemini-2.5-flash-lite",
    "status": "HEALTHY",
    "recommendation": "All systems nominal. Ready for complex operations."
  }
}
```

#### **POST /api/comparison/compare**
Updated to include context window status:

**Now returns:**
```json
{
  "results": [...],
  "context_window_status": {...},
  "token_metrics": {...},
  "retrieval_quality": {...}
}
```

---

### 5. **Updated RAG Service** (`app/services/rag.py`)

#### Token Breakdown Enhanced
Added `answer` token count to tracking:

```python
# Before: context_token_breakdown didn't include answer tokens
# After: Now includes exact answer tokens
context_token_breakdown = {
    "system_prompt": 200,
    "chat_history": 150,
    "chunks": 620,
    "query_template": 750,
    "answer": 340,      # NEW: Actual answer tokens
    "total": 2660       # Updated with answer
}
```

#### Window Status Calculation
Every request now calculates:
1. **Initial tokens**: System prompt + query + overhead
2. **Context tokens**: Chunks + chat history
3. **Answer tokens**: Actual generation output
4. **Total tokens**: Sum of all components
5. **Window fill %**: (used_tokens / safe_window) × 100
6. **Status**: Determined by fill percentage

#### Both `rag_query()` and `compare_documents()` Return:
```python
{
    "answer": str,
    "citations": List[dict],
    "tokens_used": int,
    "window_info": {
        "model": str,
        "context_window": int,
        "safe_window": int,
        "used_tokens": int,
        "remaining_tokens": int,
        "window_fill_percentage": float,
        "status": str
    },
    "token_breakdown": {
        "system_prompt": int,
        "chat_history": int,
        "chunks": int,
        "query_template": int,
        "answer": int,      # NEW
        "total": int
    },
    "retrieval_quality": {
        "chunks_retrieved": int,
        "chunks_used_for_generation": int,
        "retrieval_method": str,
        "query_complexity": str
    }
}
```

---

### 6. **Updated Analysis API** (`app/api/analysis.py`)

#### Enhanced Chat Endpoint
Now extracts and includes context window metrics:

```python
# Extract window info from RAG result
window_info = result.get("window_info", {})
context_window_status = ContextWindowStatus(
    model=window_info.get("model", "gemini-2.5-flash-lite"),
    context_window=window_info.get("context_window", 1000000),
    safe_window=window_info.get("safe_window", 750000),
    used_tokens=window_info.get("used_tokens", 0),
    remaining_tokens=window_info.get("remaining_tokens", 0),
    window_fill_percentage=window_info.get("window_fill_percentage", 0),
    status=window_info.get("status", "UNKNOWN"),
    timestamp=datetime.now(timezone.utc).isoformat(),
)

# Extract token metrics
token_metrics = TokenMetrics(
    system_prompt=token_breakdown.get("system_prompt", 0),
    chat_history=token_breakdown.get("chat_history", 0),
    query=token_breakdown.get("query", 0),
    context_chunks=token_breakdown.get("chunks", 0),
    query_template=token_breakdown.get("query_template", 0),
    answer=token_breakdown.get("answer", 0),
    total=token_breakdown.get("total", 0),
)

# Return enhanced response
return ChatResponse(
    answer=answer_text,
    citations=citations,
    session_id=str(session.id),
    context_window_status=context_window_status,
    token_metrics=token_metrics,
    retrieval_quality=retrieval_quality,
    chat_history_summarized=result.get("chat_history_summarized", False),
    context_summary=result.get("context_summary"),
)
```

#### New Context Window Monitoring Endpoint
```python
@router.get("/context-window/status")
async def get_context_window_status(user: User = Depends(get_current_user)):
    """Get current context window status and system health metrics."""
    # Returns real-time status for monitoring
```

---

### 7. **Updated Comparison API** (`app/api/comparison.py`)

Extracts window info from compare_documents result:

```python
# Extract window info from first result
window_info = raw_results[0].get("window_info", {})
context_window_status = ContextWindowStatus(
    model=window_info.get("model", "gemini-2.5-flash-lite"),
    context_window=window_info.get("context_window", 1000000),
    used_tokens=window_info.get("used_tokens", 0),
    remaining_tokens=window_info.get("remaining_tokens", 0),
    window_fill_percentage=window_info.get("window_fill_percentage", 0),
    status=window_info.get("status", "UNKNOWN"),
    timestamp=datetime.now(timezone.utc).isoformat(),
)

return ComparisonResponse(
    results=results,
    context_window_status=context_window_status,
    token_metrics=token_metrics,
    retrieval_quality=retrieval_quality,
)
```

---

## How It Works

### Every Chat Request:
```
1. Query arrives at /api/analysis/chat
2. RAG pipeline calculates:
   - Query tokens
   - System prompt tokens
   - Retrieved chunk tokens
   - Chat history tokens
   - Expected output tokens
3. Generates response and counts actual answer tokens
4. Creates ContextWindowStatus snapshot
5. Returns response with all metrics
6. Frontend displays context status to user
```

### Real-Time Monitoring:
```
Frontend can call GET /api/analysis/context-window/status
- Check system health before large operations
- Display status indicator to user
- Warn if approaching capacity
- Recommend actions based on fill level
```

### Status Indicators:
```
HEALTHY (0-70%)
├─ Use last 4 messages normally
├─ Optimal performance
└─ Ready for any operation

WARNING (70-90%)
├─ Summarize old messages
├─ Focus on current inquiry
└─ Recommend finishing session soon

CRITICAL (>90%)
├─ Emergency compression
├─ Minimal context kept
└─ Immediate action needed
```

---

## Benefits

✅ **Complete Transparency**
- Users see exactly how tokens are used
- No hidden calculations or black boxes

✅ **Proactive Management**
- Monitor window status in real-time
- Plan operations based on capacity

✅ **Better Debugging**
- Detailed token breakdown helps identify issues
- Retrieval quality metrics show efficiency

✅ **System Health Monitoring**
- Track LLM utilization across all users
- Identify capacity constraints

✅ **Improved User Experience**
- Display status indicators in UI
- Warn before hitting limits
- Recommendations for optimization

---

## Frontend Integration

### Display Context Status
```javascript
// Show status indicator
const status = response.context_window_status;

if (status.status === "HEALTHY") {
  showGreen("✅ Plenty of capacity");
} else if (status.status === "WARNING") {
  showYellow("⚠️ Moderate load");
} else {
  showRed("🔴 High load");
}

// Show token metrics
console.log(`Tokens used: ${status.used_tokens}`);
console.log(`Remaining: ${status.remaining_tokens}`);
console.log(`Fill: ${status.window_fill_percentage}%`);
```

### Monitor System Health
```javascript
// Check status before operations
const health = await fetch('/api/analysis/context-window/status');
const status = await health.json();

if (status.system_health.status === "HEALTHY") {
  // Proceed with operation
} else {
  // Show warning or queue operation
}
```

---

## Files Modified

1. **app/schemas/schemas.py**
   - Added `ContextWindowStatus`
   - Added `TokenMetrics`
   - Added `RetrievalQuality`
   - Updated `ChatResponse`
   - Updated `ComparisonResponse`

2. **app/services/rag.py**
   - Updated `rag_query()` to include `answer` in token_breakdown
   - Updated `compare_documents()` to include `answer` in token_breakdown
   - Existing window tracking now exposed in responses

3. **app/api/analysis.py**
   - Imported new schemas
   - Updated chat endpoint to extract and return window info
   - Added new `/context-window/status` endpoint

4. **app/api/comparison.py**
   - Imported new schemas
   - Updated compare endpoint to extract and return window info

---

## Next Steps for Frontend

1. **Display context status** in chat responses
2. **Show token breakdown** in details panel
3. **Add status indicator** (✅/⚠️/🔴) to UI
4. **Create status monitor** page
5. **Warn users** when approaching capacity
6. **Store metrics** for analytics/reporting

---

## Example Response Structure

```json
{
  "answer": "Based on the payment clause...",
  "citations": [
    {
      "doc_name": "Service Agreement",
      "page_number": 3,
      "clause_text": "Payment shall be due within 30 days..."
    }
  ],
  "session_id": "sess_123abc",
  "context_window_status": {
    "model": "gemini-2.5-flash-lite",
    "context_window": 1000000,
    "safe_window": 750000,
    "used_tokens": 2105,
    "remaining_tokens": 747895,
    "expected_output": 1024,
    "available_for_output": 746871,
    "window_fill_percentage": 0.28,
    "status": "HEALTHY",
    "timestamp": "2025-05-15T14:32:10.123456Z"
  },
  "token_metrics": {
    "system_prompt": 200,
    "chat_history": 150,
    "query": 45,
    "context_chunks": 620,
    "query_template": 750,
    "answer": 340,
    "total": 2105
  },
  "retrieval_quality": {
    "chunks_retrieved": 5,
    "chunks_used_for_generation": 3,
    "retrieval_method": "hybrid",
    "query_complexity": "moderate"
  }
}
```

---

## Testing

### Test Token Accounting
```bash
# Check that token_breakdown["total"] == context_window_status["used_tokens"]
assert response.token_metrics.total == response.context_window_status.used_tokens
```

### Test Status Levels
```bash
# HEALTHY: fill < 70%
assert response.context_window_status.status == "HEALTHY"
assert response.context_window_status.window_fill_percentage < 70

# WARNING: 70 <= fill < 90%
assert response.context_window_status.status == "WARNING"
assert 70 <= response.context_window_status.window_fill_percentage < 90

# CRITICAL: fill >= 90%
assert response.context_window_status.status == "CRITICAL"
assert response.context_window_status.window_fill_percentage >= 90
```

---

## Summary

The system now provides **complete visibility** into context window usage on every request. Users and administrators can:

- 📊 **See exact token usage** for each component
- 📈 **Monitor system health** in real-time
- 🎯 **Make informed decisions** about operations
- ⚠️ **Get warned** before hitting limits
- 📉 **Optimize performance** based on metrics

All of this information flows automatically with every API response, requiring no additional calls or configuration.
