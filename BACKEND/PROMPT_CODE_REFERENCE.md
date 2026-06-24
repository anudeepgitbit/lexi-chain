# Code Location Reference: Enhanced Prompts in rag.py

## 📍 Where to Find Each Prompt in `BACKEND/app/services/rag.py`

---

## 1. SYSTEM_PROMPT (Primary Gemini Instructions)

**Location**: Lines ~273-316  
**What it does**: Sets the professional legal assistant personality and output requirements for Google Gemini

**Key Sections**:
- Professional header with visual structure
- 5 Core Principles (Contextual Accuracy, Professional Formatting, etc.)
- Response Structure Guidelines
- Formatting Standards
- Essential Rules (✓ and ✗)

**Used by**: `_generate_with_fallback()` for Gemini API calls

**Size**: 60+ lines (7.5× larger than original)

**Example**:
```python
SYSTEM_PROMPT = """
═══════════════════════════════════════════════════════════════════════
                           LexiChain Legal Assistant
═══════════════════════════════════════════════════════════════════════

You are a professional legal document analysis assistant...
[60+ lines of detailed instructions]
"""
```

---

## 2. OLLAMA_SYSTEM_PROMPT (Local Model Instructions)

**Location**: Lines ~318-330  
**What it does**: Streamlined instructions for fast local Ollama model

**Key Features**:
- Concise but comprehensive
- Core directives format
- Output quality standards

**Used by**: `_generate_with_fallback()` for Ollama local model

**Size**: 12 lines (6× larger than original)

**Example**:
```python
OLLAMA_SYSTEM_PROMPT = """
You are LexiChain, a professional legal document analyst.

CORE DIRECTIVES:
1. Answer ONLY from provided documents...
[12 lines of concise instructions]
"""
```

---

## 3. COMPARISON_PROMPT (Detailed Comparison Framework)

**Location**: Lines ~332-440  
**What it does**: Template for detailed comparative analysis of multiple documents

**Structure**: 6 mandatory sections:
1. Comparative Overview
2. Document-by-Document Analysis
3. Side-by-Side Comparison Table
4. Material Differences & Implications
5. Risk Analysis & Considerations
6. Summary & Recommendations

**Used by**: `compare_documents()` function for Gemini

**Size**: 110+ lines (5.5× larger than original)

**Parameters**:
- `{aspect}`: The aspect to compare (e.g., "payment terms")
- `{context}`: Retrieved document chunks

**Example Usage**:
```python
prompt = COMPARISON_PROMPT.format(aspect="payment terms", context=context)
summary_text = await _generate_with_fallback(
    contents=prompt,
    temperature=0.2,
    max_output_tokens=768,
    label=f"Compare:{aspect}",
)
```

---

## 4. OLLAMA_COMPARISON_PROMPT (Fast Comparison)

**Location**: Lines ~442-470  
**What it does**: Concise comparison template for Ollama fallback

**Structure**: 4 focused sections:
1. Overview
2. Document-by-Document Analysis
3. Key Differences
4. Recommendation

**Used by**: `compare_documents()` function for Ollama fallback

**Size**: 20+ lines (4× larger than original)

**Parameters**:
- `{aspect}`: The aspect being compared
- `{context}`: Document chunks

---

## 5. build_context_from_chunks() Function (Context Formatting)

**Location**: Lines ~473-507  
**What it does**: Formats retrieved chunks into professional context for LLM

**Enhancements**:
- Numbered headers: `### [1] Document Name`
- Source info: Page, Section, Relevance
- Relevance indicators:
  - "Highly Relevant" (distance < 0.5)
  - "Relevant" (distance 0.5-0.8)
  - "Related" (distance > 0.8)
- Professional separators: `─` × 73

**Called by**: `rag_query()` function

**Input**: 
- `chunks`: List of document chunks with metadata
- `doc_name_map`: Dictionary mapping doc_id to display name

**Output**:
```
### [1] Service Agreement
**Source:** Page 5 | Section: Payment Terms | Relevance: Highly Relevant

[Chunk text...]

─────────────────────────────────────────────────────────────────────────

### [2] Vendor Contract
**Source:** Page 12 | Section: Compensation | Relevance: Relevant

[Chunk text...]
```

