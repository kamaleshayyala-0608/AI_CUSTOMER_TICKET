"""Comprehensive API tests over the real FastAPI app (SQLite in-memory).

Covers: auth (register/login/me), ticket create/list/get/assign/status/comments,
SLA evaluate, knowledge approval (Admin only), AI chat (Groq mocked).
"""
import uuid
from datetime import datetime, timezone, timedelta
from unittest import mock

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool
import pytest

from app.main import app
from app.core.database import get_db
from app.core.config import settings
from app.models import (
    Role, User, Customer, Agent, TicketCategory, TicketPriority,
    TicketStatus, Ticket, SLARule, SLARecord, KnowledgeDocument,
    AIConversation, AIMessage, TicketComment, TicketAttachment, Notification,
    TicketAssignment, TicketStatusHistory, EmailNotificationHistory,
)
from app.services.auth_service import hash_password
import sqlalchemy as sa

engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)

TABLES = [
    Role.__table__, User.__table__, Customer.__table__, Agent.__table__,
    TicketCategory.__table__, TicketPriority.__table__, TicketStatus.__table__,
    SLARule.__table__, Ticket.__table__, SLARecord.__table__,
    TicketComment.__table__, TicketAttachment.__table__, Notification.__table__,
    TicketAssignment.__table__, TicketStatusHistory.__table__,
    KnowledgeDocument.__table__, AIConversation.__table__,
    EmailNotificationHistory.__table__,
]


