# LLM Provider Configuration Guide

This RAG system supports multiple LLM providers: **Ollama** and **LM Studio**.

## Switching Between Providers

Edit the `.env` file and change the `LLM_PROVIDER` value:

```bash
# Use Ollama
LLM_PROVIDER=ollama

# OR use LM Studio
LLM_PROVIDER=lmstudio
```

## Provider-Specific Configuration

### Ollama Configuration

```bash
# Ollama Configuration (using local Ollama)
OLLAMA_HOST=http://host.docker.internal:11434
OLLAMA_EMBEDDING_MODEL=nomic-embed-text
OLLAMA_LLM_MODEL=llama3.2
```

**Setup Steps:**
1. Install Ollama: https://ollama.ai/download
2. Start Ollama service: `ollama serve`
3. Pull required models:
   ```bash
   ollama pull nomic-embed-text
   ollama pull llama3.2
   ```
4. Set `LLM_PROVIDER=ollama` in `.env`
5. Restart backend: `docker-compose restart backend`

### LM Studio Configuration

```bash
# LM Studio Configuration
LMSTUDIO_HOST=http://host.docker.internal:1234
LMSTUDIO_EMBEDDING_MODEL=nomic-embed-text
LMSTUDIO_LLM_MODEL=llama-3.2-3b-instruct
```

**Setup Steps:**
1. Install LM Studio: https://lmstudio.ai/
2. Download models in LM Studio:
   - Embedding model: `nomic-embed-text` or compatible
   - LLM model: `llama-3.2-3b-instruct` or any model you prefer
3. Start LM Studio's local server (default port: 1234)
4. Set `LLM_PROVIDER=lmstudio` in `.env`
5. Update model names in `.env` if using different models
6. Restart backend: `docker-compose restart backend`

## Verifying the Configuration

After changing providers, check the backend logs:

```bash
docker logs rag-backend --tail 30
```

You should see:
```
[EMBEDDING] Using ollama at http://host.docker.internal:11434 with model nomic-embed-text
[LLM] Using ollama at http://host.docker.internal:11434 with model llama3.2
```

OR

```
[EMBEDDING] Using lmstudio at http://host.docker.internal:1234 with model nomic-embed-text
[LLM] Using lmstudio at http://host.docker.internal:1234 with model llama-3.2-3b-instruct
```

## API Compatibility

- **Ollama**: Uses native Ollama API
  - Chat: `/api/chat`
  - Embeddings: `/api/embeddings`

- **LM Studio**: Uses OpenAI-compatible API
  - Chat: `/v1/chat/completions`
  - Embeddings: `/v1/embeddings`

## Troubleshooting

### Connection Issues

**For Ollama:**
```bash
# Test Ollama is running
curl http://localhost:11434/api/tags

# From Docker container
curl http://host.docker.internal:11434/api/tags
```

**For LM Studio:**
```bash
# Test LM Studio is running
curl http://localhost:1234/v1/models

# From Docker container
curl http://host.docker.internal:1234/v1/models
```

### Model Not Found

- **Ollama**: Make sure you've pulled the model with `ollama pull <model-name>`
- **LM Studio**: Ensure the model is loaded in LM Studio UI

### Performance Differences

- **Ollama**: Generally faster model loading, good CLI control
- **LM Studio**: Better GPU utilization, user-friendly GUI, more model options

## Recommended Models

### Embedding Models
- `nomic-embed-text` (768 dimensions) - Best for general use
- `all-minilm` (384 dimensions) - Faster, smaller
- `mxbai-embed-large` (1024 dimensions) - Higher quality

### LLM Models
- `llama3.2` (3B) - Fast, good for basic tasks
- `llama3.2:8b` - Better quality responses
- `qwen2.5:7b` - Good for multilingual
- `phi4` (14B) - Strong reasoning capabilities

Remember to restart the backend after any configuration changes:
```bash
docker-compose restart backend
```
