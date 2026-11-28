import os
import io
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
from app.core.config import settings
from app.core.database import db
from app.services.gmail_service import gmail_service
from app.services.rag_pipeline import rag_pipeline

logger = logging.getLogger(__name__)

class DriveService:
    def __init__(self):
        self.cache_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "data", "drive_cache"))
        os.makedirs(self.cache_dir, exist_ok=True)

    async def get_client(self):
        creds = await gmail_service.get_credentials()
        if not creds:
            return None
        return build("drive", "v3", credentials=creds, cache_discovery=False)

    async def list_folders(self) -> List[Dict[str, str]]:
        """Lists Google Drive folders available to the user."""
        client = await self.get_client()
        if not client:
            return []

        try:
            results = client.files().list(
                q="mimeType = 'application/vnd.google-apps.folder' and trashed = false",
                fields="files(id, name)",
                pageSize=50
            ).execute()
            return [{"id": f["id"], "name": f["name"]} for f in results.get("files", [])]
        except Exception as e:
            logger.error(f"Error listing Drive folders: {e}")
            return []

    async def list_pdf_files(self, folder_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Lists PDF files in the designated Google Drive folder."""
        client = await self.get_client()
        if not client:
            return []

        query = "mimeType = 'application/pdf' and trashed = false"
        target_folder = folder_id or settings.GOOGLE_DRIVE_FOLDER_ID
        if target_folder:
            query += f" and '{target_folder}' in parents"

        try:
            results = client.files().list(
                q=query,
                fields="files(id, name, mimeType, size, modifiedTime, md5Checksum)",
                pageSize=100
            ).execute()
            return results.get("files", [])
        except Exception as e:
            logger.error(f"Error listing Drive PDF files: {e}")
            return []

    async def download_file(self, file_id: str, file_name: str) -> str:
        """Downloads a PDF file from Google Drive to local cache."""
        client = await self.get_client()
        if not client:
            raise ValueError("Google Drive client not connected.")

        request = client.files().get_media(fileId=file_id)
        local_path = os.path.join(self.cache_dir, f"{file_id}_{file_name}")

        fh = io.FileIO(local_path, "wb")
        downloader = MediaIoBaseDownload(fh, request)
        done = False
        while not done:
            status, done = downloader.next_chunk()
        fh.close()

        logger.info(f"Downloaded Drive file {file_name} ({file_id}) to {local_path}")
        return local_path

    async def sync_folder(self, folder_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Synchronizes all PDFs from Google Drive folder with ChromaDB.
        Performs incremental sync, updates modified files, and deletes removed documents.
        """
        client = await self.get_client()
        if not client:
            return {
                "success": False,
                "error": "Google account not connected or Drive access not granted."
            }

        docs_collection = db.get_collection("documents")
        logs_collection = db.get_collection("processing_logs")

        drive_files = await self.list_pdf_files(folder_id)
        drive_file_ids = {f["id"]: f for f in drive_files}

        synced_count = 0
        skipped_count = 0
        deleted_count = 0
        errors = []

        # 1. Sync or update Drive files
        for f in drive_files:
            file_id = f["id"]
            file_name = f["name"]
            checksum = f.get("md5Checksum")
            modified_time = f.get("modifiedTime")

            # Check if unchanged
            existing = await docs_collection.find_one({"drive_file_id": file_id})
            if existing and existing.get("sync_status") == "synced":
                if checksum and existing.get("checksum") == checksum:
                    skipped_count += 1
                    continue

            # Download and index
            try:
                local_path = await self.download_file(file_id, file_name)
                summary = await rag_pipeline.ingest_single_file(
                    file_path=local_path,
                    document_name=os.path.splitext(file_name)[0],
                    drive_file_id=file_id
                )
                synced_count += 1
                logger.info(f"Indexed Drive PDF: {file_name} ({summary.get('total_chunks')} chunks)")
            except Exception as e:
                err_msg = f"Failed to sync Drive PDF {file_name}: {str(e)}"
                logger.error(err_msg)
                errors.append(err_msg)
                await docs_collection.update_one(
                    {"drive_file_id": file_id},
                    {"$set": {
                        "name": file_name,
                        "drive_file_id": file_id,
                        "sync_status": "error",
                        "error_message": str(e),
                        "updated_at": datetime.utcnow()
                    }},
                    upsert=True
                )

        # 2. Check for deleted Drive files
        existing_drive_docs = await docs_collection.find({"source_type": "drive"}).to_list()
        for doc in existing_drive_docs:
            d_id = doc.get("drive_file_id")
            if d_id and d_id not in drive_file_ids:
                # File deleted from Drive: purge vectors and mark in DB
                rag_pipeline.vector_store.delete_by_drive_file_id(d_id)
                if doc.get("source"):
                    rag_pipeline.vector_store.delete_by_source(doc["source"])
                await docs_collection.delete_one({"_id": doc["_id"]})
                deleted_count += 1
                logger.info(f"Removed deleted Drive file from vector store: {doc.get('name')}")

        # Log sync history
        await logs_collection.insert_one({
            "event": "google_drive_sync",
            "folder_id": folder_id or settings.GOOGLE_DRIVE_FOLDER_ID,
            "total_files_in_drive": len(drive_files),
            "synced_count": synced_count,
            "skipped_count": skipped_count,
            "deleted_count": deleted_count,
            "errors": errors,
            "timestamp": datetime.utcnow()
        })

        return {
            "success": len(errors) == 0,
            "total_files": len(drive_files),
            "synced_count": synced_count,
            "skipped_count": skipped_count,
            "deleted_count": deleted_count,
            "errors": errors
        }

drive_service = DriveService()
