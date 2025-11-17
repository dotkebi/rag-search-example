from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from database import get_db
from models import QueryHistory
from services import EmbeddingService, QdrantService, OllamaService
from services.reranker_service import RerankerService
from services.hybrid_search_service import HybridSearchService
from services.query_rewriter_service import QueryRewriterService
from services.multihop_service import MultiHopService
from services.elasticsearch_service import ElasticsearchService
import time

router = APIRouter(prefix="/search", tags=["search"])

# Services
embedding_service = EmbeddingService()
qdrant_service = QdrantService()
ollama_service = OllamaService()
reranker_service = RerankerService()
elasticsearch_service = ElasticsearchService()
hybrid_search_service = HybridSearchService(elasticsearch_service=elasticsearch_service)
query_rewriter_service = QueryRewriterService()
multihop_service = MultiHopService()


# Schemas
class SearchRequest(BaseModel):
    query: str
    top_k: int = 5
    use_rag: bool = True
    use_reranking: bool = False
    use_hybrid: bool = False
    use_query_rewriting: bool = False
    use_multihop: bool = False


class SearchResult(BaseModel):
    id: str
    text: str
    score: float
    metadata: Dict[str, Any]


class SearchResponse(BaseModel):
    query: str
    results: List[SearchResult]
    answer: Optional[str] = None
    response_time_ms: int


@router.post("/query", response_model=SearchResponse)
async def search_query(
    request: SearchRequest,
    db: Session = Depends(get_db)
):
    """Perform RAG search with advanced features"""
    start_time = time.time()

    try:
        print(f"[SEARCH] 🔍 New search query: '{request.query}'")
        print(f"[SEARCH] Settings: top_k={request.top_k}, rag={request.use_rag}, rerank={request.use_reranking}, hybrid={request.use_hybrid}, rewrite={request.use_query_rewriting}, multihop={request.use_multihop}")

        original_query = request.query

        # Multi-hop reasoning (if enabled, this handles the entire search)
        if request.use_multihop:
            print(f"[SEARCH] 🧠 Using multi-hop reasoning...")
            multihop_result = await multihop_service.multi_hop_search(
                query=request.query,
                max_hops=3,
                top_k_per_hop=request.top_k
            )
            search_results = multihop_result["results"]
            answer = multihop_result["answer"]

            response_time = int((time.time() - start_time) * 1000)

            # Save query history
            context_used = "\n\n".join([r["text"][:200] for r in search_results])
            query_history = QueryHistory(
                query_text=request.query,
                response_text=answer or "",
                context_used=context_used,
                response_time=response_time
            )
            db.add(query_history)
            db.commit()

            print(f"[SEARCH] 🎉 Multi-hop search completed in {response_time}ms")

            return {
                "query": request.query,
                "results": search_results[:request.top_k],
                "answer": answer,
                "response_time_ms": response_time
            }

        # Query rewriting (if enabled)
        if request.use_query_rewriting:
            print(f"[SEARCH] ✍️  Rewriting query...")
            request.query = await query_rewriter_service.rewrite_query(request.query)

        # Generate query embedding
        print(f"[SEARCH] 🧠 Step 1: Generating query embedding...")
        embed_start = time.time()
        query_embedding = await embedding_service.get_embedding(request.query)
        embed_time = time.time() - embed_start
        print(f"[SEARCH] ✅ Query embedding generated in {embed_time:.2f}s (dim={len(query_embedding)})")

        # Search in Qdrant (retrieve more if using reranking or hybrid)
        search_limit = request.top_k * 2 if (request.use_reranking or request.use_hybrid) else request.top_k

        print(f"[SEARCH] 🔎 Step 2: Searching in Qdrant for top {search_limit} results...")
        search_start = time.time()
        search_results = qdrant_service.search(
            query_vector=query_embedding,
            limit=search_limit
        )
        search_time = time.time() - search_start
        print(f"[SEARCH] ✅ Found {len(search_results)} results in {search_time:.2f}s")

        if search_results:
            for i, result in enumerate(search_results[:5]):  # Show first 5
                print(f"[SEARCH]   Result {i+1}: score={result['score']:.4f}, doc_id={result['metadata'].get('document_id')}, chunk={result['metadata'].get('chunk_index')}")
        else:
            print(f"[SEARCH] ⚠️  No results found in vector database")

        # Hybrid search (if enabled)
        if request.use_hybrid and search_results:
            print(f"[SEARCH] 🔀 Applying hybrid search with Elasticsearch...")
            search_results = hybrid_search_service.search_with_elasticsearch(
                query=request.query,
                vector_results=search_results,
                alpha=0.7  # 70% vector, 30% keyword
            )

        # Re-ranking (if enabled)
        if request.use_reranking and search_results:
            print(f"[SEARCH] 🔄 Re-ranking results...")
            search_results = await reranker_service.rerank(
                query=request.query,
                results=search_results,
                top_k=request.top_k
            )
        else:
            # Just take top_k
            search_results = search_results[:request.top_k]

        # Generate answer if RAG is enabled
        answer = None
        if request.use_rag and search_results:
            print(f"[SEARCH] 🤖 Step 3: Generating RAG answer using {len(search_results)} chunks...")
            rag_start = time.time()
            answer = await ollama_service.generate_rag_response(
                query=original_query,  # Use original query for answer generation
                context_chunks=search_results
            )
            rag_time = time.time() - rag_start
            print(f"[SEARCH] ✅ RAG answer generated in {rag_time:.2f}s (length={len(answer)} chars)")
        elif request.use_rag:
            print(f"[SEARCH] ⚠️  RAG requested but no search results available")

        response_time = int((time.time() - start_time) * 1000)

        # Save query history
        print(f"[SEARCH] 💾 Step 4: Saving query history...")
        context_used = "\n\n".join([r["text"][:200] for r in search_results])
        query_history = QueryHistory(
            query_text=original_query,  # Save original query
            response_text=answer or "",
            context_used=context_used,
            response_time=response_time
        )
        db.add(query_history)
        db.commit()

        print(f"[SEARCH] 🎉 Search completed in {response_time}ms")

        return {
            "query": original_query,  # Return original query
            "results": search_results,
            "answer": answer,
            "response_time_ms": response_time
        }

    except Exception as e:
        import traceback
        print(f"[SEARCH] ❌ Error in search query: {str(e)}")
        print(f"[SEARCH] Traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/history")
