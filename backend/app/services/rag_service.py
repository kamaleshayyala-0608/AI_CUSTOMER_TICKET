import json
import logging
import math
from typing import List, Dict, Any, Optional, Tuple
from uuid import UUID

from pgvector.sqlalchemy import Vector
from sqlalchemy import select, text

from app.services.embedding_service import EmbeddingService
from app.repositories.knowledge import KnowledgeDocumentRepository, KnowledgeChunkRepository
from app.models import KnowledgeDocument, KnowledgeChunk
from app.core.database import SessionLocal

logger = logging.getLogger("css.rag")


class RAGService:
    def __init__(self, db=None, embedding_service: Optional[EmbeddingService] = None):
        self.db = db or SessionLocal()
        self.embedding = embedding_service or EmbeddingService()
        self.doc_repo = KnowledgeDocumentRepository(self.db)
        self.chunk_repo = KnowledgeChunkRepository(self.db)

    def _pgvector_available(self) -> bool:
        """True only when the pgvector extension is installed AND the embedding column is a vector type."""
        if self.db.bind.dialect.name == "sqlite":
            return False
        try:
            has_ext = self.db.execute(
                text("SELECT 1 FROM pg_extension WHERE extname = 'vector'")
            ).scalar()
            if not has_ext:
                return False
            col_type = self.db.execute(text(
                "SELECT data_type FROM information_schema.columns "
                "WHERE table_name = 'knowledge_chunks' AND column_name = 'embedding'"
            )).scalar()
            return col_type == "USER-DEFINED"
        except Exception as e:
            logger.warning(f"pgvector availability check failed: {e}")
            return False

    def semantic_search(self, query: str, limit: int = 5, threshold: float = 0.3) -> List[Dict[str, Any]]:
        """Retrieve relevant chunks from APPROVED knowledge documents only.

        Uses pgvector cosine distance in SQL when available, otherwise falls back
        to an in-Python cosine similarity scan (used when pgvector is not installed).
        """
        query_embedding = self.embedding.embed(query)

        if self._pgvector_available():
            try:
                return self._pgvector_search(query_embedding, limit, threshold)
            except Exception as e:
                logger.warning(f"pgvector search failed, falling back to Python scan: {e}")

        return self._python_search(query_embedding, limit, threshold)

    def _pgvector_search(self, query_embedding, limit: int, threshold: float) -> List[Dict[str, Any]]:
        rows = (
            self.db.query(
                KnowledgeChunk,
                KnowledgeChunk.embedding.op("<=>")(query_embedding).label("distance"),
            )
            .join(KnowledgeDocument, KnowledgeChunk.document_id == KnowledgeDocument.id)
            .filter(KnowledgeDocument.status == "APPROVED")
            .filter(KnowledgeChunk.embedding.is_not(None))
            .order_by("distance")
            .limit(limit)
            .all()
        )

        results = []
        for chunk, distance in rows:
            similarity = 1.0 - float(distance)
            if similarity < threshold:
                continue
            doc = self.doc_repo.get_by_id(chunk.document_id)
            results.append({
                "content": chunk.content,
                "document_id": str(chunk.document_id),
                "document_title": doc.title if doc else "",
                "category": doc.category if doc else None,
                "similarity": round(similarity, 4),
                "chunk_index": chunk.chunk_index,
                "metadata": chunk.metadata_,
            })
        return results

    def _python_search(self, query_embedding, limit: int, threshold: float) -> List[Dict[str, Any]]:
        approved_docs = self.doc_repo.get_approved()
        if not approved_docs:
            return []
        approved_ids = [d.id for d in approved_docs]
        chunks = self.db.query(KnowledgeChunk).filter(
            KnowledgeChunk.document_id.in_(approved_ids),
            KnowledgeChunk.embedding.is_not(None),
        ).all()
        results = []
        for chunk in chunks:
            sim = self._cosine_similarity(query_embedding, self._parse_embedding(chunk.embedding))
            if sim < threshold:
                continue
            doc = self.doc_repo.get_by_id(chunk.document_id)
            results.append({
                "content": chunk.content,
                "document_id": str(chunk.document_id),
                "document_title": doc.title if doc else "",
                "category": doc.category if doc else None,
                "similarity": round(sim, 4),
                "chunk_index": chunk.chunk_index,
                "metadata": chunk.metadata_,
            })
        results.sort(key=lambda x: x["similarity"], reverse=True)
        return results[:limit]

    @staticmethod
    def _parse_embedding(raw) -> Optional[List[float]]:
        """Parse an embedding that may be a list, a JSON string, or a Postgres array literal like {1,2,3}."""
        if raw is None:
            return None
        if isinstance(raw, (list, tuple)):
            return [float(x) for x in raw]
        if isinstance(raw, str):
            s = raw.strip()
            if s.startswith("{") and s.endswith("}"):
                s = s[1:-1]
            if not s:
                return []
            try:
                return [float(x) for x in s.split(",") if x.strip()]
            except ValueError:
                return json.loads(s)
        return None

    def _cosine_similarity(self, a: List[float], b: List[float]) -> float:
        if not a or not b or len(a) != len(b):
            return 0.0
        dot = sum(x * y for x, y in zip(a, b))
        na = math.sqrt(sum(x * x for x in a))
        nb = math.sqrt(sum(y * y for y in b))
        if na == 0 or nb == 0:
            return 0.0
        return dot / (na * nb)

    def ingest_document(self, document: KnowledgeDocument, content: str, chunk_size: int = 500):
        """Chunk text, embed, and store chunks for a knowledge document."""
        self.chunk_repo.delete_by_document(document.id)
        chunks = self._chunk_text(content, chunk_size)
        for idx, chunk_text in enumerate(chunks):
            embedding = self.embedding.embed(chunk_text)
            chunk = KnowledgeChunk(
                document_id=document.id,
                chunk_index=idx,
                content=chunk_text,
                embedding=embedding,
                metadata_={"document_title": document.title, "category": document.category},
            )
            self.chunk_repo.create(chunk)
        return len(chunks)

    def _chunk_text(self, text: str, chunk_size: int = 500) -> List[str]:
        if not text:
            return []
        words = text.split()
        chunks = []
        current = []
        current_len = 0
        for w in words:
            current.append(w)
            current_len += len(w) + 1
            if current_len >= chunk_size:
                chunks.append(" ".join(current))
                current = []
                current_len = 0
        if current:
            chunks.append(" ".join(current))
        return chunks
