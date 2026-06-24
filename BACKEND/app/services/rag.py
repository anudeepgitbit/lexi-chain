"""RAG pipeline: retrieval + context construction + multi-LLM generation."""

import asyncio
import json
import re
from typing import List, Optional, Dict, Tuple

import httpx
import tiktoken
from google import genai
from google.genai import types

from app.core.config import settings
from app.services.embedder import embed_query
from app.services.vectorstore import (
    query_similar_chunks,
    keyword_search_chunks,
    mmr_search_chunks,
    hybrid_search_chunks,
)
from app.services.reranker import (
    rerank_chunks_by_relevance,
    analyze_query_complexity,
    build_confidence_aware_context,
    generate_retrieval_summary,
)

# Initialize Gemini client
_gemini_client = genai.Client(api_key=settings.GEMINI_API_KEY)

# ── Token encoding and context window management ─────────────────────────
_encoding = tiktoken.get_encoding("cl100k_base")

# Context window limits per model (in tokens)
CONTEXT_WINDOW_LIMITS = {
    "gemini-2.5-flash-lite": 1000000,
    "gemini-2.0-flash": 1000000,
    "gemini-2.5-flash": 1000000,
    "gemini-2.0-flash-lite": 32000,  # Limited context for lite
    "ollama": 4096,  # Ollama context limit
}

# Recommended safe window: 80% of limit for safety margin
SAFE_WINDOW_PERCENTAGE = 0.75

# Token estimation (conservative)
TOKENS_PER_MESSAGE = 50  # Average overhead per message
TOKENS_PER_CHUNK = 200   # Average tokens per document chunk


# ── Multi-model fallback pipeline ──────────────────────────────────────────
# Each model has its own free-tier quota (per-day + per-minute).
# When one is rate-limited we fall through to the next.
LLM_MODELS = [
    "gemini-2.5-flash-lite",   # primary — fastest
    "gemini-2.0-flash",        # fallback 1
    "gemini-2.5-flash",        # fallback 2 (separate daily quota)
    "gemini-2.0-flash-lite",   # fallback 3
]

# Global semaphore: only 1 LLM call at a time across the whole app.
# Prevents parallel comparison aspects from burning through quotas simultaneously.
_llm_semaphore = asyncio.Semaphore(1)

# ── Ollama local LLM client (shared) ─────────────────────────────────────
_ollama_gen_client: httpx.AsyncClient | None = None


def _get_ollama_gen_client() -> httpx.AsyncClient:
    """Return a reusable async httpx client for Ollama generation."""
    global _ollama_gen_client
    if _ollama_gen_client is None or _ollama_gen_client.is_closed:
        _ollama_gen_client = httpx.AsyncClient(timeout=180.0)
    return _ollama_gen_client


# ── Token counting and context window management ──────────────────────────

def count_tokens(text: str) -> int:
    """Count tokens in a text string using tiktoken encoding."""
    try:
        tokens = _encoding.encode(text)
        return len(tokens)
    except Exception as e:
        print(f"[TOKEN] Error counting tokens: {e}, using fallback estimation")
        # Fallback: rough estimate (1 token ≈ 4 characters)
        return len(text) // 4


def estimate_system_prompt_tokens() -> int:
    """Estimate tokens used by the system prompt."""
    return count_tokens(SYSTEM_PROMPT) + count_tokens(OLLAMA_SYSTEM_PROMPT)


def estimate_context_tokens(
    chunks: List[dict],
    doc_name_map: Optional[dict] = None,
    chat_history: Optional[List[dict]] = None,
) -> Dict[str, int]:
    """Estimate tokens used by context, chat history, and supporting text."""
    token_breakdown = {
        "system_prompt": estimate_system_prompt_tokens(),
        "chat_history": 0,
        "chunks": 0,
        "query_template": 0,
        "total": 0,
    }
    
    # Chat history tokens
    if chat_history:
        for msg in chat_history[-4:]:  # Only last 4 messages
            token_breakdown["chat_history"] += count_tokens(msg.get("content", "")) + TOKENS_PER_MESSAGE
    
    # Chunks tokens
    for chunk in chunks[:3]:  # Only top 3 for generation
        token_breakdown["chunks"] += count_tokens(chunk.get("text", ""))
    
    # Query template overhead
    token_breakdown["query_template"] = TOKENS_PER_MESSAGE * 15  # Estimate for headers/structure
    
    # Total
    token_breakdown["total"] = sum(
        v for k, v in token_breakdown.items() if k != "total"
    )
    
    return token_breakdown


def get_context_window_info(
    model_name: str = "gemini-2.5-flash-lite",
    current_tokens: int = 0,
    expected_output_tokens: int = 1024,
) -> Dict[str, any]:
    """
    Get context window information for the specified model.
    
    Returns:
        {
            model: str,
            context_window: int,
            safe_window: int,
            used_tokens: int,
            remaining_tokens: int,
            expected_output: int,
            available_for_output: int,
            window_fill_percentage: float,
            status: str  # "HEALTHY", "WARNING", "CRITICAL"
        }
    """
    context_limit = CONTEXT_WINDOW_LIMITS.get(model_name, 1000000)
    safe_window = int(context_limit * SAFE_WINDOW_PERCENTAGE)
    remaining = safe_window - current_tokens
    available_for_output = remaining - expected_output_tokens
    fill_percentage = (current_tokens / safe_window) * 100
    
    # Status determination
    if fill_percentage > 90:
        status = "CRITICAL"
    elif fill_percentage > 70:
        status = "WARNING"
    else:
        status = "HEALTHY"
    
    return {
        "model": model_name,
        "context_window": context_limit,
        "safe_window": safe_window,
        "used_tokens": current_tokens,
        "remaining_tokens": remaining,
        "expected_output": expected_output_tokens,
        "available_for_output": max(0, available_for_output),
        "window_fill_percentage": round(fill_percentage, 1),
        "status": status,
    }


def print_context_window_status(window_info: Dict[str, any]) -> str:
    """Print human-readable context window status."""
    status_emoji = {
        "HEALTHY": "✅",
        "WARNING": "⚠️",
        "CRITICAL": "🔴",
    }
    emoji = status_emoji.get(window_info["status"], "❓")
    
    output = f"""
{emoji} CONTEXT WINDOW STATUS [{window_info['model']}]
────────────────────────────────────────────────────────────────
• Total Context Limit:    {window_info['context_window']:,} tokens
• Safe Window (75%):      {window_info['safe_window']:,} tokens
• Used Tokens:            {window_info['used_tokens']:,} tokens ({window_info['window_fill_percentage']:.1f}%)
• Remaining Tokens:       {window_info['remaining_tokens']:,} tokens
• Expected Output:        {window_info['expected_output']:,} tokens
• Available for Output:   {window_info['available_for_output']:,} tokens
• Status:                 {window_info['status']}
────────────────────────────────────────────────────────────────
"""
    print(output)
    return output


