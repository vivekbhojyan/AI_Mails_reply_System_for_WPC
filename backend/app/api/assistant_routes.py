import uuid
import logging
from fastapi import APIRouter, HTTPException
from app.services.assistant_service import assistant_service
from app.services.response_generator import response_generator
from app.services.draft_service import draft_service
from app.services.email_analyzer import email_analyzer
from app.services.rag_pipeline import rag_pipeline
from app.schemas.email import ProcessEmailRequest
from app.schemas.response import GenerateResponseRequest, GeneratedResponseOutput, CreateDraftRequest, DraftResponse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/assistant", tags=["Assistant"])

@router.post("/process-email")
async def process_email_endpoint(payload: ProcessEmailRequest):
    """
    Processes an incoming customer email through the complete RAG assistant pipeline.
    Creates draft reply in original Gmail thread.
    """
    try:
        record = await assistant_service.process_email(
            message_id=payload.message_id,
            subject=payload.subject,
            body=payload.body,
            sender=payload.sender,
            sender_name=payload.sender_name,
            recipient=payload.recipient,
            thread_id=payload.thread_id,
            auto_create_draft=payload.auto_create_draft
        )
        return {"success": True, "email": record}
    except Exception as e:
        logger.error(f"Failed to process email: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/generate-response", response_model=GeneratedResponseOutput)
async def generate_response_endpoint(payload: GenerateResponseRequest):
    """
    Understands email, retrieves RAG context, and generates a grounded response.
    """
    try:
        analysis = email_analyzer.analyze_email(
            subject=payload.email_subject,
            body=payload.email_body,
            sender=payload.sender_email or "",
            sender_name=payload.sender_name or ""
        )
        retrieved_chunks = rag_pipeline.retrieve_context(analysis.all_questions)
        output = response_generator.generate_response(
            email_subject=payload.email_subject,
            email_body=payload.email_body,
            sender_name=payload.sender_name or "Valued Customer",
            sender_email=payload.sender_email or "",
            analysis=analysis,
            retrieved_chunks=retrieved_chunks,
            conversation_history=payload.conversation_history
        )
        return output
    except Exception as e:
        logger.error(f"Response generation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/create-draft")
async def create_draft_endpoint(payload: CreateDraftRequest):
    """
    Creates a reply draft associated with original thread.
    """
    try:
        res = await draft_service.create_reply_draft(
            message_id=payload.message_id,
            thread_id=payload.thread_id,
            recipient=payload.to,
            subject=payload.subject,
            response_body=payload.response_body,
            in_reply_to=payload.in_reply_to,
            references=payload.references
        )
        return {"success": True, "draft": res}
    except Exception as e:
        logger.error(f"Draft creation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
