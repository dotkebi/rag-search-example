"""
Query rewriting service to improve search quality
"""

from typing import List
from services.ollama_service import OllamaService


class QueryRewriterService:
    def __init__(self):
        self.ollama_service = OllamaService()
        print("[QUERY_REWRITER] Query rewriter service initialized")

    async def rewrite_query(self, query: str) -> str:
        """
        Rewrite user query to improve search results

        Args:
            query: Original user query

        Returns:
            Rewritten query
        """
        print(f"[QUERY_REWRITER] Rewriting query: '{query}'")

        prompt = f"""사용자의 질문을 더 명확하고 검색에 적합하게 다시 작성하세요.

원본 질문: {query}

요구사항:
1. 핵심 의도를 유지하면서 더 구체적으로 표현
2. 검색 키워드를 추가하여 관련 문서를 더 잘 찾을 수 있게 함
3. 불필요한 말은 제거하고 핵심만 포함
4. 한 문장으로 작성

다시 작성된 질문:"""

        try:
            rewritten = await self.ollama_service.generate(
                prompt=prompt,
                temperature=0.3
            )

            rewritten = rewritten.strip()
            print(f"[QUERY_REWRITER] ✅ Rewritten: '{rewritten}'")

            return rewritten if rewritten else query

        except Exception as e:
            print(f"[QUERY_REWRITER] ⚠️  Error rewriting query: {e}")
            return query

    async def expand_query(self, query: str) -> List[str]:
        """
        Expand query with synonyms and related terms

        Args:
            query: Original user query

        Returns:
            List of expanded queries
        """
        print(f"[QUERY_REWRITER] Expanding query: '{query}'")

        prompt = f"""다음 질문과 관련된 유사한 표현 3가지를 생성하세요.

원본 질문: {query}

유사 표현은:
1. 같은 의미를 다른 단어로 표현
2. 더 구체적이거나 더 일반적인 표현
3. 관련된 다른 관점의 질문

각 줄에 하나씩 작성하세요:"""

        try:
            response = await self.ollama_service.generate(
                prompt=prompt,
                temperature=0.7
            )

            # Parse expanded queries
            expanded = [query]  # Include original
            lines = response.strip().split('\n')

            for line in lines:
                # Remove numbering and clean up
                clean_line = line.strip()
                if clean_line:
                    # Remove leading numbers and dots
                    clean_line = clean_line.lstrip('0123456789.)-• ').strip()
                    if clean_line and len(clean_line) > 3:
                        expanded.append(clean_line)

            # Limit to 4 queries total
            expanded = expanded[:4]

            print(f"[QUERY_REWRITER] ✅ Expanded to {len(expanded)} queries")
            for i, q in enumerate(expanded):
                print(f"[QUERY_REWRITER]   {i+1}. {q}")

            return expanded

        except Exception as e:
            print(f"[QUERY_REWRITER] ⚠️  Error expanding query: {e}")
            return [query]

    async def decompose_query(self, query: str) -> List[str]:
        """
        Decompose complex query into simpler sub-queries

        Args:
            query: Complex user query

        Returns:
            List of simpler sub-queries
        """
        print(f"[QUERY_REWRITER] Decomposing query: '{query}'")

        prompt = f"""복잡한 질문을 간단한 하위 질문들로 분해하세요.

질문: {query}

이 질문에 답하기 위해 필요한 하위 질문들을 작성하세요.
각 하위 질문은 한 줄씩 작성하세요:"""

        try:
            response = await self.ollama_service.generate(
                prompt=prompt,
                temperature=0.3
            )

            # Parse sub-queries
            sub_queries = []
            lines = response.strip().split('\n')

            for line in lines:
                clean_line = line.strip()
                if clean_line:
                    # Remove leading numbers and dots
                    clean_line = clean_line.lstrip('0123456789.)-• ').strip()
                    if clean_line and len(clean_line) > 3:
                        sub_queries.append(clean_line)

            if not sub_queries:
                sub_queries = [query]

            print(f"[QUERY_REWRITER] ✅ Decomposed into {len(sub_queries)} sub-queries")
            for i, q in enumerate(sub_queries):
                print(f"[QUERY_REWRITER]   {i+1}. {q}")

            return sub_queries

        except Exception as e:
            print(f"[QUERY_REWRITER] ⚠️  Error decomposing query: {e}")
            return [query]