**Code Example**:
```python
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
        
        # Relevance indicator based on distance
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
```

---

## 6. User Message Construction in rag_query()

**Location**: Lines ~650-700  
**What it does**: Constructs the professional inquiry prompt for each user query

**Structure**:
- Visual header: `═══...═══`
- Clear QUESTION section
- RELEVANT DOCUMENT CONTEXT (formatted by build_context_from_chunks)
- RESPONSE REQUIREMENTS (7 explicit directives)
- Professional dividers

**Called by**: `rag_query()` async function

**Variables Used**:
- `{query}`: User's question
- `{context}`: Formatted context from build_context_from_chunks()

**Code Example**:
```python
user_message = f"""
═══════════════════════════════════════════════════════════════════════
                              LEGAL INQUIRY
═══════════════════════════════════════════════════════════════════════

QUESTION:
{query}

─────────────────────────────────────────────────────────────────────────
RELEVANT DOCUMENT CONTEXT
─────────────────────────────────────────────────────────────────────────

{context}

─────────────────────────────────────────────────────────────────────────
RESPONSE REQUIREMENTS
─────────────────────────────────────────────────────────────────────────

Based EXCLUSIVELY on the context provided above:

1. DIRECT ANSWER: Provide a clear, concise response...
2. SUPPORTING EVIDENCE: Support answer with specific references...
[7 requirements total...]

═══════════════════════════════════════════════════════════════════════
"""
```

---

## 7. No Relevant Information Response

**Location**: Lines ~615-630  
**What it does**: Professional error message when search finds no chunks

**Components**:
- Warning emoji: ⚠️
- Clear heading
- Possible reasons list
- Actionable recommendations
- Professional formatting

**Returned by**: `rag_query()` function when `chunks` is empty

**Code Example**:
```python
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
    }
```

---

## 8. Service Unavailable Response

**Location**: Lines ~813-820  
**What it does**: Professional error when LLM generation fails

**Components**:
- Warning header
- Clear explanation
- 3 specific action items
- Alternative suggestions
- Maintained professionalism

**Returned by**: `rag_query()` function when `answer` is empty

**Code Example**:
```python
if not answer:
    answer = """## ⚠️ Service Unavailable

We are currently experiencing high demand and were unable to generate a response at this time.

**What to do:**
1. Please wait a moment and try your question again
2. If the issue persists, try with fewer documents or a simpler question
3. Consider using keyword search for faster results

Our analysis engine will be available again shortly. We apologize for the inconvenience."""
```

---

## 9. Comparison Failure Response

**Location**: Lines ~813-820  
**What it does**: Error message when comparison generation fails

**Components**:
- Professional explanation
- Troubleshooting steps
- Alternative approach suggestions
- Confidence in future availability

**Code Example**:
```python
"summary": summary_text or """## ⚠️ Comparison Generation Unavailable

Unable to generate the comparison analysis at this time due to service constraints.

**What to do:**
1. Wait a moment and try the comparison again
2. Try comparing fewer documents or a simpler aspect
3. Check that all documents have completed processing

The analysis will be available shortly. We apologize for any inconvenience."""
```

---

## 📝 Function Signature Reference

### rag_query() - Main RAG Pipeline

```python
async def rag_query(
    user_id: str,
    query: str,
    doc_ids: List[str],
    doc_name_map: Optional[dict] = None,
    chat_history: Optional[List[dict]] = None,
    top_k: int = 5,
    search_method: str = "semantic",
    keyword_weight: float = 0.3,
    lambda_param: float = 0.6,
) -> dict:
    """
    Full RAG pipeline: embed query → retrieve chunks → filter → generate answer.
    
    Returns:
        {
            answer: str,  # Professional formatted answer
            citations: [...],  # [Source: Doc | Page | Section]
            retrieved_chunks: [...],
            search_method: str
        }
    """
```

**Prompts Used**:
1. SYSTEM_PROMPT
2. OLLAMA_SYSTEM_PROMPT
3. build_context_from_chunks()
4. user_message format

---

### compare_documents() - Comparison Pipeline

```python
async def compare_documents(
    user_id: str,
    doc_ids: List[str],
    aspect: str,
    doc_name_map: Optional[dict] = None,
) -> dict:
    """
    Compare multiple documents on a specific aspect using RAG.
    
    Returns:
        {
            aspect: str,
            doc_results: [...],
            summary: str  # Professional formatted comparison
        }
    """
```

