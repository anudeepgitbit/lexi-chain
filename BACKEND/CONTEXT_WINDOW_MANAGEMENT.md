# Context Window Management Guide

## Overview

LexiChain now includes comprehensive context window management that:

✅ **Tracks token usage** across all components  
✅ **Prints remaining window size** in real-time  
✅ **Summarizes old chat** when window fills up  
✅ **Maintains conversation continuity** across sessions  
✅ **Prevents token overflow** errors  

---

## What is a Context Window?

A **context window** is the maximum number of tokens (words/subwords) that an LLM can process in a single request.

### Model Context Windows

| Model | Window Size | Safe Limit (75%) | Use Case |
|-------|-------------|-----------------|----------|
| **gemini-2.5-flash-lite** | 1,000,000 tokens | 750,000 | Primary (largest) |
| **gemini-2.0-flash** | 1,000,000 tokens | 750,000 | Fallback |
| **gemini-2.5-flash** | 1,000,000 tokens | 750,000 | Fallback |
| **ollama** | 4,096 tokens | 3,072 | Local fast model |

> **Safe Limit**: We use 75% of the context window to leave room for the LLM's response

---

## How It Works

### 1. Token Counting

Every text component is counted using **tiktoken** (OpenAI's encoding):

```python
# Example token counts
count_tokens("Payment is due within 30 days")  # ~6 tokens

SYSTEM_PROMPT  # ~200 tokens (detailed instructions)
USER_QUERY  # Variable (typically 20-100 tokens)
DOCUMENT_CHUNKS  # ~200 tokens per chunk
CHAT_HISTORY  # ~50+ tokens per message
```

### 2. Window Status Tracking

The system displays real-time status:

```
✅ CONTEXT WINDOW STATUS [gemini-2.5-flash-lite]
────────────────────────────────────────────────────────────────
• Total Context Limit:    1,000,000 tokens
• Safe Window (75%):      750,000 tokens
• Used Tokens:            125,000 tokens (16.7%)
• Remaining Tokens:       625,000 tokens
• Expected Output:        1,024 tokens
• Available for Output:   623,976 tokens
• Status:                 HEALTHY
────────────────────────────────────────────────────────────────
```

### 3. Window Status Levels

| Status | Fill % | Action | Example |
|--------|--------|--------|---------|
| **✅ HEALTHY** | 0-70% | Normal operation | Use last 4 messages |
| **⚠️ WARNING** | 70-90% | Optimize inputs | Summarize old messages |
| **🔴 CRITICAL** | >90% | Emergency measures | Severe compression |

### 4. Automatic Chat Summarization

When the window approaches capacity, the system:

1. **Identifies old messages** (beyond the last 2)
2. **Creates a professional summary** of the previous conversation
3. **Prepends the summary** to current context
4. **Maintains continuity** - LLM understands previous decisions

**Example**:
```
Original Chat (4 messages):
[USER]: What are the payment terms?
[ASSISTANT]: Payment is due within 30 days...
[USER]: What about penalties?
[ASSISTANT]: Penalties are 1.5% monthly...

When Window 70% Full:
PREVIOUS CONVERSATION SUMMARY:
[USER]: What are the payment terms?
[ASSISTANT]: Payment is due within 30 days, document specifies...
[USER]: What about penalties?
[ASSISTANT]: Late penalties are 1.5% monthly interest...

─────────────────────────────────────────────────────────────────

[NEW MESSAGE] Follow-up question...
```

---

## Token Breakdown

### Per-Request Token Usage

```
System Prompt         ~200 tokens (fixed)
Query/Message         20-100 tokens (variable)
Document Context      100-600 tokens (3 chunks)
Chat History          50-300 tokens (last 4 messages)
Template/Overhead     150 tokens (headers, structure)
─────────────────────────────────
Subtotal              ~520-1,350 tokens

Expected Output       1,024 tokens
─────────────────────────────────
TOTAL PER REQUEST     ~1,544-2,374 tokens
```

### Efficient Usage

At these rates, you can handle:
- **Gemini**: ~300+ conversation turns before summarization
- **Ollama**: ~1-2 conversation turns (limited window)

---

## Real-Time Monitoring

### Console Output Examples

#### Healthy Status
```
[CONTEXT] Using last 4 messages (45.2% window filled)
[TOKENS] Context breakdown: {
  "system_prompt": 200,
  "chat_history": 150,
  "chunks": 450,
  "query_template": 200,
  "total": 1000
}
[TOKENS] Total before generation: 1,200 tokens
[TOKENS] Answer generated: 250 tokens
[TOKENS] TOTAL TOKENS USED: 1,450
[TOKENS] Window remaining: 748,550 tokens
```

#### Warning Status
```
[CONTEXT] Window approaching capacity (72.5%), summarizing old messages...
[CONTEXT] Preserving conversation continuity: 8 old messages → summary
[TOKENS] Chat history summarized: 10 messages → 80 tokens
```

#### Critical Status
```
🔴 CONTEXT WINDOW STATUS [gemini-2.5-flash-lite]
────────────────────────────────────────────────────────────────
• Used Tokens:            690,000 tokens (92.0%)
• Remaining Tokens:       60,000 tokens
• Status:                 CRITICAL
────────────────────────────────────────────────────────────────
```

---

## Implementation Details

### Functions Added to `rag.py`

#### 1. `count_tokens(text: str) -> int`
Counts actual tokens using tiktoken encoding
```python
tokens = count_tokens("Payment is due in 30 days")
print(f"This text uses {tokens} tokens")
```

#### 2. `get_context_window_info(model_name, current_tokens, expected_output) -> dict`
Returns comprehensive window information
```python
info = get_context_window_info(
    model_name="gemini-2.5-flash-lite",
    current_tokens=125000,
    expected_output_tokens=1024
)
print(f"Remaining: {info['remaining_tokens']} tokens")
print(f"Status: {info['status']}")  # HEALTHY/WARNING/CRITICAL
```

#### 3. `print_context_window_status(window_info: dict) -> str`
Prints human-readable status
```python
status_output = print_context_window_status(window_info)
# Outputs formatted table with all metrics
```

#### 4. `estimate_context_tokens(chunks, doc_name_map, chat_history) -> dict`
Estimates token usage by component
```python
breakdown = estimate_context_tokens(chunks, doc_map, history)
# Returns: {system_prompt, chat_history, chunks, query_template, total}
```

#### 5. `prepare_chat_history_with_window_management(chat_history, current_tokens, model_name) -> tuple`
Manages chat history automatically
```python
processed_history, summary, window_info = prepare_chat_history_with_window_management(
    chat_history=chat_messages,
    current_token_usage=125000,
    model_name="gemini-2.5-flash-lite"
)
# Returns: (condensed_history, summary_prefix, status)
```

#### 6. `summarize_chat_history(chat_history, user_id) -> tuple`
Creates professional summaries of old conversations
```python
summary, tokens = await summarize_chat_history(
    chat_history=messages,
    user_id="user123"
)
print(f"Summary: {summary}")
print(f"Tokens saved: {sum_tokens}")
```

---

## API Response Changes

### Enhanced Response Object

All responses from `rag_query()` and `compare_documents()` now include:

```python
{
    "answer": "str",  # The response
    "citations": [...],  # Document citations
    "retrieved_chunks": [...],  # Retrieved documents
    "search_method": "semantic",  # Search method used
    
    # NEW: Token tracking
    "tokens_used": 1450,  # Total tokens for this request
    "window_info": {
        "model": "gemini-2.5-flash-lite",
        "context_window": 1000000,
        "safe_window": 750000,
        "used_tokens": 125000,
        "remaining_tokens": 625000,
        "expected_output": 1024,
        "available_for_output": 623976,
        "window_fill_percentage": 16.7,
        "status": "HEALTHY"
    },
    "token_breakdown": {  # NEW: Token usage by component
        "system_prompt": 200,
        "chat_history": 150,
        "chunks": 450,
        "query_template": 200,
        "total": 1000
    },
    
    # NEW: Chat history management
    "context_summary": "str (if summarized)",  # Summary of old chat
    "chat_history_summarized": True  # Boolean flag
}
```

---

## Frontend Integration

### Display Window Status in UI

```javascript
// In your frontend chat component

const response = await api.chat(query, documents);

// Show token information
console.log(`Tokens Used: ${response.tokens_used}`);
console.log(`Window Status: ${response.window_info.status}`);
console.log(`Remaining: ${response.window_info.remaining_tokens} tokens`);

// Display warning if approaching capacity
if (response.window_info.status === "WARNING") {
    showWarning("Chat window approaching capacity. Summarizing old messages...");
}

if (response.window_info.status === "CRITICAL") {
    showError("Chat window critical. Conversation may be condensed.");
}

// Show in UI
displayTokenometer(response.window_info.window_fill_percentage);
```

### Token Meter Component

```jsx
function TokenMeter({ windowInfo }) {
    const fillPercent = windowInfo.window_fill_percentage;
    const statusColor = {
        "HEALTHY": "green",
        "WARNING": "orange",
        "CRITICAL": "red"
    }[windowInfo.status];
    
    return (
        <div className="token-meter">
            <div className="meter-bar" style={{
                width: `${fillPercent}%`,
                backgroundColor: statusColor
            }}>
                {fillPercent.toFixed(1)}%
            </div>
            <div className="meter-label">
                {windowInfo.used_tokens.toLocaleString()} / {windowInfo.safe_window.toLocaleString()} tokens
            </div>
        </div>
    );
}
```

---

## Best Practices

### 1. Monitor Token Usage
```python
# Check window status after each request
if response["window_info"]["status"] == "WARNING":
    # Suggest user to start a new conversation
    print("Consider starting a fresh conversation for optimal performance")
```

### 2. Handle Summarization Gracefully
```python
if response.get("chat_history_summarized"):
    # Inform user that old chat was compressed
    print("Note: Previous conversation has been summarized to fit context window")
    print(f"Summary: {response['context_summary'][:200]}...")
```

### 3. Optimize Document Chunks
```python
# Use fewer chunks for older models with small windows
if model_name == "ollama":
    top_k = 2  # Only retrieve 2 chunks (saves ~200 tokens)
else:
    top_k = 5  # Can use 5 chunks for Gemini
```

### 4. Manage Long Conversations
```python
# Start a new session after reaching 80% capacity
if response["window_info"]["window_fill_percentage"] > 80:
    # Save current conversation
    save_session(session_id, messages)
    # Start new session
    new_session = start_new_session(user_id)
    print("Starting fresh conversation - previous chat saved")
```

---

## Troubleshooting

### Issue: "Window reaching capacity"

**Cause**: Too many turns in chat history

**Solution**:
```python
# Option 1: Use fewer chat history messages
# (Already handled automatically, but can override)
response = await rag_query(
    ...,
    chat_history=chat_history[-2:]  # Only last 2 messages
)

# Option 2: Start a new conversation session
session = start_new_session(user_id)
```

### Issue: "CRITICAL status before summarization completes"

**Cause**: Extremely long documents or many chunks

**Solution**:
```python
# Reduce number of retrieved chunks
response = await rag_query(
    ...,
    top_k=2  # Instead of default 5
)

# Or use keyword search (more concise)
response = await rag_query(
    ...,
    search_method="keyword"  # Uses less context
)
```

### Issue: "Summary doesn't preserve all context"

**Cause**: Very old conversation with many turns

**Solution**:
```python
# Save important context explicitly
important_decisions = [
    {"role": "user", "content": "Key question about payment terms"},
    {"role": "assistant", "content": "Payment is due within 30 days"}
]

# Combine with new context
messages = important_decisions + recent_messages
```

---

## Monitoring & Logging

### Server-Side Logging

All token operations are logged with `[TOKENS]` prefix:

```
[TOKENS] Initial tokens: 245
[TOKENS] Context breakdown: {...}
[TOKENS] Total before generation: 1,200 tokens
[TOKENS] Answer generated: 250 tokens
[TOKENS] TOTAL TOKENS USED: 1,450
[TOKENS] Window remaining: 748,550 tokens
```

### Log Analysis

```bash
# Find all token-related logs
grep "\[TOKENS\]" logs/backend.log

# Find critical window status
grep "CRITICAL" logs/backend.log

# Find summary operations
grep "Chat history summarized" logs/backend.log
```

---

## Configuration

### Edit Token Limits

In `rag.py`, modify `CONTEXT_WINDOW_LIMITS`:

```python
CONTEXT_WINDOW_LIMITS = {
    "gemini-2.5-flash-lite": 1000000,  # Increase if available
    "gemini-2.0-flash": 1000000,
    "gemini-2.5-flash": 1000000,
    "gemini-2.0-flash-lite": 32000,
    "ollama": 4096,
}
```

### Edit Safe Window Percentage

```python
SAFE_WINDOW_PERCENTAGE = 0.75  # Use 75% of window (leave 25% buffer)
# Reduce to 0.6 for more conservative usage
# Increase to 0.85 for aggressive usage
```

### Edit Token Estimation

```python
TOKENS_PER_MESSAGE = 50    # Average tokens per chat message
TOKENS_PER_CHUNK = 200     # Average tokens per document chunk
```

---

## Performance Impact

### Token Overhead

- Tiktoken encoding: ~1-2ms per 1000 tokens
- Window calculation: <1ms per request
- Summarization (if needed): 2-5 seconds (async)

**Total impact**: <100ms for typical requests

---

## Summary

✅ **Automatic tracking** - No manual intervention needed  
✅ **Real-time visibility** - Know token usage instantly  
✅ **Intelligent management** - Summarize when needed  
✅ **Conversation continuity** - Never lose context  
✅ **Graceful degradation** - Works with all model sizes  

The system ensures LexiChain can handle long, complex conversations while maintaining professional output quality and user experience.

---

## Related Documentation

- [PROMPT_ENGINEERING_GUIDE.md](PROMPT_ENGINEERING_GUIDE.md) - LLM prompt details
- [HYBRID_SEARCH_GUIDE.md](HYBRID_SEARCH_GUIDE.md) - Search methods
- [README.md](../README.md) - Main project documentation
