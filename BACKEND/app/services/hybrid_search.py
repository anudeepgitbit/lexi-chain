"""Hybrid search: keyword search (BM25) + semantic search with MMR (Maximum Marginal Relevance)."""

import math
from typing import Any, Dict, List, Optional, Tuple
from collections import Counter
import re


class BM25:
    """BM25 ranking algorithm for keyword-based search."""
    
    def __init__(self, corpus: List[str]):
        """Initialize BM25 with a corpus of documents."""
        self.corpus = corpus
        self.k1 = 1.5  # Saturation point
        self.b = 0.75  # Length normalization
        self.docs = [self._tokenize(doc) for doc in corpus]
        self.idf = self._compute_idf()
        self.avg_doc_len = sum(len(doc) for doc in self.docs) / max(len(self.docs), 1)
    
    @staticmethod
    def _tokenize(text: str) -> List[str]:
        """Simple tokenization: lowercase, split by non-alphanumeric."""
        text = text.lower()
        # Keep alphanumeric and hyphens
        tokens = re.findall(r"\b\w+\b", text)
        return tokens
    
    def _compute_idf(self) -> Dict[str, float]:
        """Compute IDF (Inverse Document Frequency) for all terms."""
        idf = {}
        n_docs = len(self.docs)
        
        for doc in self.docs:
            unique_terms = set(doc)
            for term in unique_terms:
                idf[term] = idf.get(term, 0) + 1
        
        for term in idf:
            # BM25 IDF formula
            idf[term] = math.log(1 + (n_docs - idf[term] + 0.5) / (idf[term] + 0.5))
        
        return idf
    
    def score(self, query: str) -> List[Tuple[int, float]]:
        """
        Score each document against the query.
        Returns list of (doc_index, score) tuples.
        """
        query_tokens = self._tokenize(query)
        scores = []
        
        for i, doc in enumerate(self.docs):
            score = 0.0
            doc_len = len(doc)
            
            for token in query_tokens:
                if token not in self.idf:
                    continue
                
                # Count term frequency in document
                tf = doc.count(token)
                
                # BM25 formula
                idf_score = self.idf[token]
                numerator = idf_score * tf * (self.k1 + 1)
                denominator = tf + self.k1 * (1 - self.b + self.b * (doc_len / self.avg_doc_len))
                
                score += numerator / denominator
            
            scores.append((i, score))
        
        return scores


def keyword_search(
    query: str,
    chunks: List[dict],
    top_k: int = 5,
) -> List[dict]:
    """
    Keyword-based search using BM25 algorithm.
    
    Args:
        query: Search query string
        chunks: List of chunk dicts with 'text' key
        top_k: Number of results to return
        
    Returns:
        List of chunks ranked by BM25 score
    """
    if not chunks:
        return []
    
    # Build corpus from chunk texts
    corpus = [chunk["text"] for chunk in chunks]
    
    # Create BM25 ranker
    bm25 = BM25(corpus)
    scores = bm25.score(query)
    
    # Sort by score (descending)
    scores.sort(key=lambda x: x[1], reverse=True)
    
    # Return top-k chunks with BM25 scores
    results = []
    for idx, score in scores[:top_k]:
        chunk = chunks[idx].copy()
        chunk["bm25_score"] = float(score)
        results.append(chunk)
    
    return results


def mmr_search(
    query_embedding: List[float],
    chunks: List[dict],
    chunk_embeddings: Optional[List[List[float]]] = None,
    top_k: int = 5,
    lambda_param: float = 0.6,
    max_distance: float = 1.3,
) -> List[dict]:
    """
    Maximum Marginal Relevance (MMR) search for diverse results.
    
    Balances:
    - Relevance: closeness to query in vector space
    - Diversity: dissimilarity to already-selected results
    
    Args:
        query_embedding: Query vector (1024-dim for mxbai-embed-large)
        chunks: List of chunk dicts with 'distance' and 'vector' keys (if available)
        chunk_embeddings: List of chunk embeddings (if chunks don't have 'vector')
        top_k: Number of results to return
        lambda_param: Weight between relevance (1.0) and diversity (0.0)
                      0.6 = 60% relevance, 40% diversity
        max_distance: Filter out chunks beyond this distance threshold
        
    Returns:
        List of chunks ranked by MMR score
    """
    if not chunks:
        return []
    
    # Get embeddings for each chunk
    if chunk_embeddings is None:
        chunk_embeddings = [chunk.get("vector", []) for chunk in chunks]
    
    # Calculate similarities to query (1 - distance)
    similarities_to_query = []
    for i, chunk in enumerate(chunks):
        distance = chunk.get("distance", 1.3)
        
        # Filter by distance threshold
        if distance > max_distance:
            similarities_to_query.append(-1.0)  # Mark as filtered
            continue
        
        # Convert distance to similarity (cosine distance -> cosine similarity)
        similarity = 1 - (distance / 2.0)  # normalize to [0, 1]
        similarities_to_query.append(similarity)
    
    selected_indices = []
    remaining_indices = [
        i for i in range(len(chunks))
        if similarities_to_query[i] >= 0  # Only include non-filtered chunks
    ]
    
    while len(selected_indices) < top_k and remaining_indices:
        best_idx = None
        best_score = -float("inf")
        
        for idx in remaining_indices:
            # Relevance: similarity to query
            relevance = similarities_to_query[idx]
            
            # Diversity: average dissimilarity to selected chunks
            diversity = 0.0
            if selected_indices:
                dissimilarities = []
                for sel_idx in selected_indices:
                    dist = _cosine_distance(
                        chunk_embeddings[idx],
                        chunk_embeddings[sel_idx]
                    )
                    dissimilarities.append(dist)
                diversity = sum(dissimilarities) / len(dissimilarities)
            
            # MMR score
            score = lambda_param * relevance + (1 - lambda_param) * diversity
            
            if score > best_score:
                best_score = score
                best_idx = idx
        
        if best_idx is not None:
            selected_indices.append(best_idx)
            remaining_indices.remove(best_idx)
        else:
            break
    
    # Build result with MMR scores
    results = []
    for idx in selected_indices:
        chunk = chunks[idx].copy()
        chunk["mmr_score"] = similarities_to_query[idx]
        results.append(chunk)
    
    return results


