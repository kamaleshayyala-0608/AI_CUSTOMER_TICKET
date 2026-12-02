import os
import hashlib
from typing import Optional, List, Dict, Any

try:
    from sentence_transformers import SentenceTransformer
    _SENTENCE_TRANSFORMERS = True
except Exception:  # pragma: no cover - fallback when model unavailable
    _SENTENCE_TRANSFORMERS = False

from app.core.config import settings


class EmbeddingService:
    def __init__(self):
        self.model = None
        self.dimension = 384
        if _SENTENCE_TRANSFORMERS:
            try:
                self.model = SentenceTransformer("all-MiniLM-L6-v2")
                self.dimension = self.model.get_sentence_embedding_dimension()
            except Exception:
                self.model = None

    def embed(self, text: str) -> List[float]:
        if self.model is not None:
            return self.model.encode(text).tolist()
        # Deterministic fallback embedding for development without model
        return self._fallback_embed(text)

    def _fallback_embed(self, text: str) -> List[float]:
        # Simple stable hash-based embedding (not for production semantic search)
        embeddings = []
        for i in range(self.dimension):
            h = hashlib.sha256(f"{text}:{i}".encode()).digest()
            val = int.from_bytes(h[:4], "little") / (2 ** 32)
            embeddings.append(val * 2 - 1)
        return embeddings

    def embed_many(self, texts: List[str]) -> List[List[float]]:
        return [self.embed(t) for t in texts]
