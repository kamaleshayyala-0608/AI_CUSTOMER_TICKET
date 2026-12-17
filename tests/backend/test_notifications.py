import threading
import uuid
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import get_db
from app.main import app
from app.models import (
    Agent,
    Customer,
    EmailNotificationHistory,
    Notification,
    Role,
    SLARecord,
    SLARule,
    Ticket,
    TicketAssignment,
    TicketAttachment,
    TicketComment,
    TicketCategory,
    TicketPriority,
    TicketStatus,
    TicketStatusHistory,
    User,
)
from app.services.auth_service import hash_password


TABLES = [
    Role.__table__,
    User.__table__,
    Customer.__table__,
    Agent.__table__,
    TicketCategory.__table__,
    TicketPriority.__table__,
    TicketStatus.__table__,
    SLARule.__table__,
    Ticket.__table__,
    TicketComment.__table__,
    TicketAttachment.__table__,
    SLARecord.__table__,
    TicketAssignment.__table__,
    TicketStatusHistory.__table__,
    Notification.__table__,
    EmailNotificationHistory.__table__,
]


def seed(db, engine):
    for table in TABLES:
        table.create(bind=engine, checkfirst=True)

    roles = {}
    for name in ["Administrator", "Manager", "Agent", "Customer"]:
        role = db.query(Role).filter(Role.name == name).first()
        if not role:
            role = Role(id=uuid.uuid4(), name=name)
            db.add(role)
            db.commit()
            db.refresh(role)
        roles[name] = role

    def mk_user(email, name, role_name, password):
        user = db.query(User).filter(User.email == email).first()
        if not user:
            user = User(
                id=uuid.uuid4(),
                email=email,
                password_hash=hash_password(password),
                full_name=name,
                role_id=roles[role_name].id,
                is_active=True,
            )
            db.add(user)
            db.commit()
            db.refresh(user)
        return user

    def mk_customer(user, name, email):
        customer = db.query(Customer).filter(Customer.user_id == user.id).first()
        if not customer:
            customer = Customer(
                id=uuid.uuid4(),
                user_id=user.id,
                name=name,
                email=email,
                account_status="active",
            )
            db.add(customer)
            db.commit()
            db.refresh(customer)
        return customer

    def mk_agent(user, name, email, employee_id):
        agent = db.query(Agent).filter(Agent.user_id == user.id).first()
        if not agent:
            agent = Agent(
                id=uuid.uuid4(),
                user_id=user.id,
                employee_id=employee_id,
                name=name,
                email=email,
                is_available=True,
            )
            db.add(agent)
            db.commit()
            db.refresh(agent)
        return agent

    admin = mk_user("admin@example.com", "Admin", "Administrator", "Admin123!")
    manager = mk_user("manager@example.com", "Manager", "Manager", "Manager123!")
    agent1 = mk_user("agent1@example.com", "Agent One", "Agent", "Agent123!")
    agent2 = mk_user("agent2@example.com", "Agent Two", "Agent", "Agent123!")
    customer1 = mk_user("customer1@example.com", "Customer One", "Customer", "Customer123!")
    customer2 = mk_user("customer2@example.com", "Customer Two", "Customer", "Customer123!")

    customer1_row = mk_customer(customer1, "Customer One", "customer1@example.com")
    customer2_row = mk_customer(customer2, "Customer Two", "customer2@example.com")
    agent1_row = mk_agent(agent1, "Agent One", "agent1@example.com", "AGT-101")
    agent2_row = mk_agent(agent2, "Agent Two", "agent2@example.com", "AGT-102")

    statuses = {}
    for name in ["NEW", "ASSIGNED", "IN_PROGRESS", "RESOLVED", "REOPENED"]:
        status = db.query(TicketStatus).filter(TicketStatus.name == name).first()
        if not status:
            status = TicketStatus(id=uuid.uuid4(), name=name)
            db.add(status)
            db.commit()
            db.refresh(status)
        statuses[name] = status

    priority = db.query(TicketPriority).filter(TicketPriority.name == "HIGH").first()
    if not priority:
        priority = TicketPriority(id=uuid.uuid4(), name="HIGH", level=3)
        db.add(priority)
        db.commit()
        db.refresh(priority)

    category = db.query(TicketCategory).filter(TicketCategory.name == "Tech").first()
    if not category:
        category = TicketCategory(id=uuid.uuid4(), name="Tech")
        db.add(category)
        db.commit()
        db.refresh(category)

    db.commit()
    return {
        "admin_id": str(admin.id),
        "manager_id": str(manager.id),
        "agent1_id": str(agent1_row.id),
        "agent2_id": str(agent2_row.id),
        "customer1_id": str(customer1_row.id),
        "customer2_id": str(customer2_row.id),
        "category_id": str(category.id),
        "priority_id": str(priority.id),
        "statuses": {name: str(status.id) for name, status in statuses.items()},
    }


