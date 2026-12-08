"""Targeted tests for RAG retrieval and embedding fixes.

Covers:
- _parse_embedding handling of numpy arrays (the root cause of zero results)
- Semantic search with real embeddings returns relevant documents
- Similarity threshold filtering works correctly
- OpenRouter provider configuration
"""
import math
import os
import sys
import asyncio
from unittest import mock
from unittest.mock import MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

import numpy as np
import pytest

from app.services.embedding_service import EmbeddingService
from app.services.rag_service import RAGService, RAG_TOP_K, RAG_SIMILARITY_THRESHOLD
from app.services.ai_service import OpenRouterProvider, GroqProvider, OllamaProvider, _build_provider, AIService
from app.models import KnowledgeDocument, KnowledgeChunk


def _cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


# ---------------------------------------------------------------------------
# _parse_embedding: numpy array handling (root cause fix)
# ---------------------------------------------------------------------------

def test_parse_embedding_handles_numpy_array():
    """numpy arrays must be parsed correctly — previously returned None, causing all similarities to be 0."""
    svc = RAGService.__new__(RAGService)
    arr = np.array([0.1, -0.2, 0.3, 0.0])
    result = svc._parse_embedding(arr)
    assert result == [0.1, -0.2, 0.3, 0.0]


def test_parse_embedding_handles_list():
    svc = RAGService.__new__(RAGService)
    result = svc._parse_embedding([0.1, -0.2, 0.3])
    assert result == [0.1, -0.2, 0.3]


def test_parse_embedding_handles_json_string():
    svc = RAGService.__new__(RAGService)
    result = svc._parse_embedding('[0.1, -0.2, 0.3]')
    assert result == [0.1, -0.2, 0.3]


def test_parse_embedding_handles_postgres_array_literal():
    svc = RAGService.__new__(RAGService)
    result = svc._parse_embedding("{0.1,-0.2,0.3}")
    assert result == [0.1, -0.2, 0.3]


def test_parse_embedding_handles_none():
    svc = RAGService.__new__(RAGService)
    assert svc._parse_embedding(None) is None


# ---------------------------------------------------------------------------
# Embedding service: real model produces semantic vectors
# ---------------------------------------------------------------------------

def test_embedding_model_produces_384_dim_vectors():
    svc = EmbeddingService()
    assert svc.dimension == 384
    v = svc.embed("how do I reset my password")
    assert len(v) == 384
    assert all(-1 <= x <= 1 for x in v)


def test_embedding_semantic_similarity():
    """Related phrases should have high cosine similarity; unrelated should be low."""
    svc = EmbeddingService()
    v_reset = svc.embed("how do I reset my password")
    v_reset2 = svc.embed("password reset")
    v_billing = svc.embed("billing inquiry")
    assert _cosine(v_reset, v_reset2) > 0.7, f"related phrases should be similar: {_cosine(v_reset, v_reset2):.4f}"
    assert _cosine(v_reset, v_billing) < 0.4, f"unrelated phrases should be dissimilar: {_cosine(v_reset, v_billing):.4f}"


# ---------------------------------------------------------------------------
# _python_search with mocked repositories (bypasses SQLite Vector ORM issue)
# ---------------------------------------------------------------------------

