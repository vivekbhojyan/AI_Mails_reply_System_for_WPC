import os
import base64
import asyncio
import email
from email.mime.text import MIMEText
from email.utils import parseaddr
from datetime import datetime
import logging
from typing import List, Dict, Any, Optional
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from app.core.config import settings
from app.core.database import db

logger = logging.getLogger(__name__)

class GmailService:
    def __init__(self):
        self._service = None
        self._sync_lock = asyncio.Lock()
        self._skipped_ids: set = set()

    async def get_credentials(self) -> Optional[Credentials]:
        """Loads stored Google OAuth credentials for the connected account."""
        accounts_coll = db.get_collection("connected_accounts")
        account = await accounts_coll.find_one({"provider": "google"})
        if not account or "credentials" not in account:
            return None

        cred_data = account["credentials"]
        creds = Credentials(
            token=cred_data.get("token"),
            refresh_token=cred_data.get("refresh_token"),
            token_uri="https://oauth2.googleapis.com/token",
            client_id=settings.GOOGLE_CLIENT_ID,
            client_secret=settings.GOOGLE_CLIENT_SECRET,
            scopes=settings.GOOGLE_SCOPES
        )

        # Refresh if expired
        if creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
                # Update stored token
                await accounts_coll.update_one(
                    {"provider": "google"},
                    {"$set": {
                        "credentials.token": creds.token,
                        "updated_at": datetime.utcnow()
                    }}
                )
                logger.info("Successfully refreshed Google OAuth token.")
            except Exception as e:
                logger.error(f"Failed to refresh Google token: {e}")
                return None

        return creds

    async def get_client(self):
        creds = await self.get_credentials()
        if not creds:
            return None
        return build("gmail", "v1", credentials=creds, cache_discovery=False)

    @staticmethod
    def _decode_body(payload: Dict[str, Any]) -> str:
        """Recursively parses email payload to extract plain-text or sanitized HTML body."""
        body = ""
        parts = payload.get("parts", [])
        
        # If payload itself contains body data
        if "data" in payload.get("body", {}):
            data = payload["body"]["data"]
            try:
                decoded = base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")
                return decoded
            except Exception:
                pass

        # If multipart, prefer text/plain then text/html
        plain_text = ""
        html_text = ""

        for part in parts:
            mime_type = part.get("mimeType", "")
            part_body = part.get("body", {})
            data = part_body.get("data")
            if data:
                try:
                    content = base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")
                    if mime_type == "text/plain":
                        plain_text = content
                    elif mime_type == "text/html":
                        html_text = content
                except Exception:
                    pass
            elif "parts" in part:
                nested = GmailService._decode_body(part)
                if nested:
                    plain_text = nested

        if plain_text:
            return plain_text
        if html_text:
            # Strip basic HTML tags
            import re
            clean = re.sub(r'<[^>]+>', ' ', html_text)
            clean = re.sub(r'\s+', ' ', clean)
            return clean.strip()
        return body

    async def fetch_incoming_emails(
        self,
        max_results: int = 10,
        query: str = "in:inbox -in:spam -in:trash -in:sent -category:promotions -category:social -category:forums newer_than:7d"
    ) -> List[Dict[str, Any]]:
        """
        Fetches incoming Primary Inbox emails from the last 7 days via Gmail API.
        Skips already-processed and known automated/no-reply message IDs before downloading payloads.
        """
        client = await self.get_client()
        if not client:
            logger.warning("Gmail client not available (account not connected).")
            return []

        try:
            results = client.users().messages().list(
                userId="me",
                q=query,
                maxResults=max_results
            ).execute()

            messages_meta = results.get("messages", [])
            if not messages_meta:
                return []

            # Filter out in-memory skipped automated IDs first
            candidate_ids = [m["id"] for m in messages_meta if m["id"] not in self._skipped_ids]
            if not candidate_ids:
                return []

            # Skip already-processed message IDs before downloading full payloads
            processed_coll = db.get_collection("processed_emails")
            existing_docs = await processed_coll.find(
                {"message_id": {"$in": candidate_ids}}
            ).to_list()
            existing_ids = {d.get("message_id") for d in existing_docs}

            emails = []
            for msg_id in candidate_ids:
                if msg_id in existing_ids:
                    continue
                msg = client.users().messages().get(
                    userId="me",
                    id=msg_id,
                    format="full"
                ).execute()

                payload = msg.get("payload", {})
                headers = payload.get("headers", [])
                header_dict = {h["name"].lower(): h["value"] for h in headers}

                subject = header_dict.get("subject", "(No Subject)")
                from_header = header_dict.get("from", "")
                to_header = header_dict.get("to", "")
                date_header = header_dict.get("date", "")
                msg_id_header = header_dict.get("message-id", msg_id)

                sender_name, sender_email = parseaddr(from_header)
                sender_lower = (sender_email or from_header).lower()
                # Skip automated/no-reply system notifications and cache ID so it isn't re-fetched
                if any(skip in sender_lower for skip in [
                    "no-reply@", "noreply@", "do-not-reply@", "donotreply@",
                    "mailer-daemon@", "postmaster@", "-noreply@"
                ]):
                    self._skipped_ids.add(msg_id)
                    logger.debug(f"Skipping automated system email from {sender_lower}")
                    continue

                body = self._decode_body(payload)

                emails.append({
                    "message_id": msg_id,
                    "internet_message_id": msg_id_header,
                    "thread_id": msg.get("threadId"),
                    "sender": sender_email or from_header,
                    "sender_name": sender_name or (sender_email.split("@")[0] if "@" in sender_email else "Customer"),
                    "recipient": to_header,
                    "subject": subject,
                    "body": body or msg.get("snippet", ""),
                    "snippet": msg.get("snippet", ""),
                    "labels": msg.get("labelIds", []),
                    "received_at": date_header,
                    "timestamp": datetime.utcnow()
                })

            return emails

        except Exception as e:
            logger.error(f"Error fetching Gmail messages: {e}")
            raise

    async def get_thread(self, thread_id: str) -> Optional[Dict[str, Any]]:
        client = await self.get_client()
        if not client:
            return None
        try:
            return client.users().threads().get(userId="me", id=thread_id).execute()
        except Exception as e:
            logger.error(f"Error getting thread {thread_id}: {e}")
            return None

    async def sync_and_process_unread(self, max_results: int = 10, wait_for_lock: bool = False) -> int:
        """
        Synchronizes new emails from Gmail and processes them through the RAG assistant pipeline.
        Uses a lock to prevent concurrent manual + background syncs.
        When wait_for_lock=True (manual Refresh), waits for any active background sync to finish
        instead of returning early so the UI always gets the latest emails.
        """
        from app.services.assistant_service import assistant_service
        if self._sync_lock.locked() and not wait_for_lock:
            logger.info("Gmail sync already in progress; skipping duplicate run.")
            return 0

        async with self._sync_lock:
            try:
                # Ensure Knowledge Base is populated before processing emails (important after Render restarts)
                from app.services.rag_pipeline import rag_pipeline
                if rag_pipeline.vector_store.count() == 0 and settings.GOOGLE_DRIVE_FOLDER_ID:
                    from app.services.drive_service import drive_service
                    if await drive_service.get_client():
                        logger.info("ChromaDB is empty; auto-syncing Google Drive Knowledge Base before processing emails...")
                        await drive_service.sync_folder(settings.GOOGLE_DRIVE_FOLDER_ID)

                incoming = await self.fetch_incoming_emails(max_results=max_results)
                if not incoming:
                    return 0

                processed_count = 0
                for email_item in reversed(incoming):
                    msg_id = email_item["message_id"]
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

                if processed_count > 0:
                    logger.info(f"Synced and processed {processed_count} new email(s).")
                return processed_count
            except Exception as e:
                logger.debug(f"Gmail sync check skipped or failed: {e}")
                return 0

gmail_service = GmailService()
