from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from app.schemas.rag import SourceReference

class GenerateResponseRequest(BaseModel):
    email_subject: str
    email_body: str
    sender_name: Optional[str] = None
    sender_email: Optional[str] = None
    conversation_history: Optional[List[Dict[str, str]]] = None

class GeneratedResponseOutput(BaseModel):
    subject: str
    response: str
    sources: List[SourceReference] = Field(default_factory=list)
    confidence: str = "high" # high, medium, low
    requires_human_review: bool = False
    review_reason: Optional[str] = None
    unanswered_questions: List[str] = Field(default_factory=list)

class CreateDraftRequest(BaseModel):
    message_id: str
    thread_id: Optional[str] = None
    to: str
    subject: str
    response_body: str
    in_reply_to: Optional[str] = None
    references: Optional[str] = None

class DraftResponse(BaseModel):
    id: str
    draft_id: Optional[str] = None  # Gmail draft ID
    message_id: str
    thread_id: Optional[str] = None
    recipient: str
    subject: str
    response_body: str
    sources: List[SourceReference] = Field(default_factory=list)
    status: str  # draft_created, review_required, sent_manually
    created_at: datetime
    updated_at: datetime
