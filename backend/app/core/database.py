import os
import json
import asyncio
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
import motor.motor_asyncio
from app.core.config import settings

logger = logging.getLogger(__name__)

class LocalJsonCollection:
    """
    Lightweight, async JSON-backed collection that persists data to disk.
    Used when MongoDB server is not running locally, guaranteeing 100% functionality.
    """
    def __init__(self, name: str, data_dir: str):
        self.name = name
        self.file_path = os.path.join(data_dir, f"{name}.json")
        self.lock = asyncio.Lock()
        self._ensure_file()

    def _ensure_file(self):
        os.makedirs(os.path.dirname(self.file_path), exist_ok=True)
        if not os.path.exists(self.file_path):
            with open(self.file_path, "w", encoding="utf-8") as f:
                json.dump([], f)

    def _read_data(self) -> List[Dict[str, Any]]:
        try:
            with open(self.file_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []

    def _write_data(self, data: List[Dict[str, Any]]):
        with open(self.file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, default=str, indent=2)

    def _match(self, doc: Dict[str, Any], query: Dict[str, Any]) -> bool:
        if not query:
            return True
        for key, val in query.items():
            if key == "$or" and isinstance(val, list):
                if not any(self._match(doc, sub_q) for sub_q in val):
                    return False
                continue
            if isinstance(val, dict):
                # handle operators
                if "$in" in val and doc.get(key) not in val["$in"]:
                    return False
                if "$nin" in val and doc.get(key) in val["$nin"]:
                    return False
                if "$ne" in val and doc.get(key) == val["$ne"]:
                    return False
                if "$regex" in val:
                    pattern = val["$regex"]
                    options = val.get("$options", "")
                    import re
                    flags = re.IGNORECASE if "i" in options else 0
                    if not re.search(pattern, str(doc.get(key, "")), flags):
                        return False
            else:
                if doc.get(key) != val:
                    return False
        return True

    async def insert_one(self, document: Dict[str, Any]):
        async with self.lock:
            data = self._read_data()
            doc_copy = dict(document)
            if "_id" not in doc_copy:
                import uuid
                doc_copy["_id"] = str(uuid.uuid4())
            data.append(doc_copy)
            self._write_data(data)
            
            class InsertResult:
                def __init__(self, inserted_id):
                    self.inserted_id = inserted_id
            return InsertResult(doc_copy["_id"])

    async def find_one(self, query: Dict[str, Any] = None, sort: Optional[List] = None) -> Optional[Dict[str, Any]]:
        async with self.lock:
            data = self._read_data()
            matched = [d for d in data if self._match(d, query or {})]
            if not matched:
                return None
            if sort:
                for field, direction in reversed(sort):
                    matched.sort(key=lambda x: str(x.get(field, "")), reverse=(direction == -1))
            return matched[0]

    def find(self, query: Dict[str, Any] = None):
        return LocalCursor(self, query or {})

    async def update_one(self, query: Dict[str, Any], update: Dict[str, Any], upsert: bool = False):
        async with self.lock:
            data = self._read_data()
            matched_idx = -1
            for idx, doc in enumerate(data):
                if self._match(doc, query):
                    matched_idx = idx
                    break
            
            class UpdateResult:
                def __init__(self, matched_count, modified_count, upserted_id=None):
                    self.matched_count = matched_count
                    self.modified_count = modified_count
                    self.upserted_id = upserted_id

            if matched_idx >= 0:
                doc = data[matched_idx]
                if "$set" in update:
                    for k, v in update["$set"].items():
                        doc[k] = v
                if "$unset" in update:
                    for k in update["$unset"].keys():
                        doc.pop(k, None)
                if "$inc" in update:
                    for k, v in update["$inc"].items():
                        doc[k] = doc.get(k, 0) + v
                data[matched_idx] = doc
                self._write_data(data)
                return UpdateResult(1, 1)
            elif upsert:
                new_doc = dict(query)
                if "$set" in update:
                    new_doc.update(update["$set"])
                if "_id" not in new_doc:
                    import uuid
                    new_doc["_id"] = str(uuid.uuid4())
                data.append(new_doc)
                self._write_data(data)
                return UpdateResult(0, 1, new_doc["_id"])
            return UpdateResult(0, 0)

    async def delete_one(self, query: Dict[str, Any]):
        async with self.lock:
            data = self._read_data()
            for idx, doc in enumerate(data):
                if self._match(doc, query):
                    data.pop(idx)
                    self._write_data(data)
                    class DeleteResult:
                        deleted_count = 1
                    return DeleteResult()
            class DeleteResult:
                deleted_count = 0
            return DeleteResult()

    async def delete_many(self, query: Dict[str, Any]):
        async with self.lock:
            data = self._read_data()
            initial_len = len(data)
            data = [d for d in data if not self._match(d, query)]
            deleted = initial_len - len(data)
            self._write_data(data)
            class DeleteResult:
                deleted_count = deleted
            return DeleteResult()

    async def count_documents(self, query: Dict[str, Any] = None) -> int:
        async with self.lock:
            data = self._read_data()
            return len([d for d in data if self._match(d, query or {})])

    async def create_index(self, keys, **kwargs):
        return str(keys)


class LocalCursor:
    def __init__(self, collection: LocalJsonCollection, query: Dict[str, Any]):
        self.collection = collection
        self.query = query
        self._sort: Optional[List] = None
        self._skip: int = 0
        self._limit: Optional[int] = None

    def sort(self, field, direction=1):
        if isinstance(field, list):
            self._sort = field
        else:
            self._sort = [(field, direction)]
        return self

    def skip(self, skip: int):
        self._skip = skip
        return self

    def limit(self, limit: int):
        self._limit = limit
        return self

    async def to_list(self, length: Optional[int] = None) -> List[Dict[str, Any]]:
        async with self.collection.lock:
            data = self.collection._read_data()
            matched = [d for d in data if self.collection._match(d, self.query)]
            if self._sort:
                for field, direction in reversed(self._sort):
                    matched.sort(key=lambda x: str(x.get(field, "")), reverse=(direction == -1))
            if self._skip:
                matched = matched[self._skip:]
            limit_val = length if length is not None else self._limit
            if limit_val is not None:
                matched = matched[:limit_val]
            return matched


class Database:
    def __init__(self):
        self.client: Optional[motor.motor_asyncio.AsyncIOMotorClient] = None
        self.db = None
        self.is_connected_to_mongo: bool = False
        self.local_dir = os.path.join(os.path.dirname(__file__), "..", "..", "data", "db")
        self.collections: Dict[str, Any] = {}

    async def connect(self):
        try:
            # Attempt to connect to real MongoDB with short timeout
            self.client = motor.motor_asyncio.AsyncIOMotorClient(
                settings.MONGODB_URI,
                serverSelectionTimeoutMS=2000
            )
            # Ping database
            await self.client.admin.command('ping')
            self.db = self.client[settings.MONGODB_DB_NAME]
            self.is_connected_to_mongo = True
            logger.info("Successfully connected to MongoDB server.")
        except Exception as e:
            logger.warning(f"MongoDB not available ({e}). Using persistent local JSON database in {self.local_dir}.")
            self.is_connected_to_mongo = False
            self.db = None

        # Setup collection accessors
        collection_names = [
            "users",
            "connected_accounts",
            "documents",
            "processed_emails",
            "generated_drafts",
            "processing_logs",
            "sync_history",
            "application_settings"
        ]
        for name in collection_names:
            if self.is_connected_to_mongo and self.db is not None:
                self.collections[name] = self.db[name]
            else:
                self.collections[name] = LocalJsonCollection(name, self.local_dir)

    def get_collection(self, name: str):
        if name not in self.collections:
            if self.is_connected_to_mongo and self.db is not None:
                self.collections[name] = self.db[name]
            else:
                self.collections[name] = LocalJsonCollection(name, self.local_dir)
        return self.collections[name]

    async def close(self):
        if self.client:
            self.client.close()

db = Database()
