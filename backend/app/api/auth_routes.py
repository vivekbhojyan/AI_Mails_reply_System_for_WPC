import os
import logging
from typing import Optional
from datetime import datetime
from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import RedirectResponse
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from app.core.config import settings
from app.core.database import db
from app.schemas.auth import GoogleAuthUrlResponse, GoogleCallbackResponse, AuthStatusResponse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["Authentication"])

# Global in-memory storage for OAuth states & code verifiers
_oauth_states = {}

def get_oauth_flow():
    client_config = {
        "web": {
            "client_id": settings.GOOGLE_CLIENT_ID,
            "client_secret": settings.GOOGLE_CLIENT_SECRET,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [settings.GOOGLE_REDIRECT_URI]
        }
    }
    return Flow.from_client_config(
        client_config=client_config,
        scopes=settings.GOOGLE_SCOPES,
        redirect_uri=settings.GOOGLE_REDIRECT_URI
    )

@router.post("/google", response_model=GoogleAuthUrlResponse)
async def generate_google_auth_url():
    """Generates the Google OAuth 2.0 authorization URL."""
    if not settings.GOOGLE_CLIENT_ID or not settings.GOOGLE_CLIENT_SECRET:
        return GoogleAuthUrlResponse(
            auth_url=f"{settings.FRONTEND_URL}/settings?setup_guide=google"
        )
    try:
        flow = get_oauth_flow()
        # Explicitly disable PKCE code_verifier so standard web application OAuth flow is used
        flow.code_verifier = None
        authorization_url, state = flow.authorization_url(
            access_type="offline",
            include_granted_scopes="true",
            prompt="consent"
        )
        # In case library still generated one, save it keyed by state
        if getattr(flow, 'code_verifier', None):
            _oauth_states[state] = flow.code_verifier
            
        return GoogleAuthUrlResponse(auth_url=authorization_url)
    except Exception as e:
        logger.error(f"Failed to generate Google auth URL: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/google/callback")
async def google_callback(code: str = Query(...), state: Optional[str] = Query(None)):
    """Handles OAuth 2.0 redirect callback, exchanges code for tokens, saves credentials."""
    try:
        flow = get_oauth_flow()
        # Retrieve code_verifier if one was generated during URL creation
        verifier = _oauth_states.pop(state, None) if state else None
        if verifier:
            flow.code_verifier = verifier
        else:
            flow.code_verifier = None

        flow.fetch_token(code=code)
        creds = flow.credentials

        # Fetch user profile info
        oauth2_client = build("oauth2", "v2", credentials=creds, cache_discovery=False)
        user_info = oauth2_client.userinfo().get().execute()

        email_address = user_info.get("email")
        name = user_info.get("name")
        picture = user_info.get("picture")

        # Save securely in database
        accounts_coll = db.get_collection("connected_accounts")
        await accounts_coll.update_one(
            {"provider": "google"},
            {"$set": {
                "provider": "google",
                "email": email_address,
                "name": name,
                "picture": picture,
                "credentials": {
                    "token": creds.token,
                    "refresh_token": creds.refresh_token,
                    "token_uri": creds.token_uri,
                    "client_id": creds.client_id,
                    "client_secret": creds.client_secret,
                    "scopes": creds.scopes
                },
                "scopes": creds.scopes or settings.GOOGLE_SCOPES,
                "has_gmail_access": True,
                "has_drive_access": True,
                "updated_at": datetime.utcnow()
            }},
            upsert=True
        )

        logger.info(f"Connected Google account for {email_address}")
        # Redirect back to frontend dashboard
        return RedirectResponse(url=f"{settings.FRONTEND_URL}/dashboard?auth=success")
    except Exception as e:
        logger.error(f"Google OAuth callback error: {e}")
        return RedirectResponse(url=f"{settings.FRONTEND_URL}/login?error={str(e)}")

@router.get("/status", response_model=AuthStatusResponse)
async def get_auth_status():
    """Checks whether a Google account is currently authenticated."""
    accounts_coll = db.get_collection("connected_accounts")
    account = await accounts_coll.find_one({"provider": "google"})
    if not account:
        return AuthStatusResponse(is_authenticated=False)

    return AuthStatusResponse(
        is_authenticated=True,
        email=account.get("email"),
        name=account.get("name"),
        picture=account.get("picture"),
        connected_at=account.get("updated_at"),
        scopes=account.get("scopes", []),
        has_drive_access=account.get("has_drive_access", True),
        has_gmail_access=account.get("has_gmail_access", True)
    )

@router.post("/disconnect")
async def disconnect_google_account():
    """Disconnects Google account and clears stored tokens."""
    accounts_coll = db.get_collection("connected_accounts")
    await accounts_coll.delete_many({"provider": "google"})
    return {"success": True, "message": "Google account disconnected successfully."}