def seed(db: Session):
    for t in TABLES:
        t.create(bind=engine, checkfirst=True)
    # ai_messages has JSONB 'sources'; knowledge_chunks has JSONB 'metadata'; SQLite needs TEXT copies
    with engine.connect() as conn:
        conn.execute(
            sa.text(
                "CREATE TABLE IF NOT EXISTS ai_messages ("
                "id TEXT PRIMARY KEY, conversation_id TEXT NOT NULL, role TEXT NOT NULL, "
                "content TEXT NOT NULL, sources TEXT, created_at TIMESTAMP)"
            )
        )
        conn.execute(
            sa.text(
                "CREATE TABLE IF NOT EXISTS knowledge_chunks ("
                "id TEXT PRIMARY KEY, document_id TEXT NOT NULL, chunk_index INTEGER NOT NULL, "
                "content TEXT NOT NULL, embedding BLOB, metadata TEXT, created_at TIMESTAMP)"
            )
        )
        conn.commit()
    roles = {}
    for name in ["Administrator", "Manager", "Agent", "Customer"]:
        r = db.query(Role).filter(Role.name == name).first()
        if not r:
            r = Role(id=uuid.uuid4(), name=name)
            db.add(r); db.commit(); db.refresh(r)
        roles[name] = r

    def mk_user(email, password, name, role_name):
        u = db.query(User).filter(User.email == email).first()
        if not u:
            u = User(id=uuid.uuid4(), email=email, password_hash=hash_password(password),
                     full_name=name, role_id=roles[role_name].id, is_active=True)
            db.add(u); db.commit(); db.refresh(u)
        return u

    admin = mk_user("admin@example.com", "Admin123!", "Admin", "Administrator")
    manager = mk_user("manager@example.com", "Manager123!", "Manager", "Manager")
    agent = mk_user("agent@example.com", "Agent123!", "Agent", "Agent")
    customer = mk_user("customer@example.com", "Customer123!", "Customer", "Customer")

    def mk_customer(user, name, email):
        c = db.query(Customer).filter(Customer.email == email).first()
        if not c:
            c = Customer(id=uuid.uuid4(), user_id=user.id, name=name, email=email, account_status="active")
            db.add(c); db.commit(); db.refresh(c)
        return c

    mk_customer(admin, "Admin", "admin@example.com")
    mk_customer(manager, "Manager", "manager@example.com")
    mk_customer(agent, "Agent", "agent@example.com")
    customer_row = mk_customer(customer, "Customer", "customer@example.com")

    agent_row = db.query(Agent).filter(Agent.user_id == agent.id).first()
    if not agent_row:
        agent_row = Agent(id=uuid.uuid4(), user_id=agent.id, employee_id="AGT-1",
                          name="Agent One", email="agent@example.com", is_available=True)
        db.add(agent_row); db.commit(); db.refresh(agent_row)

    statuses = {}
    for name in ["NEW", "ASSIGNED", "IN_PROGRESS", "RESOLVED", "REOPENED"]:
        s = db.query(TicketStatus).filter(TicketStatus.name == name).first()
        if not s:
            s = TicketStatus(id=uuid.uuid4(), name=name)
            db.add(s); db.commit(); db.refresh(s)
        statuses[name] = s
    p = db.query(TicketPriority).filter(TicketPriority.name == "HIGH").first()
    if not p:
        p = TicketPriority(id=uuid.uuid4(), name="HIGH", level=3)
        db.add(p); db.commit(); db.refresh(p)
    cat = db.query(TicketCategory).filter(TicketCategory.name == "Tech").first()
    if not cat:
        cat = TicketCategory(id=uuid.uuid4(), name="Tech")
        db.add(cat); db.commit(); db.refresh(cat)

    now = datetime.now(timezone.utc)

    ticket = db.query(Ticket).filter(Ticket.ticket_number == "CS-100001").first()
    if not ticket:
        ticket = Ticket(
            id=uuid.uuid4(), ticket_number="CS-100001", customer_id=customer_row.id,
            category_id=cat.id, priority_id=p.id, status_id=statuses["NEW"].id,
            assigned_agent_id=None, subject="Help", description="d", created_at=now,
        )
        db.add(ticket); db.commit(); db.refresh(ticket)

    ticket2 = db.query(Ticket).filter(Ticket.ticket_number == "CS-100002").first()
    if not ticket2:
        ticket2 = Ticket(
            id=uuid.uuid4(), ticket_number="CS-100002", customer_id=customer_row.id,
            category_id=cat.id, priority_id=p.id, status_id=statuses["ASSIGNED"].id,
            assigned_agent_id=agent_row.id, subject="Assigned", description="d",
            created_at=now - timedelta(hours=5),
        )
        db.add(ticket2); db.commit(); db.refresh(ticket2)
        db.add(SLARecord(
            id=uuid.uuid4(), ticket_id=ticket2.id, sla_rule_id=None,
            response_deadline=now - timedelta(minutes=30),
            resolution_deadline=now - timedelta(minutes=5),
            sla_status="ON_TRACK",
        ))

    doc = db.query(KnowledgeDocument).filter(KnowledgeDocument.title == "Draft Doc").first()
    if not doc:
        doc = KnowledgeDocument(
            id=uuid.uuid4(), title="Draft Doc", content="secret content",
            category="Account", status="DRAFT", created_by_id=admin.id,
        )
        db.add(doc); db.commit(); db.refresh(doc)

    conv = db.query(AIConversation).filter(AIConversation.customer_id == customer_row.id).first()
    if not conv:
        conv = AIConversation(id=uuid.uuid4(), customer_id=customer_row.id, title="c", status="active")
        db.add(conv); db.commit(); db.refresh(conv)

    db.commit()
    return {
        "admin": admin, "manager": manager, "agent": agent, "customer": customer,
        "agent_row_id": str(agent_row.id),
        "statuses": {k: str(v.id) for k, v in statuses.items()},
        "priority_id": str(p.id), "category_id": str(cat.id),
        "ticket_id": str(ticket.id), "ticket2_id": str(ticket2.id),
        "doc_id": str(doc.id), "conv_id": str(conv.id),
    }


def login(email, password):
    r = client.post("/api/auth/login", data={"username": email, "password": password})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(autouse=True)
def _install_db_override():
    app.dependency_overrides[get_db] = override_get_db
    yield
    app.dependency_overrides.clear()


# ---------------------------------------------------------------- auth
def test_register_always_customer():
    db = TestingSessionLocal()
    data = seed(db)
    db.close()
    r = client.post("/api/auth/register", json={
        "email": f"new{uuid.uuid4().hex[:6]}@example.com",
        "password": "Secret123!",
        "full_name": "New User",
        "role_id": "administrator",  # ignored
    })
    assert r.status_code == 201, r.text
    assert r.json()["role"]["name"] == "Customer"


