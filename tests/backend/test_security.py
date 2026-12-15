"""Phase 2 security API tests."""
import uuid
import os
from datetime import datetime, timezone

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool
import pytest

from app.main import app
from app.core.database import get_db
from app.core.config import settings
from app.db.base import Base
from app.models import (
    Role, User, Customer, Agent, Ticket, TicketCategory, TicketPriority,
    TicketStatus, TicketAttachment, TicketComment, TicketAssignment,
    TicketStatusHistory, Notification, AIConversation, AIMessage,
    KnowledgeDocument, SLARule, EmailNotificationHistory,
)
from app.services.auth_service import hash_password
from app.services.rag_service import RAGService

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


@pytest.fixture(autouse=True)
def _install_db_override():
    app.dependency_overrides[get_db] = override_get_db
    yield
    app.dependency_overrides.clear()

TABLES = [
    Role.__table__, User.__table__, Customer.__table__, Agent.__table__,
    TicketCategory.__table__, TicketPriority.__table__, TicketStatus.__table__,
    SLARule.__table__, Ticket.__table__, TicketAttachment.__table__, TicketComment.__table__,
    TicketAssignment.__table__, TicketStatusHistory.__table__,
    Notification.__table__, AIConversation.__table__, KnowledgeDocument.__table__,
    EmailNotificationHistory.__table__,
]


