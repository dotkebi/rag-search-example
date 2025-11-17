import httpx
from config import get_settings
from typing import List, Dict, Any

settings = get_settings()


class OllamaService:
    def __init__(self):
        self.provider = settings.LLM_PROVIDER

        if self.provider == "ollama":
            self.host = settings.OLLAMA_HOST
            self.model = settings.OLLAMA_LLM_MODEL
        elif self.provider == "lmstudio":
            self.host = settings.LMSTUDIO_HOST
            self.model = settings.LMSTUDIO_LLM_MODEL
        else:
            raise ValueError(f"Unknown LLM provider: {self.provider}")

        print(f"[LLM] Using {self.provider} at {self.host} with model {self.model}")

    async def generate(
        self,
        prompt: str,
        system_prompt: str = None,
        temperature: float = 0.7
    ) -> str:
        """Generate response using configured LLM provider"""
        import time
        messages = []

        if system_prompt:
            messages.append({
                "role": "system",
                "content": system_prompt
            })

        messages.append({
            "role": "user",
            "content": prompt
        })

        print(f"[LLM] 🤖 Sending request to {self.model} ({self.provider})...")
        print(f"[LLM] 📝 Prompt length: {len(prompt)} chars, System prompt: {len(system_prompt) if system_prompt else 0} chars")

        start_time = time.time()
        async with httpx.AsyncClient(timeout=300.0) as client:
            try:
                if self.provider == "ollama":
                    response = await client.post(
                        f"{self.host}/api/chat",
                        json={
                            "model": self.model,
                            "messages": messages,
                            "stream": False,
                            "options": {
                                "temperature": temperature,
                                "num_ctx": 32768  # Increased for larger context support
                            }
                        }
                    )
                    response.raise_for_status()
                    result = response.json()
                    answer = result["message"]["content"]

                elif self.provider == "lmstudio":
                    # LM Studio uses OpenAI-compatible API
                    response = await client.post(
                        f"{self.host}/v1/chat/completions",
                        json={
                            "model": self.model,
                            "messages": messages,
                            "temperature": temperature,
                            "max_tokens": -1,  # LM Studio uses -1 for unlimited
                            "stream": False
                        }
                    )
                    response.raise_for_status()
                    result = response.json()
                    answer = result["choices"][0]["message"]["content"]

                elapsed = time.time() - start_time
                print(f"[LLM] ✅ Response received in {elapsed:.2f}s ({len(answer)} chars)")
                return answer

            except httpx.ReadTimeout:
                elapsed = time.time() - start_time
                print(f"[LLM] ⏱️ Timeout after {elapsed:.2f}s")
                raise
            except Exception as e:
                elapsed = time.time() - start_time
                print(f"[LLM] ❌ Error after {elapsed:.2f}s: {str(e)}")
                raise

    async def generate_rag_response(
        self,
        query: str,
        context_chunks: List[Dict[str, Any]]
    ) -> str:
        """Generate RAG response using context"""
        # Format context
        context_text = "\n\n".join([
            f"[Document {i+1}]\n{chunk['text']}"
            for i, chunk in enumerate(context_chunks)
        ])

        system_prompt = """You are a helpful assistant that answers questions based on the provided context.
Use the context below to answer the user's question. If the answer cannot be found in the context, say so.
Be concise and accurate in your responses."""

        user_prompt = f"""Context:
{context_text}

Question: {query}

Answer:"""

        return await self.generate(
            prompt=user_prompt,
            system_prompt=system_prompt,
            temperature=0.3
        )

    async def check_health(self) -> bool:
        """Check if LLM service is running"""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                if self.provider == "ollama":
                    response = await client.get(f"{self.host}/api/tags")
                elif self.provider == "lmstudio":
                    response = await client.get(f"{self.host}/v1/models")
                return response.status_code == 200
        except Exception:
            return False