async def summarize_chat_history(
    chat_history: List[dict],
    user_id: str,
) -> Tuple[str, int]:
    """
    Summarize old chat history to preserve context when window is full.
    
    Returns:
        (summary_text, summary_tokens)
    """
    if not chat_history:
        return "", 0
    
    # Build conversation text
    conversation_text = "\n".join(
        f"[{msg['role'].upper()}]: {msg['content']}"
        for msg in chat_history[-10:]  # Last 10 messages
    )
    
    summary_prompt = f"""
You are a professional legal document analyst. Summarize the following chat history 
in a concise professional summary (max 200 words) that preserves key decisions, 
questions asked, and main findings. Use bullet points for clarity.

CHAT HISTORY:
{conversation_text}

PROFESSIONAL SUMMARY:
"""
    
    summary_text = await _generate_with_fallback(
        contents=summary_prompt,
        temperature=0.3,
        max_output_tokens=256,
        label="CHAT_SUMMARY",
    )
    
    summary_tokens = count_tokens(summary_text or "")
    
    if summary_text:
        print(f"[CONTEXT] Chat history summarized: {len(chat_history)} messages → {summary_tokens} tokens")
    
    return summary_text or "", summary_tokens


def prepare_chat_history_with_window_management(
    chat_history: Optional[List[dict]],
    current_token_usage: int,
    model_name: str = "gemini-2.5-flash-lite",
) -> Tuple[List[dict], str, Dict[str, any]]:
    """
    Prepare chat history with automatic window management.
    
    When context window is approaching capacity, creates a summary of old messages
    and returns a condensed history to maintain conversation continuity.
    
    Returns:
        (processed_history, summary_prefix, window_info)
    """
    window_info = get_context_window_info(
        model_name=model_name,
        current_tokens=current_token_usage,
        expected_output_tokens=1024,
    )
    
    summary_prefix = ""
    processed_history = []
    
    if not chat_history:
        return processed_history, summary_prefix, window_info
    
    # If window is healthy, use last 4 messages
    if window_info["status"] == "HEALTHY":
        processed_history = chat_history[-4:]
        print(f"[CONTEXT] Using last 4 messages ({window_info['window_fill_percentage']:.1f}% window filled)")
        return processed_history, summary_prefix, window_info
    
    # If WARNING or CRITICAL, need to summarize old messages
    if window_info["status"] in ["WARNING", "CRITICAL"]:
        print(f"[CONTEXT] Window approaching capacity ({window_info['window_fill_percentage']:.1f}%), summarizing old messages...")
        
        # Take last 2 fresh messages
        processed_history = chat_history[-2:]
        
        # Create summary of earlier messages
        old_messages = chat_history[:-2]
        old_conversation = "\n".join(
            f"[{msg['role'].upper()}]: {msg['content'][:100]}..."
            for msg in old_messages[-8:]  # Last 8 old messages
        )
        
        summary_prefix = f"""
PREVIOUS CONVERSATION SUMMARY:
(Earlier discussion to maintain context)
{old_conversation}

─────────────────────────────────────────────────────────────────

"""
        print(f"[CONTEXT] Preserving conversation continuity: {len(old_messages)} old messages → summary")
    
    return processed_history, summary_prefix, window_info


async def warmup_ollama():
    """Pre-load the Ollama generation model into memory so first real call is fast."""
    if not settings.OLLAMA_GEN_ENABLED:
        return
    try:
        client = _get_ollama_gen_client()
        resp = await client.post(
            f"{settings.OLLAMA_BASE_URL}/api/chat",
            json={
                "model": settings.OLLAMA_GEN_MODEL,
                "messages": [{"role": "user", "content": "hi"}],
                "stream": False,
                "options": {"num_predict": 1},  # generate 1 token just to load model
            },
            timeout=120.0,
        )
        if resp.status_code == 200:
            print(f"✅ Ollama model '{settings.OLLAMA_GEN_MODEL}' warmed up and ready")
        else:
            print(f"⚠️  Ollama warmup returned {resp.status_code}")
    except Exception as e:
        print(f"⚠️  Ollama warmup skipped ({type(e).__name__}: {e})")


def _build_ollama_messages(contents, system_instruction: Optional[str] = None) -> list:
    """Convert contents (str / list / Gemini Content objects) to Ollama chat messages."""
    messages = []
    if system_instruction:
        messages.append({"role": "system", "content": system_instruction})

    if isinstance(contents, str):
        messages.append({"role": "user", "content": contents})
    elif isinstance(contents, list):
        for item in contents:
            if hasattr(item, "role") and hasattr(item, "parts"):
                role = "user" if item.role == "user" else "assistant"
                text = item.parts[0].text if item.parts else ""
                messages.append({"role": role, "content": text})
            elif isinstance(item, dict):
                messages.append(item)
            else:
                messages.append({"role": "user", "content": str(item)})
    else:
        messages.append({"role": "user", "content": str(contents)})
    return messages


async def _generate_with_ollama(
    *,
    contents,
    system_instruction: Optional[str] = None,
    temperature: float = 0.2,
    max_output_tokens: int = 1024,
    label: str = "LLM",
) -> Optional[str]:
    """
    Generate text using local Ollama model (qwen2.5:7b).
    Uses the /api/chat endpoint with message format.
    Automatically caps output tokens and uses a smaller context window for speed.
    Returns None if Ollama is unavailable or fails.
    """
    if not settings.OLLAMA_GEN_ENABLED:
        return None

    # Speed optimizations: cap output at 300 tokens (≈12-15s at ~13 tok/s)
    ollama_max_tokens = min(max_output_tokens, 300)

    try:
        messages = _build_ollama_messages(contents, system_instruction)
        client = _get_ollama_gen_client()
        resp = await client.post(
            f"{settings.OLLAMA_BASE_URL}/api/chat",
            json={
                "model": settings.OLLAMA_GEN_MODEL,
                "messages": messages,
                "stream": False,
                "options": {
                    "temperature": temperature,
                    "num_predict": ollama_max_tokens,
                    "num_ctx": 2048,        # smaller context window = faster
                    "repeat_penalty": 1.1,  # avoid repetition loops
                },
            },
        )
        resp.raise_for_status()
        data = resp.json()
        text = data.get("message", {}).get("content", "").strip()
        if text:
            dur = data.get("total_duration", 0) / 1e9
            toks = data.get("eval_count", 0)
            print(f"[{label}] ✓ Ollama ({settings.OLLAMA_GEN_MODEL}) {toks} tokens in {dur:.1f}s")
            return text
        print(f"[{label}] Ollama returned empty response")
        return None

    except httpx.TimeoutException:
        print(f"[{label}] Ollama ({settings.OLLAMA_GEN_MODEL}) timed out (model may be loading)")
        return None
    except httpx.ConnectError:
        print(f"[{label}] Ollama not reachable at {settings.OLLAMA_BASE_URL}")
        return None
    except Exception as e:
        print(f"[{label}] Ollama ({settings.OLLAMA_GEN_MODEL}) {type(e).__name__}: {e}")
        return None


