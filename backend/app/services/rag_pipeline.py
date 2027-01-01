import os
import glob
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
from app.core.config import settings
from app.core.database import db
from app.services.pdf_processor import pdf_processor
from app.services.vector_store import vector_store

logger = logging.getLogger(__name__)

class RAGPipeline:
    def __init__(self):
        self.pdf_processor = pdf_processor
        self.vector_store = vector_store

    async def ingest_local_directory(
        self,
        directory_path: str = None,
        force_reindex: bool = False
    ) -> Dict[str, Any]:
        """
        Scans a local directory for PDFs, detects changes via checksum,
        chunks text, updates ChromaDB, and updates database document records.
        """
        dir_path = directory_path or settings.LOCAL_PDF_DIRECTORY
        dir_path = os.path.abspath(dir_path)

        if not os.path.exists(dir_path):
            os.makedirs(dir_path, exist_ok=True)
            return {
                "success": True,
                "total_documents": 0,
                "total_chunks": 0,
                "documents_indexed": [],
                "errors": [f"Directory {dir_path} was empty or newly created."]
            }

        pdf_files = glob.glob(os.path.join(dir_path, "*.pdf"))
        docs_collection = db.get_collection("documents")
        logs_collection = db.get_collection("processing_logs")

        indexed_docs = []
        total_chunks_added = 0
        errors = []

        for pdf_path in pdf_files:
            filename = os.path.basename(pdf_path)
            try:
                current_checksum = self.pdf_processor.calculate_checksum(pdf_path)
                
                # Check if already indexed in DB
                existing_doc = await docs_collection.find_one({"source": filename})
                if existing_doc and not force_reindex:
                    if existing_doc.get("checksum") == current_checksum and existing_doc.get("sync_status") == "synced":
                        logger.info(f"Skipping unchanged document: {filename}")
                        continue

                # Document is new or modified; purge old vectors first
                self.vector_store.delete_by_source(filename)

                # Extract and chunk
                chunks, summary = self.pdf_processor.extract_from_file(pdf_path)
                
                # Add to vector store
                self.vector_store.add_chunks(chunks)
                total_chunks_added += len(chunks)

                # Update database document record
                doc_record = {
                    "source": filename,
                    "name": filename,
                    "document_name": summary["document_name"],
                    "file_id": filename, # Local ID
                    "mime_type": "application/pdf",
                    "file_size": summary["file_size"],
                    "total_pages": summary["total_pages"],
                    "total_chunks": len(chunks),
                    "checksum": current_checksum,
                    "sync_status": "synced",
                    "source_type": "local",
                    "last_synced_at": datetime.utcnow(),
                    "updated_at": datetime.utcnow()
                }

                await docs_collection.update_one(
                    {"source": filename},
                    {"$set": doc_record},
                    upsert=True
                )

                indexed_docs.append(filename)
                logger.info(f"Successfully indexed {filename} ({len(chunks)} chunks)")

            except Exception as e:
                err_msg = f"Failed to ingest {filename}: {str(e)}"
                logger.error(err_msg)
                errors.append(err_msg)
                await docs_collection.update_one(
                    {"source": filename},
                    {"$set": {
                        "source": filename,
                        "name": filename,
                        "sync_status": "error",
                        "error_message": str(e),
                        "updated_at": datetime.utcnow()
                    }},
                    upsert=True
                )

        # Log sync event
        await logs_collection.insert_one({
            "event": "knowledge_base_sync",
            "type": "local",
            "documents_indexed": indexed_docs,
            "total_chunks_added": total_chunks_added,
            "errors": errors,
            "timestamp": datetime.utcnow()
        })

        return {
            "success": len(errors) == 0,
            "total_documents": len(pdf_files),
            "total_chunks": total_chunks_added,
            "documents_indexed": indexed_docs,
            "errors": errors
        }

    async def ingest_single_file(
        self,
        file_path: str,
        document_name: str = None,
        drive_file_id: str = None
    ) -> Dict[str, Any]:
        """Ingests or reindexes a single PDF file (local or downloaded from Drive)."""
        filename = os.path.basename(file_path)
        docs_collection = db.get_collection("documents")

        # Purge existing vectors for this file
        if drive_file_id:
            self.vector_store.delete_by_drive_file_id(drive_file_id)
        else:
            self.vector_store.delete_by_source(filename)

        chunks, summary = self.pdf_processor.extract_from_file(
            file_path,
            document_name=document_name,
            drive_file_id=drive_file_id
        )

        self.vector_store.add_chunks(chunks)

        doc_record = {
            "source": filename,
            "name": filename,
            "document_name": summary["document_name"],
            "file_id": drive_file_id or filename,
            "drive_file_id": drive_file_id,
            "mime_type": "application/pdf",
            "file_size": summary["file_size"],
            "total_pages": summary["total_pages"],
            "total_chunks": len(chunks),
            "checksum": summary["checksum"],
            "sync_status": "synced",
            "source_type": "drive" if drive_file_id else "local",
            "last_synced_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }

        query = {"drive_file_id": drive_file_id} if drive_file_id else {"source": filename}
        await docs_collection.update_one(query, {"$set": doc_record}, upsert=True)

        return summary

    async def delete_document(self, file_id: str) -> bool:
        """Deletes a document from ChromaDB and the database."""
        docs_collection = db.get_collection("documents")
        doc = await docs_collection.find_one({"$or": [{"file_id": file_id}, {"drive_file_id": file_id}, {"source": file_id}]})
        
        if not doc:
            return False

        if doc.get("drive_file_id"):
            self.vector_store.delete_by_drive_file_id(doc["drive_file_id"])
        if doc.get("source"):
            self.vector_store.delete_by_source(doc["source"])

        await docs_collection.delete_one({"_id": doc["_id"]})
        return True

    def retrieve_context(
        self,
        questions: List[str],
        top_k: int = None,
        similarity_threshold: float = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieves relevant context chunks for a list of questions.
        Deduplicates chunks across questions and sorts by maximum relevance score.
        """
        k = max(top_k or settings.TOP_K, 8)
        threshold = similarity_threshold if similarity_threshold is not None else settings.SIMILARITY_THRESHOLD

        dedup_chunks: Dict[str, Dict[str, Any]] = {}

        for q in questions:
            matches = self.vector_store.similarity_search(
                query=q,
                top_k=k,
                similarity_threshold=threshold
            )
            for m in matches:
                cid = m["chunk_id"]
                if cid not in dedup_chunks or m["score"] > dedup_chunks[cid]["score"]:
                    dedup_chunks[cid] = m

        sorted_matches = sorted(dedup_chunks.values(), key=lambda x: x["score"], reverse=True)
        return sorted_matches[:max(k + 4, 12)]

rag_pipeline = RAGPipeline()
