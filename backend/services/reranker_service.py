"""
Re-ranking service for improving search result relevance
Uses cross-encoder approach with LLM scoring
"""

from typing import List, Dict, Any
from services.ollama_service import OllamaService


class RerankerService:
    def __init__(self):
        self.ollama_service = OllamaService()
        print("[RERANKER] Reranker service initialized")

    async def rerank(
        self,
        query: str,
        results: List[Dict[str, Any]],
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Re-rank search results using LLM-based scoring

        Args:
            query: User query
            results: Initial search results from vector search
            top_k: Number of top results to return after re-ranking

        Returns:
            Re-ranked results
        """
        if not results:
            return results

        print(f"[RERANKER] Re-ranking {len(results)} results for query: '{query}'")

        # Score each result
        scored_results = []
        for idx, result in enumerate(results):
            try:
                score = await self._score_relevance(query, result["text"])
                result["rerank_score"] = score
                result["original_rank"] = idx + 1
                scored_results.append(result)
                print(f"[RERANKER]   Result {idx+1}: original_score={result['score']:.4f}, rerank_score={score:.4f}")
            except Exception as e:
                print(f"[RERANKER] ⚠️  Error scoring result {idx+1}: {e}")
                result["rerank_score"] = result["score"]  # Fallback to original score
                scored_results.append(result)

        # Sort by rerank score (descending)
        reranked = sorted(scored_results, key=lambda x: x["rerank_score"], reverse=True)

        # Take top_k
        final_results = reranked[:top_k]

        print(f"[RERANKER] ✅ Re-ranking complete. Top result rerank_score: {final_results[0]['rerank_score']:.4f}")

        return final_results

    async def _score_relevance(self, query: str, text: str) -> float:
        """
        Score the relevance of a text passage to a query using LLM

        Returns:
            Relevance score between 0 and 1
        """
        prompt = f"""질문과 문서의 관련성을 0~10점으로 평가하세요.

질문: {query}

문서: {text[:500]}

관련성이 높을수록 높은 점수를 주세요.
- 10점: 매우 관련성이 높고 질문에 직접적으로 답변할 수 있음
- 7-9점: 관련성이 있고 부분적으로 답변할 수 있음
- 4-6점: 약간 관련이 있음
- 1-3점: 거의 관련이 없음
- 0점: 전혀 관련이 없음

숫자만 출력하세요 (0-10 사이의 정수):"""

        try:
            response = await self.ollama_service.generate(
                prompt=prompt,
                temperature=0.1  # Low temperature for consistent scoring
            )

            # Extract numeric score
            score_str = response.strip().split()[0]
            score = float(score_str)

            # Normalize to 0-1
            normalized_score = max(0, min(10, score)) / 10.0

            return normalized_score

        except Exception as e:
            print(f"[RERANKER] ⚠️  Error parsing score: {e}, response: {response[:100]}")
            return 0.5  # Default middle score on error