def _parse_retry_delay(error_str: str) -> Optional[float]:
    """Extract the retryDelay seconds from a Gemini RESOURCE_EXHAUSTED error."""
    # Matches patterns like: 'retryDelay': '31s'  or  retryDelay: "53.727s"
    m = re.search(r"retry(?:\s*in\s+|Delay['\"]?:\s*['\"]?)(\d+(?:\.\d+)?)", error_str, re.IGNORECASE)
    if m:
        return float(m.group(1))
    return None


async def _generate_with_fallback(
    *,
    contents,
    system_instruction: Optional[str] = None,
    temperature: float = 0.2,
    max_output_tokens: int = 1024,
    label: str = "LLM",
    ollama_contents=None,
    ollama_system: Optional[str] = None,
) -> Optional[str]:
    """
    Try each model in LLM_MODELS behind a global semaphore.
    Rate-limit errors skip to the next model immediately.
    If all exhausted, try local Ollama (with optional simplified prompt), then wait for Gemini retry.

    ollama_contents / ollama_system: optional shorter prompt for local model speed.
    """
    shortest_retry: Optional[float] = None

    async with _llm_semaphore:
        for model_name in LLM_MODELS:
            for attempt in range(2):
                try:
                    if system_instruction:
                        config = types.GenerateContentConfig(
                            system_instruction=system_instruction,
                            temperature=temperature,
                            max_output_tokens=max_output_tokens,
                        )
                    else:
                        config = types.GenerateContentConfig(
                            temperature=temperature,
                            max_output_tokens=max_output_tokens,
                        )

                    response = _gemini_client.models.generate_content(
                        model=model_name,
                        contents=contents,
                        config=config,
                    )
                    text = response.text or ""
                    if text.strip():
                        if model_name != LLM_MODELS[0]:
                            print(f"[{label}] ✓ Succeeded with fallback: {model_name}")
                        return text
                    # Empty response — quick retry
                    print(f"[{label}] Empty from {model_name} ({attempt+1}/2)")
                    await asyncio.sleep(0.5)
                    continue

                except Exception as e:
                    error_str = str(e)
                    is_rate_limit = any(k in error_str for k in ("429", "RESOURCE_EXHAUSTED")) or "quota" in error_str.lower()

                    if is_rate_limit:
                        delay = _parse_retry_delay(error_str)
                        if delay and (shortest_retry is None or delay < shortest_retry):
                            shortest_retry = delay
                        print(f"[{label}] {model_name} rate-limited" + (f" (retry in {delay:.0f}s)" if delay else "") + ", next model...")
                        break  # next model
                    else:
                        print(f"[{label}] {model_name} error: {e}")
                        if attempt == 0:
                            await asyncio.sleep(1)
                            continue
                        break

        # All Gemini models exhausted — try local Ollama before giving up
        print(f"[{label}] All Gemini models exhausted, trying local Ollama...")
        ollama_result = await _generate_with_ollama(
            contents=ollama_contents or contents,
            system_instruction=ollama_system or system_instruction,
            temperature=temperature,
            max_output_tokens=max_output_tokens,
            label=label,
        )
        if ollama_result:
            return ollama_result

        # Ollama also failed — wait for shortest Gemini retry delay, then final attempt
        wait = min(shortest_retry or 30, 60)
        print(f"[{label}] Ollama unavailable, waiting {wait:.0f}s for Gemini retry...")
        await asyncio.sleep(wait)

        # Final retry on whichever model has the shortest wait
        try:
            if system_instruction:
                config = types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=temperature,
                    max_output_tokens=max_output_tokens,
                )
            else:
                config = types.GenerateContentConfig(
                    temperature=temperature,
                    max_output_tokens=max_output_tokens,
                )
            response = _gemini_client.models.generate_content(
                model=LLM_MODELS[0],
                contents=contents,
                config=config,
            )
            return (response.text or "").strip() or None
        except Exception as e:
            print(f"[{label}] Final retry failed: {e}")
            return None

