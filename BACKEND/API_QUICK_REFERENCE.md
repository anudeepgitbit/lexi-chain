# Quick Reference: Hybrid Search API

## Endpoint

```
POST /api/analysis/chat
```

## Request Schema

```json
{
  "query": "string (required)",
  "doc_ids": ["string (required, 1-3 docs)"],
  "session_id": "string (optional)",
  "search_method": "string (optional, default: 'semantic')",
  "keyword_weight": "float (optional, default: 0.3)",
  "lambda_param": "float (optional, default: 0.6)"
}
```

## Response Schema

```json
{
  "answer": "string",
  "citations": [
    {
      "doc_name": "string",
      "page_number": "int",
      "clause_text": "string",
      "clause_type": "string"
    }
  ],
  "session_id": "string",
  "search_method": "string"
}
```

## Search Method Reference

### 1️⃣ Semantic (Default)
```bash
curl -X POST http://localhost:8000/api/analysis/chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer TOKEN" \
  -d '{
    "query": "What are the payment terms?",
    "doc_ids": ["doc123"],
    "search_method": "semantic"
  }'
```
**Use when**: Need to understand context and meaning
**Speed**: ⚡⚡⚡ Fast
**Best for**: General Q&A, summarization

---

### 2️⃣ Keyword (BM25)
```bash
curl -X POST http://localhost:8000/api/analysis/chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer TOKEN" \
  -d '{
    "query": "Payment terms clause Section 3",
    "doc_ids": ["doc123"],
    "search_method": "keyword"
  }'
```
**Use when**: Need exact term matching
**Speed**: ⚡⚡⚡⚡ Fastest
**Best for**: Finding specific clauses, technical searches

---

### 3️⃣ MMR (Maximum Marginal Relevance)
```bash
curl -X POST http://localhost:8000/api/analysis/chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer TOKEN" \
  -d '{
    "query": "Summarize all liability terms",
    "doc_ids": ["doc123"],
    "search_method": "mmr",
    "lambda_param": 0.4
  }'
```
**Use when**: Need diverse results without redundancy
**Speed**: ⚡⚡ Medium
**Best for**: Summaries, comprehensive analysis
**Parameters**:
- `lambda_param`: 0.4 (favor diversity) to 0.8 (favor relevance)

---

### 4️⃣ Hybrid (Recommended) 🌟
```bash
curl -X POST http://localhost:8000/api/analysis/chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer TOKEN" \
  -d '{
    "query": "What are the payment terms and conditions?",
    "doc_ids": ["doc123", "doc456"],
    "search_method": "hybrid",
    "keyword_weight": 0.3,
    "lambda_param": 0.6
  }'
```
**Use when**: Need balanced accuracy (recommended default)
**Speed**: ⚡⚡ Medium
**Best for**: All-purpose legal document analysis
**Parameters**:
- `keyword_weight`: 0.0-1.0 (higher = more keyword emphasis)
  - 0.2: Emphasize semantic understanding
  - 0.3: Balanced (default)
  - 0.5: Equal weight to both
  - 0.7: Emphasize keywords
- `lambda_param`: 0.0-1.0 (higher = more relevance, less diversity)
  - 0.4: Favor diversity
  - 0.6: Balanced (default)
  - 0.8: Favor relevance

---

## Document Format Support

### Supported Formats
- ✅ PDF (Digital & Scanned with OCR)
- ✅ DOCX (Word Documents)
- ✅ DOC (Legacy Word)
- ✅ TXT (Plain Text)

### Example: Upload Different Formats
```bash
# PDF Upload
curl -X POST http://localhost:8000/api/documents/upload \
  -H "Authorization: Bearer TOKEN" \
  -F "files=@contract.pdf"

# Word Document Upload
curl -X POST http://localhost:8000/api/documents/upload \
  -H "Authorization: Bearer TOKEN" \
  -F "files=@agreement.docx"

# Text File Upload
curl -X POST http://localhost:8000/api/documents/upload \
  -H "Authorization: Bearer TOKEN" \
  -F "files=@terms.txt"
```

---

## Use Case Examples

### Use Case 1: Finding Specific Clause
**Query**: "What is the confidentiality period?"
**Recommended Method**: `keyword`
```json
{
  "search_method": "keyword"
}
```
**Why**: Exact term matching for precise clause location

---

### Use Case 2: Understanding Contract Obligations
**Query**: "What are the supplier's main obligations?"
**Recommended Method**: `hybrid`
```json
{
  "search_method": "hybrid",
  "keyword_weight": 0.4,
  "lambda_param": 0.6
}
```
**Why**: Combines exact terminology with semantic understanding

---

### Use Case 3: Risk Analysis
**Query**: "What are all the liability limitations across both contracts?"
**Recommended Method**: `mmr`
```json
{
  "search_method": "mmr",
  "lambda_param": 0.5
}
```
**Why**: Diverse results avoid redundancy, show complete picture

---