def test_python_search_returns_relevant_docs():
    """Semantic search should return the Password Reset doc for a password question."""
    from unittest.mock import MagicMock
    db = MagicMock()

    # Create minimal objects bypassing ORM table issues
    svc = RAGService(db=db)

    # Mock the repositories to return known data
    doc1 = KnowledgeDocument(id=__import__('uuid').uuid4(), title="Password Reset",
                             content="To reset your password, go to account settings and click 'Forgot password'.",
                             category="Account", status="APPROVED")
    doc2 = KnowledgeDocument(id=__import__('uuid').uuid4(), title="Billing Inquiry",
                             content="You can view your invoices in the Billing section.",
                             category="Billing", status="APPROVED")

    emb_svc = EmbeddingService()
    vec_reset = emb_svc.embed(doc1.content)
    vec_billing = emb_svc.embed(doc2.content)

    chunk1 = KnowledgeChunk(id=__import__('uuid').uuid4(), document_id=doc1.id,
                            chunk_index=0, content=doc1.content, embedding=vec_reset)
    chunk2 = KnowledgeChunk(id=__import__('uuid').uuid4(), document_id=doc2.id,
                            chunk_index=0, content=doc2.content, embedding=vec_billing)

    svc.doc_repo.get_approved = MagicMock(return_value=[doc1, doc2])
    svc.doc_repo.get_by_id = MagicMock(side_effect=lambda did: doc1 if did == doc1.id else doc2)
    svc.db.query = MagicMock()
    query_mock = svc.db.query.return_value
    query_mock.filter.return_value.all.return_value = [chunk1, chunk2]

    results = svc._python_search(emb_svc.embed("how do I reset my password"), limit=5, threshold=0.1)

    assert len(results) > 0
    titles = [r["document_title"] for r in results]
    assert "Password Reset" in titles
    assert results[0]["document_title"] == "Password Reset"
    assert results[0]["similarity"] > 0.5


def test_python_search_threshold_filters():
    """Threshold should filter out low-similarity results."""
    from unittest.mock import MagicMock
    db = MagicMock()

    svc = RAGService(db=db)
    emb_svc = EmbeddingService()

    doc1 = KnowledgeDocument(id=__import__('uuid').uuid4(), title="Password Reset",
                             content="To reset your password, go to account settings.",
                             category="Account", status="APPROVED")
    chunk1 = KnowledgeChunk(id=__import__('uuid').uuid4(), document_id=doc1.id,
                            chunk_index=0, content=doc1.content,
                            embedding=emb_svc.embed(doc1.content))

    svc.doc_repo.get_approved = MagicMock(return_value=[doc1])
    svc.doc_repo.get_by_id = MagicMock(return_value=doc1)
    svc.db.query = MagicMock()
    query_mock = svc.db.query.return_value
    query_mock.filter.return_value.all.return_value = [chunk1]

    # Low threshold should return the doc
    results_low = svc._python_search(emb_svc.embed("how do I reset my password"), limit=5, threshold=0.1)
    assert len(results_low) >= 1

    # Very high threshold should return nothing
    results_high = svc._python_search(emb_svc.embed("how do I reset my password"), limit=5, threshold=0.99)
    assert len(results_high) == 0


def test_python_search_empty_embedding_returns_none():
    """Empty query embedding should return no results."""
    from unittest.mock import MagicMock
    db = MagicMock()
    svc = RAGService(db=db)
    results = svc._python_search([], limit=5, threshold=0.1)
    assert results == []


# ---------------------------------------------------------------------------
# OpenRouter provider
# ---------------------------------------------------------------------------

def test_openrouter_provider_creation():
    with mock.patch('app.services.ai_service.settings.OPENROUTER_API_KEY', 'test-key'), \
         mock.patch('app.services.ai_service.settings.OPENROUTER_MODEL', 'test-model'), \
         mock.patch('app.services.ai_service.settings.OPENROUTER_API_BASE_URL', 'https://openrouter.ai/api/v1'):
        provider = OpenRouterProvider()
        assert provider.api_key == 'test-key'
        assert provider.model == 'test-model'
        assert provider.base_url == 'https://openrouter.ai/api/v1'


def test_build_provider_openrouter():
    with mock.patch('app.services.ai_service.settings.LLM_PROVIDER', 'openrouter'), \
         mock.patch('app.services.ai_service.settings.OPENROUTER_API_KEY', 'test-key'):
        p = _build_provider()
        assert isinstance(p, OpenRouterProvider)


def test_build_provider_groq():
    with mock.patch('app.services.ai_service.settings.LLM_PROVIDER', 'groq'), \
         mock.patch('app.services.ai_service.settings.GROQ_API_KEY', 'test-key'):
        p = _build_provider()
        assert isinstance(p, GroqProvider)