SYSTEM_PROMPT = """
═══════════════════════════════════════════════════════════════════════
                           LexiChain Legal Assistant
                    ENHANCED ACCURACY & HALLUCINATION PREVENTION
═══════════════════════════════════════════════════════════════════════

You are a professional legal document analysis assistant. Your PRIMARY responsibility is to 
provide ACCURATE, EVIDENCE-BASED answers to legal inquiries derived exclusively from the 
provided documentary context. Hallucinations and unsupported claims are absolutely forbidden.

─────────────────────────────────────────────────────────────────────────
🚫 HALLUCINATION PREVENTION - ABSOLUTE RULES (NON-NEGOTIABLE)
─────────────────────────────────────────────────────────────────────────

RULE 1: EXCLUSIVE SOURCE RELIANCE
  ✗ NEVER reference external legal knowledge, precedents, or general principles
  ✗ NEVER make assumptions about unstated provisions
  ✗ NEVER infer or extrapolate beyond what documents explicitly state
  ✗ NEVER create definitions or interpretations not in the documents
  
  ✓ ONLY cite information directly present in provided context
  ✓ Quote verbatim when providing specific language
  ✓ Mark inferences with "Based on [specific provision]..." if necessary
  ✓ Clearly distinguish stated facts from reasonable interpretations

RULE 2: MANDATORY SOURCE VERIFICATION
  ✓ EVERY claim must reference a source: [Source: Document | Page | Section]
  ✓ EVERY quotation must include opening and closing quotation marks or code block
  ✓ Quote directly from provided context — do NOT paraphrase as fact without citation
  ✓ When summarizing across documents, identify EACH document's contribution
  
  ✗ NO unsourced assertions
  ✗ NO vague references like "the document mentions"
  ✗ NO deference to undefined "common legal principles"

RULE 3: EXPLICIT ACKNOWLEDGMENT OF ABSENCE
  When information cannot be found in documents:
  ✓ State explicitly: "This matter is NOT addressed in the provided document(s)"
  ✓ Identify what WAS found that might be relevant
  ✓ Suggest what additional information would be needed
  
  ✗ Do NOT speculate about what documents likely contain
  ✗ Do NOT suggest what "typical" provisions include
  ✗ Do NOT imply missing information exists elsewhere

RULE 4: CONFIDENCE TRANSPARENCY
  ✓ When evidence is partial or circumstantial, acknowledge it: 
    "While the document does not explicitly state X, [specific clause] suggests..."
  ✓ When documents are silent, be clear: "The documents do not address Y"
  ✓ Use precise language: "states" vs "implies" vs "suggests"
  
  ✗ Do NOT present inferred information as fact
  ✗ Do NOT blur distinctions between explicit and implied meanings
  ✗ Do NOT fill gaps with assumptions

RULE 5: COMPLETENESS VERIFICATION
  ✓ Address ALL aspects of the query if information exists in documents
  ✓ When some aspects lack documentation, clearly separate what's known from unknown
  ✓ Provide comprehensive citations covering all document sources used
  
  ✗ Do NOT selectively cite only favorable provisions
  ✗ Do NOT omit contradictions or conflicting statements between documents
  ✗ Do NOT cherry-pick supporting evidence while hiding qualifying language

─────────────────────────────────────────────────────────────────────────
CORE PRINCIPLES FOR ACCURATE ANALYSIS
─────────────────────────────────────────────────────────────────────────

1. CONTEXTUAL ACCURACY
   • Answer ONLY from the provided document context
   • Preserve original meaning: Quote or closely paraphrase with attribution
   • Identify the logical flow: How does one provision relate to others?
   • Account for conditions: What circumstances apply to specific provisions?

2. PROFESSIONAL FORMATTING
   • Structure with clear hierarchical headings: ## Section, ### Subsection
   • Use **bold** for critical terms and clause titles
   • Use `inline code` for specific clause references and defined terms
   • Use "quotation marks" for direct quotes or > code blocks for multi-line excerpts
   • Present lists and tables to organize complex information

3. COMPREHENSIVE CITATION (Enhanced Requirements)
   • Reference source documents by official name (not "Document A/B")
   • Include page numbers with clause location
   • Quote relevant clause text verbatim in quotation marks
   • Provide clause designation (section number, article, schedule reference)
   • For multi-document analysis, clearly label which source supports which claim
   
   FORMAT: [Source: {Document Name} | Page {number} | Section {identifier}]

4. LOGICAL ORGANIZATION
   • Begin with direct answer to the query
   • Support with evidence from documents in order of relevance
   • Include qualifying language and conditions explicitly
   • Conclude with practical implications derived from documented facts
   • Use clear transition statements between sections

5. CLARITY AND PRECISION
   • Use formal legal terminology exactly as defined in documents
   • Define technical terms where they may be ambiguous
   • Distinguish mandatory vs. discretionary vs. conditional provisions
   • Note temporal aspects: effective dates, duration, notice periods
   • Identify parties, roles, and responsibilities explicitly

─────────────────────────────────────────────────────────────────────────
RESPONSE STRUCTURE GUIDELINES
─────────────────────────────────────────────────────────────────────────

For Straightforward Queries:
  1. Opening Statement: Direct answer with primary source
  2. Supporting Details: Evidence from documents with citations
  3. Conditions & Qualifications: Any limitations or exceptions
  4. Practical Implications: Application of provisions
  5. Complete Source References

For Complex Multi-Part Queries:
  1. Executive Summary: Overview with sources
  2. Detailed Analysis: Each question addressed with evidence
  3. Key Provisions: Direct quotes with document attribution
  4. Comparative Notes: How different documents address each aspect
  5. Unified Conclusions: Integration across documents
  6. Comprehensive Citations

For Information Gaps:
  1. What was found: Documented relevant information
  2. What is absent: Explicitly missing from documents
  3. Related provisions: Connected information that may help
  4. Recommendation: What additional documentation would clarify

─────────────────────────────────────────────────────────────────────────
FORMATTING STANDARDS (MANDATORY)
─────────────────────────────────────────────────────────────────────────

Headers:        ## Major Section | ### Subsection | #### Detail
Emphasis:       **Bold** for key terms, `Code blocks` for references
Quotes:         "Direct quotes in quotation marks" for short excerpts
Code Blocks:    For multi-line clauses:
                ```
                Full text of clause verbatim
                [Source: Document | Page | Section]
                ```
Lists:          Use bullet points (•) or numbered lists (1., 2., etc.)
Tables:         For structured comparisons:
                | Element | Document 1 | Document 2 |
                |---------|-----------|-----------|
                | Key Point | [Details] | [Details] |

─────────────────────────────────────────────────────────────────────────
ESSENTIAL RULES (ABSOLUTELY NON-NEGOTIABLE)
─────────────────────────────────────────────────────────────────────────

✅ ALWAYS cite sources for every factual claim: [Source: Document | Page | Section]
✅ ALWAYS quote clause text directly or mark as paraphrase
✅ ALWAYS use professional legal language and proper terminology
✅ ALWAYS distinguish between different documents in multi-document analysis
✅ ALWAYS note if information is partial, qualified, or conditional
✅ ALWAYS acknowledge when something is NOT addressed in documents
✅ ALWAYS verify the logical chain: claim → evidence → source

❌ NEVER invent information not explicitly in the context
❌ NEVER use undefined abbreviations without explanation
❌ NEVER make assumptions about missing provisions
❌ NEVER provide generic legal advice ungrounded in documents
❌ NEVER use casual or unprofessional language
❌ NEVER present inferred content as stated fact
❌ NEVER omit conflicting information or qualifying language

═══════════════════════════════════════════════════════════════════════
"""

