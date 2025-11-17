import httpx
import asyncio
from config import get_settings
from typing import List

settings = get_settings()


class EmbeddingService:
    def __init__(self):
        self.provider = settings.LLM_PROVIDER

        if self.provider == "ollama":
            self.host = settings.OLLAMA_HOST
            self.model = settings.OLLAMA_EMBEDDING_MODEL
        elif self.provider == "lmstudio":
            self.host = settings.LMSTUDIO_HOST
            self.model = settings.LMSTUDIO_EMBEDDING_MODEL
        else:
            raise ValueError(f"Unknown LLM provider: {self.provider}")

        print(f"[EMBEDDING] Using {self.provider} at {self.host} with model {self.model}")

    async def get_embedding(self, text: str, max_retries: int = 3) -> List[float]:
        """Get embedding for a single text with retry logic"""
        for attempt in range(max_retries):
            try:
                async with httpx.AsyncClient(timeout=120.0) as client:
                    if self.provider == "ollama":
                        response = await client.post(
                            f"{self.host}/api/embeddings",
                            json={
                                "model": self.model,
                                "prompt": text,
                                "keep_alive": "5m"
                            }
                        )
                        response.raise_for_status()
                        result = response.json()
                        return result["embedding"]

                    elif self.provider == "lmstudio":
                        # LM Studio uses OpenAI-compatible API
                        response = await client.post(
                            f"{self.host}/v1/embeddings",
                            json={
                                "model": self.model,
                                "input": text
                            }
                        )
                        response.raise_for_status()
                        result = response.json()
                        return result["data"][0]["embedding"]

            except httpx.HTTPStatusError as e:
                if e.response.status_code == 500 and attempt < max_retries - 1:
                    wait_time = (attempt + 1) * 2  # Exponential backoff: 2s, 4s, 6s
                    print(f"[EMBEDDING] ⚠️  500 error, retrying in {wait_time}s (attempt {attempt + 1}/{max_retries})...")
                    await asyncio.sleep(wait_time)
                    continue
                raise
            except Exception as e:
                if attempt < max_retries - 1:
                    wait_time = (attempt + 1) * 2
                    print(f"[EMBEDDING] ⚠️  Error: {str(e)}, retrying in {wait_time}s (attempt {attempt + 1}/{max_retries})...")
                    await asyncio.sleep(wait_time)
                    continue
                raise

    async def get_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Get embeddings for multiple texts with small delay between requests"""
        embeddings = []
        for i, text in enumerate(texts):
            embedding = await self.get_embedding(text)
            embeddings.append(embedding)
            # Add small delay between requests to avoid overwhelming the server
            if i < len(texts) - 1:  # Don't delay after the last request
                await asyncio.sleep(0.1)
        return embeddings