def hybrid_search(
    query: str,
    query_embedding: List[float],
    chunks: List[dict],
    top_k: int = 5,
    keyword_weight: float = 0.3,
    semantic_weight: float = 0.7,
    lambda_param: float = 0.6,
    max_distance: float = 1.3,
) -> List[dict]:
    """
    Hybrid search: combines keyword (BM25) + semantic (MMR) ranking.
    
    Args:
        query: Search query string
        query_embedding: Query vector
        chunks: List of chunk dicts
        top_k: Number of results to return
        keyword_weight: Weight for BM25 keyword matching (0-1)
        semantic_weight: Weight for semantic similarity (0-1)
        lambda_param: MMR parameter (0-1)
        max_distance: Distance threshold for semantic filtering
        
    Returns:
        List of chunks ranked by combined score
    """
    if not chunks:
        return []
    
    # Normalize weights
    total_weight = keyword_weight + semantic_weight
    if total_weight == 0:
        semantic_weight = 1.0
    else:
        keyword_weight /= total_weight
        semantic_weight /= total_weight
    
    # Get keyword scores (BM25)
    keyword_results = keyword_search(query, chunks, top_k=len(chunks))
    keyword_scores = {
        i: result.get("bm25_score", 0.0)
        for i, result in enumerate(keyword_results)
    }
    
    # Normalize keyword scores to [0, 1]
    max_bm25 = max(keyword_scores.values()) if keyword_scores else 1.0
    if max_bm25 > 0:
        keyword_scores = {k: v / max_bm25 for k, v in keyword_scores.items()}
    
    # Get semantic scores (semantic search)
    semantic_results = mmr_search(
        query_embedding,
        chunks,
        top_k=len(chunks),
        lambda_param=lambda_param,
        max_distance=max_distance,
    )
    semantic_scores = {
        i: result.get("mmr_score", 0.0)
        for i, result in enumerate(semantic_results)
    }
    
    # Combine scores and rank
    combined_scores = {}
    for i, chunk in enumerate(chunks):
        keyword_score = keyword_scores.get(i, 0.0)
        semantic_score = semantic_scores.get(i, 0.0)
        combined_score = (
            keyword_weight * keyword_score +
            semantic_weight * semantic_score
        )
        combined_scores[i] = combined_score
    
    # Sort by combined score
    ranked = sorted(combined_scores.items(), key=lambda x: x[1], reverse=True)
    
    # Build results
    results = []
    for idx, score in ranked[:top_k]:
        chunk = chunks[idx].copy()
        chunk["hybrid_score"] = float(score)
        chunk["keyword_score"] = float(keyword_scores.get(idx, 0.0))
        chunk["semantic_score"] = float(semantic_scores.get(idx, 0.0))
        results.append(chunk)
    
    return results


def _cosine_distance(vec1: List[float], vec2: List[float]) -> float:
    """Calculate cosine distance between two vectors."""
    if not vec1 or not vec2 or len(vec1) == 0 or len(vec2) == 0:
        return 2.0  # Maximum distance
    
    dot_product = sum(a * b for a, b in zip(vec1, vec2))
    mag1 = math.sqrt(sum(a * a for a in vec1))
    mag2 = math.sqrt(sum(b * b for b in vec2))
    
    if mag1 == 0 or mag2 == 0:
        return 2.0
    
    cosine_sim = dot_product / (mag1 * mag2)
    # Convert similarity to distance
    return 1 - cosine_sim