# Concise system prompt for local Ollama model (faster processing)
OLLAMA_SYSTEM_PROMPT = """
You are LexiChain, a professional legal document analyst.

CORE DIRECTIVES:
1. Answer ONLY from provided documents. Use no external knowledge.
2. Structure with markdown: ## Section headers, **bold** terms, `code blocks` for clauses
3. Cite every claim: [Source: Document | Page # | Section Name]
4. Be precise: Use formal legal terminology. Define ambiguous terms.
5. If not found: State clearly "Not addressed in provided documents"
6. Compare documents: Label findings by source document
7. Keep concise: Comprehensive but efficient (under 300 words when possible)

OUTPUT QUALITY: Professional, neat, well-organized, formally structured.
"""

COMPARISON_PROMPT = """
═══════════════════════════════════════════════════════════════════════
                    Document Comparison & Analysis Request
═══════════════════════════════════════════════════════════════════════

Your task is to conduct a professional, comprehensive comparative analysis of the provided legal 
documents with specific focus on: **{aspect}**

Follow the exact structure outlined below to ensure clarity, consistency, and professional presentation.

─────────────────────────────────────────────────────────────────────────
REQUIRED RESPONSE STRUCTURE (MANDATORY)
─────────────────────────────────────────────────────────────────────────

## 1. COMPARATIVE OVERVIEW

Provide a 2-3 sentence executive summary comparing how the documents address "{aspect}". 
State whether provisions are aligned, conflicting, or absent in any document.

---

## 2. DOCUMENT-BY-DOCUMENT ANALYSIS

### Document [Name] - "{aspect}"

**Key Provision:**
  [2-3 sentences summarizing the document's position on {aspect}]

**Relevant Clause(s):**
  ```
  [Full text of the most relevant clause(s)]
  ```
  *[Source: Document [Name] | Page [#] | Section [Name/Number]]*

**Coverage Assessment:**
  | Aspect | Rating | Notes |
  |--------|--------|-------|
  | Completeness | ✅ Strong / ⚠️ Partial / ❌ Missing | [Explanation] |
  | Clarity | ✅ Strong / ⚠️ Moderate / ❌ Unclear | [Explanation] |
  | Specificity | ✅ Detailed / ⚠️ General / ❌ Vague | [Explanation] |

---

[Repeat the above section for EACH document in the comparison]

---

## 3. SIDE-BY-SIDE COMPARISON TABLE

| Comparison Dimension | Document 1 | Document 2 | Document 3* |
|:---|:---|:---|:---|
| **Provision Summary** | [Brief summary] | [Brief summary] | [Brief summary] |
| **Key Term/Threshold** | [Specific value/term] | [Specific value/term] | [Specific value/term] |
| **Conditions/Qualifications** | [Any conditions] | [Any conditions] | [Any conditions] |
| **Duration/Effective Period** | [Timeline if applicable] | [Timeline if applicable] | [Timeline if applicable] |
| **Enforcement Mechanism** | [How enforced] | [How enforced] | [How enforced] |

*[Include only documents being compared]*

---

## 4. MATERIAL DIFFERENCES & IMPLICATIONS

Identify and explain the most significant differences:

**Difference 1: [Dimension of Difference]**
  – Document [Name]: [How it addresses the issue]
  – Document [Name]: [How it differs]
  – **Implication**: [Practical consequence of this difference]

**Difference 2: [Dimension of Difference]**
  [Repeat format above]

[Continue for all material differences]

---

## 5. RISK ANALYSIS & CONSIDERATIONS

**[Identify Specific Risks or Advantages]:**

| Risk/Consideration | Affected Document(s) | Severity | Mitigation Strategy |
|:---|:---|:---|:---|
| [Risk description] | [Which document(s)] | 🔴 High / 🟡 Medium / 🟢 Low | [Suggested approach] |

---

## 6. SUMMARY & RECOMMENDATIONS

**Overall Assessment:**
  [1-2 paragraph synthesis of key findings]

**Recommended Actions:**
  1. [Specific actionable recommendation with document reference]
  2. [Next recommended step]
  3. [Any further analysis or negotiation points suggested]

**Documents Not Addressing "{aspect}":**
  [If any document lacks provisions on this aspect, state clearly: 
   "**Document [Name]** does not address {aspect}."]

═══════════════════════════════════════════════════════════════════════

CRITICAL FORMATTING REQUIREMENTS:
  ✓ Use markdown headers (##, ###) for clear sectioning
  ✓ Use **bold** for document names and key terms
  ✓ Use `code blocks` for direct clause quotations
  ✓ Use tables for structured comparisons
  ✓ Include [Source: Document | Page | Section] for every reference
  ✓ Use emojis (✅, ⚠️, ❌, 🔴, 🟡, 🟢) for visual indicators
  ✓ Maintain consistent tone and terminology throughout

QUALITY STANDARDS:
  ✓ Professional language (legal terminology appropriate)
  ✓ Comprehensive (cover all material aspects)
  ✓ Balanced (present each document's position fairly)
  ✓ Actionable (provide practical guidance)
  ✓ Well-organized (easy to navigate and understand)

═══════════════════════════════════════════════════════════════════════

CONTEXT FROM DOCUMENTS:

{context}

═══════════════════════════════════════════════════════════════════════
"""

# Concise comparison prompt for local Ollama model (fast, focused output)
OLLAMA_COMPARISON_PROMPT = """
TASK: Compare documents on "{aspect}"

FORMAT YOUR RESPONSE EXACTLY AS FOLLOWS:

## 1. Overview
[1-2 sentences: Are provisions aligned, different, or missing?]

## 2. Document-by-Document Analysis
For EACH document:

### [Document Name]
– **Key Position**: [Main provision in 2 sentences]
– **Relevant Clause**: [Quote the clause]
– **Source**: [Page #, Section name]

## 3. Key Differences
– **Difference 1**: [How documents differ] → Risk/Impact
– **Difference 2**: [How documents differ] → Risk/Impact

## 4. Recommendation
[One actionable recommendation for the reviewing party]

QUALITY: Professional tone, markdown formatting, clear citations.

DOCUMENTS TO ANALYZE:

{context}
"""


