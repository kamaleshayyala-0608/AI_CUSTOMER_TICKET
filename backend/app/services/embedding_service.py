import os
import logging
from typing import List

from app.core.config import settings

logger = logging.getLogger("css.embedding")


class EmbeddingService:
    """Loads the sentence-transformers model once as a class-level singleton."""

    _model = None
    _dimension = 384

    def __init__(self):
        self.model = self._load_model()
        self.dimension = (
            self.model.get_sentence_embedding_dimension() if self.model else self._dimension
        )

    @classmethod
    def _load_model(cls):
        if cls._model is not None:
            return cls._model
        try:
            from sentence_transformers import SentenceTransformer

            model = SentenceTransformer("all-MiniLM-L6-v2")
            cls._model = model
            cls._dimension = model.get_sentence_embedding_dimension()
            logger.info("Loaded sentence-transformers model (singleton)")
        except Exception as e:
            logger.warning(f"sentence-transformers unavailable: {e}")
            cls._model = None
        return cls._model

    def embed(self, text: str) -> List[float]:
        if self.model is not None:
            return self.model.encode(text).tolist()
        if settings.APP_ENV == "development":
            logger.warning("Embedding model unavailable; using deterministic fallback")
            return self._fallback_embed(text)
        raise RuntimeError("Embedding model unavailable and APP_ENV is not development")

    def _fallback_embed(self, text: str) -> List[float]:
        import hashlib

        embeddings = []
        for i in range(self.dimension):
            h = hashlib.sha256(f"{text}:{i}".encode()).digest()
            val = int.from_bytes(h[:4], "little") / (2 ** 32)
            embeddings.append(val * 2 - 1)
        return embeddings

    def embed_many(self, texts: List[str]) -> List[List[float]]:
        return [self.embed(t) for t in texts]
