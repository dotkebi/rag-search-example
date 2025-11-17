.PHONY: help setup up down restart logs clean pull-models

help:
	@echo "RAG 검색 시스템 - 사용 가능한 명령어:"
	@echo ""
	@echo "  make setup          - 초기 설정 (env 파일 생성, 디렉토리 생성)"
	@echo "  make up             - 모든 서비스 시작"
	@echo "  make down           - 모든 서비스 중지"
	@echo "  make restart        - 모든 서비스 재시작"
	@echo "  make logs           - 로그 확인 (Ctrl+C로 종료)"
	@echo "  make clean          - 모든 컨테이너 및 볼륨 삭제"
	@echo "  make pull-models    - Ollama 모델 다운로드"
	@echo ""

setup:
	@bash setup.sh

up:
	docker-compose up -d
	@echo "✅ 서비스가 시작되었습니다."
	@echo "   - 프론트엔드: http://localhost:3000"
	@echo "   - 백엔드: http://localhost:8000"
	@echo "   - API 문서: http://localhost:8000/docs"

down:
	docker-compose down
	@echo "✅ 서비스가 중지되었습니다."

restart:
	docker-compose restart
	@echo "✅ 서비스가 재시작되었습니다."

logs:
	docker-compose logs -f

clean:
	@echo "⚠️  주의: 모든 데이터가 삭제됩니다!"
	@read -p "계속하시겠습니까? [y/N] " confirm && [ "$$confirm" = "y" ]
	docker-compose down -v
	rm -rf documents/*
	@echo "✅ 모든 데이터가 삭제되었습니다."

pull-models:
	@echo "📥 Ollama 모델 다운로드 중..."
	docker exec rag-ollama ollama pull nomic-embed-text
	docker exec rag-ollama ollama pull llama3.2
	@echo "✅ 모델 다운로드 완료!"