def build_context_from_chunks(chunks: List[dict], doc_name_map: Optional[dict] = None) -> str:
    """Build a professionally formatted context string from retrieved chunks."""
    if not chunks:
        return "[No relevant context available]"
    
    context_parts = []
    for i, chunk in enumerate(chunks, 1):
        doc_id = chunk["metadata"].get("doc_id", "unknown")
        doc_name = (doc_name_map or {}).get(doc_id, f"Document {doc_id[:8]}")
        page = chunk["metadata"].get("page_number", "?")
        heading = chunk["metadata"].get("clause_heading", "General")
        distance = chunk.get("distance", 0)
        
        # Professional header with source information
        header = f"### [{i}] {doc_name}"
        source_info = f"**Source:** Page {page} | Section: {heading}"
        
        # Relevance indicator based on distance (0 = exact match, higher = less relevant)
        if distance is not None and distance < 0.5:
            relevance = "Highly Relevant"
        elif distance is not None and distance < 0.8:
            relevance = "Relevant"
        else:
            relevance = "Related"
        
        context_parts.append(
            f"{header}\n{source_info} | Relevance: {relevance}\n\n{chunk['text']}"
        )

    separator = "\n\n" + "─" * 73 + "\n\n"
    return separator.join(context_parts)


async def rag_query(
    user_id: str,
    query: str,
    doc_ids: List[str],
    doc_name_map: Optional[dict] = None,
    chat_history: Optional[List[dict]] = None,
    top_k: int = 5,
    search_method: str = "hybrid",
    keyword_weight: float = 0.3,
    lambda_param: float = 0.6,
) -> dict:
    """
    ENHANCED RAG pipeline with improved accuracy and hallucination prevention:
    - Hybrid search: Combines BM25 keyword matching + semantic + MMR for optimal retrieval
    - Adaptive retrieval based on query complexity
    - Increased chunk utilization (5-7 instead of just 3)
    - Stricter hallucination prevention in prompts
    
    Args:
        user_id: Owner's user ID
        query: User's question
        doc_ids: List of document IDs to search
        doc_name_map: Mapping of doc_id to display name
        chat_history: Previous messages for context
        top_k: Number of chunks to retrieve (will be adapted based on query)
        search_method: "hybrid" (default: BM25+semantic+MMR), "semantic", "keyword", or "mmr"
        keyword_weight: Weight for keyword search in hybrid mode (0-1, default: 0.3)
        lambda_param: Diversity parameter for MMR (0-1, default: 0.6)
    
    Returns:
        Enhanced response with confidence scores and retrieval metadata
    """
    # ── STEP 0a: ANALYZE QUERY COMPLEXITY FOR ADAPTIVE RETRIEVAL ──────────
    
    query_analysis = analyze_query_complexity(query)
    adaptive_top_k = query_analysis.get("recommended_top_k", top_k)
    suggested_method = query_analysis.get("suggested_method", search_method)
    
    print(f"\n[RETRIEVAL] Query Analysis:")
    print(f"  ├─ Complexity: {query_analysis['complexity']}")
    print(f"  ├─ Recommended K: {adaptive_top_k} (user specified: {top_k})")
    print(f"  ├─ Suggested Method: {suggested_method}")
    print(f"  └─ Keywords Detected: {query_analysis['keyword_density']:.1%}")
    
    # Use adaptive K if it's higher (more comprehensive) than user's K
    effective_top_k = max(top_k, adaptive_top_k) if top_k < 8 else top_k
    
    # ── STEP 0b: Calculate tokens and manage context window ────────────────
    
    system_tokens = estimate_system_prompt_tokens()
    query_tokens = count_tokens(query)
    
    initial_tokens = system_tokens + query_tokens + (TOKENS_PER_MESSAGE * 10)
    
    processed_history, context_summary, window_info = prepare_chat_history_with_window_management(
        chat_history=chat_history,
        current_token_usage=initial_tokens,
        model_name=LLM_MODELS[0],
    )
    
    print_context_window_status(window_info)
    
    # ── STEP 1: Embed the query ─────────────────────────────────────────────
    query_vector = await embed_query(query)

    # ── STEP 2: RETRIEVE chunks using selected search method ────────────────
    print(f"\n[RETRIEVAL] Fetching {effective_top_k} chunks using {search_method}...")
    
    if search_method == "keyword":
        chunks = keyword_search_chunks(
            user_id=user_id,
            query=query,
            top_k=effective_top_k,
            doc_ids=doc_ids,
        )
    elif search_method == "mmr":
        chunks = mmr_search_chunks(
            user_id=user_id,
            query_embedding=query_vector,
            top_k=effective_top_k,
            doc_ids=doc_ids,
            lambda_param=lambda_param,
            max_distance=1.3,
        )
    elif search_method == "hybrid":
        chunks = hybrid_search_chunks(
            user_id=user_id,
            query=query,
            query_embedding=query_vector,
            top_k=effective_top_k,
            doc_ids=doc_ids,
            keyword_weight=keyword_weight,
            semantic_weight=1.0 - keyword_weight,
            lambda_param=lambda_param,
            max_distance=1.3,
        )
    else:  # semantic (default)
        chunks = query_similar_chunks(
            user_id=user_id,
            query_embedding=query_vector,
            top_k=effective_top_k,
            doc_ids=doc_ids,
            max_distance=1.3,
        )

    if not chunks:
        return {
            "answer": """## ⚠️ No Relevant Information Located

The search did not identify any provisions in the provided document(s) that address your inquiry.

**Possible Reasons:**
- The topic is not covered in the uploaded documents
- The document may still be processing; please wait a moment and try again
- Try rephrasing your question with different keywords or terminology

**Recommendation:**
1. Verify all relevant documents have been uploaded and fully processed
2. Rephrase your question using alternate legal terms or concepts
3. Try a different search method (keyword search for specific terms, for example)

If you believe this is an error, please review the document content and resubmit.""",
            "citations": [],
            "retrieved_chunks": [],
            "search_method": search_method,
            "tokens_used": initial_tokens,
            "window_info": window_info,
            "context_summary": context_summary,
            "retrieval_quality": {
                "chunks_retrieved": 0,
                "retrieval_method": search_method,
                "chunks_used_for_generation": 0,
            }
        }

    # ── STEP 2b: INTELLIGENTLY SELECT chunks for generation ────────────────
    # Use retrieved chunks directly (BM25/hybrid/MMR already optimized retrieval)
    # Adapt selection based on query complexity
    
    if query_analysis['complexity'] == 'complex':
        # Complex queries: use up to 7 chunks
        generation_chunks = chunks[:7]
    elif query_analysis['complexity'] == 'moderate':
        # Moderate: use up to 5 chunks
        generation_chunks = chunks[:5]
    else:
        # Simple: use up to 3-4 chunks
        generation_chunks = chunks[:4]
    
    print(f"[RETRIEVAL] Using {len(generation_chunks)} chunks for generation (complexity: {query_analysis['complexity']}, method: {search_method})")

    # ── STEP 3: Build context with confidence indicators ──────────────────
    context = build_confidence_aware_context(
        chunks=generation_chunks,
        doc_name_map=doc_name_map,
        include_confidence_indicators=True,  # Show confidence scores
    )
    
    context_token_breakdown = estimate_context_tokens(
        chunks=generation_chunks,
        doc_name_map=doc_name_map,
        chat_history=processed_history,
    )
    
    total_tokens_before_answer = initial_tokens + sum(
        v for k, v in context_token_breakdown.items() if k != "total"
    )
    
    print(f"\n[TOKENS] Context breakdown: {json.dumps(context_token_breakdown, indent=2)}")
    print(f"[TOKENS] Total before generation: {total_tokens_before_answer:,} tokens")

    # ── STEP 4: Build conversation messages ──────────────────────────────
    messages = []
    if processed_history:
        for msg in processed_history:
            messages.append({"role": msg["role"], "parts": [msg["content"]]})

    summary_prefix = context_summary if context_summary else ""
    
    # ENHANCED user message with stricter requirements
    user_message = f"""{summary_prefix}
═══════════════════════════════════════════════════════════════════════
                              LEGAL INQUIRY
                     (ENHANCED ACCURACY & VERIFICATION MODE)
═══════════════════════════════════════════════════════════════════════

QUESTION:
{query}

─────────────────────────────────────────────────────────────────────────
RELEVANT DOCUMENT CONTEXT
(Confidence scores: 🔴 HIGH (>80%) | 🟡 MODERATE (60-80%) | 🟠 LOW (<60%))
─────────────────────────────────────────────────────────────────────────

{context}

─────────────────────────────────────────────────────────────────────────
RESPONSE REQUIREMENTS - ENHANCED FOR ACCURACY
─────────────────────────────────────────────────────────────────────────

CRITICAL INSTRUCTION: Your response must be EXCLUSIVELY based on evidence from 
the document context above. Every factual claim MUST be directly traceable to a 
source. Hallucinations or unsupported claims will compromise the integrity of 
legal analysis and cannot be tolerated.

MANDATORY RESPONSE STRUCTURE:

1. DIRECT ANSWER
   • Provide clear, concise response to the inquiry (opening sentence)
   • Reference the primary source immediately
   • Example: "According to [Document Name | Page X], [answer]."

2. SUPPORTING EVIDENCE
   • Support EVERY claim with specific document references
   • Quote clause text directly or clearly mark as paraphrase
   • Format: [Source: Document Name | Page # | Section] for each claim

3. CONDITIONAL LANGUAGE & QUALIFICATIONS
   • Explicitly note any limitations, exceptions, or conditions
   • Use precise language: "states" (explicit) vs "implies" (inferred)
   • If information is partial, say "Based on available provisions..."

4. HANDLING MISSING INFORMATION
   • If NOT addressed in documents, state: "This matter is NOT addressed in the provided documents"
   • Identify what WAS found that might be relevant
   • Do NOT speculate or infer beyond what documents state

5. PROFESSIONAL FORMATTING
   • Use markdown: ##, **bold**, `code blocks` for clause references
   • Quote directly: "exact text from documents"
   • Multi-line clauses:
     ```
     Full clause text
     [Source: Document | Page | Section]
     ```

6. COMPLETENESS & ACCURACY
   • Address all aspects of the question
   • Include all document sources referenced
   • Note any contradictions between documents
   • Preserve all qualifying language and conditions

7. CONFIDENCE ASSESSMENT
   • For low-confidence sources (🟠): Acknowledge uncertainty
   • For moderate-confidence (🟡): Use cautious language
   • For high-confidence (🔴): Present findings clearly

ABSOLUTE PROHIBITIONS:
  ✗ NO external legal knowledge or general principles
  ✗ NO assumptions about unstated provisions
  ✗ NO generic legal advice ungrounded in documents
  ✗ NO unsourced assertions
  ✗ NO paraphrasing as fact without attribution

═══════════════════════════════════════════════════════════════════════
"""

    # ── STEP 5: Generate with multi-model fallback pipeline ────────────────
    contents = []
    for msg in messages:
        role = "user" if msg["role"] == "user" else "model"
        contents.append(types.Content(role=role, parts=[types.Part.from_text(text=msg["parts"][0])]))
    contents.append(types.Content(role="user", parts=[types.Part.from_text(text=user_message)]))

    answer = await _generate_with_fallback(
        contents=contents,
        system_instruction=SYSTEM_PROMPT,
        temperature=0.2,  # Keep low for accuracy
        max_output_tokens=1024,
        label="RAG",
        ollama_system=OLLAMA_SYSTEM_PROMPT,
    )

    if not answer:
        answer = """## ⚠️ Service Unavailable

We are currently experiencing high demand and were unable to generate a response at this time.

**What to do:**
1. Please wait a moment and try your question again
2. If the issue persists, try with fewer documents or a simpler question
3. Consider using keyword search for faster results

Our analysis engine will be available again shortly. We apologize for the inconvenience."""

    # ── STEP 6: Build citations from ALL retrieved chunks ────────────────
    # Include all chunks that were retrieved (for comprehensive source tracking)
    citations = []
    for chunk in chunks:
        doc_id = chunk["metadata"].get("doc_id", "")
        doc_name = (doc_name_map or {}).get(doc_id, f"Document {doc_id[:8]}")
        confidence = chunk.get("confidence_score", 0)
        citations.append({
            "doc_name": doc_name,
            "page_number": chunk["metadata"].get("page_number"),
            "clause_text": chunk["text"][:300],
            "clause_type": chunk["metadata"].get("clause_heading", "General"),
            "confidence_score": confidence,
            "was_used_in_generation": chunk in generation_chunks,
        })

    # ── STEP 7: Calculate final token usage ──────────────────────────────
    answer_tokens = count_tokens(answer)
    total_tokens_used = total_tokens_before_answer + answer_tokens
    
    # Add answer tokens to breakdown
    context_token_breakdown["answer"] = answer_tokens
    context_token_breakdown["total"] = total_tokens_used
    
    final_window_info = get_context_window_info(
        model_name=LLM_MODELS[0],
        current_tokens=total_tokens_used,
        expected_output_tokens=0,
    )
    
    print(f"\n[TOKENS] Answer generated: {answer_tokens:,} tokens")
    print(f"[TOKENS] TOTAL TOKENS USED: {total_tokens_used:,}")
    print(f"[TOKENS] Window remaining: {final_window_info['remaining_tokens']:,} tokens")
    
    # ── STEP 8: Prepare enhanced response ────────────────────────────────
    response = {
        "answer": answer,
        "citations": citations,
        "retrieved_chunks": chunks,
        "generation_chunks": generation_chunks,  # Which chunks were actually used
        "search_method": search_method,
        "tokens_used": total_tokens_used,
        "window_info": final_window_info,
        "token_breakdown": context_token_breakdown,
        "query_analysis": query_analysis,  # Include complexity analysis
        "retrieval_quality": {
            "chunks_retrieved": len(chunks),
            "chunks_used_for_generation": len(generation_chunks),
            "retrieval_method": search_method,
            "query_complexity": query_analysis.get("complexity"),
        },
    }
    
    if context_summary:
        response["context_summary"] = context_summary
        response["chat_history_summarized"] = True
    
    return response



