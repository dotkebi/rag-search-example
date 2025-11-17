from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import Literal


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "postgresql://rag_user:rag_password@postgres:5432/rag_db"

    # Qdrant
    QDRANT_HOST: str = "qdrant"
    QDRANT_PORT: int = 6333
    QDRANT_COLLECTION_NAME: str = "documents"

    # LLM Provider Configuration
    LLM_PROVIDER: Literal["ollama", "lmstudio"] = "ollama"

    # Ollama Configuration
    OLLAMA_HOST: str = "http://host.docker.internal:11434"
    OLLAMA_EMBEDDING_MODEL: str = "nomic-embed-text"
    OLLAMA_LLM_MODEL: str = "llama3.2"

    # LM Studio Configuration
    LMSTUDIO_HOST: str = "http://host.docker.internal:1234"
    LMSTUDIO_EMBEDDING_MODEL: str = "nomic-embed-text"
    LMSTUDIO_LLM_MODEL: str = "llama-3.2-3b-instruct"

    # Application
    APP_NAME: str = "RAG Search System"
    DEBUG: bool = True

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings():
    return Settings()
