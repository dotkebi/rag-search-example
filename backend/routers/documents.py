from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime
import os
import shutil
from database import get_db
from models import Document
from services import DocumentService, EmbeddingService, QdrantService
from services.elasticsearch_service import ElasticsearchService
from pydantic import BaseModel

router = APIRouter(prefix="/documents", tags=["documents"])

# Services
document_service = DocumentService()
embedding_service = EmbeddingService()
qdrant_service = QdrantService()
elasticsearch_service = ElasticsearchService()

# Schemas
class DocumentResponse(BaseModel):
    id: int
    filename: str
    file_type: str
    file_size: int
    chunk_count: int
    is_processed: bool
    created_at: datetime

    class Config:
        from_attributes = True


class DocumentList(BaseModel):
    documents: List[DocumentResponse]
    total: int


async def process_document_background(
    file_path: str,
    document_id: int,
    filename: str
):
    """Background task to process document"""
    from database import SessionLocal
    import time

    db = SessionLocal()
    try:
        print(f"[DOC {document_id}] 📄 Starting document processing: {filename}")
        start_time = time.time()

        # Process document and create chunks
        print(f"[DOC {document_id}] 🔍 Step 1: Extracting text and creating chunks...")
        result = document_service.process_document(file_path, document_id, filename)
        print(f"[DOC {document_id}] ✅ Extracted {len(result['chunks'])} chunks from document")

        # Generate embeddings
        texts = [chunk["text"] for chunk in result["chunks"]]
        metadatas = [chunk["metadata"] for chunk in result["chunks"]]

        print(f"[DOC {document_id}] 🧠 Step 2: Generating embeddings for {len(texts)} chunks...")
        embed_start = time.time()
        embeddings = await embedding_service.get_embeddings(texts)
        embed_time = time.time() - embed_start
        print(f"[DOC {document_id}] ✅ Generated {len(embeddings)} embeddings in {embed_time:.2f}s")

        # Store in Qdrant
        print(f"[DOC {document_id}] 💾 Step 3: Storing embeddings in Qdrant...")
        qdrant_start = time.time()
        chunk_ids = qdrant_service.add_documents(texts, embeddings, metadatas)
        qdrant_time = time.time() - qdrant_start
        print(f"[DOC {document_id}] ✅ Stored in Qdrant in {qdrant_time:.2f}s")

        # Store in Elasticsearch
        print(f"[DOC {document_id}] 🔍 Step 4: Indexing documents in Elasticsearch...")
        es_start = time.time()
        es_documents = [
            {
                "chunk_id": chunk_ids[i],
                "text": texts[i],
                **metadatas[i]
            }
            for i in range(len(texts))
        ]
        indexed_count = elasticsearch_service.index_documents_bulk(es_documents)
        es_time = time.time() - es_start
        print(f"[DOC {document_id}] ✅ Indexed {indexed_count} documents in Elasticsearch in {es_time:.2f}s")

        # Update document status
        print(f"[DOC {document_id}] 💽 Step 5: Updating database status...")
        document = db.query(Document).filter(Document.id == document_id).first()
        if document:
            document.is_processed = True
            document.chunk_count = result["chunk_count"]
            document.content_preview = result["text"][:500]
            db.commit()

        total_time = time.time() - start_time
        print(f"[DOC {document_id}] 🎉 Document processing completed in {total_time:.2f}s")

    except Exception as e:
        import traceback
        print(f"[DOC {document_id}] ❌ Error processing document: {str(e)}")
        print(f"[DOC {document_id}] Traceback: {traceback.format_exc()}")
        document = db.query(Document).filter(Document.id == document_id).first()
        if document:
            document.is_processed = False
            db.commit()
    finally:
        db.close()


@router.post("/upload", response_model=DocumentResponse)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Upload and process a document"""
    # Validate file type
    allowed_extensions = ['.pdf', '.docx', '.txt']
    _, ext = os.path.splitext(file.filename)
    if ext.lower() not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"File type {ext} not supported. Allowed: {allowed_extensions}"
        )

    # Create upload directory if not exists
    upload_dir = "/documents"
    os.makedirs(upload_dir, exist_ok=True)

    # Save file
    file_path = os.path.join(upload_dir, file.filename)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # Get file size
    file_size = os.path.getsize(file_path)

    # Create document record
    document = Document(
        filename=file.filename,
        file_path=file_path,
        file_type=ext.lower(),
        file_size=file_size,
        is_processed=False
    )
    db.add(document)
    db.commit()
    db.refresh(document)

    # Process in background
    background_tasks.add_task(
        process_document_background,
        file_path,
        document.id,
        file.filename
    )

    return document


@router.get("/", response_model=DocumentList)
def get_documents(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Get all documents"""
    documents = db.query(Document).offset(skip).limit(limit).all()
    total = db.query(Document).count()

    return {
        "documents": documents,
        "total": total
    }


@router.get("/{document_id}", response_model=DocumentResponse)
def get_document(document_id: int, db: Session = Depends(get_db)):
    """Get a specific document"""
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    return document


@router.delete("/{document_id}")
def delete_document(document_id: int, db: Session = Depends(get_db)):
    """Delete a document"""
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    # Delete from Qdrant
    qdrant_service.delete_by_document_id(document_id)

    # Delete from Elasticsearch
    elasticsearch_service.delete_by_document_id(document_id)

    # Delete file
    if os.path.exists(document.file_path):
        os.remove(document.file_path)

    # Delete from database
    db.delete(document)
    db.commit()

    return {"message": "Document deleted successfully"}
