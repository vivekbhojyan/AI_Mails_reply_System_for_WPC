import os
from fastapi import APIRouter
from app.core.config import settings
from app.core.database import db
from app.services.rag_pipeline import rag_pipeline
from app.schemas.settings import SettingsUpdateRequest, SettingsResponse

router = APIRouter(prefix="/settings", tags=["Settings"])

@router.get("", response_model=SettingsResponse)
async def get_settings():
    """Returns application configuration status without exposing secret keys."""
    accounts_coll = db.get_collection("connected_accounts")
    account = await accounts_coll.find_one({"provider": "google"})

    gemini_configured = bool(settings.GEMINI_API_KEY and not settings.GEMINI_API_KEY.startswith("your_"))
    claude_configured = bool(settings.ANTHROPIC_API_KEY and not settings.ANTHROPIC_API_KEY.startswith("your_"))
    openai_configured = bool(settings.OPENAI_API_KEY and not settings.OPENAI_API_KEY.startswith("your_"))
    google_configured = bool(settings.GOOGLE_CLIENT_ID and not settings.GOOGLE_CLIENT_ID.startswith("your_"))

    return SettingsResponse(
        llm_provider=settings.LLM_PROVIDER,
        claude_api_key_configured=claude_configured,
        claude_model=settings.CLAUDE_MODEL,
        gemini_api_key_configured=gemini_configured,
        gemini_model=settings.GEMINI_MODEL,
        gemini_embedding_model=settings.GEMINI_EMBEDDING_MODEL,
        openai_api_key_configured=openai_configured,
        openai_model=settings.OPENAI_MODEL,
        openai_embedding_model=settings.OPENAI_EMBEDDING_MODEL,
        google_oauth_configured=google_configured,
        google_connected=bool(account),
        google_connected_email=account.get("email") if account else None,
        google_drive_folder_id=settings.GOOGLE_DRIVE_FOLDER_ID,
        chunk_size=settings.CHUNK_SIZE,
        chunk_overlap=settings.CHUNK_OVERLAP,
        top_k=settings.TOP_K,
        similarity_threshold=settings.SIMILARITY_THRESHOLD,
        vector_store_type="ChromaDB",
        vector_count=rag_pipeline.vector_store.count(),
        n8n_webhook_url=settings.N8N_WEBHOOK_URL,
        ai_tone="professional"
    )

@router.put("", response_model=SettingsResponse)
async def update_settings(payload: SettingsUpdateRequest):
    """Updates runtime settings (API keys, models, chunk parameters, folder ID)."""
    from app.services.embedding_service import embedding_service
    from app.services.response_generator import response_generator
    from app.services.email_analyzer import email_analyzer

    if payload.llm_provider:
        settings.LLM_PROVIDER = payload.llm_provider

    if payload.anthropic_api_key:
        settings.ANTHROPIC_API_KEY = payload.anthropic_api_key.strip()
        response_generator._init_client()
        email_analyzer._init_client()

    if payload.claude_model:
        settings.CLAUDE_MODEL = payload.claude_model
        response_generator._init_client()
        email_analyzer._init_client()

    if payload.gemini_api_key:
        settings.GEMINI_API_KEY = payload.gemini_api_key.strip()
        embedding_service.refresh_gemini_key(settings.GEMINI_API_KEY)
        response_generator._init_client()
        email_analyzer._init_client()

    if payload.gemini_model:
        settings.GEMINI_MODEL = payload.gemini_model
        response_generator._init_client()
        email_analyzer._init_client()

    if payload.gemini_embedding_model:
        settings.GEMINI_EMBEDDING_MODEL = payload.gemini_embedding_model

    if payload.openai_api_key:
        settings.OPENAI_API_KEY = payload.openai_api_key.strip()
        embedding_service.refresh_key(settings.OPENAI_API_KEY)
        response_generator._init_client()
        email_analyzer._init_client()

    if payload.openai_model:
        settings.OPENAI_MODEL = payload.openai_model
    if payload.openai_embedding_model:
        settings.OPENAI_EMBEDDING_MODEL = payload.openai_embedding_model
    if payload.chunk_size:
        settings.CHUNK_SIZE = payload.chunk_size
    if payload.chunk_overlap:
        settings.CHUNK_OVERLAP = payload.chunk_overlap
    if payload.top_k:
        settings.TOP_K = payload.top_k
    if payload.similarity_threshold is not None:
        settings.SIMILARITY_THRESHOLD = payload.similarity_threshold
    if payload.google_drive_folder_id:
        settings.GOOGLE_DRIVE_FOLDER_ID = payload.google_drive_folder_id
    if payload.n8n_webhook_url:
        settings.N8N_WEBHOOK_URL = payload.n8n_webhook_url

    return await get_settings()
