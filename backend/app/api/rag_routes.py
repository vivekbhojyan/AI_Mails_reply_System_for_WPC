import logging
from fastapi import APIRouter, HTTPException
from app.services.rag_pipeline import rag_pipeline
from app.schemas.rag import RAGQueryRequest, RAGQueryResponse, DocumentChunk, IngestLocalRequest, IngestResponse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/rag", tags=["RAG"])

@router.post("/query", response_model=RAGQueryResponse)
async def query_rag(payload: RAGQueryRequest):
    """
    Executes semantic search against ChromaDB knowledge base.
    Returns matching chunks, source metadata, and relevance checks.
    """
    try:
        if payload.search_type == "mmr":
            matches = rag_pipeline.vector_store.mmr_search(
                query=payload.query,
                top_k=payload.top_k or 4,
                similarity_threshold=payload.similarity_threshold
            )
        else:
            matches = rag_pipeline.vector_store.similarity_search(
                query=payload.query,
                top_k=payload.top_k or 4,
                similarity_threshold=payload.similarity_threshold
            )

        chunks = []
        for m in matches:
            chunks.append(DocumentChunk(
                chunk_id=m["chunk_id"],
                text=m["text"],
                source=m["source"],
                page=m["page"],
                drive_file_id=m.get("drive_file_id"),
                document_name=m["document_name"],
                metadata=m.get("metadata", {})
            ))

        avg_score = sum(m["score"] for m in matches) / len(matches) if matches else 0.0

        return RAGQueryResponse(
            query=payload.query,
            chunks=chunks,
            has_sufficient_context=len(chunks) > 0,
            relevance_score=round(avg_score, 4)
        )
    except Exception as e:
        logger.error(f"RAG query error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/ingest", response_model=IngestResponse)
async def trigger_ingestion(payload: IngestLocalRequest = IngestLocalRequest()):
    """Triggers PDF extraction, chunking, and embedding into ChromaDB."""
    try:
        res = await rag_pipeline.ingest_local_directory(
            directory_path=payload.directory_path,
            force_reindex=payload.force_reindex
        )
        return IngestResponse(**res)
    except Exception as e:
        logger.error(f"Ingestion error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
