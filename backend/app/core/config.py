import os
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import Field

class Settings(BaseSettings):
    PROJECT_NAME: str = "TechNova AI Gmail Assistant"
    VERSION: str = "1.0.0"
    API_V1_PREFIX: str = "/api"
    
    # LLM Provider: "claude" | "gemini" | "openai"
    LLM_PROVIDER: str = Field(default="claude", env="LLM_PROVIDER")

    # Claude (Anthropic) — primary LLM
    ANTHROPIC_API_KEY: str = Field(default="", env="ANTHROPIC_API_KEY")
    CLAUDE_MODEL: str = Field(default="claude-sonnet-4-5", env="CLAUDE_MODEL")

    # Gemini Settings — used ONLY for embeddings
    GEMINI_API_KEY: str = Field(default="", env="GEMINI_API_KEY")
    GEMINI_MODEL: str = Field(default="gemini-3.5-flash-lite", env="GEMINI_MODEL")
    GEMINI_EMBEDDING_MODEL: str = Field(default="models/gemini-embedding-001", env="GEMINI_EMBEDDING_MODEL")

    # OpenAI Settings (Optional fallback)
    OPENAI_API_KEY: str = Field(default="", env="OPENAI_API_KEY")
    OPENAI_MODEL: str = Field(default="gpt-4o-mini", env="OPENAI_MODEL")
    OPENAI_EMBEDDING_MODEL: str = Field(default="text-embedding-3-small", env="OPENAI_EMBEDDING_MODEL")
    
    # Google OAuth Settings
    GOOGLE_CLIENT_ID: str = Field(default="", env="GOOGLE_CLIENT_ID")
    GOOGLE_CLIENT_SECRET: str = Field(default="", env="GOOGLE_CLIENT_SECRET")
    GOOGLE_REDIRECT_URI: str = Field(
        default="http://localhost:8000/api/auth/google/callback",
        env="GOOGLE_REDIRECT_URI"
    )
    GOOGLE_DRIVE_FOLDER_ID: Optional[str] = Field(default=None, env="GOOGLE_DRIVE_FOLDER_ID")
    
    # Scopes: Gmail read, drafts create/modify, Drive read-only, userinfo
    GOOGLE_SCOPES: List[str] = [
        "openid",
        "https://www.googleapis.com/auth/userinfo.email",
        "https://www.googleapis.com/auth/userinfo.profile",
        "https://www.googleapis.com/auth/gmail.readonly",
        "https://www.googleapis.com/auth/gmail.compose",
        "https://www.googleapis.com/auth/gmail.modify",
        "https://www.googleapis.com/auth/drive.readonly"
    ]
    
    # MongoDB Settings
    MONGODB_URI: str = Field(default="mongodb://localhost:27017", env="MONGODB_URI")
    MONGODB_DB_NAME: str = Field(default="gmail_ai_assistant", env="MONGODB_DB_NAME")
    
    # ChromaDB & Local PDF storage
    CHROMA_PERSIST_DIRECTORY: str = Field(
        default=os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data", "chroma"),
        env="CHROMA_PERSIST_DIRECTORY"
    )
    LOCAL_PDF_DIRECTORY: str = Field(
        default=os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data", "knowledge_base_demo"),
        env="LOCAL_PDF_DIRECTORY"
    )
    
    # RAG Settings
    CHUNK_SIZE: int = Field(default=800, env="CHUNK_SIZE")
    CHUNK_OVERLAP: int = Field(default=150, env="CHUNK_OVERLAP")
    TOP_K: int = Field(default=4, env="TOP_K")
    SIMILARITY_THRESHOLD: float = Field(default=0.65, env="SIMILARITY_THRESHOLD")
    
    # Security & CORS
    SECRET_KEY: str = Field(default="tech_nova_gmail_assistant_secure_secret_key_2026", env="SECRET_KEY")
    FRONTEND_URL: str = Field(default="http://localhost:5173", env="FRONTEND_URL")
    BACKEND_URL: str = Field(default="http://localhost:8000", env="BACKEND_URL")
    ALLOWED_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000"
    ]
    
    # Polling Settings
    GMAIL_AUTO_POLL: bool = Field(default=True, env="GMAIL_AUTO_POLL")
    GMAIL_POLL_INTERVAL_SECONDS: int = Field(default=60, env="GMAIL_POLL_INTERVAL_SECONDS")

    # n8n Settings
    N8N_WEBHOOK_URL: Optional[str] = Field(default=None, env="N8N_WEBHOOK_URL")

    class Config:
        env_file = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), ".env")
        extra = "allow"

settings = Settings()