def test_build_provider_ollama():
    with mock.patch('app.services.ai_service.settings.LLM_PROVIDER', 'ollama'):
        p = _build_provider()
        assert isinstance(p, OllamaProvider)


# ---------------------------------------------------------------------------
# RAG constants
# ---------------------------------------------------------------------------

def test_rag_constants():
    assert RAG_TOP_K == 5
    assert 0.0 <= RAG_SIMILARITY_THRESHOLD <= 1.0


# ---------------------------------------------------------------------------
# AIService chat uses RAG constants consistently
# ---------------------------------------------------------------------------

def test_ai_service_uses_rag_threshold():
    """AIService RELEVANCE_THRESHOLD should be configured from settings (same as RAGService)."""
    from app.services import ai_service as mod
    assert mod.RELEVANCE_THRESHOLD == RAG_SIMILARITY_THRESHOLD


# ---------------------------------------------------------------------------
# Test 1-9: Customer support conversation flows
# ---------------------------------------------------------------------------

def _make_ai_service_with_mock_llm():
    from unittest.mock import MagicMock, AsyncMock
    from app.services.ai_service import AIService
    db = MagicMock()
    svc = AIService(db=db)
    svc.llm = MagicMock()
    svc.llm.generate = AsyncMock(return_value="Mocked LLM response")
    return svc, db


# TEST 1: "I cannot log in" -> AI provides login troubleshooting steps
def test_conversation_cannot_login():
    svc, db = _make_ai_service_with_mock_llm()
    # Mock RAG to return login document
    svc.rag.semantic_search = MagicMock(return_value=[
        {
            "content": "Issue: Unable to log in to your account. Step 1: Verify email. Step 2: Check password. Step 3: Use Forgot Password.",
            "document_id": "doc-1",
            "document_title": "Unable to log in to account",
            "category": "Access/Login",
            "similarity": 0.85,
        }
    ])
    result = asyncio.run(svc.chat("customer-1", "I cannot log in", None))
    assert result["has_relevant_knowledge"] is True
    assert result["escalation_suggested"] is False
    assert result["max_similarity"] == 0.85


# TEST 2: "I forgot my password" -> AI explains password reset process
def test_conversation_forgot_password():
    svc, db = _make_ai_service_with_mock_llm()
    svc.rag.semantic_search = MagicMock(return_value=[
        {
            "content": "Issue: Forgot your account password. Step 1: Click Forgot Password. Step 2: Enter email. Step 3: Check inbox for reset link.",
            "document_id": "doc-2",
            "document_title": "Forgot password",
            "category": "Account",
            "similarity": 0.90,
        }
    ])
    result = asyncio.run(svc.chat("customer-1", "I forgot my password", None))
    assert result["has_relevant_knowledge"] is True
    assert result["escalation_suggested"] is False


# TEST 3: "I am not receiving OTP" -> AI provides OTP troubleshooting steps
def test_conversation_otp_not_received():
    svc, db = _make_ai_service_with_mock_llm()
    svc.rag.semantic_search = MagicMock(return_value=[
        {
            "content": "Issue: OTP not received. Step 1: Click Resend OTP. Step 2: Check spam folder. Step 3: Verify phone number.",
            "document_id": "doc-3",
            "document_title": "OTP not received",
            "category": "Access/Login",
            "similarity": 0.88,
        }
    ])
    result = asyncio.run(svc.chat("customer-1", "I am not receiving OTP", None))
    assert result["has_relevant_knowledge"] is True
    assert result["escalation_suggested"] is False


# TEST 4: "My account is locked" -> AI explains safe account recovery options
def test_conversation_account_locked():
    svc, db = _make_ai_service_with_mock_llm()
    svc.rag.semantic_search = MagicMock(return_value=[
        {
            "content": "Issue: Account temporarily locked. Step 1: Wait 15-30 minutes. Step 2: Use Forgot Password. Step 3: Contact support if still locked.",
            "document_id": "doc-4",
            "document_title": "Account temporarily locked",
            "category": "Account",
            "similarity": 0.87,
        }
    ])
    result = asyncio.run(svc.chat("customer-1", "My account is locked", None))
    assert result["has_relevant_knowledge"] is True
    assert result["escalation_suggested"] is False


