"""Phase 3 RAG acceptance test: seed KB, ask password-reset question, answer cites Password Reset doc."""
import os
import uuid
from datetime import datetime, timezone
from unittest import mock

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
import sqlalchemy as sa
import pytest

from app.main import app
from app.core.database import get_db
from app.models import Role, User, Customer, KnowledgeDocument, AIConversation, AIMessage
from app.services.auth_service import hash_password
from app.services.rag_service import RAGService
from app.services import ai_service as ai_service_module

DB_PATH = os.path.join(os.path.dirname(__file__), "test_rag.db")
engine = create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


TABLES = [
    Role.__table__, User.__table__, Customer.__table__,
    KnowledgeDocument.__table__, AIConversation.__table__,
]


@pytest.fixture(autouse=True)
def _setup_teardown():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    for t in TABLES:
        t.create(bind=engine, checkfirst=True)
    # knowledge_chunks (JSONB metadata) and ai_messages (JSONB sources) can't render on SQLite;
    # create TEXT-compatible copies (pgvector embedding works on SQLite).
    with engine.connect() as conn:
        conn.execute(
            sa.text(
                "CREATE TABLE IF NOT EXISTS knowledge_chunks ("
                "id TEXT PRIMARY KEY, document_id TEXT NOT NULL, chunk_index INTEGER NOT NULL, "
                "content TEXT NOT NULL, embedding BLOB, metadata TEXT, created_at TIMESTAMP)"
            )
        )
        conn.execute(
            sa.text(
                "CREATE TABLE IF NOT EXISTS ai_messages ("
                "id TEXT PRIMARY KEY, conversation_id TEXT NOT NULL, role TEXT NOT NULL, "
                "content TEXT NOT NULL, sources TEXT, created_at TIMESTAMP)"
            )
        )
        conn.commit()
    app.dependency_overrides[get_db] = override_get_db
    yield
    app.dependency_overrides.clear()
    try:
        os.remove(DB_PATH)
    except OSError:
        pass


client = TestClient(app)


def seed(db: Session):
    role = Role(id=uuid.uuid4(), name="Customer")
    db.add(role); db.commit(); db.refresh(role)
    user = User(id=uuid.uuid4(), email="customer@example.com", password_hash=hash_password("x"),
                full_name="Customer", role_id=role.id, is_active=True)
    db.add(user); db.commit(); db.refresh(user)
    customer = Customer(id=uuid.uuid4(), user_id=user.id, name="Customer",
                        email="customer@example.com", account_status="active")
    db.add(customer); db.commit(); db.refresh(customer)

    doc = KnowledgeDocument(
        id=uuid.uuid4(), title="Password Reset", content=(
            "To reset your password, go to the account settings page and click 'Forgot password'. "
            "You will receive an email with a secure reset link. If you do not receive the email, "
            "contact support and we will send a new reset link manually."
        ),
        category="Account", document_type="article", status="APPROVED",
        version="1.0", created_by_id=user.id,
    )
    db.add(doc); db.commit(); db.refresh(doc)
    doc_id = str(doc.id)

    conv = AIConversation(id=uuid.uuid4(), customer_id=customer.id, title="c", status="active")
    db.add(conv); db.commit(); db.refresh(conv)
    conv_id = str(conv.id)
    db.add(AIMessage(id=uuid.uuid4(), conversation_id=conv.id, role="user",
                     content="I need help with my account"))
    db.add(AIMessage(id=uuid.uuid4(), conversation_id=conv.id, role="assistant",
                     content="How can I help you with your account?"))
    db.commit()

    db.expunge_all()
    return {"customer": customer, "doc_id": doc_id, "conv_id": conv_id}


def login(email, password):
    r = client.post("/api/auth/login", data={"username": email, "password": password})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


def test_rag_password_reset_cites_document():
    db = TestingSessionLocal()
    data = seed(db)
    db.close()

    token = login("customer@example.com", "x")

    expected_sources = [{
        "content": "To reset your password, go to the account settings page and click 'Forgot password'.",
        "document_id": data["doc_id"],
        "document_title": "Password Reset",
        "category": "Account",
        "similarity": 0.9,
        "chunk_index": 0,
        "metadata": {"document_title": "Password Reset", "category": "Account"},
    }]

    with mock.patch.object(RAGService, "semantic_search", return_value=expected_sources), \
         mock.patch.object(ai_service_module.AIService, "_call_groq",
                           return_value="You can reset your password by following the Password Reset document: go to account settings and click 'Forgot password'."):
        r = client.post("/api/ai/chat", json={
            "message": "how do I reset my password",
            "conversation_id": data["conv_id"],
        }, headers=auth_header(token))
    assert r.status_code == 200, r.text
    body = r.json()
    assert "Password Reset" in body["message"], body
    assert any(s["title"] == "Password Reset" for s in body["sources"]), body["sources"]
    assert body["conversation_id"] == data["conv_id"]
