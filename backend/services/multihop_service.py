"""
Multi-hop reasoning service for complex queries requiring multiple steps
"""

from typing import List, Dict, Any
from services.ollama_service import OllamaService
from services.qdrant_service import QdrantService
from services.embedding_service import EmbeddingService


class MultiHopService:
    def __init__(self):
        self.ollama_service = OllamaService()
        self.qdrant_service = QdrantService()
        self.embedding_service = EmbeddingService()
        print("[MULTIHOP] Multi-hop reasoning service initialized")

    async def multi_hop_search(
        self,
        query: str,
        max_hops: int = 3,
        top_k_per_hop: int = 3
    ) -> Dict[str, Any]:
        """
        Perform multi-hop reasoning search

        Args:
            query: User query
            max_hops: Maximum number of reasoning hops
            top_k_per_hop: Number of documents to retrieve per hop

        Returns:
            Dictionary with reasoning chain and final results
        """
        print(f"[MULTIHOP] Starting multi-hop search for: '{query}' (max_hops={max_hops})")

        reasoning_chain = []
        all_results = []
        current_query = query

        for hop in range(max_hops):
            print(f"[MULTIHOP] === Hop {hop + 1}/{max_hops} ===")
            print(f"[MULTIHOP] Current query: '{current_query}'")

            # Search for current query
            query_embedding = await self.embedding_service.get_embedding(current_query)
            results = self.qdrant_service.search(
                query_vector=query_embedding,
                limit=top_k_per_hop
            )

            if not results:
                print(f"[MULTIHOP] No results found at hop {hop + 1}, stopping")
                break

            # Add to all results (avoid duplicates)
            existing_ids = {r["id"] for r in all_results}
            new_results = [r for r in results if r["id"] not in existing_ids]
            all_results.extend(new_results)

            # Analyze if we have enough information
            has_answer, next_query = await self._analyze_and_generate_next_query(
                original_query=query,
                current_results=results,
                hop_number=hop + 1
            )

            reasoning_chain.append({
                "hop": hop + 1,
                "query": current_query,
                "results_count": len(results),
                "has_answer": has_answer,
                "next_query": next_query
            })

            print(f"[MULTIHOP] Hop {hop + 1}: found {len(results)} results, has_answer={has_answer}")

            # If we have the answer or no next query, stop
            if has_answer or not next_query:
                print(f"[MULTIHOP] ✅ Stopping at hop {hop + 1} (has_answer={has_answer})")
                break

            current_query = next_query

        # Generate final answer
        final_answer = await self._generate_final_answer(query, all_results)

        print(f"[MULTIHOP] ✅ Multi-hop search complete with {len(reasoning_chain)} hops, {len(all_results)} total results")

        return {
            "query": query,
            "reasoning_chain": reasoning_chain,
            "total_hops": len(reasoning_chain),
            "results": all_results,
            "answer": final_answer
        }

    async def _analyze_and_generate_next_query(
        self,
        original_query: str,
        current_results: List[Dict[str, Any]],
        hop_number: int
    ) -> tuple[bool, str]:
        """
        Analyze current results and determine if we need another hop

        Returns:
            (has_answer, next_query) tuple
        """
        # Format current context
        context = "\n\n".join([
            f"[문서 {i+1}] {r['text'][:300]}"
            for i, r in enumerate(current_results)
        ])

        prompt = f"""현재까지 수집한 정보로 질문에 답할 수 있는지 판단하세요.

원래 질문: {original_query}

현재 정보 (Hop {hop_number}):
{context}

분석:
1. 이 정보만으로 원래 질문에 충분히 답할 수 있나요? (예/아니오)
2. 답할 수 없다면, 추가로 찾아야 할 정보는 무엇인가요?

다음 형식으로 답하세요:
답변가능: [예/아니오]
다음질문: [필요한 경우 추가 검색 질문]"""

        try:
            response = await self.ollama_service.generate(
                prompt=prompt,
                temperature=0.3
            )

            # Parse response
            has_answer = "답변가능: 예" in response or "답변가능:예" in response
            next_query = ""

            if not has_answer:
                # Extract next question
                lines = response.split('\n')
                for line in lines:
                    if '다음질문:' in line:
                        next_query = line.split('다음질문:')[1].strip()
                        break

            return has_answer, next_query

        except Exception as e:
            print(f"[MULTIHOP] ⚠️  Error analyzing results: {e}")
            return True, ""  # Default to stopping

    async def _generate_final_answer(
        self,
        query: str,
        all_results: List[Dict[str, Any]]
    ) -> str:
        """
        Generate final answer from all collected results
        """
        if not all_results:
            return "관련 정보를 찾을 수 없습니다."

        # Format all context
        context = "\n\n".join([
            f"[문서 {i+1}] {r['text']}"
            for i, r in enumerate(all_results[:10])  # Limit to top 10
        ])

        system_prompt = """당신은 여러 문서에서 수집한 정보를 종합하여 답변하는 전문가입니다.
수집된 모든 정보를 활용하여 정확하고 포괄적인 답변을 제공하세요."""

        user_prompt = f"""다음 문서들을 참고하여 질문에 답하세요.

질문: {query}

참고 문서:
{context}

답변:"""

        return await self.ollama_service.generate(
            prompt=user_prompt,
            system_prompt=system_prompt,
            temperature=0.3
        )
