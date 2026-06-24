"""
Advanced re-ranking pipeline for improved retrieval accuracy.
Uses cross-encoder scoring to re-rank chunks by semantic relevance to the query.
Prevents hallucinations by filtering low-confidence chunks.
"""

from typing import List, Optional, Dict
import json

try:
    from sentence_transformers import CrossEncoder
    CROSS_ENCODER_AVAILABLE = True
except ImportError:
    CROSS_ENCODER_AVAILABLE = False
    print("⚠️  sentence-transformers not available. Install: pip install sentence-transformers")


# Initialize cross-encoder model (cached)
_cross_encoder_model = None


def _get_cross_encoder():
    """Get or initialize the cross-encoder model."""
    global _cross_encoder_model, CROSS_ENCODER_AVAILABLE
    if _cross_encoder_model is None and CROSS_ENCODER_AVAILABLE:
        try:
            print("[RERANKER] Loading cross-encoder model: cross-encoder/ms-marco-MiniLM-L-6-v2...")
            _cross_encoder_model = CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')
            print("[RERANKER] ✓ Cross-encoder model loaded successfully")
        except Exception as e:
            print(f"[RERANKER] ⚠️  Failed to load cross-encoder: {e}")
            CROSS_ENCODER_AVAILABLE = False
    return _cross_encoder_model


def rerank_chunks_by_relevance(
    query: str,
    chunks: List[dict],
    top_k: int = 5,
    confidence_threshold: float = 0.3,
    use_cross_encoder: bool = True,
) -> tuple[List[dict], Dict]:
    """
    Re-rank chunks by semantic relevance using cross-encoder.
    Filters out low-confidence chunks to prevent hallucinations.
    
    Args:
        query: User's question
        chunks: Retrieved chunks with text and metadata
        top_k: Number of chunks to return after re-ranking
        confidence_threshold: Minimum confidence score to include (0.0-1.0)
        use_cross_encoder: Whether to use cross-encoder for re-ranking
    
    Returns:
        (reranked_chunks, scoring_metadata)
        where scoring_metadata contains:
            - scores: List of confidence scores per chunk
            - average_confidence: Average confidence of selected chunks
            - filtered_count: Number of chunks filtered out
            - reranking_method: "cross-encoder" or "distance-based"
    """
    
    if not chunks:
        return [], {
            "scores": [],
            "average_confidence": 0.0,
            "filtered_count": 0,
            "reranking_method": "none"
        }
    
    scoring_metadata = {
        "scores": [],
        "average_confidence": 0.0,
        "filtered_count": 0,
        "reranking_method": "distance-based",
        "cross_encoder_available": CROSS_ENCODER_AVAILABLE,
    }
    
    # Method 1: Cross-encoder re-ranking (more accurate)
    if use_cross_encoder and CROSS_ENCODER_AVAILABLE:
        model = _get_cross_encoder()
        if model is not None:
            try:
                # Prepare query-chunk pairs
                pairs = []
                chunk_texts = []
                for chunk in chunks:
                    chunk_text = chunk.get("text", "")
                    pairs.append([query, chunk_text])
                    chunk_texts.append(chunk_text)
                
                # Score all pairs
                scores = model.predict(pairs)
                
                # Normalize scores to 0-1 range
                scores = (scores - scores.min()) / (scores.max() - scores.min() + 1e-8)
                
                # Add scores to chunks
                scored_chunks = []
                for i, chunk in enumerate(chunks):
                    chunk["confidence_score"] = float(scores[i])
                    chunk["rerank_score"] = float(scores[i])
                    scored_chunks.append(chunk)
                
                scoring_metadata["reranking_method"] = "cross-encoder"
                scoring_metadata["scores"] = scores.tolist()
                
            except Exception as e:
                print(f"[RERANKER] Error in cross-encoder: {e}. Falling back to distance-based.")
                scored_chunks = _score_by_distance(chunks)
                scoring_metadata["reranking_method"] = "distance-based (fallback)"
    else:
        # Method 2: Distance-based scoring (fallback)
        scored_chunks = _score_by_distance(chunks)
        if CROSS_ENCODER_AVAILABLE:
            scoring_metadata["reranking_method"] = "distance-based (not requested)"
        else:
            scoring_metadata["reranking_method"] = "distance-based (no cross-encoder)"
    
    # Sort by confidence score
    scored_chunks.sort(key=lambda x: x.get("confidence_score", 0), reverse=True)
    
    # Filter by confidence threshold
    filtered_chunks = [
        chunk for chunk in scored_chunks
        if chunk.get("confidence_score", 0) >= confidence_threshold
    ]
    
    # Calculate statistics
    scoring_metadata["filtered_count"] = len(scored_chunks) - len(filtered_chunks)
    
    if filtered_chunks:
        confidences = [chunk.get("confidence_score", 0) for chunk in filtered_chunks]
        scoring_metadata["average_confidence"] = sum(confidences) / len(confidences)
        scoring_metadata["scores"] = confidences
    else:
        # If all filtered out, include top chunk anyway (with warning)
        if scored_chunks:
            print(f"[RERANKER] ⚠️  All chunks below confidence threshold {confidence_threshold}. "
                  f"Using highest-scoring chunk (score: {scored_chunks[0].get('confidence_score', 0):.3f})")
            filtered_chunks = [scored_chunks[0]]
            scoring_metadata["filtered_count"] = len(scored_chunks) - 1
            scoring_metadata["average_confidence"] = scored_chunks[0].get("confidence_score", 0)
            scoring_metadata["confidence_warning"] = True
    
    # Return top-k after filtering
    return filtered_chunks[:top_k], scoring_metadata