def test_login_and_me():
    db = TestingSessionLocal()
    data = seed(db)
    db.close()
    token = login("admin@example.com", "Admin123!")
    r = client.get("/api/auth/me", headers=auth_header(token))
    assert r.status_code == 200, r.text
    assert r.json()["email"] == "admin@example.com"
    assert r.json()["role"]["name"] == "Administrator"


# ---------------------------------------------------------------- tickets
def test_ticket_lookups():
    db = TestingSessionLocal()
    data = seed(db)
    db.close()
    r = client.get("/api/tickets/meta/lookups")
    assert r.status_code == 200, r.text
    body = r.json()
    assert any(c["name"] == "Tech" for c in body["categories"])
    assert any(p["name"] == "HIGH" for p in body["priorities"])
    assert any(s["name"] == "NEW" for s in body["statuses"])


def test_customer_create_ticket():
    db = TestingSessionLocal()
    data = seed(db)
    db.close()
    token = login("customer@example.com", "Customer123!")
    r = client.post("/api/tickets/", json={
        "subject": "Broken",
        "description": "It does not work",
        "category_id": data["category_id"],
        "priority_id": data["priority_id"],
    }, headers=auth_header(token))
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["ticket_number"].startswith("CS-")
    assert body["status"]["name"] == "NEW"
    assert body["category"]["name"] == "Tech"
    assert body["priority"]["name"] == "HIGH"


def test_ticket_list_and_get():
    db = TestingSessionLocal()
    data = seed(db)
    db.close()
    token = login("admin@example.com", "Admin123!")
    r = client.get("/api/tickets/", headers=auth_header(token))
    assert r.status_code == 200, r.text
    items = r.json()["items"]
    assert any(i["id"] == data["ticket_id"] for i in items)
    item = next(i for i in items if i["id"] == data["ticket_id"])
    assert item["status"]["name"] == "NEW"

    r = client.get(f"/api/tickets/{data['ticket_id']}", headers=auth_header(token))
    assert r.status_code == 200, r.text
    assert r.json()["ticket_number"] == "CS-100001"


def test_assign_and_status_change():
    db = TestingSessionLocal()
    data = seed(db)
    db.close()
    admin_tok = login("admin@example.com", "Admin123!")
    agent_tok = login("agent@example.com", "Agent123!")
    customer_tok = login("customer@example.com", "Customer123!")

    tid = data["ticket_id"]        # unassigned
    tid2 = data["ticket2_id"]      # assigned to agent
    agent_id = data["agent_row_id"]

    # Administrator assigns agent to the unassigned ticket
    r = client.post(f"/api/tickets/{tid}/assign", json={"agent_id": agent_id},
                    headers=auth_header(admin_tok))
    assert r.status_code == 200, r.text

    # Customer cannot assign
    r = client.post(f"/api/tickets/{tid}/assign", json={"agent_id": agent_id},
                    headers=auth_header(customer_tok))
    assert r.status_code == 403, r.text

    # Agent moves NEW -> IN_PROGRESS -> RESOLVED on assigned ticket
    r = client.post(f"/api/tickets/{tid2}/status", json={"status_id": data["statuses"]["IN_PROGRESS"]},
                    headers=auth_header(agent_tok))
    assert r.status_code == 200, r.text
    r = client.post(f"/api/tickets/{tid2}/status", json={"status_id": data["statuses"]["RESOLVED"]},
                    headers=auth_header(agent_tok))
    assert r.status_code == 200, r.text
    r = client.get(f"/api/tickets/{tid2}", headers=auth_header(agent_tok))
    assert r.json()["status"]["name"] == "RESOLVED"
    assert r.json()["resolved_at"] is not None

    # Customer cannot change status
    r = client.post(f"/api/tickets/{tid2}/status", json={"status_id": data["statuses"]["REOPENED"]},
                    headers=auth_header(customer_tok))
    assert r.status_code == 403, r.text


def test_comments_set_first_response():
    db = TestingSessionLocal()
    data = seed(db)
    db.close()
    agent_tok = login("agent@example.com", "Agent123!")
    tid = data["ticket2_id"]

    r = client.post(f"/api/tickets/{tid}/comments", json={
        "content": "Here is the fix",
        "is_internal": False,
    }, headers=auth_header(agent_tok))
    assert r.status_code == 201, r.text
    r = client.get(f"/api/tickets/{tid}", headers=auth_header(agent_tok))
    assert r.json()["first_response_at"] is not None


