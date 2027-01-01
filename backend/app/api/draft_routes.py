import logging
from typing import Optional
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from app.services.draft_service import draft_service
from app.services.assistant_service import assistant_service
from app.services.response_generator import response_generator
from app.services.email_analyzer import email_analyzer
from app.services.rag_pipeline import rag_pipeline
from app.core.database import db

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/drafts", tags=["Drafts"])

@router.get("")
async def list_drafts(limit: int = Query(50, ge=1, le=100)):
    """Lists all generated Gmail drafts with source citations and status."""
    drafts = await draft_service.list_drafts(limit)
    return {"drafts": drafts, "count": len(drafts)}

@router.get("/{draft_id}")
async def get_draft_details(draft_id: str):
    """Retrieves full details of a specific draft."""
    draft = await draft_service.get_draft_by_id(draft_id)
    if not draft:
        raise HTTPException(status_code=404, detail="Draft not found")
    return draft

@router.post("/{draft_id}/regenerate")
async def regenerate_draft(draft_id: str):
    """
    Regenerates the AI response for an existing draft and updates it.
    """
    draft = await draft_service.get_draft_by_id(draft_id)
    if not draft:
        raise HTTPException(status_code=404, detail="Draft not found")

    message_id = draft.get("message_id")
    processed_emails_coll = db.get_collection("processed_emails")
    drafts_coll = db.get_collection("generated_drafts")

    email_doc = await processed_emails_coll.find_one({"message_id": message_id})
    if not email_doc:
        raise HTTPException(status_code=404, detail="Associated email not found")

    # Re-analyze and re-query RAG
    analysis = email_analyzer.analyze_email(
        subject=email_doc["subject"],
        body=email_doc["body"],
        sender=email_doc["sender"],
        sender_name=email_doc.get("sender_name", "")
    )
    retrieved_chunks = rag_pipeline.retrieve_context(analysis.all_questions)
    new_response = response_generator.generate_response(
        email_subject=email_doc["subject"],
        email_body=email_doc["body"],
        sender_name=email_doc.get("sender_name", "Valued Customer"),
        sender_email=email_doc["sender"],
        analysis=analysis,
        retrieved_chunks=retrieved_chunks
    )

    # Update draft in database, processed_emails, and Gmail
    await draft_service.update_draft(
        draft_id=draft_id,
        response_body=new_response.response,
        subject=new_response.subject
    )
    await drafts_coll.update_one(
        {"draft_id": draft_id},
        {"$set": {
            "sources": [s.dict() for s in new_response.sources],
            "confidence": new_response.confidence,
            "requires_human_review": new_response.requires_human_review
        }}
    )

    return {
        "success": True,
        "draft_id": draft_id,
        "new_response": new_response.response,
        "sources": [s.dict() for s in new_response.sources]
    }

class DraftUpdateRequest(BaseModel):
    response_body: str
    subject: Optional[str] = None

@router.put("/{draft_id}")
async def update_draft(draft_id: str, payload: DraftUpdateRequest):
    """Updates the text (and optional subject) of an existing draft."""
    try:
        updated = await draft_service.update_draft(
            draft_id=draft_id,
            response_body=payload.response_body,
            subject=payload.subject
        )
        return {"success": True, "draft": updated}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error updating draft {draft_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{draft_id}/send")
async def send_draft_one_click(draft_id: str):
    """
    Sends a draft to the recipient with one click.
    """
    try:
        res = await draft_service.send_draft(draft_id)
        return res
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error sending draft {draft_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))
