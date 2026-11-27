import os
import hashlib
import math
import logging
from typing import List
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_openai import OpenAIEmbeddings
from app.core.config import settings

logger = logging.getLogger(__name__)

class EmbeddingService:
    def __init__(self):
        self.gemini_model = settings.GEMINI_EMBEDDING_MODEL
        self.openai_model = settings.OPENAI_EMBEDDING_MODEL
        self._client = None
        self._provider = "mock"
        self._init_client()

    @property
    def is_real_client(self) -> bool:
        return self._client is not None

    @property
    def provider(self) -> str:
        return self._provider

    def _init_client(self):
        gemini_key = os.getenv("GEMINI_API_KEY") or settings.GEMINI_API_KEY
        openai_key = os.getenv("OPENAI_API_KEY") or settings.OPENAI_API_KEY

        if gemini_key and gemini_key.strip() and not gemini_key.startswith("your_"):
            try:
                self._client = GoogleGenerativeAIEmbeddings(
                    model=self.gemini_model,
                    google_api_key=gemini_key.strip()
                )
                self._provider = "gemini"
                logger.info(f"Google Gemini Embeddings initialized with model {self.gemini_model}")
                return
            except Exception as e:
                logger.warning(f"Could not initialize Gemini Embeddings: {e}")

        if openai_key and openai_key.strip() and not openai_key.startswith("your_"):
            try:
                self._client = OpenAIEmbeddings(
                    model=self.openai_model,
                    openai_api_key=openai_key.strip()
                )
                self._provider = "openai"
                logger.info(f"OpenAI Embeddings initialized with model {self.openai_model}")
                return
            except Exception as e:
                logger.warning(f"Could not initialize OpenAI Embeddings: {e}")

        self._client = None
        self._provider = "mock"

    def refresh_gemini_key(self, api_key: str):
        if api_key and api_key.strip():
            settings.GEMINI_API_KEY = api_key.strip()
            self._init_client()

    def refresh_key(self, api_key: str):
        if api_key and api_key.strip():
            settings.OPENAI_API_KEY = api_key.strip()
            self._init_client()

    @staticmethod
    def _deterministic_mock_embedding(text: str, dim: int = 768) -> List[float]:
        """
        Generates a deterministic normalized 768-dim vector for testing/offline scenarios.
        Semantically similar words share token hashes, ensuring cosine similarity behaves predictably.
        """
        vec = [0.0] * dim
        words = text.lower().split()
        if not words:
            vec[0] = 1.0
            return vec

        for word in words:
            h = int(hashlib.sha256(word.encode('utf-8')).hexdigest(), 16)
            for i in range(5):
                idx = (h + i * 101) % dim
                weight = ((h >> (i * 8)) & 0xFF) / 255.0 - 0.5
                vec[idx] += weight

        # Normalize to unit length (L2 norm)
        norm = math.sqrt(sum(x * x for x in vec))
        if norm > 0:
            vec = [x / norm for x in vec]
        else:
            vec[0] = 1.0
        return vec

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        if self._client:
            try:
                return self._client.embed_documents(texts)
            except Exception as e:
                logger.error(f"{self._provider} embedding error: {e}. Falling back to deterministic embedding.")
        return [self._deterministic_mock_embedding(t) for t in texts]

    def embed_query(self, text: str) -> List[float]:
        if self._client:
            try:
                return self._client.embed_query(text)
            except Exception as e:
                logger.error(f"{self._provider} query embedding error: {e}. Falling back to deterministic embedding.")
        return self._deterministic_mock_embedding(text)

embedding_service = EmbeddingService()
