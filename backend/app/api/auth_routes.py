import os
import hmac
import time
import base64
import hashlib
import secrets
import logging
from email.mime.text import MIMEText
from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from app.core.config import settings
from app.core.database import db
from app.core.security import create_access_token, require_auth, hash_password, verify_password
from app.schemas.auth import GoogleAuthUrlResponse, GoogleCallbackResponse, AuthStatusResponse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["Authentication"])


class LoginRequest(BaseModel):
    password: str


class ResetPasswordRequest(BaseModel):
    otp: str
    new_password: str


def _mask_email(email_addr: str) -> str:
    if "@" not in email_addr:
        return "***"
    local, domain = email_addr.split("@", 1)
    prefix = local[:2] if len(local) > 2 else local[:1]
    return f"{prefix}***@{domain}"


@router.post("/login")
async def login_with_password(payload: LoginRequest):
    """Verifies the application password on the backend and returns a signed session token."""
    app_settings_coll = db.get_collection("application_settings")
    saved = await app_settings_coll.find_one({"key": "active_settings"})
    stored_hash = saved.get("app_password_hash") if saved else None

    if stored_hash:
        if not verify_password(payload.password, stored_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid password. Please try again.",
            )
    else:
        expected = (settings.APP_PASSWORD or "").strip()
        if not expected:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="APP_PASSWORD is not configured on the server.",
            )
        if not hmac.compare_digest(payload.password, expected):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid password. Please try again.",
            )

    token = create_access_token()
    return {"access_token": token, "token_type": "bearer"}


@router.post("/forgot-password")
async def forgot_password():
    """Sends a 6-digit password reset code to the connected company Gmail account."""
    from app.services.gmail_service import gmail_service

    accounts_coll = db.get_collection("connected_accounts")
    account = await accounts_coll.find_one({"provider": "google"})
    gmail_client = await gmail_service.get_client()

    if not account or not account.get("email") or not gmail_client:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No Google account is connected to send the reset code. Please update APP_PASSWORD in your server environment.",
        )

    target_email = account["email"]
    otp = f"{secrets.randbelow(900000) + 100000}"
    otp_hash = hashlib.sha256(otp.encode("utf-8")).hexdigest()

    app_settings_coll = db.get_collection("application_settings")
    await app_settings_coll.update_one(
        {"key": "password_reset_otp"},
        {
            "$set": {
                "key": "password_reset_otp",
                "otp_hash": otp_hash,
                "expires_at": int(time.time()) + 600,
                "attempts": 0,
            }
        },
        upsert=True,
    )

    body_text = (
        "Hello,\n\n"
        f"Your White Polar Consultancy (WPC) AI Email Assistant password reset code is: {otp}\n\n"
        "This code expires in 10 minutes. If you did not request this, you can safely ignore this email.\n\n"
        "— WPC AI Email Assistant"
    )
    mime_msg = MIMEText(body_text, "plain", "utf-8")
    mime_msg["To"] = target_email
    mime_msg["From"] = target_email
    mime_msg["Subject"] = "WPC AI Assistant — Password Reset Code"
    raw_b64 = base64.urlsafe_b64encode(mime_msg.as_bytes()).decode("utf-8")

    try:
        gmail_client.users().messages().send(userId="me", body={"raw": raw_b64}).execute()
    except Exception as e:
        logger.error(f"Failed to send password reset OTP via Gmail: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send reset code via Gmail. Please check Gmail permissions or update APP_PASSWORD on Render.",
        )

    return {
        "success": True,
        "message": f"A 6-digit reset code has been sent to {_mask_email(target_email)}.",
    }


@router.post("/reset-password")
async def reset_password_with_otp(payload: ResetPasswordRequest):
    """Verifies the 6-digit Gmail OTP and updates the login password."""
    if len(payload.new_password.strip()) < 6:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be at least 6 characters.",
        )

    app_settings_coll = db.get_collection("application_settings")
    otp_record = await app_settings_coll.find_one({"key": "password_reset_otp"})
    if not otp_record:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No active reset code found. Please request a new code.",
        )

    if otp_record.get("expires_at", 0) < int(time.time()):
        await app_settings_coll.delete_one({"key": "password_reset_otp"})
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Reset code has expired. Please request a new code.",
        )

    attempts = int(otp_record.get("attempts", 0))
    if attempts >= 5:
        await app_settings_coll.delete_one({"key": "password_reset_otp"})
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many failed attempts. Please request a new reset code.",
        )

    submitted_hash = hashlib.sha256(payload.otp.strip().encode("utf-8")).hexdigest()
    if not hmac.compare_digest(submitted_hash, otp_record.get("otp_hash", "")):
        await app_settings_coll.update_one(
            {"key": "password_reset_otp"},
            {"$set": {"attempts": attempts + 1}},
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid reset code. Please check your email and try again.",
        )

    new_hash = hash_password(payload.new_password.strip())
    await app_settings_coll.update_one(
        {"key": "active_settings"},
        {"$set": {"key": "active_settings", "app_password_hash": new_hash}},
        upsert=True,
    )
    await app_settings_coll.delete_one({"key": "password_reset_otp"})

    return {
        "success": True,
        "message": "Password updated successfully. Please sign in with your new password.",
    }


@router.get("/verify")
async def verify_session(_: str = Depends(require_auth)):
    """Verifies that the current Bearer token is valid."""
    return {"authenticated": True}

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
async def generate_google_auth_url(_: str = Depends(require_auth)):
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
async def get_auth_status(_: str = Depends(require_auth)):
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
async def disconnect_google_account(_: str = Depends(require_auth)):
    """Disconnects Google account and clears stored tokens."""
    accounts_coll = db.get_collection("connected_accounts")
    await accounts_coll.delete_many({"provider": "google"})
    return {"success": True, "message": "Google account disconnected successfully."}