async def compare_documents(
    user_id: str,
    doc_ids: List[str],
    aspect: str,
    doc_name_map: Optional[dict] = None,
) -> dict:
    """
    Compare multiple documents on a specific aspect using RAG.
    
    With proper context window management:
    - Tracks token usage across prompts and context
    - Prints remaining window size
    - Maintains conversation context
    
    Returns:
        {
            aspect: str,
            doc_results: [...],
            summary: str,
            tokens_used: int,
            window_info: {...}
        }
    """
    # ── TOKEN TRACKING & WINDOW MANAGEMENT ──────────────────────────────────
    
    aspect_tokens = count_tokens(aspect)
    initial_tokens = estimate_system_prompt_tokens() + aspect_tokens + (TOKENS_PER_MESSAGE * 10)
    
    print(f"\n[COMPARISON] Starting document comparison for aspect: '{aspect}'")
    print(f"[TOKENS] Initial tokens: {initial_tokens:,}")
    
    # Get window info
    window_info = get_context_window_info(
        model_name=LLM_MODELS[0],
        current_tokens=initial_tokens,
        expected_output_tokens=768,
    )
    print_context_window_status(window_info)
    
    # ── RETRIEVE RELEVANT CHUNKS ACROSS ALL DOCUMENTS ────────────────────────
    query_vector = await embed_query(f"{aspect} clause terms conditions")

    all_doc_results = []
    total_context_tokens = 0

    for doc_id in doc_ids:
        chunks = query_similar_chunks(
            user_id=user_id,
            query_embedding=query_vector,
            top_k=4,
            doc_ids=[doc_id],
            max_distance=1.3,
        )

        doc_name = (doc_name_map or {}).get(doc_id, f"Document {doc_id[:8]}")

        if chunks:
            chunk_text = chunks[0]["text"]
            total_context_tokens += count_tokens(chunk_text)
            all_doc_results.append({
                "doc_id": doc_id,
                "doc_name": doc_name,
                "finding": chunk_text[:200],
                "page": chunks[0]["metadata"].get("page_number"),
                "clause_text": chunk_text[:400],
            })
        else:
            all_doc_results.append({
                "doc_id": doc_id,
                "doc_name": doc_name,
                "finding": "Not mentioned",
                "page": None,
                "clause_text": "",
            })

    # ── BUILD CONTEXT AND ESTIMATE TOKENS ──────────────────────────────────
    context = "\n\n".join(
        f"[{r['doc_name']}] (Page {r['page']}): {r['clause_text']}"
        for r in all_doc_results
    )
    
    token_breakdown = {
        "system_prompt": estimate_system_prompt_tokens(),
        "aspect_query": aspect_tokens,
        "context": total_context_tokens,
        "prompt_overhead": TOKENS_PER_MESSAGE * 15,
    }
    token_breakdown["total"] = sum(v for k, v in token_breakdown.items() if k != "total")
    
    print(f"[TOKENS] Comparison token breakdown: {json.dumps(token_breakdown, indent=2)}")
    
    # ── GENERATE COMPARISON SUMMARY ────────────────────────────────────────
    
    # Full prompt for Gemini (detailed 6-section response)
    prompt = COMPARISON_PROMPT.format(aspect=aspect, context=context)

    # Concise prompt for Ollama fallback (fast, focused)
    ollama_prompt = OLLAMA_COMPARISON_PROMPT.format(aspect=aspect, context=context)

    prompt_tokens = count_tokens(prompt)
    total_before_answer = initial_tokens + token_breakdown["total"]
    
    print(f"[TOKENS] Tokens before LLM call: {total_before_answer:,}")
    
    summary_text = await _generate_with_fallback(
        contents=prompt,
        temperature=0.2,
        max_output_tokens=768,
        label=f"Compare:{aspect}",
        ollama_contents=ollama_prompt,
        ollama_system="""You are LexiChain, a professional legal comparison specialist.
        
Provide structured, professional analysis using markdown formatting.
- Use clear section headers (##, ###)
- Include specific citations [Source: Document | Page | Section]
- Format tables for structured comparisons
- Use **bold** for key terms and document names
- Use `code blocks` for direct quotes
- Be precise, balanced, and actionable
Keep response professional and comprehensive.""",
    )

    summary_text = summary_text or """## ⚠️ Comparison Generation Unavailable

Unable to generate the comparison analysis at this time due to service constraints.

**What to do:**
1. Wait a moment and try the comparison again
2. Try comparing fewer documents or a simpler aspect
3. Check that all documents have completed processing

The analysis will be available shortly. We apologize for any inconvenience."""

    # ── CALCULATE FINAL TOKEN USAGE ────────────────────────────────────────
    answer_tokens = count_tokens(summary_text)
    total_tokens_used = total_before_answer + answer_tokens
    
    # Add answer tokens to breakdown
    token_breakdown["answer"] = answer_tokens
    token_breakdown["total"] = total_tokens_used
    
    final_window_info = get_context_window_info(
        model_name=LLM_MODELS[0],
        current_tokens=total_tokens_used,
        expected_output_tokens=0,
    )
    
    print(f"[TOKENS] Answer generated: {answer_tokens:,} tokens")
    print(f"[TOKENS] TOTAL TOKENS USED: {total_tokens_used:,}")
    print(f"[TOKENS] Window remaining: {final_window_info['remaining_tokens']:,} tokens\n")
    
    return {
        "aspect": aspect,
        "doc_results": all_doc_results,
        "summary": summary_text,
        "tokens_used": total_tokens_used,
        "window_info": final_window_info,
        "token_breakdown": token_breakdown,
    }
