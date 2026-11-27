from fastapi import APIRouter
from app.core.database import db
from app.services.rag_pipeline import rag_pipeline
from app.schemas.settings import DashboardStatsResponse

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

@router.get("/stats", response_model=DashboardStatsResponse)
async def get_dashboard_stats():
    """Returns actual KPI statistics computed dynamically from database collections."""
    emails_coll = db.get_collection("processed_emails")
    drafts_coll = db.get_collection("generated_drafts")
    docs_coll = db.get_collection("documents")

    total_emails = await emails_coll.count_documents()
    processed_emails = await emails_coll.count_documents({"status": {"$in": ["draft_created", "processed", "sent"]}})
    emails_sent = await drafts_coll.count_documents({"status": "sent"})
    drafts_generated = await drafts_coll.count_documents({"status": {"$ne": "sent"}})
    review_needed = await emails_coll.count_documents({"status": "review_required"})
    failed_jobs = await emails_coll.count_documents({"status": "failed"})
    doc_count = await docs_coll.count_documents()
    chunk_count = rag_pipeline.vector_store.count()

    return {
        "total_emails_received": total_emails,
        "emails_processed": processed_emails,
        "emails_sent": emails_sent,
        "drafts_generated": drafts_generated,
        "emails_requiring_review": review_needed,
        "failed_processing_jobs": failed_jobs,
        "knowledge_base_document_count": doc_count,
        "knowledge_base_chunk_count": chunk_count
    }
