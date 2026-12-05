import uuid
import logging
from datetime import datetime
from typing import Dict, Any, Optional, List
from app.core.database import db
from app.services.email_analyzer import email_analyzer
from app.services.rag_pipeline import rag_pipeline
from app.services.response_generator import response_generator
from app.services.draft_service import draft_service
from app.schemas.response import GeneratedResponseOutput

logger = logging.getLogger(__name__)

class AssistantService:
    def __init__(self):
        pass

    async def process_email(
        self,
        message_id: str,
        subject: str,
        body: str,
        sender: str,
        sender_name: Optional[str] = None,
        recipient: Optional[str] = None,
        thread_id: Optional[str] = None,
        internet_message_id: Optional[str] = None,
        auto_create_draft: bool = True
    ) -> Dict[str, Any]:
        """
        Full end-to-end processing pipeline for an incoming email:
        1. Duplicate prevention
        2. Email understanding & entity extraction
        3. RAG retrieval from ChromaDB
        4. GPT response generation
        5. Reply draft creation in Gmail
        6. Logging and state persistence
        """
        processed_emails_coll = db.get_collection("processed_emails")
        logs_coll = db.get_collection("processing_logs")

        # 1. Duplicate check
        existing = await processed_emails_coll.find_one({"message_id": message_id})
        if existing:
            logger.info(f"Email {message_id} already processed. Returning existing record.")
            return existing

        start_time = datetime.utcnow()
        clean_sender_name = sender_name or sender.split("@")[0].replace(".", " ").capitalize()

        # Initial record status
        record = {
            "message_id": message_id,
            "thread_id": thread_id or f"thread_{message_id}",
            "internet_message_id": internet_message_id or message_id,
            "sender": sender,
            "sender_name": clean_sender_name,
            "recipient": recipient or "support@whitepolar.example.com",
            "subject": subject,
            "body": body,
            "snippet": body[:180] if body else "",
            "status": "processing",
            "created_at": start_time,
            "updated_at": start_time
        }
        await processed_emails_coll.insert_one(record)

        try:
            # 2. Analyze email (intent, questions, entities, injection check)
            analysis = email_analyzer.analyze_email(
                subject=subject,
                body=body,
                sender=sender,
                sender_name=clean_sender_name
            )

            # 3. Retrieve RAG context chunks
            questions_to_query = analysis.all_questions if analysis.all_questions else [subject]
            retrieved_chunks = rag_pipeline.retrieve_context(questions_to_query)

            # 4. Generate AI response
            generated: GeneratedResponseOutput = response_generator.generate_response(
                email_subject=subject,
                email_body=body,
                sender_name=clean_sender_name,
                sender_email=sender,
                analysis=analysis,
                retrieved_chunks=retrieved_chunks
            )

            # 5. Create Draft (if requested and human review not strictly blocking)
            draft_id = None
            draft_status = "pending"
            
            if auto_create_draft:
                draft_res = await draft_service.create_reply_draft(
                    message_id=message_id,
                    thread_id=thread_id or record["thread_id"],
                    recipient=sender,
                    subject=generated.subject,
                    response_body=generated.response,
                    in_reply_to=internet_message_id or message_id,
                    sources=[s.dict() for s in generated.sources]
                )
                draft_id = draft_res.get("draft_id")
                draft_status = "draft_created"

            final_status = "review_required" if generated.requires_human_review else draft_status

            # Update processed email record
            update_data = {
                "analysis": analysis.dict(),
                "retrieved_chunks": retrieved_chunks,
                "generated_response": generated.dict(),
                "generated_draft_id": draft_id,
                "status": final_status,
                "processing_time_ms": int((datetime.utcnow() - start_time).total_seconds() * 1000),
                "updated_at": datetime.utcnow()
            }

            await processed_emails_coll.update_one(
                {"message_id": message_id},
                {"$set": update_data}
            )

            # Log audit
            await logs_coll.insert_one({
                "event": "email_processed",
                "message_id": message_id,
                "sender": sender,
                "intent": analysis.intent,
                "chunks_retrieved": len(retrieved_chunks),
                "sources_cited": len(generated.sources),
                "requires_human_review": generated.requires_human_review,
                "draft_id": draft_id,
                "timestamp": datetime.utcnow()
            })

            record.update(update_data)
            return record

        except Exception as e:
            logger.error(f"Error processing email {message_id}: {e}", exc_info=True)
            await processed_emails_coll.update_one(
                {"message_id": message_id},
                {"$set": {
                    "status": "failed",
                    "error_message": str(e),
                    "updated_at": datetime.utcnow()
                }}
            )
            await logs_coll.insert_one({
                "event": "email_processing_error",
                "message_id": message_id,
                "error": str(e),
                "timestamp": datetime.utcnow()
            })
            raise

assistant_service = AssistantService()