def get_search_history(
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """Get search history"""
    history = db.query(QueryHistory)\
        .order_by(QueryHistory.created_at.desc())\
        .offset(skip)\
        .limit(limit)\
        .all()

    return {
        "history": [
            {
                "id": h.id,
                "query": h.query_text,
                "response": h.response_text,
                "response_time": h.response_time,
                "created_at": h.created_at.isoformat()
            }
            for h in history
        ]
    }


@router.get("/stats")
def get_stats(db: Session = Depends(get_db)):
    """Get search statistics"""
    total_queries = db.query(QueryHistory).count()
    avg_response_time = db.query(QueryHistory).with_entities(
        QueryHistory.response_time
    ).all()

    if avg_response_time:
        avg_time = sum(r[0] or 0 for r in avg_response_time) / len(avg_response_time)
    else:
        avg_time = 0

    # Get Qdrant stats
    qdrant_info = qdrant_service.get_collection_info()

    # Get Elasticsearch stats
    es_stats = elasticsearch_service.get_stats()

    return {
        "total_queries": total_queries,
        "average_response_time_ms": int(avg_time),
        "total_documents": qdrant_info.get("points_count", 0),
        "qdrant_status": qdrant_info.get("status", "unknown"),
        "elasticsearch_documents": es_stats.get("document_count", 0),
        "elasticsearch_index_size_bytes": es_stats.get("index_size_bytes", 0)
    }
