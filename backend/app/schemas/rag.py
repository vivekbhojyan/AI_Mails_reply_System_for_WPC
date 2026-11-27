from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

class SourceReference(BaseModel):
    document: str
    page: int
    score: Optional[float] = None
    chunk_text: Optional[str] = None

class DocumentChunk(BaseModel):
    chunk_id: str
    text: str
    source: str
    page: int
    drive_file_id: Optional[str] = None
    document_name: str
    metadata: Dict[str, Any] = Field(default_factory=dict)

class RAGQueryRequest(BaseModel):
    query: str
    top_k: Optional[int] = 4
    similarity_threshold: Optional[float] = None
    search_type: str = "similarity" # "similarity" or "mmr"

class RAGQueryResponse(BaseModel):
    query: str
    chunks: List[DocumentChunk]
    has_sufficient_context: bool
    relevance_score: float

class IngestLocalRequest(BaseModel):
    directory_path: Optional[str] = None
    force_reindex: bool = False

class IngestResponse(BaseModel):
    success: bool
    total_documents: int
    total_chunks: int
    documents_indexed: List[str]
    errors: List[str] = Field(default_factory=list)
