"""SLA evaluation: AT_RISK and BREACHED via real SLAService.evaluate_all()."""
import uuid
from datetime import datetime, timezone, timedelta

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.services.sla_service import SLAService
from app.models import (
    Role, User, Customer, Agent, TicketCategory, TicketPriority,
    TicketStatus, Ticket, SLARule, SLARecord,
)

engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(bind=engine)


def _seed(db):
    roles = {}
    for name in ["Administrator", "Agent"]:
        r = Role(id=uuid.uuid4(), name=name)
        db.add(r); db.commit(); db.refresh(r)
        roles[name] = r

    def mk_user(email, password, name, role_name):
        u = User(id=uuid.uuid4(), email=email, password_hash="x",
                 full_name=name, role_id=roles[role_name].id, is_active=True)
        db.add(u); db.commit(); db.refresh(u)
        return u

    admin = mk_user("admin@example.com", "Admin123!", "Admin", "Administrator")
    agent_user = mk_user("agent@example.com", "Agent123!", "Agent", "Agent")

    db.add(Customer(id=uuid.uuid4(), user_id=admin.id, name="Admin", email="admin@example.com"))
    db.add(Customer(id=uuid.uuid4(), user_id=agent_user.id, name="Agent", email="agent@example.com"))
    agent = Agent(id=uuid.uuid4(), user_id=agent_user.id, employee_id="AGT-1",
                  name="Agent One", email="agent@example.com", is_available=True)
    db.add(agent); db.commit(); db.refresh(agent)

    statuses = {}
    for name in ["NEW", "IN_PROGRESS", "RESOLVED"]:
        s = TicketStatus(id=uuid.uuid4(), name=name)
        db.add(s); db.commit(); db.refresh(s)
        statuses[name] = s
    p = TicketPriority(id=uuid.uuid4(), name="HIGH", level=3)
    db.add(p); db.commit(); db.refresh(p)
    cat = TicketCategory(id=uuid.uuid4(), name="Tech")
    db.add(cat); db.commit(); db.refresh(cat)

    now = datetime.now(timezone.utc)

    breached_rule = SLARule(id=uuid.uuid4(), priority_id=p.id,
                            response_target_minutes=60,
                            resolution_target_minutes=120,
                            escalation_threshold_minutes=30)
    db.add(breached_rule); db.commit(); db.refresh(breached_rule)
    breached_ticket = Ticket(
        id=uuid.uuid4(), ticket_number="CS-BREACHED", customer_id=admin.id,
        category_id=cat.id, priority_id=p.id, status_id=statuses["NEW"].id,
        assigned_agent_id=agent.id, subject="Breached", description="d",
        created_at=now - timedelta(hours=5),
    )
    db.add(breached_ticket); db.commit(); db.refresh(breached_ticket)
    db.add(SLARecord(
        id=uuid.uuid4(), ticket_id=breached_ticket.id, sla_rule_id=breached_rule.id,
        response_deadline=now - timedelta(minutes=30),
        resolution_deadline=now - timedelta(minutes=5),
        sla_status="ON_TRACK",
    ))

    at_risk_rule = SLARule(id=uuid.uuid4(), priority_id=p.id,
                           response_target_minutes=60,
                           resolution_target_minutes=1440,
                           escalation_threshold_minutes=60)
    db.add(at_risk_rule); db.commit(); db.refresh(at_risk_rule)
    at_risk_ticket = Ticket(
        id=uuid.uuid4(), ticket_number="CS-ATRISK", customer_id=admin.id,
        category_id=cat.id, priority_id=p.id, status_id=statuses["NEW"].id,
        assigned_agent_id=agent.id, subject="At Risk", description="d",
        created_at=now - timedelta(hours=20),
    )
    db.add(at_risk_ticket); db.commit(); db.refresh(at_risk_ticket)
    db.add(SLARecord(
        id=uuid.uuid4(), ticket_id=at_risk_ticket.id, sla_rule_id=at_risk_rule.id,
        response_deadline=now + timedelta(minutes=1000),
        resolution_deadline=now + timedelta(minutes=30),
        sla_status="ON_TRACK",
    ))

    on_track_rule = SLARule(id=uuid.uuid4(), priority_id=p.id,
                            response_target_minutes=60,
                            resolution_target_minutes=10080,
                            escalation_threshold_minutes=60)
    db.add(on_track_rule); db.commit(); db.refresh(on_track_rule)
    on_track_ticket = Ticket(
        id=uuid.uuid4(), ticket_number="CS-ONTRAK", customer_id=admin.id,
        category_id=cat.id, priority_id=p.id, status_id=statuses["NEW"].id,
        assigned_agent_id=agent.id, subject="On Track", description="d",
        created_at=now - timedelta(minutes=10),
    )
    db.add(on_track_ticket); db.commit(); db.refresh(on_track_ticket)
    db.add(SLARecord(
        id=uuid.uuid4(), ticket_id=on_track_ticket.id, sla_rule_id=on_track_rule.id,
        response_deadline=now + timedelta(hours=2),
        resolution_deadline=now + timedelta(days=6),
        sla_status="ON_TRACK",
    ))

    db.commit()
    return {
        "breached_id": str(breached_ticket.id),
        "at_risk_id": str(at_risk_ticket.id),
        "on_track_id": str(on_track_ticket.id),
    }


def test_sla_evaluate_at_risk_and_breached():
    tables = [
        Role.__table__, User.__table__, Customer.__table__, Agent.__table__,
        TicketCategory.__table__, TicketPriority.__table__, TicketStatus.__table__,
        SLARule.__table__, Ticket.__table__, SLARecord.__table__,
    ]
    for t in tables:
        t.create(bind=engine, checkfirst=True)

    db = TestingSessionLocal()
    ids = _seed(db)
    svc = SLAService(db)
    results = svc.evaluate_all()
    db.close()

    by_ticket = {r["ticket_id"]: r["sla_status"] for r in results}
    assert by_ticket[ids["breached_id"]] == "BREACHED", by_ticket
    assert by_ticket[ids["at_risk_id"]] == "AT_RISK", by_ticket
    assert by_ticket[ids["on_track_id"]] == "ON_TRACK", by_ticket
