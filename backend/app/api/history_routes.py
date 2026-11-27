import logging
from typing import Optional
from fastapi import APIRouter, HTTPException, Query
from app.core.database import db

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/history", tags=["History & Audit"])

@router.get("")
async def get_processing_history(
    limit: int = Query(50, ge=1, le=100),
    event_type: Optional[str] = Query(None)
):
    """Retrieves chronological processing audit logs."""
    logs_coll = db.get_collection("processing_logs")
    query = {}
    if event_type:
        query["event"] = event_type
    logs = await logs_coll.find(query).sort("timestamp", -1).limit(limit).to_list()
    return {"logs": logs, "count": len(logs)}

@router.get("/{email_id}")
async def get_email_history_item(email_id: str):
    """Retrieves full audit trail and RAG details for a processed email."""
    emails_coll = db.get_collection("processed_emails")
    item = await emails_coll.find_one({"$or": [{"message_id": email_id}, {"_id": email_id}]})
    if not item:
        raise HTTPException(status_code=404, detail="History record not found")
    return item