### Use Case 4: Contract Comparison
**Query**: "Compare payment terms in both documents"
**Recommended Method**: `hybrid`
```json
{
  "search_method": "hybrid",
  "keyword_weight": 0.35,
  "lambda_param": 0.5
}
```
**Why**: Balance between exact matching and semantic similarity

---

### Use Case 5: Summarization
**Query**: "Summarize the key terms of this agreement"
**Recommended Method**: `mmr`
```json
{
  "search_method": "mmr",
  "lambda_param": 0.4
}
```
**Why**: MMR ensures comprehensive coverage without repetition

---

## Parameter Quick Guide

### Choosing Between Methods

```
Does the query need exact keywords?
├─ YES → Use "keyword"
└─ NO → Need diverse results?
   ├─ YES → Use "mmr"
   └─ NO → Use "semantic" (fast) or "hybrid" (better)
```

### Tuning keyword_weight (Hybrid Only)

```
More Keywords Needed?
├─ Low recall on searches (missing results)
│  └─ Increase keyword_weight (try 0.4-0.5)
└─ Low precision (irrelevant results)
   └─ Decrease keyword_weight (try 0.2-0.3)
```

### Tuning lambda_param (MMR/Hybrid)

```
Too Much Duplication?
├─ Results are repetitive
│  └─ Decrease lambda_param (try 0.4-0.5)
└─ Results are too different from query
   └─ Increase lambda_param (try 0.7-0.8)
```

---

## Performance Tips

1. **Semantic for Speed**: Use "semantic" when latency matters
2. **Keyword for Precision**: Use "keyword" for exact matches
3. **Hybrid as Default**: Use "hybrid" when unsure
4. **MMR for Diversity**: Use "mmr" for summaries/comprehensive analysis
5. **Batch Queries**: Process multiple questions at once to amortize overhead
6. **Cache Results**: Consider caching frequent queries

---

## Troubleshooting

### "No relevant information found"
- Try different search method (e.g., switch from "semantic" to "hybrid")
- Rephrase query with more keywords
- Ensure document has finished processing

### "Results seem irrelevant"
- Use "keyword" search if exact terms exist
- Increase `keyword_weight` in hybrid mode
- Try more specific query terms

### "Results are too similar"
- Use "mmr" instead of "semantic"
- Decrease `lambda_param` to emphasize diversity

### "Results missing important terms"
- Use "keyword" or increase `keyword_weight`
- Check if terms are in documents (by keyword search first)

---

## API Response Examples

### Semantic Search Response
```json
{
  "answer": "The payment terms are 30 days net from invoice date...",
  "citations": [
    {
      "doc_name": "Service Agreement",
      "page_number": 5,
      "clause_text": "Payment shall be made within 30 days of invoice date...",
      "clause_type": "Payment Terms"
    }
  ],
  "session_id": "sess_123abc",
  "search_method": "semantic"
}
```

### Hybrid Search Response (Same Format)
```json
{
  "answer": "...",
  "citations": [...],
  "session_id": "...",
  "search_method": "hybrid"
}
```

---

## Integration Examples

### Python Backend
```python
import httpx

client = httpx.AsyncClient()
response = await client.post(
    "http://localhost:8000/api/analysis/chat",
    headers={"Authorization": f"Bearer {token}"},
    json={
        "query": "What are the payment terms?",
        "doc_ids": ["doc123"],
        "search_method": "hybrid",
        "keyword_weight": 0.3,
        "lambda_param": 0.6
    }
)
result = response.json()
print(result["answer"])
```

### JavaScript/Node.js
```javascript
const response = await fetch('/api/analysis/chat', {
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${token}`,
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({
    query: 'What are the payment terms?',
    doc_ids: ['doc123'],
    search_method: 'hybrid',
    keyword_weight: 0.3,
    lambda_param: 0.6
  })
});

const { answer, citations } = await response.json();
console.log(answer);
```

### React Component
```jsx
const [answer, setAnswer] = useState('');
const [searchMethod, setSearchMethod] = useState('hybrid');

const handleQuery = async (query, docIds) => {
  const response = await fetch('/api/analysis/chat', {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${authToken}`,
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({
      query,
      doc_ids: docIds,
      search_method: searchMethod
    })
  });
  
  const data = await response.json();
  setAnswer(data.answer);
};
```

---

## Version History

| Version | Changes |
|---------|---------|
| 1.0 | Initial release with 4 search methods |
| 1.0 | Format-agnostic document extraction |
| 1.0 | BM25 keyword search algorithm |
| 1.0 | MMR diversity optimization |
| 1.0 | Hybrid search combination |

---

## Support & Feedback

For issues, questions, or feature requests:
1. Check [HYBRID_SEARCH_GUIDE.md](./HYBRID_SEARCH_GUIDE.md) for detailed documentation
2. Review [IMPLEMENTATION_SUMMARY.md](./IMPLEMENTATION_SUMMARY.md) for technical details
3. Check logs for error messages and timestamps
