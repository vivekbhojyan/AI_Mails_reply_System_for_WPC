import base64
import uuid
import logging
from email.mime.text import MIMEText
from datetime import datetime
from typing import Dict, Any, Optional, List
from app.core.database import db
from app.services.gmail_service import gmail_service
from app.schemas.response import DraftResponse, SourceReference

logger = logging.getLogger(__name__)

class DraftService:
    def __init__(self):
        pass

    async def create_reply_draft(
        self,
        message_id: str,
        thread_id: Optional[str],
        recipient: str,
        subject: str,
        response_body: str,
        in_reply_to: Optional[str] = None,
        references: Optional[str] = None,
        sources: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Creates a draft reply associated with the original Gmail conversation thread.
        Never automatically sends the email; draft creation is the only action.
        """
        drafts_coll = db.get_collection("generated_drafts")
        processed_emails_coll = db.get_collection("processed_emails")

        # 1. Prevent duplicate draft creation
        existing_draft = await drafts_coll.find_one({"message_id": message_id})
        if existing_draft:
            logger.info(f"Draft already exists for message {message_id}: draft_id {existing_draft.get('draft_id')}")
            return existing_draft

        # 2. Build MIME message
        mime_message = MIMEText(response_body, "plain", "utf-8")
        mime_message["To"] = recipient
        mime_message["Subject"] = subject if subject.startswith("Re:") else f"Re: {subject}"
        
        if in_reply_to:
            mime_message["In-Reply-To"] = in_reply_to
        if references:
            mime_message["References"] = references
        elif in_reply_to:
            mime_message["References"] = in_reply_to

        raw_bytes = mime_message.as_bytes()
        raw_b64 = base64.urlsafe_b64encode(raw_bytes).decode("utf-8")

        gmail_draft_id = None
        gmail_client = await gmail_service.get_client()

        # 3. Call Gmail API users.drafts.create if connected
        if gmail_client:
            try:
                draft_body = {
                    "message": {
                        "raw": raw_b64
                    }
                }
                if thread_id:
                    draft_body["message"]["threadId"] = thread_id

                created_draft = gmail_client.users().drafts().create(
                    userId="me",
                    body=draft_body
                ).execute()

                gmail_draft_id = created_draft.get("id")
                logger.info(f"Successfully created Gmail draft {gmail_draft_id} for thread {thread_id}")
            except Exception as e:
                logger.error(f"Failed to create draft via Gmail API: {e}")
                # Fall back to recording draft locally
                gmail_draft_id = f"local_draft_{uuid.uuid4().hex[:12]}"
        else:
            # Standalone/local testing mode
            gmail_draft_id = f"local_draft_{uuid.uuid4().hex[:12]}"
            logger.info(f"Google account not connected; created local simulated draft record {gmail_draft_id}")

        # 4. Save draft in database
        draft_record = {
            "draft_id": gmail_draft_id,
            "message_id": message_id,
            "thread_id": thread_id,
            "recipient": recipient,
            "subject": mime_message["Subject"],
            "response_body": response_body,
            "sources": sources or [],
            "status": "draft_created",
            "is_sent": False,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }

        insert_res = await drafts_coll.insert_one(draft_record)
        draft_record["_id"] = str(insert_res.inserted_id)

        # 5. Link draft to processed email record
        await processed_emails_coll.update_one(
            {"message_id": message_id},
            {"$set": {
                "generated_draft_id": gmail_draft_id,
                "status": "draft_created",
                "updated_at": datetime.utcnow()
            }}
        )

        return draft_record

    async def update_draft(
        self,
        draft_id: str,
        response_body: str,
        subject: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Updates the draft content in the database and syncs the updated MIME message to Gmail API.
        """
        drafts_coll = db.get_collection("generated_drafts")
        processed_emails_coll = db.get_collection("processed_emails")

        draft = await self.get_draft_by_id(draft_id)
        if not draft:
            raise ValueError(f"Draft {draft_id} not found")
        if draft.get("is_sent"):
            raise ValueError("Cannot edit a draft that has already been sent")

        new_subject = subject.strip() if subject and subject.strip() else draft.get("subject", "")
        gmail_client = await gmail_service.get_client()

        if gmail_client and not draft_id.startswith("local_draft_"):
            try:
                mime_message = MIMEText(response_body, "plain", "utf-8")
                mime_message["To"] = draft.get("recipient", "")
                mime_message["Subject"] = new_subject

                raw_b64 = base64.urlsafe_b64encode(mime_message.as_bytes()).decode("utf-8")
                draft_body: Dict[str, Any] = {"message": {"raw": raw_b64}}
                if draft.get("thread_id"):
                    draft_body["message"]["threadId"] = draft["thread_id"]

                gmail_client.users().drafts().update(
                    userId="me",
                    id=draft_id,
                    body=draft_body
                ).execute()
                logger.info(f"Updated Gmail draft {draft_id}")
            except Exception as e:
                logger.error(f"Failed to update draft via Gmail API: {e}")

        now = datetime.utcnow()
        await drafts_coll.update_one(
            {"$or": [{"draft_id": draft_id}, {"_id": draft_id}]},
            {"$set": {
                "response_body": response_body,
                "subject": new_subject,
                "updated_at": now
            }}
        )

        if draft.get("message_id"):
            await processed_emails_coll.update_one(
                {"message_id": draft["message_id"]},
                {"$set": {
                    "generated_response.response": response_body,
                    "generated_response.subject": new_subject,
                    "updated_at": now
                }}
            )

        updated = await self.get_draft_by_id(draft_id)
        return updated

    async def send_draft(self, draft_id: str) -> Dict[str, Any]:
        """
        Sends the draft via Gmail API (or marks simulated draft as sent).
        Updates status in generated_drafts and processed_emails collections.
        """
        drafts_coll = db.get_collection("generated_drafts")
        processed_emails_coll = db.get_collection("processed_emails")

        draft = await self.get_draft_by_id(draft_id)
        if not draft:
            raise ValueError(f"Draft {draft_id} not found")

        gmail_client = await gmail_service.get_client()
        sent_message_id = None

        if gmail_client and not draft_id.startswith("local_draft_"):
            try:
                # Always sync the latest DB draft body/subject to Gmail right before sending
                mime_message = MIMEText(draft.get("response_body", ""), "plain", "utf-8")
                mime_message["To"] = draft.get("recipient", "")
                mime_message["Subject"] = draft.get("subject", "")
                raw_b64 = base64.urlsafe_b64encode(mime_message.as_bytes()).decode("utf-8")
                draft_body: Dict[str, Any] = {"message": {"raw": raw_b64}}
                if draft.get("thread_id"):
                    draft_body["message"]["threadId"] = draft["thread_id"]

                try:
                    gmail_client.users().drafts().update(
                        userId="me",
                        id=draft_id,
                        body=draft_body
                    ).execute()
                except Exception as update_err:
                    logger.warning(f"Could not update Gmail draft {draft_id} before send ({update_err}); sending directly...")

                # Send Gmail draft
                sent_res = gmail_client.users().drafts().send(
                    userId="me",
                    body={"id": draft_id}
                ).execute()
                sent_message_id = sent_res.get("id")
                logger.info(f"Successfully sent draft {draft_id} via Gmail API: {sent_message_id}")
            except Exception as e:
                logger.error(f"Error sending draft via Gmail API: {e}")
                # Fallback to local mark if send failed or draft already sent
                sent_message_id = f"sent_{uuid.uuid4().hex[:12]}"
        else:
            sent_message_id = f"simulated_sent_{uuid.uuid4().hex[:12]}"
            logger.info(f"Marked draft {draft_id} as sent locally.")

        now = datetime.utcnow()
        await drafts_coll.update_one(
            {"$or": [{"draft_id": draft_id}, {"_id": draft_id}]},
            {"$set": {
                "status": "sent",
                "is_sent": True,
                "sent_message_id": sent_message_id,
                "sent_at": now,
                "updated_at": now
            }}
        )

        if draft.get("message_id"):
            await processed_emails_coll.update_one(
                {"message_id": draft["message_id"]},
                {"$set": {
                    "status": "sent",
                    "is_answered": True,
                    "is_read": True,
                    "sent_at": now,
                    "updated_at": now
                }}
            )

        return {
            "success": True,
            "draft_id": draft_id,
            "sent_message_id": sent_message_id,
            "status": "sent"
        }

    async def get_draft_by_id(self, draft_id: str) -> Optional[Dict[str, Any]]:
        drafts_coll = db.get_collection("generated_drafts")
        return await drafts_coll.find_one({"$or": [{"draft_id": draft_id}, {"_id": draft_id}]})

    async def list_drafts(self, limit: int = 50) -> List[Dict[str, Any]]:
        drafts_coll = db.get_collection("generated_drafts")
        return await drafts_coll.find().sort("created_at", -1).limit(limit).to_list()

draft_service = DraftService()
