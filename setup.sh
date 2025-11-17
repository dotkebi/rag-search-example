#!/bin/bash

echo "🚀 RAG 검색 시스템 초기 설정을 시작합니다..."

# .env 파일 생성
if [ ! -f .env ]; then
    echo "📝 .env 파일 생성 중..."
    cp .env.example .env
    echo "✅ .env 파일이 생성되었습니다."
else
    echo "ℹ️  .env 파일이 이미 존재합니다."
fi

# documents 디렉토리 생성
if [ ! -d documents ]; then
    echo "📁 documents 디렉토리 생성 중..."
    mkdir -p documents
    echo "✅ documents 디렉토리가 생성되었습니다."
fi

# Docker 컨테이너 실행
echo "🐳 Docker 컨테이너를 시작합니다..."
docker-compose up -d

# 컨테이너 상태 확인
echo "⏳ 컨테이너가 준비될 때까지 대기 중..."
sleep 10

# Ollama 모델 다운로드 확인
echo ""
echo "📥 Ollama 모델을 다운로드해야 합니다."
echo "   다음 명령어를 실행하여 모델을 다운로드하세요:"
echo ""
echo "   docker exec -it rag-ollama ollama pull nomic-embed-text"
echo "   docker exec -it rag-ollama ollama pull llama3.2"
echo ""
echo "   또는 더 작은 모델:"
echo "   docker exec -it rag-ollama ollama pull llama3.2:1b"
echo ""

# 서비스 상태 확인
echo "🔍 서비스 상태 확인 중..."
docker-compose ps

echo ""
echo "✨ 설정이 완료되었습니다!"
echo ""
echo "📍 서비스 접속 URL:"
echo "   - 프론트엔드: http://localhost:3000"
echo "   - 백엔드 API: http://localhost:8000"
echo "   - API 문서: http://localhost:8000/docs"
echo "   - Qdrant: http://localhost:6333/dashboard"
echo ""
echo "💡 Ollama 모델 다운로드 후 사용 가능합니다."
echo ""
