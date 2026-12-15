"""Phase 1 smoke test: ticket workflow end to end against the real FastAPI app."""
import uuid
from datetime import datetime, timezone

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool
import pytest

from app.main import app
from app.core.database import get_db
from app.db.base import Base
from app.models import (
    Role, User, Customer, Agent, Ticket, TicketCategory, TicketPriority,
    TicketStatus, SLARule, TicketAttachment, TicketComment, SLARecord,
    Notification, TicketStatusHistory, TicketAssignment, EmailNotificationHistory,
)
from app.services.auth_service import hash_password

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


def seed(db: Session):
    tables = [
        Role.__table__, User.__table__, Customer.__table__, Agent.__table__,
        TicketCategory.__table__, TicketPriority.__table__, TicketStatus.__table__,
        SLARule.__table__, Ticket.__table__, TicketComment.__table__,
        TicketAttachment.__table__, SLARecord.__table__, Notification.__table__,
        TicketStatusHistory.__table__, TicketAssignment.__table__, EmailNotificationHistory.__table__,
    ]
    for t in tables:
        t.create(bind=engine)
    roles = {}
    for name in ["Administrator", "Manager", "Agent", "Customer"]:
        r = Role(id=uuid.uuid4(), name=name)
        db.add(r); db.commit(); db.refresh(r)
        roles[name] = r

    def create_user(email, password, name, role_name):
        u = User(id=uuid.uuid4(), email=email, password_hash=hash_password(password),
                 full_name=name, role_id=roles[role_name].id, is_active=True)
        db.add(u); db.commit(); db.refresh(u)
        return u

    customer_user = create_user("customer@example.com", "Customer123!", "Demo Customer", "Customer")
    agent_user = create_user("agent@example.com", "Agent123!", "Support Agent", "Agent")
    manager_user = create_user("manager@example.com", "Manager123!", "Demo Manager", "Manager")

    db.add(Customer(id=uuid.uuid4(), user_id=customer_user.id, name="Demo Customer",
                    email="customer@example.com", account_status="active"))
    agent_profile = Agent(id=uuid.uuid4(), user_id=agent_user.id, employee_id="AGT-001",
                         name="Support Agent", email="agent@example.com")
    db.add(agent_profile)
    db.commit()
    db.refresh(agent_profile)

    statuses = {}
    for name in ["NEW", "ASSIGNED", "IN_PROGRESS", "RESOLVED", "REOPENED"]:
        s = TicketStatus(id=uuid.uuid4(), name=name)
        db.add(s); db.commit(); db.refresh(s)
        statuses[name] = s

    p = TicketPriority(id=uuid.uuid4(), name="MEDIUM", level=2)
    db.add(p); db.commit(); db.refresh(p)
    c = TicketCategory(id=uuid.uuid4(), name="Technical Issue")
    db.add(c); db.commit(); db.refresh(c)

    agent_profile_id = agent_profile.id
    db.expunge_all()
    return {
        "customer_user": customer_user, "agent_user": agent_user,
        "agent_profile_id": agent_profile_id,
        "statuses": statuses, "priority": p, "category": c,
    }


def login(email, password):
    r = client.post("/api/auth/login", data={"username": email, "password": password})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


def test_phase1_ticket_workflow():
    db = TestingSessionLocal()
    data = seed(db)
    db.close()

    # 1. lookups
    r = client.get("/api/tickets/meta/lookups")
    assert r.status_code == 200, r.text
    body = r.json()
    assert len(body["categories"]) >= 1 and "id" in body["categories"][0] and "name" in body["categories"][0]
    assert len(body["priorities"]) >= 1 and "id" in body["priorities"][0] and "name" in body["priorities"][0]
    assert len(body["statuses"]) >= 1 and "id" in body["statuses"][0] and "name" in body["statuses"][0]
    status_by_name = {s["name"]: s["id"] for s in body["statuses"]}
    assert "NEW" in status_by_name and "RESOLVED" in status_by_name and "REOPENED" in status_by_name

    category_id = body["categories"][0]["id"]
    priority_id = body["priorities"][0]["id"]

    # 2. customer creates ticket
    token = login("customer@example.com", "Customer123!")
    r = client.post("/api/tickets/", json={
        "subject": "Password reset issue",
        "description": "Cannot log in",
        "category_id": category_id,
        "priority_id": priority_id,
    }, headers=auth_header(token))
    assert r.status_code == 201, r.text
    ticket = r.json()
    assert ticket["ticket_number"].startswith("CS-")
    assert ticket["category"]["name"] == "Technical Issue"
    assert ticket["priority"]["name"] == "MEDIUM"
    assert ticket["status"]["name"] == "NEW"
    ticket_id = ticket["id"]
    # 3. list tickets serialized through TicketOut with status
    r = client.get("/api/tickets/", headers=auth_header(token))
    assert r.status_code == 200, r.text
    items = r.json()["items"]
    assert any(i["id"] == ticket_id for i in items)
    item = next(i for i in items if i["id"] == ticket_id)
    assert item["status"]["name"] == "NEW"

    # 3b. manager assigns ticket to agent
    manager_token = login("manager@example.com", "Manager123!")
    r = client.post(f"/api/tickets/{ticket_id}/assign", json={"agent_id": str(data["agent_profile_id"])},
                    headers=auth_header(manager_token))
    assert r.status_code == 200, r.text

    # 4. agent moves NEW -> IN_PROGRESS -> RESOLVED
    agent_token = login("agent@example.com", "Agent123!")
    r = client.post(f"/api/tickets/{ticket_id}/status", json={
        "status_id": status_by_name["IN_PROGRESS"],
    }, headers=auth_header(agent_token))
    assert r.status_code == 200, r.text

    r = client.get(f"/api/tickets/{ticket_id}", headers=auth_header(agent_token))
    assert r.json()["status"]["name"] == "IN_PROGRESS"

    r = client.post(f"/api/tickets/{ticket_id}/status", json={
        "status_id": status_by_name["RESOLVED"],
    }, headers=auth_header(agent_token))
    assert r.status_code == 200, r.text
    r = client.get(f"/api/tickets/{ticket_id}", headers=auth_header(agent_token))
    assert r.json()["status"]["name"] == "RESOLVED"
    assert r.json()["resolved_at"] is not None

    # 5. first non-internal agent comment sets first_response_at
    r = client.post(f"/api/tickets/{ticket_id}/comments", json={
        "content": "Here is the reset link",
        "is_internal": False,
    }, headers=auth_header(agent_token))
    assert r.status_code == 201, r.text
    r = client.get(f"/api/tickets/{ticket_id}", headers=auth_header(agent_token))
    assert r.json()["first_response_at"] is not None

    # 6. REOPENED clears resolved_at
    r = client.post(f"/api/tickets/{ticket_id}/status", json={
        "status_id": status_by_name["REOPENED"],
    }, headers=auth_header(agent_token))
    assert r.status_code == 200, r.text
    r = client.get(f"/api/tickets/{ticket_id}", headers=auth_header(agent_token))
    assert r.json()["status"]["name"] == "REOPENED"
    assert r.json()["resolved_at"] is None
