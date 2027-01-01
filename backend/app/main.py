import os
import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import db
from app.core.security import require_auth
from app.services.rag_pipeline import rag_pipeline

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("gmail_ai_assistant")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup actions
    logger.info("Initializing application...")
    await db.connect()

    # Restore saved runtime settings (e.g. updated Google Drive folder ID)
    app_settings_coll = db.get_collection("application_settings")
    saved_settings = await app_settings_coll.find_one({"key": "active_settings"})
    if saved_settings and saved_settings.get("google_drive_folder_id"):
        settings.GOOGLE_DRIVE_FOLDER_ID = saved_settings["google_drive_folder_id"]
        logger.info(f"Loaded Google Drive folder ID from DB: {settings.GOOGLE_DRIVE_FOLDER_ID}")
    
    # Ensure data directories exist
    os.makedirs(settings.CHROMA_PERSIST_DIRECTORY, exist_ok=True)
    os.makedirs(settings.LOCAL_PDF_DIRECTORY, exist_ok=True)
    
    current_vectors = rag_pipeline.vector_store.count()
    logger.info(f"Knowledge Base ChromaDB initialized with {current_vectors} existing vectors.")

    # Start background auto-polling task (checks Gmail periodically)
    poll_task = None
    if settings.GMAIL_AUTO_POLL:
        async def poll_gmail_loop():
            from app.services.gmail_service import gmail_service
            logger.info(f"Started Gmail auto-poll background worker (every {settings.GMAIL_POLL_INTERVAL_SECONDS}s).")
            while True:
                try:
                    await asyncio.sleep(settings.GMAIL_POLL_INTERVAL_SECONDS)
                    # Check credentials before attempting fetch
                    creds = await gmail_service.get_credentials()
                    if creds:
                        logger.info("[Auto-Poll] Checking Gmail inbox for unread customer emails...")
                        count = await gmail_service.sync_and_process_unread()
                        if count > 0:
                            logger.info(f"[Auto-Poll] Processed {count} new email(s) into drafts.")
                    else:
                        logger.debug("[Auto-Poll] Skipping sync: Google account not yet connected.")
                except asyncio.CancelledError:
                    logger.info("Gmail auto-poll worker cancelled.")
                    break
                except Exception as e:
                    logger.error(f"[Auto-Poll Error]: {e}")

        poll_task = asyncio.create_task(poll_gmail_loop())

    yield

    # Shutdown actions
    if poll_task:
        logger.info("Stopping Gmail auto-poll background worker...")
        poll_task.cancel()
        try:
            await poll_task
        except asyncio.CancelledError:
            pass

    logger.info("Shutting down application...")
    await db.close()

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Production-grade AI-powered Gmail Assistant with Google Drive PDF Knowledge Base (RAG)",
    lifespan=lifespan
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Allow local frontend and any development origin
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health Checks
@app.get("/health")
@app.get("/")
async def health_check():
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "database": "mongodb" if db.is_connected_to_mongo else "persistent_json_store",
        "vector_store": "ChromaDB",
        "vector_count": rag_pipeline.vector_store.count()
    }

# Include API Routers
from app.api.auth_routes import router as auth_router
from app.api.gmail_routes import router as gmail_router
from app.api.knowledge_base_routes import router as kb_router
from app.api.rag_routes import router as rag_router
from app.api.assistant_routes import router as assistant_router
from app.api.draft_routes import router as draft_router
from app.api.history_routes import router as history_router
from app.api.dashboard_routes import router as dashboard_router
from app.api.settings_routes import router as settings_router

app.include_router(auth_router, prefix=settings.API_V1_PREFIX)
app.include_router(gmail_router, prefix=settings.API_V1_PREFIX, dependencies=[Depends(require_auth)])
app.include_router(kb_router, prefix=settings.API_V1_PREFIX, dependencies=[Depends(require_auth)])
app.include_router(rag_router, prefix=settings.API_V1_PREFIX, dependencies=[Depends(require_auth)])
app.include_router(assistant_router, prefix=settings.API_V1_PREFIX, dependencies=[Depends(require_auth)])
app.include_router(draft_router, prefix=settings.API_V1_PREFIX, dependencies=[Depends(require_auth)])
app.include_router(history_router, prefix=settings.API_V1_PREFIX, dependencies=[Depends(require_auth)])
app.include_router(dashboard_router, prefix=settings.API_V1_PREFIX, dependencies=[Depends(require_auth)])
app.include_router(settings_router, prefix=settings.API_V1_PREFIX, dependencies=[Depends(require_auth)])

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
