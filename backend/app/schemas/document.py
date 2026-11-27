from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

class DocumentItem(BaseModel):
    id: str
    file_id: str
    name: str
    mime_type: str
    size: Optional[int] = None
    total_pages: int = 0
    total_chunks: int = 0
    modified_time: Optional[datetime] = None
    sync_status: str  # synced, indexing, error, modified
    last_synced_at: Optional[datetime] = None
    checksum: Optional[str] = None
    error_message: Optional[str] = None

class DriveFolderItem(BaseModel):
    id: str
    name: str

class SyncStatusResponse(BaseModel):
    connected_folder_id: Optional[str] = None
    connected_folder_name: Optional[str] = None
    total_files: int
    synced_files: int
    pending_files: int
    failed_files: int
    last_sync_timestamp: Optional[datetime] = None
    is_syncing: bool = False
    documents: List[DocumentItem] = Field(default_factory=list)

class SelectFolderRequest(BaseModel):
    folder_id: str
    folder_name: Optional[str] = None
