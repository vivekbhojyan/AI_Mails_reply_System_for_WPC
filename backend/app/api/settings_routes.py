import os
import re
from fastapi import APIRouter
from app.core.config import settings
from app.core.database import db
from app.services.rag_pipeline import rag_pipeline
from app.schemas.settings import SettingsUpdateRequest, SettingsResponse

router = APIRouter(prefix="/settings", tags=["Settings"])


def _extract_drive_folder_id(value: str) -> str:
    """Extracts a Google Drive folder ID from a full Drive URL or returns the raw ID."""
    cleaned = value.strip()
    match = re.search(r"/folders/([a-zA-Z0-9_-]+)", cleaned)
    if match:
        return match.group(1)
    id_param = re.search(r"[?&]id=([a-zA-Z0-9_-]+)", cleaned)
    if id_param:
        return id_param.group(1)
    return cleaned


@router.get("", response_model=SettingsResponse)
async def get_settings():
    """Returns application configuration status without exposing secret keys."""
    accounts_coll = db.get_collection("connected_accounts")
    account = await accounts_coll.find_one({"provider": "google"})

    app_settings_coll = db.get_collection("application_settings")
    saved_settings = await app_settings_coll.find_one({"key": "active_settings"})
    if saved_settings and saved_settings.get("google_drive_folder_id"):
        settings.GOOGLE_DRIVE_FOLDER_ID = saved_settings["google_drive_folder_id"]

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
    if payload.google_drive_folder_id is not None:
        folder_id = _extract_drive_folder_id(payload.google_drive_folder_id)
        settings.GOOGLE_DRIVE_FOLDER_ID = folder_id or None
        app_settings_coll = db.get_collection("application_settings")
        await app_settings_coll.update_one(
            {"key": "active_settings"},
            {"$set": {"google_drive_folder_id": folder_id}},
            upsert=True
        )

    return await get_settings()
