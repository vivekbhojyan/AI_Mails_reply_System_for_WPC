import logging
from typing import List, Optional
from fastapi import APIRouter, HTTPException, Query, BackgroundTasks
from app.core.database import db
from app.services.gmail_service import gmail_service
from app.services.assistant_service import assistant_service
from app.schemas.email import ProcessedEmailResponse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/gmail", tags=["Gmail"])

@router.get("/emails")
async def get_emails(
    limit: int = Query(25, ge=1, le=100),
    status: Optional[str] = Query(None)
):
    """Retrieves emails from the database with processing status and draft associations."""
    processed_emails_coll = db.get_collection("processed_emails")
    query = {}
    if status:
        query["status"] = status
    emails = await processed_emails_coll.find(query).sort("created_at", -1).limit(limit).to_list()
    return {"emails": emails, "count": len(emails)}

@router.get("/emails/{message_id}")
async def get_email_details(message_id: str):
    """Retrieves full details for a specific email by message_id."""
    processed_emails_coll = db.get_collection("processed_emails")
    email_doc = await processed_emails_coll.find_one({"message_id": message_id})
    if not email_doc:
        raise HTTPException(status_code=404, detail="Email not found")
    return email_doc

@router.post("/sync")
async def sync_gmail_inbox(background_tasks: BackgroundTasks):
    """
    Fetches new incoming unread emails from Gmail and processes them through the RAG assistant.
    """
    try:
        incoming = await gmail_service.fetch_incoming_emails(max_results=15)
        if not incoming:
            return {"success": True, "message": "No new unread emails found.", "processed_count": 0}

        processed_count = 0
        for email_item in incoming:
            msg_id = email_item["message_id"]
            # Process in background or synchronously
            await assistant_service.process_email(
                message_id=msg_id,
                subject=email_item["subject"],
                body=email_item["body"],
                sender=email_item["sender"],
                sender_name=email_item["sender_name"],
                recipient=email_item["recipient"],
                thread_id=email_item["thread_id"],
                internet_message_id=email_item.get("internet_message_id")
            )
            processed_count += 1

        return {
            "success": True,
            "message": f"Successfully synced and processed {processed_count} emails.",
            "processed_count": processed_count
        }
    except Exception as e:
        logger.error(f"Error during Gmail sync: {e}")
        # If not connected, return helpful message
        return {
            "success": False,
            "error": str(e),
            "message": "Gmail sync requires a connected Google Account. You can also simulate incoming emails from the dashboard."
        }

@router.post("/emails/{message_id}/read")
async def mark_email_as_read(message_id: str):
    """Marks an email as read in the database."""
    processed_emails_coll = db.get_collection("processed_emails")
    await processed_emails_coll.update_one(
        {"message_id": message_id},
        {"$set": {"is_read": True}}
    )
    return {"success": True, "message_id": message_id}

@router.get("/threads/{thread_id}")
async def get_thread_details(thread_id: str):
    """Retrieves complete conversation thread messages."""
    thread = await gmail_service.get_thread(thread_id)
    if not thread:
        # Fall back to database query for this thread
        emails_coll = db.get_collection("processed_emails")
        matched = await emails_coll.find({"thread_id": thread_id}).to_list()
        return {"thread_id": thread_id, "messages": matched}
    return thread
