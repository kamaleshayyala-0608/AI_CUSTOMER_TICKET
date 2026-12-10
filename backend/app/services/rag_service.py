import json
import logging
import math
import re
from typing import List, Dict, Any, Optional, Tuple, Union, Set
from uuid import UUID

from pgvector.sqlalchemy import Vector
from sqlalchemy import select, text

from app.services.embedding_service import EmbeddingService
from app.repositories.knowledge import KnowledgeDocumentRepository, KnowledgeChunkRepository
from app.models import KnowledgeDocument, KnowledgeChunk
from app.core.database import SessionLocal
from app.core.config import settings

logger = logging.getLogger("css.rag")

# Configurable retrieval threshold (cosine similarity: 1 - cosine_distance).
# Default 0.30 keeps results reasonably relevant without excluding valid docs.
RAG_SIMILARITY_THRESHOLD: float = float(getattr(settings, "RAG_SIMILARITY_THRESHOLD", 0.30) or 0.30)

# Top-K retrieval configuration.
RAG_TOP_K: int = int(getattr(settings, "RAG_TOP_K", 5) or 5)

# Keyword boost: documents matching query keywords get their similarity boosted by this amount.
KEYWORD_BOOST: float = 0.10

# Minimum keyword match ratio to consider a document relevant via keyword search.
KEYWORD_MIN_MATCH_RATIO: float = 0.25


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
                logger.debug("pgvector extension not installed; using Python fallback search")
                return False
            col_type = self.db.execute(text(
                "SELECT data_type FROM information_schema.columns "
                "WHERE table_name = 'knowledge_chunks' AND column_name = 'embedding'"
            )).scalar()
            # pgvector columns report data_type as 'USER-DEFINED'
            return col_type == "USER-DEFINED"
        except Exception as e:
            logger.warning(f"pgvector availability check failed: {e}")
            return False

    def semantic_search(
        self,
        query: str,
        limit: int = RAG_TOP_K,
        threshold: float = RAG_SIMILARITY_THRESHOLD,
        product_id: Optional[str] = None,
        product_name: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Retrieve relevant chunks from APPROVED knowledge documents only.

        Uses hybrid retrieval: semantic similarity + keyword matching.
        Results are combined, deduplicated, and ranked.

        When product_id or product_name is supplied, results are scoped to
        documents matching that product to improve retrieval accuracy.

        Diagnostic logs record the question, embedding dimension, result count,
        retrieved document ids, similarities, and approval status.
        """
        logger.info(
            f"RAG hybrid_search: query='{query}' limit={limit} threshold={threshold} "
            f"product_id={product_id} product_name={product_name}"
        )

        query_embedding = self.embedding.embed(query)
        embedding_dim = len(query_embedding) if query_embedding else 0
        logger.info(f"RAG embedding: dimension={embedding_dim}")

        if not query_embedding:
            logger.warning("RAG: empty query embedding; returning no results")
            return []

        # Extract keywords from the query for keyword-based matching
        keywords = self._extract_keywords(query)
        logger.debug(f"RAG extracted keywords: {keywords}")

        # Get semantic results
        if self._pgvector_available():
            try:
                semantic_results = self._pgvector_search(
                    query_embedding, limit * 2, threshold,
                    product_id=product_id, product_name=product_name,
                )
                logger.debug(f"RAG pgvector semantic results: {len(semantic_results)}")
            except Exception as e:
                logger.warning(f"pgvector search failed, falling back to Python scan: {e}")
                semantic_results = self._python_search(
                    query_embedding, limit * 2, threshold,
                    product_id=product_id, product_name=product_name,
                )
        else:
            semantic_results = self._python_search(
                query_embedding, limit * 2, threshold,
                product_id=product_id, product_name=product_name,
            )

        logger.debug(f"RAG semantic results before keyword boost: {len(semantic_results)}")

        # Get keyword-based results to supplement semantic search
        keyword_results = self._keyword_search(keywords, limit * 2,
                                               product_id=product_id, product_name=product_name)
        logger.debug(f"RAG keyword results: {len(keyword_results)}")

        # Combine and deduplicate
        combined = self._combine_results(semantic_results, keyword_results, keywords)

        # Sort by final score (similarity + keyword boost)
        combined.sort(key=lambda x: x["similarity"], reverse=True)

        # Apply threshold filtering
        filtered = []
        for r in combined:
            if r["similarity"] >= threshold:
                filtered.append(r)
            else:
                logger.debug(
                    f"RAG filtered out doc_id={r['document_id']} "
                    f"similarity={r['similarity']:.4f} < threshold={threshold}"
                )

        results = filtered[:limit]
        self._log_results(query, results)
        return results

    def _log_results(self, query: str, results: List[Dict[str, Any]]) -> None:
        """Log diagnostic info about retrieved results."""
        if not results:
            logger.info(f"RAG results: query='{query}' -> 0 matches (none above threshold)")
            return
        ids = [r.get("document_id") for r in results]
        titles = [r.get("document_title") for r in results]
        sims = [r.get("similarity") for r in results]
        logger.info(
            f"RAG results: query='{query}' -> {len(results)} matches | "
            f"doc_ids={ids} | titles={titles} | similarities={sims}"
        )

    @staticmethod
    def _extract_keywords(query: str) -> Set[str]:
        """Extract meaningful keywords from a customer query."""
        # Remove common stop words
        stop_words = {
            "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
            "have", "has", "had", "do", "does", "did", "will", "would", "could",
            "should", "may", "might", "can", "must", "shall", "to", "of", "in",
            "for", "on", "at", "by", "from", "up", "about", "into", "over",
            "after", "before", "between", "under", "again", "further", "then",
            "once", "here", "there", "when", "where", "why", "how", "all", "each",
            "few", "more", "most", "other", "some", "such", "no", "nor", "not",
            "only", "own", "same", "so", "than", "too", "very", "just", "don",
            "now", "my", "i", "me", "you", "your", "it", "its", "they", "them",
            "their", "we", "us", "our", "he", "him", "his", "she", "her", "hers",
            "this", "that", "these", "those", "am", "isn't", "aren't", "wasn't",
            "weren't", "haven't", "hasn't", "hadn't", "doesn't", "don't", "didn't",
            "won't", "wouldn't", "couldn't", "shouldn't", "can't", "cannot",
            "please", "help", "me", "with", "my", "issue", "problem", "trouble"
        }

        # Extract words (alphanumeric, 2+ chars)
        words = re.findall(r'\b[a-zA-Z0-9]{2,}\b', query.lower())
        keywords = {w for w in words if w not in stop_words}
        return keywords

    def _keyword_search(self, keywords: Set[str], limit: int,
                        product_id: Optional[str] = None,
                        product_name: Optional[str] = None) -> List[Dict[str, Any]]:
        """Search approved documents by keyword matching against title and content."""
        if not keywords:
            return []

        q = self.db.query(KnowledgeDocument).filter(KnowledgeDocument.status == "APPROVED")
        q = q.filter(KnowledgeDocument.internal == False)  # noqa: E712
        if product_id:
            q = q.filter(KnowledgeDocument.product_id == product_id)
        if product_name:
            q = q.filter(KnowledgeDocument.product_name.ilike(f"%{product_name}%"))
        approved_docs = q.all()
        if not approved_docs:
            return []

        results = []
        for doc in approved_docs:
            # Build searchable text from title, category, and content
            searchable_text = " ".join([
                doc.title or "",
                doc.category or "",
                doc.content or "",
            ]).lower()

            # Count keyword matches
            matches = sum(1 for kw in keywords if kw in searchable_text)
            if matches == 0:
                continue

            match_ratio = matches / len(keywords)
            if match_ratio < KEYWORD_MIN_MATCH_RATIO:
                continue

            # Use the full document content as one chunk
            results.append({
                "content": doc.content or "",
                "document_id": str(doc.id),
                "document_title": doc.title,
                "category": doc.category,
                "similarity": 0.0,  # Will be boosted in combine step
                "chunk_index": 0,
                "metadata": {"document_title": doc.title, "category": doc.category},
                "_keyword_match_ratio": match_ratio,
                "_keyword_matches": matches,
            })

        # Sort by keyword match ratio
        results.sort(key=lambda x: x.get("_keyword_match_ratio", 0), reverse=True)
        return results[:limit]

    def _combine_results(
        self,
        semantic_results: List[Dict[str, Any]],
        keyword_results: List[Dict[str, Any]],
        keywords: Set[str],
    ) -> List[Dict[str, Any]]:
        """Combine semantic and keyword results, deduplicating by document_id."""
        combined: Dict[str, Dict[str, Any]] = {}

        # Add semantic results first (they have real similarity scores)
        for r in semantic_results:
            doc_id = r["document_id"]
            combined[doc_id] = dict(r)
            combined[doc_id]["_source"] = "semantic"

        # Merge keyword results
        for r in keyword_results:
            doc_id = r["document_id"]
            if doc_id in combined:
                # Boost semantic result with keyword match
                existing = combined[doc_id]
                keyword_ratio = r.get("_keyword_match_ratio", 0)
                boost = min(KEYWORD_BOOST * keyword_ratio, KEYWORD_BOOST)
                existing["similarity"] = min(1.0, existing["similarity"] + boost)
                existing["_source"] = "semantic+keyword"
                existing["_keyword_match_ratio"] = keyword_ratio
            else:
                # Keyword-only result: assign a base similarity based on match ratio
                keyword_ratio = r.get("_keyword_match_ratio", 0)
                base_sim = 0.30 + (keyword_ratio * 0.30)  # 0.30 to 0.60 range
                r["similarity"] = round(min(1.0, base_sim), 4)
                r["_source"] = "keyword"
                combined[doc_id] = r

        # Clean up internal fields
        for doc_id, r in combined.items():
            r.pop("_source", None)
            r.pop("_keyword_match_ratio", None)
            r.pop("_keyword_matches", None)
            r["similarity"] = round(r.get("similarity", 0.0), 4)

        return list(combined.values())

    def _pgvector_search(self, query_embedding, limit: int, threshold: float,
                         product_id: Optional[str] = None,
                         product_name: Optional[str] = None) -> List[Dict[str, Any]]:
        q = (
            self.db.query(
                KnowledgeChunk,
                KnowledgeChunk.embedding.op("<=>")(query_embedding).label("distance"),
            )
            .join(KnowledgeDocument, KnowledgeChunk.document_id == KnowledgeDocument.id)
            .filter(KnowledgeDocument.status == "APPROVED")
            .filter(KnowledgeDocument.internal == False)  # noqa: E712
            .filter(KnowledgeChunk.embedding.is_not(None))
        )
        if product_id:
            q = q.filter(KnowledgeDocument.product_id == product_id)
        if product_name:
            q = q.filter(KnowledgeDocument.product_name.ilike(f"%{product_name}%"))
        rows = q.order_by("distance").limit(limit).all()

        results = []
        filtered_out = 0
        for chunk, distance in rows:
            similarity = 1.0 - float(distance)
            if similarity < threshold:
                filtered_out += 1
                logger.debug(
                    f"RAG filtered out chunk doc_id={chunk.document_id} chunk_index={chunk.chunk_index} "
                    f"similarity={similarity:.4f} < threshold={threshold}"
                )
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
        if filtered_out:
            logger.info(f"RAG pgvector: filtered out {filtered_out} chunks below threshold={threshold}")
        return results

    def _python_search(self, query_embedding, limit: int, threshold: float,
                       product_id: Optional[str] = None,
                       product_name: Optional[str] = None) -> List[Dict[str, Any]]:
        q = self.db.query(KnowledgeDocument).filter(KnowledgeDocument.status == "APPROVED")
        q = q.filter(KnowledgeDocument.internal == False)  # noqa: E712
        if product_id:
            q = q.filter(KnowledgeDocument.product_id == product_id)
        if product_name:
            q = q.filter(KnowledgeDocument.product_name.ilike(f"%{product_name}%"))
        approved_docs = q.all()
        if not approved_docs:
            logger.debug("RAG python_search: no approved documents")
            return []
        approved_ids = [d.id for d in approved_docs]
        chunks = self.db.query(KnowledgeChunk).filter(
            KnowledgeChunk.document_id.in_(approved_ids),
            KnowledgeChunk.embedding.is_not(None),
        ).all()
        results = []
        filtered_out = 0
        for chunk in chunks:
            sim = self._cosine_similarity(query_embedding, self._parse_embedding(chunk.embedding))
            if sim < threshold:
                filtered_out += 1
                logger.debug(
                    f"RAG filtered out chunk doc_id={chunk.document_id} chunk_index={chunk.chunk_index} "
                    f"similarity={sim:.4f} < threshold={threshold}"
                )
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
        if filtered_out:
            logger.info(f"RAG python: filtered out {filtered_out} chunks below threshold={threshold}")
        return results[:limit]

    @staticmethod
    def _parse_embedding(raw) -> Optional[List[float]]:
        """Parse an embedding that may be a list, a numpy array, a JSON string,
        or a Postgres array literal like {1,2,3}."""
        if raw is None:
            return None
        # numpy array / array-like
        if hasattr(raw, "tolist"):
            try:
                return [float(x) for x in raw.tolist()]
            except (TypeError, ValueError):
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
                try:
                    return [float(x) for x in json.loads(s)]
                except (ValueError, TypeError):
                    return None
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
                metadata_={
                    "document_title": document.title,
                    "category": document.category,
                    "product_name": document.product_name,
                    "product_id": document.product_id,
                },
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

    def list_products(self) -> List[Dict[str, Optional[str]]]:
        """Distinct product_name/product_id pairs indexed in approved documents."""
        rows = (
            self.db.query(
                KnowledgeDocument.product_name, KnowledgeDocument.product_id,
            )
            .filter(KnowledgeDocument.status == "APPROVED")
            .filter(KnowledgeDocument.internal == False)  # noqa: E712
            .filter(KnowledgeDocument.product_id.is_not(None))
            .distinct()
            .all()
        )
        return [{"product_name": r[0], "product_id": r[1]} for r in rows]