def login(client, email, password):
    response = client.post("/api/auth/login", data={"username": email, "password": password})
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def create_ticket(client, token, data, subject):
    response = client.post(
        "/api/tickets/",
        json={
            "subject": subject,
            "description": "Test description",
            "category_id": data["category_id"],
            "priority_id": data["priority_id"],
        },
        headers=auth(token),
    )
    assert response.status_code == 201, response.text
    return response.json()


def list_notifications(client, token):
    response = client.get("/api/notifications/", headers=auth(token))
    assert response.status_code == 200, response.text
    return response.json()


def unread_count(client, token):
    response = client.get("/api/notifications/unread-count", headers=auth(token))
    assert response.status_code == 200, response.text
    return response.json()["count"]


def receive_with_timeout(websocket, timeout=5):
    result = {}

    def receiver():
        try:
            result["message"] = websocket.receive_json()
        except Exception as exc:
            result["error"] = exc

    thread = threading.Thread(target=receiver, daemon=True)
    thread.start()
    thread.join(timeout)
    assert not thread.is_alive(), "Timed out waiting for websocket notification"
    if "error" in result:
        raise result["error"]
    return result["message"]


@pytest.fixture
def env():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        db = TestingSessionLocal()
        data = seed(db, engine)
        db.close()
        yield SimpleNamespace(
            client=client,
            data=data,
            login=lambda email, password: login(client, email, password),
        )
    app.dependency_overrides.clear()


def test_ticket_created_notifies_customer_and_managers_only(env):
    client = env.client
    data = env.data
    customer_token = env.login("customer1@example.com", "Customer123!")
    ticket = create_ticket(client, customer_token, data, "Printer is jammed")

    customer_notifications = list_notifications(client, customer_token)
    assert any(
        notification["type"] == "ticket_created"
        and notification["ticket_id"] == ticket["id"]
        for notification in customer_notifications
    )

    manager_token = env.login("manager@example.com", "Manager123!")
    manager_notifications = list_notifications(client, manager_token)
    assert any(
        notification["type"] == "ticket_created"
        and notification["ticket_id"] == ticket["id"]
        for notification in manager_notifications
    )

    agent_token = env.login("agent1@example.com", "Agent123!")
    agent_notifications = list_notifications(client, agent_token)
    assert not any(
        notification.get("ticket_id") == ticket["id"] for notification in agent_notifications
    )

    customer2_token = env.login("customer2@example.com", "Customer123!")
    customer2_notifications = list_notifications(client, customer2_token)
    assert not any(
        notification.get("ticket_id") == ticket["id"]
        for notification in customer2_notifications
    )