def _score_by_distance(chunks: List[dict]) -> List[dict]:
    """
    Score chunks based on semantic distance (fallback method).
    
    Converts cosine distance to confidence score:
    - distance 0 (identical) → confidence 1.0
    - distance 0.5 → confidence 0.75
    - distance 1.0 → confidence 0.5
    - distance 1.3 (threshold) → confidence 0.0
    """
    for chunk in chunks:
        distance = chunk.get("distance", 1.3)
        # Convert distance to confidence: 1.0 - (distance / 1.3)
        confidence = max(0.0, 1.0 - (distance / 1.3))
        chunk["confidence_score"] = confidence
        chunk["rerank_score"] = confidence
    
    return chunks


def analyze_query_complexity(query: str) -> Dict:
    """
    Analyze query to determine optimal retrieval parameters.
    
    Returns:
        {
            "complexity": "simple" | "moderate" | "complex",
            "recommended_top_k": int,
            "suggested_method": "semantic" | "keyword" | "hybrid",
            "question_count": int,
            "keyword_density": float,
            "requires_multiple_docs": bool,
        }
    """
    
    # Simple heuristics for query analysis
    query_lower = query.lower()
    
    # Count questions (?, compound sentences)
    question_count = query.count("?") + (query.count(" and ") + query.count(" or ")) // 2
    
    # Legal keywords that indicate complexity
    legal_keywords = [
        "payment", "liability", "indemnification", "breach", "termination",
        "compensation", "damages", "obligations", "warranties", "representations",
        "conditions", "precedent", "limitation", "exception", "amendment",
        "force majeure", "governing law", "jurisdiction", "arbitration"
    ]
    keyword_count = sum(1 for kw in legal_keywords if kw in query_lower)
    keyword_density = keyword_count / len(query.split()) if query.split() else 0
    
    # Complexity classification
    if question_count > 2 or keyword_density > 0.4:
        complexity = "complex"
        recommended_top_k = 8
        suggested_method = "hybrid"
    elif question_count > 1 or keyword_density > 0.2:
        complexity = "moderate"
        recommended_top_k = 6
        suggested_method = "hybrid"
    else:
        complexity = "simple"
        recommended_top_k = 4
        suggested_method = "semantic"
    
    # Multi-document indicator
    requires_multiple_docs = any(
        phrase in query_lower
        for phrase in ["compare", "difference", "between", "vs", "which one", "all documents"]
    )
    
    return {
        "complexity": complexity,
        "recommended_top_k": recommended_top_k,
        "suggested_method": suggested_method,
        "question_count": question_count,
        "keyword_density": keyword_density,
        "requires_multiple_docs": requires_multiple_docs,
    }


def build_confidence_aware_context(
    chunks: List[dict],
    doc_name_map: Optional[dict] = None,
    include_confidence_indicators: bool = True,
) -> str:
    """
    Build context from chunks with confidence indicators.
    Helps users understand which information is most reliable.
    
    Args:
        chunks: Ranked chunks with confidence scores
        doc_name_map: Mapping of doc_id to document names
        include_confidence_indicators: Whether to show confidence badges
    
    Returns:
        Formatted context string
    """
    
    if not chunks:
        return "[No relevant context available]"
    
    context_parts = []
    
    for i, chunk in enumerate(chunks, 1):
        doc_id = chunk["metadata"].get("doc_id", "unknown")
        doc_name = (doc_name_map or {}).get(doc_id, f"Document {doc_id[:8]}")
        page = chunk["metadata"].get("page_number", "?")
        heading = chunk["metadata"].get("clause_heading", "General")
        confidence = chunk.get("confidence_score", 0)
        
        # Confidence indicator badge
        if include_confidence_indicators:
            if confidence >= 0.8:
                confidence_badge = "🔴 HIGH CONFIDENCE"
            elif confidence >= 0.6:
                confidence_badge = "🟡 MODERATE CONFIDENCE"
            else:
                confidence_badge = "🟠 LOW CONFIDENCE"
        else:
            confidence_badge = ""
        
        # Source information
        header = f"### [{i}] {doc_name}"
        source_info = f"**Source:** Page {page} | Section: {heading}"
        
        if confidence_badge:
            source_info += f" | {confidence_badge} ({confidence:.1%})"
        
        context_parts.append(
            f"{header}\n{source_info}\n\n{chunk['text']}"
        )
    
    separator = "\n\n" + "─" * 73 + "\n\n"
    return separator.join(context_parts)


def generate_retrieval_summary(
    scoring_metadata: Dict,
    chunks_count: int,
    search_method: str,
) -> str:
    """
    Generate a summary of retrieval quality for debugging/monitoring.
    
    Returns:
        Formatted summary string
    """
    
    summary_parts = [
        f"📊 Retrieval Quality Report",
        f"├─ Search Method: {search_method}",
        f"├─ Re-ranking Method: {scoring_metadata.get('reranking_method', 'none')}",
        f"├─ Chunks Retrieved: {chunks_count}",
        f"├─ Chunks After Filtering: {chunks_count - scoring_metadata.get('filtered_count', 0)}",
        f"├─ Average Confidence: {scoring_metadata.get('average_confidence', 0):.1%}",
    ]
    
    if scoring_metadata.get('confidence_warning'):
        summary_parts.append(f"└─ ⚠️  Low confidence scores detected")
    else:
        summary_parts.append(f"└─ ✓ Confidence scores acceptable")
    
    return "\n".join(summary_parts)
