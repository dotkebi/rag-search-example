from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import init_db
from routers import documents_router, search_router
from config import get_settings

settings = get_settings()

# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    description="RAG Search System with Ollama, Qdrant, and PostgreSQL",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # Frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(documents_router)
app.include_router(search_router)


@app.on_event("startup")
async def startup_event():
    """Initialize database on startup"""
    init_db()
    print("✅ Database initialized")


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": settings.APP_NAME,
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
async def health():
    """Health check endpoint"""
    from services import OllamaService, QdrantService

    ollama_service = OllamaService()
    qdrant_service = QdrantService()

    ollama_healthy = await ollama_service.check_health()
    qdrant_info = qdrant_service.get_collection_info()

    return {
        "status": "healthy",
        "services": {
            "ollama": "up" if ollama_healthy else "down",
            "qdrant": "up" if qdrant_info else "down",
            "database": "up"
        }
    }