**Prompts Used**:
1. COMPARISON_PROMPT
2. OLLAMA_COMPARISON_PROMPT

---

## 🔍 Quick Search Guide

| What You Need | Where to Find | Line Range |
|---------------|---------------|-----------|
| Main system instructions | SYSTEM_PROMPT | ~273-316 |
| Ollama fallback instructions | OLLAMA_SYSTEM_PROMPT | ~318-330 |
| Comparison template | COMPARISON_PROMPT | ~332-440 |
| Ollama comparison | OLLAMA_COMPARISON_PROMPT | ~442-470 |
| Context formatting | build_context_from_chunks() | ~473-507 |
| User query format | rag_query() user_message | ~650-700 |
| No info error | rag_query() if not chunks | ~615-630 |
| Service error | rag_query() if not answer | ~813-820 |
| Comparison error | compare_documents() fallback | ~813-820 |

---

## ✏️ Modifying Prompts

### Step-by-Step Guide

1. **Open the file**: `BACKEND/app/services/rag.py`
2. **Find the prompt**: Use line numbers from reference above
3. **Edit the string**: Modify the prompt text while maintaining structure
4. **Validate syntax**: Make sure triple quotes and escaping are correct
5. **Test the change**: Run sample queries to verify output
6. **Document the change**: Update this reference if adding new sections

### Syntax Rules for Prompts

```python
# Correct format:
SYSTEM_PROMPT = """
[Multi-line string with content]
"""

# For strings with special characters:
PROMPT = """
Use **bold** for emphasis
Use `code` for references
Use \n for newlines
"""

# For format variables:
PROMPT = """
This {variable} will be replaced.
"""
prompt = PROMPT.format(variable="value")
```

---

## 🚀 Integration Points

### Where These Prompts Are Used

```
User Query (Frontend)
    ↓
ChatRequest (API)
    ↓
chat_with_documents() (analysis.py)
    ↓
rag_query() (rag.py) ← Uses SYSTEM_PROMPT
    ├─ build_context_from_chunks() ← Professional formatting
    ├─ user_message construction ← LEGAL INQUIRY format
    ├─ _generate_with_fallback() ← SYSTEM/OLLAMA prompts
    └─ Response construction
        ↓
ChatResponse (API)
    ↓
User (Frontend)
```

### Document Comparison Flow

```
User Query (Frontend)
    ↓
compare_documents() (rag.py)
    ├─ COMPARISON_PROMPT ← Main Gemini template
    ├─ OLLAMA_COMPARISON_PROMPT ← Fallback template
    └─ _generate_with_fallback()
        ↓
Professional Comparison Response
    ↓
User (Frontend)
```

---

## 📚 Documentation Cross-Reference

| Document | Purpose | Coverage |
|----------|---------|----------|
| PROMPT_ENGINEERING_GUIDE.md | Complete reference | All prompts & concepts |
| PROMPT_BEFORE_AFTER.md | Visual comparison | Examples & improvements |
| PROMPT_ENHANCEMENT_SUMMARY.md | Executive overview | Metrics & deployment |
| PROMPT_QUICK_REFERENCE.md | Quick info | Key features & examples |
| This file | Code location | Exact line numbers |

---

## ✅ Implementation Checklist

When deploying or modifying prompts:

- [ ] Located prompt in rag.py
- [ ] Reviewed current version
- [ ] Made necessary changes
- [ ] Validated Python syntax
- [ ] Tested with sample query
- [ ] Verified output format
- [ ] Checked error messages
- [ ] Updated documentation
- [ ] Noted line number changes
- [ ] Committed to version control

---

## 📞 Support

For questions about:
- **Prompt content**: See PROMPT_ENGINEERING_GUIDE.md
- **Examples**: See PROMPT_BEFORE_AFTER.md
- **Metrics**: See PROMPT_ENHANCEMENT_SUMMARY.md
- **Location**: See this file (PROMPT_CODE_REFERENCE.md)
- **Features**: See PROMPT_QUICK_REFERENCE.md

All documentation is in `BACKEND/` directory.
