import os
import logging
from typing import List, Dict, Any, Optional
import chromadb
from chromadb.config import Settings as ChromaSettings
from app.core.config import settings
from app.services.embedding_service import embedding_service

logger = logging.getLogger(__name__)

COLLECTION_NAME = "technova_knowledge_base"

class VectorStoreService:
    def __init__(self):
        self.persist_directory = os.path.abspath(settings.CHROMA_PERSIST_DIRECTORY)
        os.makedirs(self.persist_directory, exist_ok=True)
        self.client = chromadb.PersistentClient(
            path=self.persist_directory,
            settings=ChromaSettings(anonymized_telemetry=False)
        )
        self.collection = self.client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine", "description": "TechNova Official Knowledge Base Chunks"}
        )
        logger.info(f"ChromaDB persistent collection '{COLLECTION_NAME}' ready at {self.persist_directory}")

    def count(self) -> int:
        return self.collection.count()

    def add_chunks(self, chunks: List[Dict[str, Any]]):
        """
        Adds or upserts chunk embeddings, texts, and metadata to ChromaDB.
        """
        if not chunks:
            return

        ids = [c["chunk_id"] for c in chunks]
        documents = [c["text"] for c in chunks]
        metadatas = []
        for c in chunks:
            # ChromaDB metadata must have primitive values (str, int, float, bool)
            m = {
                "source": str(c.get("source", "")),
                "page": int(c.get("page", 1)),
                "drive_file_id": str(c.get("drive_file_id", "")),
                "document_name": str(c.get("document_name", "")),
                "chunk_id": str(c.get("chunk_id", ""))
            }
            metadatas.append(m)

        # Generate embeddings
        embeddings = embedding_service.embed_documents(documents)

        # Upsert into ChromaDB
        self.collection.upsert(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas
        )
        logger.info(f"Upserted {len(chunks)} chunks into ChromaDB collection '{COLLECTION_NAME}'.")

    def delete_by_source(self, source_filename: str):
        """Deletes all chunks belonging to a specific source document."""
        try:
            self.collection.delete(where={"source": source_filename})
            logger.info(f"Deleted chunks for source: {source_filename}")
        except Exception as e:
            logger.warning(f"Error deleting chunks for source {source_filename}: {e}")

    def delete_by_drive_file_id(self, drive_file_id: str):
        """Deletes all chunks belonging to a specific Google Drive file ID."""
        try:
            self.collection.delete(where={"drive_file_id": drive_file_id})
            logger.info(f"Deleted chunks for drive_file_id: {drive_file_id}")
        except Exception as e:
            logger.warning(f"Error deleting chunks for drive_file_id {drive_file_id}: {e}")

    def clear_all(self):
        """Resets the collection."""
        try:
            self.client.delete_collection(COLLECTION_NAME)
            self.collection = self.client.get_or_create_collection(
                name=COLLECTION_NAME,
                metadata={"description": "TechNova Official Knowledge Base Chunks"}
            )
            logger.info("Cleared all vectors from ChromaDB collection.")
        except Exception as e:
            logger.error(f"Error clearing ChromaDB: {e}")

    def similarity_search(
        self,
        query: str,
        top_k: int = 4,
        similarity_threshold: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        """
        Executes similarity search in ChromaDB.
        Returns sorted list of chunk matches with score and metadata.
        """
        query_embedding = embedding_service.embed_query(query)
        total_in_coll = self.collection.count()
        if total_in_coll == 0:
            return []

        n_results = min(top_k, total_in_coll)
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            include=["documents", "metadatas", "distances"]
        )

        matches = []
        if results and "documents" in results and results["documents"]:
            docs = results["documents"][0]
            metas = results["metadatas"][0] if "metadatas" in results else [{}] * len(docs)
            dists = results["distances"][0] if "distances" in results else [0.0] * len(docs)

            # If using real embeddings (Gemini/OpenAI), lower floor to 0.50 so short queries still match
            # If using mock deterministic token embeddings, threshold is calibrated to 0.15
            threshold = similarity_threshold if similarity_threshold is not None else settings.SIMILARITY_THRESHOLD
            effective_threshold = min(threshold, 0.55)
            if not embedding_service.is_real_client:
                effective_threshold = min(threshold, 0.15)

            scored_all = []
            for doc_text, meta, dist in zip(docs, metas, dists):
                # For cosine distance (in [0, 2]), similarity = 1 - (dist / 2)
                score = max(0.0, 1.0 - (dist / 2.0))
                item = {
                    "chunk_id": meta.get("chunk_id", ""),
                    "text": doc_text,
                    "source": meta.get("source", ""),
                    "page": int(meta.get("page", 1)),
                    "drive_file_id": meta.get("drive_file_id", ""),
                    "document_name": meta.get("document_name", ""),
                    "score": round(score, 4),
                    "metadata": meta
                }
                scored_all.append(item)
                if score >= effective_threshold:
                    matches.append(item)

            # Fallback: if threshold filtered out everything, return top 3 closest chunks above 0.40
            if not matches and scored_all:
                matches = [m for m in scored_all if m["score"] >= 0.40][:3]

        # Sort by score descending
        matches.sort(key=lambda x: x["score"], reverse=True)
        return matches

    def mmr_search(
        self,
        query: str,
        top_k: int = 4,
        lambda_mult: float = 0.5,
        fetch_k: int = 20,
        similarity_threshold: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        """
        Maximal Marginal Relevance (MMR) search to maximize relevance while minimizing redundancy.
        """
        # Fetch larger candidate pool
        candidates = self.similarity_search(query=query, top_k=fetch_k, similarity_threshold=similarity_threshold)
        if not candidates or len(candidates) <= top_k:
            return candidates

        # Simple greedy MMR selection
        selected: List[Dict[str, Any]] = [candidates[0]]
        remaining = candidates[1:]

        while len(selected) < top_k and remaining:
            best_idx = -1
            best_mmr_score = -float("inf")

            for idx, cand in enumerate(remaining):
                sim_to_query = cand["score"]
                # Approximate redundancy by source document and page overlap
                max_sim_to_selected = 0.0
                for sel in selected:
                    overlap = 0.0
                    if cand["source"] == sel["source"]:
                        overlap += 0.4
                        if cand["page"] == sel["page"]:
                            overlap += 0.4
                    max_sim_to_selected = max(max_sim_to_selected, overlap)

                mmr = lambda_mult * sim_to_query - (1 - lambda_mult) * max_sim_to_selected
                if mmr > best_mmr_score:
                    best_mmr_score = mmr
                    best_idx = idx

            if best_idx >= 0:
                selected.append(remaining.pop(best_idx))
            else:
                break

        return selected

vector_store = VectorStoreService()
