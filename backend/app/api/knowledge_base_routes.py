import os
import logging
from typing import Optional
from fastapi import APIRouter, HTTPException, Query
from app.core.config import settings
from app.core.database import db
from app.services.drive_service import drive_service
from app.services.rag_pipeline import rag_pipeline
from app.schemas.document import SyncStatusResponse, SelectFolderRequest

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/knowledge-base", tags=["Knowledge Base"])

@router.get("/documents")
async def list_documents():
    """Lists all knowledge base documents, chunks count, and synchronization status."""
    docs_coll = db.get_collection("documents")
    docs = await docs_coll.find().sort("name", 1).to_list()
    return {
        "documents": docs,
        "total": len(docs),
        "vector_count": rag_pipeline.vector_store.count()
    }

@router.get("/folders")
async def list_drive_folders():
    """Lists available Google Drive folders."""
    folders = await drive_service.list_folders()
    return {"folders": folders}

@router.post("/select-folder")
async def select_drive_folder(payload: SelectFolderRequest):
    """Configures the target Google Drive folder ID for knowledge base documents."""
    settings.GOOGLE_DRIVE_FOLDER_ID = payload.folder_id
    settings_coll = db.get_collection("application_settings")
    await settings_coll.update_one(
        {"key": "active_settings"},
        {"$set": {
            "google_drive_folder_id": payload.folder_id,
            "google_drive_folder_name": payload.folder_name
        }},
        upsert=True
    )
    return {"success": True, "folder_id": payload.folder_id, "folder_name": payload.folder_name}

@router.post("/sync")
async def sync_knowledge_base(folder_id: Optional[str] = None):
    """
    Synchronizes PDFs into the vector knowledge base.
    If Google Drive is connected and folder is provided, syncs from Drive.
    Otherwise, syncs from local demo directory.
    """
    # Check if Google Drive sync is possible
    drive_creds = await drive_service.get_client()
    if drive_creds and (folder_id or settings.GOOGLE_DRIVE_FOLDER_ID):
        res = await drive_service.sync_folder(folder_id or settings.GOOGLE_DRIVE_FOLDER_ID)
        return {
            "source": "google_drive",
            "result": res,
            "vector_count": rag_pipeline.vector_store.count()
        }
    else:
        # Sync local demo knowledge base
        res = await rag_pipeline.ingest_local_directory()
        return {
            "source": "local_demo",
            "result": res,
            "vector_count": rag_pipeline.vector_store.count()
        }

@router.post("/documents/{file_id}/reindex")
async def reindex_document(file_id: str):
    """Forces re-indexing of a specific document."""
    docs_coll = db.get_collection("documents")
    doc = await docs_coll.find_one({"$or": [{"file_id": file_id}, {"source": file_id}, {"drive_file_id": file_id}]})
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    source_path = os.path.join(settings.LOCAL_PDF_DIRECTORY, doc["source"])
    if os.path.exists(source_path):
        summary = await rag_pipeline.ingest_single_file(source_path, doc.get("document_name"))
        return {"success": True, "document": summary}

    # If from drive
    if doc.get("drive_file_id"):
        local_path = await drive_service.download_file(doc["drive_file_id"], doc["name"])
        summary = await rag_pipeline.ingest_single_file(local_path, doc.get("document_name"), doc["drive_file_id"])
        return {"success": True, "document": summary}

    raise HTTPException(status_code=400, detail="Source document file could not be located for reindexing.")

@router.delete("/documents/{file_id}")
async def delete_document(file_id: str):
    """Removes a document from the searchable knowledge base and deletes its vectors."""
    deleted = await rag_pipeline.delete_document(file_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Document not found")
    return {"success": True, "message": f"Document {file_id} removed from knowledge base."}
