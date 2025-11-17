"""
Hybrid Search combining keyword (BM25 via Elasticsearch) and semantic (vector) search
"""

from typing import List, Dict, Any
from collections import Counter
import re


class HybridSearchService:
    def __init__(self, elasticsearch_service=None):
        self.elasticsearch_service = elasticsearch_service
        self.stopwords = {
            # Korean stopwords
            '은', '는', '이', '가', '을', '를', '의', '에', '에서', '로', '으로',
            '와', '과', '도', '만', '까지', '부터', '하다', '있다', '없다',
            '되다', '이다', '그', '저', '이', '그것', '것',
            # Common words
            '및', '등', '즉', '또는', '또', '및', '그리고'
        }
        print("[HYBRID] Hybrid search service initialized")

    def search_with_elasticsearch(
        self,
        query: str,
        vector_results: List[Dict[str, Any]],
        alpha: float = 0.7
    ) -> List[Dict[str, Any]]:
        """
        Combine vector results with Elasticsearch keyword search

        Args:
            query: Search query
            vector_results: Results from vector search
            alpha: Weight for vector search (1-alpha for keyword search)

        Returns:
            Combined and re-ranked results
        """
        if not self.elasticsearch_service:
            print("[HYBRID] ⚠️  Elasticsearch not available, using fallback BM25")
            keyword_scores = self.calculate_keyword_scores(query, vector_results)
            return self.combine_results(vector_results, keyword_scores, alpha)

        # Get Elasticsearch results
        print(f"[HYBRID] Searching Elasticsearch for: '{query}'")
        es_results = self.elasticsearch_service.search(query, limit=len(vector_results) * 2)

        # Create keyword score mapping from Elasticsearch scores
        # Normalize ES scores to 0-1 range
        max_es_score = max([r["score"] for r in es_results], default=1.0)
        keyword_scores = {
            r["id"]: r["score"] / max_es_score
            for r in es_results
        }

        print(f"[HYBRID] Elasticsearch returned {len(es_results)} results")

        return self.combine_results(vector_results, keyword_scores, alpha)

    def combine_results(
        self,
        vector_results: List[Dict[str, Any]],
        keyword_scores: Dict[str, float],
        alpha: float = 0.7
    ) -> List[Dict[str, Any]]:
        """
        Combine vector search and keyword search results

        Args:
            vector_results: Results from vector search
            keyword_scores: Keyword relevance scores {chunk_id: score}
            alpha: Weight for vector search (1-alpha for keyword search)

        Returns:
            Combined and re-ranked results
        """
        print(f"[HYBRID] Combining {len(vector_results)} vector results with keyword scores (alpha={alpha})")

        combined = []
        for result in vector_results:
            chunk_id = result["id"]
            vector_score = result["score"]
            keyword_score = keyword_scores.get(chunk_id, 0.0)

            # Hybrid score: weighted combination
            hybrid_score = alpha * vector_score + (1 - alpha) * keyword_score

            result["hybrid_score"] = hybrid_score
            result["keyword_score"] = keyword_score
            combined.append(result)

            print(f"[HYBRID]   {chunk_id[:8]}... vector={vector_score:.4f}, keyword={keyword_score:.4f}, hybrid={hybrid_score:.4f}")

        # Sort by hybrid score
        combined.sort(key=lambda x: x["hybrid_score"], reverse=True)

        print(f"[HYBRID] ✅ Hybrid search complete")
        return combined

    def calculate_keyword_scores(
        self,
        query: str,
        documents: List[Dict[str, Any]]
    ) -> Dict[str, float]:
        """
        Calculate BM25-like keyword scores for documents

        Args:
            query: Search query
            documents: List of document chunks with 'id' and 'text'

        Returns:
            Dictionary mapping document IDs to keyword scores
        """
        print(f"[HYBRID] Calculating keyword scores for {len(documents)} documents")

        # Tokenize query
        query_terms = self._tokenize(query)
        if not query_terms:
            return {doc["id"]: 0.0 for doc in documents}

        # Calculate document frequencies
        doc_freq = Counter()
        doc_term_freq = {}

        for doc in documents:
            doc_id = doc["id"]
            terms = self._tokenize(doc["text"])
            doc_term_freq[doc_id] = Counter(terms)

            unique_terms = set(terms)
            for term in unique_terms:
                doc_freq[term] += 1

        # Calculate BM25 scores
        scores = {}
        N = len(documents)
        k1 = 1.5  # BM25 parameter
        b = 0.75  # BM25 parameter

        avg_doc_len = sum(len(self._tokenize(doc["text"])) for doc in documents) / N if N > 0 else 0

        for doc in documents:
            doc_id = doc["id"]
            doc_len = len(self._tokenize(doc["text"]))
            score = 0.0

            for term in query_terms:
                if term not in doc_term_freq[doc_id]:
                    continue

                # Term frequency in document
                tf = doc_term_freq[doc_id][term]

                # Inverse document frequency
                df = doc_freq[term]
                idf = max(0, (N - df + 0.5) / (df + 0.5))

                # BM25 formula
                numerator = tf * (k1 + 1)
                denominator = tf + k1 * (1 - b + b * (doc_len / avg_doc_len))
                score += idf * (numerator / denominator)

            # Normalize score to 0-1 range
            scores[doc_id] = min(1.0, score / (len(query_terms) * 2))

        return scores

    def _tokenize(self, text: str) -> List[str]:
        """
        Tokenize text into terms (simple Korean/English tokenization)
        """
        # Convert to lowercase
        text = text.lower()

        # Split on whitespace and punctuation
        terms = re.findall(r'[\w가-힣]+', text)

        # Remove stopwords
        terms = [t for t in terms if t not in self.stopwords and len(t) > 1]

        return terms
