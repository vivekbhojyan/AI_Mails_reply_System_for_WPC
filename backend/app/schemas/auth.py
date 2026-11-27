from pydantic import BaseModel, EmailStr
from typing import Optional, List, Dict, Any
from datetime import datetime

class GoogleAuthUrlResponse(BaseModel):
    auth_url: str

class GoogleCallbackResponse(BaseModel):
    success: bool
    email: str
    name: Optional[str] = None
    picture: Optional[str] = None
    message: str

class AuthStatusResponse(BaseModel):
    is_authenticated: bool
    email: Optional[str] = None
    name: Optional[str] = None
    picture: Optional[str] = None
    connected_at: Optional[datetime] = None
    scopes: List[str] = []
    has_drive_access: bool = False
    has_gmail_access: bool = False