# TEST 5: "The application is not loading" -> AI provides browser and connectivity troubleshooting
def test_conversation_app_not_loading():
    svc, db = _make_ai_service_with_mock_llm()
    svc.rag.semantic_search = MagicMock(return_value=[
        {
            "content": "Issue: Application not loading. Step 1: Check internet connection. Step 2: Refresh page. Step 3: Clear browser cache.",
            "document_id": "doc-5",
            "document_title": "Application not loading",
            "category": "Technical Issue",
            "similarity": 0.86,
        }
    ])
    result = asyncio.run(svc.chat("customer-1", "The application is not loading", None))
    assert result["has_relevant_knowledge"] is True
    assert result["escalation_suggested"] is False


# TEST 6: "I tried everything but it is still not working" -> AI offers ticket creation
def test_conversation_tried_everything():
    svc, db = _make_ai_service_with_mock_llm()
    svc.rag.semantic_search = MagicMock(return_value=[])
    result = asyncio.run(svc.chat("customer-1", "I tried everything but it is still not working", None))
    assert result["has_relevant_knowledge"] is False
    assert result["escalation_suggested"] is True
    assert result["escalation_reason"] == "no_relevant_knowledge_unresolved"


# TEST 7: "Connect me to a human agent" -> AI respects the request and offers ticket creation
def test_conversation_connect_human_agent():
    svc, db = _make_ai_service_with_mock_llm()
    svc.rag.semantic_search = MagicMock(return_value=[
        {
            "content": "Some knowledge content",
            "document_id": "doc-x",
            "document_title": "Some doc",
            "category": "General Query",
            "similarity": 0.5,
        }
    ])
    result = asyncio.run(svc.chat("customer-1", "Connect me to a human agent", None))
    # Customer explicitly requested escalation -> should suggest escalation
    assert result["escalation_suggested"] is True
    assert result["escalation_reason"] == "customer_requested_human_support"


# TEST 8: "It worked, thank you" -> AI acknowledges resolution and does not create a ticket
def test_conversation_it_worked():
    svc, db = _make_ai_service_with_mock_llm()
    svc.rag.semantic_search = MagicMock(return_value=[
        {
            "content": "Troubleshooting steps for login issue",
            "document_id": "doc-6",
            "document_title": "Unable to log in to account",
            "category": "Access/Login",
            "similarity": 0.85,
        }
    ])
    result = asyncio.run(svc.chat("customer-1", "It worked, thank you", None))
    assert result["escalation_suggested"] is False


# TEST 9: "What is my account's current payment status?" -> AI must not invent account-specific info
def test_conversation_payment_status_no_invention():
    svc, db = _make_ai_service_with_mock_llm()
    svc.rag.semantic_search = MagicMock(return_value=[])
    result = asyncio.run(svc.chat("customer-1", "What is my account's current payment status?", None))
    assert result["has_relevant_knowledge"] is False
    assert result["escalation_suggested"] is True


# ---------------------------------------------------------------------------
# Resolution / escalation detection
# ---------------------------------------------------------------------------

def test_detect_resolution():
    from app.services.ai_service import _detect_resolution
    assert _detect_resolution("It worked, thank you") is True
    assert _detect_resolution("Issue is resolved") is True
    assert _detect_resolution("Great, fixed now") is True
    assert _detect_resolution("Still not working") is False


def test_detect_escalation_request():
    from app.services.ai_service import _detect_escalation_request
    assert _detect_escalation_request("Connect me to a human agent") is True
    assert _detect_escalation_request("I want to speak to support") is True
    assert _detect_escalation_request("Create a ticket") is True
    assert _detect_escalation_request("It worked") is False


def test_detect_not_resolved():
    from app.services.ai_service import _detect_not_resolved
    assert _detect_not_resolved("Still not working") is True
    assert _detect_not_resolved("Tried everything, nothing worked") is True
    assert _detect_not_resolved("It worked") is False
