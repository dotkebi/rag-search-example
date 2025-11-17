#!/bin/bash

echo "📥 Ollama 모델을 다운로드합니다..."
echo ""
echo "⏳ 임베딩 모델 다운로드 중... (약 300MB)"
docker exec rag-ollama ollama pull nomic-embed-text

echo ""
echo "⏳ LLM 모델 다운로드 중... (약 2GB)"
docker exec rag-ollama ollama pull llama3.2

echo ""
echo "✅ 모델 다운로드 완료!"
echo ""
echo "이제 http://localhost:3000 에서 사용할 수 있습니다."
echo ""