# ---------------------------------------------------------------- SLA
def test_sla_evaluate_api():
    db = TestingSessionLocal()
    data = seed(db)
    # Create a dedicated ticket whose resolution deadline is already in the past.
    from datetime import datetime, timezone, timedelta
    now = datetime.now(timezone.utc)
    p = db.query(TicketPriority).filter(TicketPriority.name == "HIGH").first()
    cat = db.query(TicketCategory).filter(TicketCategory.name == "Tech").first()
    status_new = db.query(TicketStatus).filter(TicketStatus.name == "NEW").first()
    customer = db.query(Customer).filter(Customer.email == "customer@example.com").first()
    sla_ticket = Ticket(
        id=uuid.uuid4(), ticket_number="CS-SLA-EVAL", customer_id=customer.id,
        category_id=cat.id, priority_id=p.id, status_id=status_new.id,
        assigned_agent_id=None, subject="SLA Eval", description="d",
        created_at=now - timedelta(hours=5),
    )
    db.add(sla_ticket); db.commit(); db.refresh(sla_ticket)
    db.add(SLARecord(
        id=uuid.uuid4(), ticket_id=sla_ticket.id, sla_rule_id=None,
        response_deadline=now - timedelta(minutes=30),
        resolution_deadline=now - timedelta(minutes=5),
        sla_status="ON_TRACK",
    ))
    db.commit()
    sla_ticket_id = str(sla_ticket.id)
    db.close()

    admin_tok = login("admin@example.com", "Admin123!")
    r = client.post("/api/sla/evaluate", headers=auth_header(admin_tok))
    assert r.status_code == 200, r.text
    results = r.json()
    by_ticket = {x["ticket_id"]: x["sla_status"] for x in results}
    assert by_ticket.get(sla_ticket_id) == "BREACHED", by_ticket


# ---------------------------------------------------------------- knowledge
def test_knowledge_approval_admin_only():
    db = TestingSessionLocal()
    data = seed(db)
    db.close()
    admin_tok = login("admin@example.com", "Admin123!")
    manager_tok = login("manager@example.com", "Manager123!")

    # Administrator can approve
    r = client.patch(f"/api/knowledge/documents/{data['doc_id']}", json={"status": "APPROVED"},
                     headers=auth_header(admin_tok))
    assert r.status_code == 200, r.text

    # reset to DRAFT
    client.patch(f"/api/knowledge/documents/{data['doc_id']}", json={"status": "DRAFT"},
                 headers=auth_header(admin_tok))

    # Manager cannot approve
    r = client.patch(f"/api/knowledge/documents/{data['doc_id']}", json={"status": "APPROVED"},
                     headers=auth_header(manager_tok))
    assert r.status_code == 403, r.text


# ---------------------------------------------------------------- AI chat
def test_ai_chat_mock_groq():
    db = TestingSessionLocal()
    data = seed(db)
    db.close()
    token = login("customer@example.com", "Customer123!")

    expected_sources = [{
        "content": "To reset your password, go to account settings and click 'Forgot password'.",
        "document_id": str(uuid.uuid4()),
        "document_title": "Password Reset",
        "category": "Account",
        "similarity": 0.9,
        "chunk_index": 0,
        "metadata": {"document_title": "Password Reset", "category": "Account"},
    }]

    from app.services.rag_service import RAGService
    from app.services import ai_service as ai_service_module
    with mock.patch.object(RAGService, "semantic_search", return_value=expected_sources), \
         mock.patch.object(ai_service_module.AIService, "_call_groq",
                           return_value="Follow the Password Reset document: go to account settings and click 'Forgot password'."):
        r = client.post("/api/ai/chat", json={
            "message": "how do I reset my password",
            "conversation_id": data["conv_id"],
        }, headers=auth_header(token))
    assert r.status_code == 200, r.text
    body = r.json()
    assert "Password Reset" in body["message"], body
    assert any(s["title"] == "Password Reset" for s in body["sources"]), body["sources"]
