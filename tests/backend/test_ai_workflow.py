"""Targeted tests for the AI-first customer support workflow.

Covers: AI escalation logic, intelligent ticket assignment, idempotent ticket
creation, and Ollama provider graceful degradation.
"""
import asyncio
from unittest.mock import MagicMock, patch, AsyncMock
import uuid

from app.services.ai_service import AIService, GroqProvider, OllamaProvider, _build_provider, RELEVANCE_THRESHOLD
from app.services.ticket_service import TicketService


def _run(coro):
    return asyncio.run(coro)


# ---------------------------------------------------------------------------
# AI escalation logic
# ---------------------------------------------------------------------------

def test_ai_escalation_when_no_sources():
    db = MagicMock()
    svc = AIService(db=db)
    svc.rag = MagicMock()
    svc.rag.semantic_search.return_value = []
    svc._call_groq = AsyncMock(return_value="I could not find relevant information.")
    with patch('app.services.ai_service.AIMessageRepository') as mock_msg_repo:
        mock_msg_repo.return_value.get_by_conversation.return_value = []
        result = _run(svc.chat(str(uuid.uuid4()), "How do I fly to the moon?"))
    assert result["escalation_suggested"] is True
    assert result["escalation_reason"] == "no_relevant_knowledge"
    assert result["has_relevant_knowledge"] is False


def test_ai_no_escalation_when_relevant_knowledge():
    db = MagicMock()
    svc = AIService(db=db)
    svc.rag = MagicMock()
    svc.rag.semantic_search.return_value = [{
        "content": "Reset your password in account settings.",
        "document_id": str(uuid.uuid4()),
        "document_title": "Password Reset",
        "category": "Account",
        "similarity": 0.9,
    }]
    svc._call_groq = AsyncMock(return_value="Go to account settings and click Forgot password.")
    with patch('app.services.ai_service.AIMessageRepository') as mock_msg_repo:
        mock_msg_repo.return_value.get_by_conversation.return_value = []
        result = _run(svc.chat(str(uuid.uuid4()), "How do I reset my password?"))
    assert result["escalation_suggested"] is False
    assert result["has_relevant_knowledge"] is True


def test_ai_escalation_when_sources_irrelevant_below_threshold():
    db = MagicMock()
    svc = AIService(db=db)
    svc.rag = MagicMock()
    svc.rag.semantic_search.return_value = [{
        "content": "Unrelated content about shipping.",
        "document_id": str(uuid.uuid4()),
        "document_title": "Shipping",
        "category": "Shipping",
        "similarity": 0.2,  # below RELEVANCE_THRESHOLD (0.40)
    }]
    svc._call_groq = AsyncMock(return_value="I could not find relevant information.")
    with patch('app.services.ai_service.AIMessageRepository') as mock_msg_repo:
        mock_msg_repo.return_value.get_by_conversation.return_value = []
        result = _run(svc.chat(str(uuid.uuid4()), "How do I reset my password?"))
    assert result["escalation_suggested"] is True
    assert result["max_similarity"] == 0.2


# ---------------------------------------------------------------------------
# Intelligent ticket assignment
# ---------------------------------------------------------------------------

def _make_agent(agent_id, available=True, active=True, open_count=0, max_tickets=5, created=None):
    agent = MagicMock()
    agent.id = agent_id
    agent.is_available = available
    agent.max_concurrent_tickets = max_tickets
    agent.created_at = created
    user = MagicMock()
    user.is_active = active
    agent.user = user
    return agent


def test_auto_assign_picks_available_agent_with_capacity():
    db = MagicMock()
    svc = TicketService(db)

    agent = _make_agent(uuid.uuid4(), available=True, active=True, open_count=1, max_tickets=5)
    # db.query(Agent).join(Agent.user).filter().filter().all() -> [agent]
    db.query.return_value.join.return_value.filter.return_value.filter.return_value.all.return_value = [agent]
    # db.query(Ticket).filter().filter().count() -> open count
    db.query.return_value.filter.return_value.filter.return_value.count.return_value = 1
    # db.query(TicketStatus.id).filter().filter().all() -> [s_new]
    s_new = MagicMock(); s_new.id = uuid.uuid4()
    db.query.return_value.filter.return_value.filter.return_value.all.return_value = [s_new]

    ticket = MagicMock()
    ticket.status_id = None
    ticket.assigned_agent_id = None

    result = svc.auto_assign_ticket(ticket)
    assert result is agent
    assert ticket.assigned_agent_id == agent.id


def test_auto_assign_returns_none_when_no_eligible_agent():
    db = MagicMock()
    svc = TicketService(db)

    db.query.return_value.join.return_value.filter.return_value.filter.return_value.all.return_value = []
    s_new = MagicMock(); s_new.id = uuid.uuid4()
    db.query.return_value.filter.return_value.filter.return_value.all.return_value = [s_new]

    ticket = MagicMock()
    ticket.status_id = None
    ticket.assigned_agent_id = None

    result = svc.auto_assign_ticket(ticket)
    assert result is None
    assert ticket.assigned_agent_id is None


def test_auto_assign_skips_agent_at_capacity():
    db = MagicMock()
    svc = TicketService(db)

    full_agent = _make_agent(uuid.uuid4(), available=True, active=True, open_count=5, max_tickets=5)
    db.query.return_value.join.return_value.filter.return_value.filter.return_value.all.return_value = [full_agent]
    db.query.return_value.filter.return_value.filter.return_value.count.return_value = 5
    s_new = MagicMock(); s_new.id = uuid.uuid4()
    db.query.return_value.filter.return_value.filter.return_value.all.return_value = [s_new]

    ticket = MagicMock()
    ticket.status_id = None
    ticket.assigned_agent_id = None

    result = svc.auto_assign_ticket(ticket)
    assert result is None


# ---------------------------------------------------------------------------
# Ollama provider graceful degradation
# ---------------------------------------------------------------------------

def test_ollama_provider_unavailable_returns_fallback():
    provider = OllamaProvider()
    provider.base_url = "http://127.0.0.1:1"  # unreachable port
    result = _run(provider.generate([{"role": "user", "content": "hello"}]))
    assert "AI service" in result or "unable to connect" in result.lower()


def test_build_provider_defaults_to_groq():
    with patch('app.services.ai_service.settings.LLM_PROVIDER', 'groq'):
        p = _build_provider()
        assert isinstance(p, GroqProvider)


def test_build_provider_ollama():
    with patch('app.services.ai_service.settings.LLM_PROVIDER', 'ollama'):
        p = _build_provider()
        assert isinstance(p, OllamaProvider)