def seed(db: Session):
    for t in TABLES:
        t.create(bind=engine, checkfirst=True)
    # ai_messages has a JSONB 'sources' column SQLite can't render; create a TEXT-compatible copy.
    # knowledge_chunks has a JSONB 'metadata' column; create a TEXT-compatible copy.
    with engine.connect() as conn:
        conn.execute(
            text(
                "CREATE TABLE IF NOT EXISTS ai_messages ("
                "id TEXT PRIMARY KEY, conversation_id TEXT NOT NULL, role TEXT NOT NULL, "
                "content TEXT NOT NULL, sources TEXT, created_at TIMESTAMP)"
            )
        )
        conn.execute(
            text(
                "CREATE TABLE IF NOT EXISTS knowledge_chunks ("
                "id TEXT PRIMARY KEY, document_id TEXT NOT NULL, chunk_index INTEGER NOT NULL, "
                "content TEXT NOT NULL, embedding TEXT, metadata TEXT, created_at TIMESTAMP)"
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

    def get_or_create_user(email, password, name, role_name):
        u = db.query(User).filter(User.email == email).first()
        if not u:
            u = User(id=uuid.uuid4(), email=email, password_hash=hash_password(password),
                     full_name=name, role_id=roles[role_name].id, is_active=True)
            db.add(u); db.commit(); db.refresh(u)
        return u

    admin_user = get_or_create_user("admin@example.com", "Admin123!", "Admin", "Administrator")
    manager_user = get_or_create_user("manager@example.com", "Manager123!", "Manager", "Manager")
    agent_user = get_or_create_user("agent@example.com", "Agent123!", "Agent", "Agent")
    customer_user = get_or_create_user("customer@example.com", "Customer123!", "Customer", "Customer")
    other_customer_user = get_or_create_user("other@example.com", "Other123!", "Other", "Customer")

    def get_or_create_customer(user, name, email):
        c = db.query(Customer).filter(Customer.email == email).first()
        if not c:
            c = Customer(id=uuid.uuid4(), user_id=user.id, name=name, email=email, account_status="active")
            db.add(c); db.commit(); db.refresh(c)
        return c

    customer_admin = get_or_create_customer(admin_user, "Admin", "admin@example.com")
    customer_manager = get_or_create_customer(manager_user, "Manager", "manager@example.com")
    customer_agent = get_or_create_customer(agent_user, "Agent", "agent@example.com")
    customer_row = get_or_create_customer(customer_user, "Customer", "customer@example.com")
    customer_other_row = get_or_create_customer(other_customer_user, "Other", "other@example.com")

    agent_row = db.query(Agent).filter(Agent.user_id == agent_user.id).first()
    if not agent_row:
        agent_row = Agent(id=uuid.uuid4(), user_id=agent_user.id, employee_id="AGT-001", name="Agent",
                          email="agent@example.com", is_available=True)
        db.add(agent_row); db.commit(); db.refresh(agent_row)

    statuses = {}
    for name in ["NEW", "ASSIGNED", "IN_PROGRESS", "RESOLVED", "REOPENED"]:
        s = db.query(TicketStatus).filter(TicketStatus.name == name).first()
        if not s:
            s = TicketStatus(id=uuid.uuid4(), name=name)
            db.add(s); db.commit(); db.refresh(s)
        statuses[name] = s
    p = db.query(TicketPriority).filter(TicketPriority.name == "MEDIUM").first()
    if not p:
        p = TicketPriority(id=uuid.uuid4(), name="MEDIUM", level=2)
        db.add(p); db.commit(); db.refresh(p)
    c = db.query(TicketCategory).filter(TicketCategory.name == "Technical Issue").first()
    if not c:
        c = TicketCategory(id=uuid.uuid4(), name="Technical Issue")
        db.add(c); db.commit(); db.refresh(c)

    def get_ticket(ticket_number):
        return db.query(Ticket).filter(Ticket.ticket_number == ticket_number).first()

    ticket = get_ticket("CS-100001")
    if not ticket:
        ticket = Ticket(
            id=uuid.uuid4(), ticket_number="CS-100001", customer_id=customer_row.id,
            category_id=c.id, priority_id=p.id, status_id=statuses["ASSIGNED"].id,
            assigned_agent_id=agent_row.id, subject="Test", description="d",
        )
        db.add(ticket); db.commit(); db.refresh(ticket)
    else:
        ticket.assigned_agent_id = agent_row.id
        ticket.status_id = statuses["ASSIGNED"].id
        db.commit()
    ticket_id = str(ticket.id)

    ticket2 = get_ticket("CS-100002")
    if not ticket2:
        ticket2 = Ticket(
            id=uuid.uuid4(), ticket_number="CS-100002", customer_id=customer_row.id,
            category_id=c.id, priority_id=p.id, status_id=statuses["NEW"].id,
            assigned_agent_id=None, subject="Test2", description="d",
        )
        db.add(ticket2); db.commit(); db.refresh(ticket2)
    ticket2_id = str(ticket2.id)

    conv = db.query(AIConversation).filter(AIConversation.customer_id == customer_row.id).first()
    if not conv:
        conv = AIConversation(id=uuid.uuid4(), customer_id=customer_row.id, title="c", status="active")
        db.add(conv); db.commit(); db.refresh(conv)
    conv_id = str(conv.id)
    if not db.query(AIMessage).filter(AIMessage.conversation_id == conv.id).first():
        db.add(AIMessage(id=uuid.uuid4(), conversation_id=conv.id, role="user", content="hi"))
        db.commit()
    conv2 = db.query(AIConversation).filter(AIConversation.customer_id == customer_other_row.id).first()
    if not conv2:
        conv2 = AIConversation(id=uuid.uuid4(), customer_id=customer_other_row.id, title="c2", status="active")
        db.add(conv2); db.commit(); db.refresh(conv2)
    conv2_id = str(conv2.id)

    doc = db.query(KnowledgeDocument).filter(KnowledgeDocument.title == "Doc").first()
    if not doc:
        doc = KnowledgeDocument(
            id=uuid.uuid4(), title="Doc", content="content", status="DRAFT",
            created_by_id=admin_user.id,
        )
        db.add(doc); db.commit(); db.refresh(doc)
    doc_id = str(doc.id)
    agent_row_id = str(agent_row.id)

    status_ids = {name: str(s.id) for name, s in statuses.items()}
    db.expunge_all()
    return {
        "admin_user": admin_user, "manager_user": manager_user, "agent_user": agent_user,
        "customer_user": customer_user, "other_customer_user": other_customer_user,
        "statuses": statuses, "status_ids": status_ids,
        "ticket_id": ticket_id, "ticket2_id": ticket2_id,
        "conv_id": conv_id, "conv2_id": conv2_id,
        "doc_id": doc_id, "agent_row_id": agent_row_id,
    }


def login(email, password):
    r = client.post("/api/auth/login", data={"username": email, "password": password})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


def test_register_always_customer():
    db = TestingSessionLocal()
    data = seed(db)
    db.close()
    # Ensure Customer role exists
    r = client.post("/api/auth/register", json={
        "email": f"new{uuid.uuid4().hex[:6]}@example.com",
        "password": "Secret123!",
        "full_name": "New User",
        "role_id": "administrator",  # client-supplied, must be ignored
    })
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["role"]["name"] == "Customer"


def test_assign_ticket_role_checks():
    db = TestingSessionLocal()
    data = seed(db)
    db.close()
    tokens = {
        "administrator": login("admin@example.com", "Admin123!"),
        "manager": login("manager@example.com", "Manager123!"),
        "agent": login("agent@example.com", "Agent123!"),
        "customer": login("customer@example.com", "Customer123!"),
    }
    tid = data["ticket_id"]

    # Administrator can assign
    r = client.post(f"/api/tickets/{tid}/assign", json={"agent_id": data["agent_row_id"]},
                    headers=auth_header(tokens["administrator"]))
    assert r.status_code == 200, r.text

    # Manager can assign
    r = client.post(f"/api/tickets/{tid}/assign", json={"agent_id": data["agent_row_id"]},
                    headers=auth_header(tokens["manager"]))
    assert r.status_code == 200, r.text

    # Agent cannot assign
    r = client.post(f"/api/tickets/{tid}/assign", json={"agent_id": data["agent_row_id"]},
                    headers=auth_header(tokens["agent"]))
    assert r.status_code == 403, r.text

    # Customer cannot assign
    r = client.post(f"/api/tickets/{tid}/assign", json={"agent_id": data["agent_row_id"]},
                    headers=auth_header(tokens["customer"]))
    assert r.status_code == 403, r.text


def test_change_status_role_and_scope():
    db = TestingSessionLocal()
    data = seed(db)
    db.close()
    tokens = {
        "administrator": login("admin@example.com", "Admin123!"),
        "manager": login("manager@example.com", "Manager123!"),
        "agent": login("agent@example.com", "Agent123!"),
        "customer": login("customer@example.com", "Customer123!"),
    }
    assigned_tid = data["ticket_id"]     # assigned to agent
    unassigned_tid = data["ticket2_id"]  # unassigned

    # Agent can change status on assigned ticket
    r = client.post(f"/api/tickets/{assigned_tid}/status", json={"status_id": data["status_ids"]["IN_PROGRESS"]},
                    headers=auth_header(tokens["agent"]))
    assert r.status_code == 200, r.text

    # Agent cannot change status on unassigned ticket (strict isolation)
    r = client.post(f"/api/tickets/{unassigned_tid}/status", json={"status_id": data["status_ids"]["IN_PROGRESS"]},
                    headers=auth_header(tokens["agent"]))
    assert r.status_code == 403, r.text

    # Manager and Administrator can
    for role in ["manager", "administrator"]:
        r = client.post(f"/api/tickets/{assigned_tid}/status", json={"status_id": data["status_ids"]["RESOLVED"]},
                        headers=auth_header(tokens[role]))
        assert r.status_code == 200, f"{role}: {r.text}"

    # Customer cannot
    r = client.post(f"/api/tickets/{assigned_tid}/status", json={"status_id": data["status_ids"]["RESOLVED"]},
                    headers=auth_header(tokens["customer"]))
    assert r.status_code == 403, r.text


def test_patch_ticket_role_and_scope():
    db = TestingSessionLocal()
    data = seed(db)
    db.close()
    tokens = {
        "administrator": login("admin@example.com", "Admin123!"),
        "manager": login("manager@example.com", "Manager123!"),
        "agent": login("agent@example.com", "Agent123!"),
        "customer": login("customer@example.com", "Customer123!"),
    }
    assigned_tid = data["ticket_id"]

    # Agent can PATCH assigned ticket
    r = client.patch(f"/api/tickets/{assigned_tid}", json={"subject": "Updated"},
                     headers=auth_header(tokens["agent"]))
    assert r.status_code == 200, r.text

    # Manager/Administrator can PATCH
    for role in ["manager", "administrator"]:
        r = client.patch(f"/api/tickets/{assigned_tid}", json={"subject": "Updated2"},
                         headers=auth_header(tokens[role]))
        assert r.status_code == 200, f"{role}: {r.text}"

    # Customer cannot PATCH
    r = client.patch(f"/api/tickets/{assigned_tid}", json={"subject": "Nope"},
                     headers=auth_header(tokens["customer"]))
    assert r.status_code == 403, r.text


def test_ai_messages_ownership():
    db = TestingSessionLocal()
    data = seed(db)
    db.close()
    tokens = {
        "agent": login("agent@example.com", "Agent123!"),
        "customer": login("customer@example.com", "Customer123!"),
        "other_customer": login("other@example.com", "Other123!"),
    }
    own_conv = data["conv_id"]
    other_conv = data["conv2_id"]

    # Customer can read own conversation messages
    r = client.get(f"/api/ai/conversations/{own_conv}/messages", headers=auth_header(tokens["customer"]))
    assert r.status_code == 200, r.text

    # Customer cannot read another customer's conversation
    r = client.get(f"/api/ai/conversations/{other_conv}/messages", headers=auth_header(tokens["customer"]))
    assert r.status_code == 403, r.text

    # Staff can read all
    r = client.get(f"/api/ai/conversations/{other_conv}/messages", headers=auth_header(tokens["agent"]))
    assert r.status_code == 200, r.text


def test_knowledge_approve_only_administrator(monkeypatch):
    db = TestingSessionLocal()
    data = seed(db)
    db.close()
    monkeypatch.setattr(RAGService, "ingest_document", lambda self, document, content, chunk_size=500: 0)
    tokens = {
        "administrator": login("admin@example.com", "Admin123!"),
        "manager": login("manager@example.com", "Manager123!"),
    }
    doc_id = data["doc_id"]

    # Administrator can set APPROVED
    r = client.patch(f"/api/knowledge/documents/{doc_id}", json={"status": "APPROVED"},
                     headers=auth_header(tokens["administrator"]))
    assert r.status_code == 200, r.text

    # Reset to DRAFT
    client.patch(f"/api/knowledge/documents/{doc_id}", json={"status": "DRAFT"},
                 headers=auth_header(tokens["administrator"]))

    # Manager cannot set APPROVED
    r = client.patch(f"/api/knowledge/documents/{doc_id}", json={"status": "APPROVED"},
                     headers=auth_header(tokens["manager"]))
    assert r.status_code == 403, r.text


def test_uploads_validation_and_file_size(tmp_path, monkeypatch):
    db = TestingSessionLocal()
    data = seed(db)
    db.close()
    token = login("customer@example.com", "Customer123!")
    tid = data["ticket_id"]

    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path))

    # Invalid type -> 400
    r = client.post(f"/api/tickets/{tid}/attachments",
                    files={"file": ("bad.exe", b"x" * 10, "application/octet-stream")},
                    headers=auth_header(token))
    assert r.status_code == 400, r.text

    # Oversize -> 413
    big = b"x" * (settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024 + 1)
    r = client.post(f"/api/tickets/{tid}/attachments",
                    files={"file": ("big.txt", big, "text/plain")},
                    headers=auth_header(token))
    assert r.status_code == 413, r.text

    # Valid -> 201 with file_size stored
    r = client.post(f"/api/tickets/{tid}/attachments",
                    files={"file": ("small.txt", b"hello", "text/plain")},
                    headers=auth_header(token))
    assert r.status_code == 201, r.text
    assert r.json()["file_size"] == 5
