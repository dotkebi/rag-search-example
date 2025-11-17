#!/bin/bash

echo "🚀 RAG 검색 시스템을 시작합니다..."

# .env 파일 생성
if [ ! -f .env ]; then
    echo "📝 .env 파일 생성 중..."
    cp .env.example .env
fi

# documents 디렉토리 생성
mkdir -p documents

# Docker 컨테이너 시작
echo "🐳 Docker 컨테이너 시작 중..."
docker-compose up -d

echo ""
echo "✅ 서비스가 시작되었습니다!"
echo ""
echo "📍 다음 명령어로 Ollama 모델을 다운로드하세요:"
echo ""
echo "   ./download-models.sh"
echo ""
echo "📍 서비스 접속 URL:"
echo "   - 프론트엔드: http://localhost:3000"
echo "   - 백엔드 API: http://localhost:8000"
echo "   - API 문서: http://localhost:8000/docs"
echo ""
