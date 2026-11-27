from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any

class SettingsUpdateRequest(BaseModel):
    llm_provider: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    claude_model: Optional[str] = None
    gemini_api_key: Optional[str] = None
    gemini_model: Optional[str] = None
    gemini_embedding_model: Optional[str] = None
    openai_api_key: Optional[str] = None
    openai_model: Optional[str] = None
    openai_embedding_model: Optional[str] = None
    chunk_size: Optional[int] = None
    chunk_overlap: Optional[int] = None
    top_k: Optional[int] = None
    similarity_threshold: Optional[float] = None
    google_drive_folder_id: Optional[str] = None
    ai_tone: Optional[str] = "professional" # professional, friendly, concise
    n8n_webhook_url: Optional[str] = None

class SettingsResponse(BaseModel):
    llm_provider: str = "claude"
    claude_api_key_configured: bool = False
    claude_model: str = "claude-sonnet-4-5"
    gemini_api_key_configured: bool = False
    gemini_model: str = "gemini-3.5-flash-lite"
    gemini_embedding_model: str = "models/gemini-embedding-001"
    openai_api_key_configured: bool = False
    openai_model: str
    openai_embedding_model: str
    google_oauth_configured: bool
    google_connected: bool
    google_connected_email: Optional[str] = None
    google_drive_folder_id: Optional[str] = None
    chunk_size: int
    chunk_overlap: int
    top_k: int
    similarity_threshold: float
    vector_store_type: str = "ChromaDB"
    vector_count: int = 0
    n8n_webhook_url: Optional[str] = None
    ai_tone: str = "professional"

class DashboardStatsResponse(BaseModel):
    total_emails_received: int
    emails_processed: int
    emails_sent: int = 0
    drafts_generated: int
    emails_requiring_review: int
    failed_processing_jobs: int
    knowledge_base_document_count: int
    knowledge_base_chunk_count: int
