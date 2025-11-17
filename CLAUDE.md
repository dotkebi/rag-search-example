# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a RAG (Retrieval-Augmented Generation) search system that combines Ollama (local LLM), Qdrant (vector database), and PostgreSQL to enable semantic document search and AI-powered question answering. Users can upload documents (PDF, DOCX, TXT), which are chunked, embedded, and stored for semantic search.

## Development Commands

### Starting the System

```bash
./start.sh              # Start all Docker services
./download-models.sh    # Download Ollama models (first time only)
make up                 # Alternative: start services via Makefile
```

### Common Operations

```bash
./stop.sh               # Stop all services
./logs.sh               # View logs from all services
docker-compose ps       # Check service status
make restart            # Restart all services
make clean              # Remove all containers and volumes (destructive)
```

### Service-Specific Commands

```bash
# Backend development (FastAPI hot-reload is enabled)
docker logs rag-backend -f

# Frontend development (Next.js hot-reload is enabled)
docker logs rag-frontend -f

# Check Ollama models
docker exec rag-ollama ollama list

# Pull a different model
docker exec rag-ollama ollama pull <model-name>

# Access PostgreSQL
docker exec -it rag-postgres psql -U rag_user -d rag_db
```

### Service URLs

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs (Swagger): http://localhost:8000/docs
- Qdrant Dashboard: http://localhost:6333/dashboard

## Architecture

### Service Communication Flow

1. **Document Upload Flow**:
   - Frontend uploads file to `/documents/upload`
   - Backend saves file to `/documents` directory
   - `DocumentService` extracts text (PDF/DOCX/TXT)
   - Text is chunked (default: 500 words, 50 word overlap)
   - `EmbeddingService` generates embeddings via Ollama's `nomic-embed-text` model
   - Chunks and embeddings stored in Qdrant
   - Metadata stored in PostgreSQL

2. **Search Flow**:
   - User query sent to `/search/query`
   - Query embedded using `EmbeddingService`
   - `QdrantService` performs cosine similarity search
   - Top-k most similar chunks retrieved (default: 5)
   - Chunks passed to `OllamaService` as context
   - LLM generates answer using RAG pattern
   - Response includes answer + source chunks with scores

### Key Services (Backend)

- **QdrantService** (`backend/services/qdrant_service.py`): Manages vector storage and similarity search. Creates collection with 768-dimensional vectors (nomic-embed-text size). Uses cosine distance for similarity.

- **OllamaService** (`backend/services/ollama_service.py`): Interfaces with Ollama for LLM generation. Handles both chat completion and RAG-specific prompting. Default model: `llama3.2`.

- **EmbeddingService** (`backend/services/embedding_service.py`): Generates embeddings using Ollama's embedding endpoint.

- **DocumentService** (`backend/services/document_service.py`): Handles text extraction and chunking. Supports PDF (pypdf), DOCX (python-docx), and TXT files.

### Database Models

Located in `backend/models.py`:
- `Document`: Stores uploaded document metadata (filename, upload_date, status, chunk_count)
- `SearchHistory`: Records all search queries and timestamps

### Configuration

Configuration is managed via environment variables (see `backend/config.py`):
- `DATABASE_URL`: PostgreSQL connection string
- `QDRANT_HOST`, `QDRANT_PORT`: Qdrant connection
- `OLLAMA_HOST`: Ollama service URL
- `EMBEDDING_MODEL`: Model for embeddings (default: nomic-embed-text)
- `LLM_MODEL`: Model for text generation (default: llama3.2)

All services run in Docker containers defined in `docker-compose.yml`.

### Frontend Structure

Next.js 15 app with TypeScript:
- `src/app/page.tsx`: Main tabbed interface
- `src/components/SearchInterface.tsx`: RAG search UI
- `src/components/DocumentUpload.tsx`: File upload interface
- `src/components/DocumentList.tsx`: Document management

API calls made via axios to `http://localhost:8000`.

## Important Implementation Details

### Chunking Strategy

Documents are chunked by word count (not character count) with overlap to preserve context across chunk boundaries. Default: 500 words per chunk, 50 word overlap. Modify in `DocumentService.__init__()`.

### Vector Dimensions

Qdrant collection is configured for 768-dimensional vectors (nomic-embed-text dimension). If switching embedding models, you must update the `VectorParams.size` in `QdrantService._ensure_collection()` to match the new model's dimensions.

### RAG Prompt Template

The RAG system prompt is defined in `OllamaService.generate_rag_response()`. It instructs the LLM to answer based only on provided context and to acknowledge when information is not available.

### Model Management

Ollama models are pulled into a persistent Docker volume (`ollama_data`). Models must be downloaded once via `./download-models.sh`. To use different models, update `.env` file and pull the new models into the Ollama container.

### CORS Configuration

Backend accepts requests only from `http://localhost:3000` (see `backend/main.py`). Update `allow_origins` if deploying to different domains.

## Troubleshooting

### Common Issues

- **Ollama model not found**: Run `./download-models.sh` or manually pull models
- **Qdrant connection errors**: Ensure Qdrant container is running (`docker-compose ps`)
- **Out of memory**: Use smaller models like `llama3.2:1b` or `phi3:mini`
- **Slow inference**: Consider enabling GPU support in `docker-compose.yml` (NVIDIA only)

### Log Locations

All services log to Docker. Use `./logs.sh` or `docker logs <container-name>` to view:
- `rag-backend`: FastAPI logs
- `rag-frontend`: Next.js logs
- `rag-ollama`: Model loading and inference logs
- `rag-postgres`: Database logs
- `rag-qdrant`: Vector DB logs