def test_assignment_and_reassignment_notifications(env):
    client = env.client
    data = env.data
    admin_token = env.login("admin@example.com", "Admin123!")
    customer1_token = env.login("customer1@example.com", "Customer123!")
    customer2_token = env.login("customer2@example.com", "Customer123!")
    agent1_token = env.login("agent1@example.com", "Agent123!")
    agent2_token = env.login("agent2@example.com", "Agent123!")

    ticket1 = create_ticket(client, customer1_token, data, "Assignment test")
    response = client.post(
        f"/api/tickets/{ticket1['id']}/assign",
        json={"agent_id": data["agent1_id"]},
        headers=auth(admin_token),
    )
    assert response.status_code == 200, response.text

    def ticket_ids(token):
        return {
            notification.get("ticket_id")
            for notification in list_notifications(client, token)
            if notification.get("ticket_id")
        }

    assert ticket1["id"] in ticket_ids(agent1_token)
    assert ticket1["id"] in ticket_ids(customer1_token)
    assert ticket1["id"] not in ticket_ids(agent2_token)

    ticket2 = create_ticket(client, customer2_token, data, "Other agent ticket")
    response = client.post(
        f"/api/tickets/{ticket2['id']}/assign",
        json={"agent_id": data["agent1_id"]},
        headers=auth(admin_token),
    )
    assert response.status_code == 200, response.text
    assert ticket2["id"] not in ticket_ids(agent2_token)

    response = client.post(
        f"/api/tickets/{ticket1['id']}/assign",
        json={"agent_id": data["agent2_id"]},
        headers=auth(admin_token),
    )
    assert response.status_code == 200, response.text

    agent2_notifications = list_notifications(client, agent2_token)
    assert any(
        notification["type"] == "ticket_reassigned"
        and notification["ticket_id"] == ticket1["id"]
        for notification in agent2_notifications
    )
    agent1_notifications = list_notifications(client, agent1_token)
    assert any(
        notification["type"] == "ticket_reassigned"
        and notification["ticket_id"] == ticket1["id"]
        for notification in agent1_notifications
    )


def test_mark_read_isolation_and_unread_counts(env):
    client = env.client
    data = env.data
    customer1_token = env.login("customer1@example.com", "Customer123!")
    customer2_token = env.login("customer2@example.com", "Customer123!")

    ticket1 = create_ticket(client, customer1_token, data, "Read isolation one")
    ticket2 = create_ticket(client, customer2_token, data, "Read isolation two")

    def notification_for(token, ticket_id):
        matches = [
            notification
            for notification in list_notifications(client, token)
            if notification.get("ticket_id") == ticket_id
            and notification["type"] == "ticket_created"
        ]
        assert len(matches) == 1
        return matches[0]

    notification1 = notification_for(customer1_token, ticket1["id"])
    notification2 = notification_for(customer2_token, ticket2["id"])

    response = client.post(
        "/api/notifications/mark-read",
        json={"notification_ids": [notification1["id"], notification2["id"]]},
        headers=auth(customer1_token),
    )
    assert response.status_code == 200, response.text
    assert response.json()["marked"] == 1

    updated1 = notification_for(customer1_token, ticket1["id"])
    updated2 = notification_for(customer2_token, ticket2["id"])
    assert updated1["is_read"] is True
    assert updated1["read_at"] is not None
    assert updated2["is_read"] is False
    assert updated2["read_at"] is None

    response = client.patch(
        f"/api/notifications/{notification1['id']}/read",
        headers=auth(customer2_token),
    )
    assert response.status_code == 404

    response = client.patch("/api/notifications/mark-all-read", headers=auth(customer2_token))
    assert response.status_code == 200, response.text
    assert response.json()["marked"] == 1
    assert unread_count(client, customer1_token) == 0
    assert unread_count(client, customer2_token) == 0

    ticket3 = create_ticket(client, customer1_token, data, "Read isolation three")
    response = client.patch("/api/notifications/mark-all-read", headers=auth(customer2_token))
    assert response.status_code == 200, response.text
    assert response.json()["marked"] == 0
    assert unread_count(client, customer1_token) == 1

    updated3 = notification_for(customer1_token, ticket3["id"])
    assert updated3["is_read"] is False


def test_websocket_delivers_notification_for_connected_user(env):
    client = env.client
    data = env.data
    admin_token = env.login("admin@example.com", "Admin123!")
    customer_token = env.login("customer1@example.com", "Customer123!")
    agent1_token = env.login("agent1@example.com", "Agent123!")

    ticket = create_ticket(client, customer_token, data, "Websocket test")
    with client.websocket_connect(
        f"/api/notifications/ws?token={agent1_token}"
    ) as websocket:
        connected = websocket.receive_json()
        assert connected["type"] == "connected"

        response = client.post(
            f"/api/tickets/{ticket['id']}/assign",
            json={"agent_id": data["agent1_id"]},
            headers=auth(admin_token),
        )
        assert response.status_code == 200, response.text

        message = receive_with_timeout(websocket)
        assert message["type"] == "notification"
        assert message["notification"]["ticket_id"] == ticket["id"]
        assert message["notification"]["type"] == "ticket_assigned"