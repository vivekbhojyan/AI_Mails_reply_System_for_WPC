from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime

class EmailEntity(BaseModel):
    product: Optional[str] = None
    order_id: Optional[str] = None
    purchase_age_days: Optional[int] = None
    customer_name: Optional[str] = None
    extra: Dict[str, Any] = Field(default_factory=dict)

class EmailAnalysisResult(BaseModel):
    intent: str
    primary_question: str
    additional_questions: List[str] = Field(default_factory=list)
    all_questions: List[str] = Field(default_factory=list)
    entities: EmailEntity = Field(default_factory=EmailEntity)
    requires_human_review: bool = False
    review_reason: Optional[str] = None
    detected_urgency: str = "normal"
    confidence: float = 1.0

class ProcessEmailRequest(BaseModel):
    message_id: str
    thread_id: Optional[str] = None
    sender: str
    sender_name: Optional[str] = None
    recipient: Optional[str] = None
    subject: str
    body: str
    received_at: Optional[datetime] = None
    labels: List[str] = Field(default_factory=list)
    auto_create_draft: bool = True

class ProcessedEmailResponse(BaseModel):
    id: str
    message_id: str
    thread_id: Optional[str] = None
    sender: str
    sender_name: Optional[str] = None
    subject: str
    body_snippet: str
    analysis: Optional[EmailAnalysisResult] = None
    generated_draft_id: Optional[str] = None
    status: str  # pending, processed, review_required, failed
    created_at: datetime
    updated_at: datetime
