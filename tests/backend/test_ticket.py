import uuid
from datetime import datetime, timezone, timedelta
from unittest.mock import MagicMock
from app.services.ticket_service import TicketService


def test_ticket_number_generation():
    db = MagicMock()
    db.query.return_value.order_by.return_value.first.return_value = None
    svc = TicketService(db)
    assert svc.generate_ticket_number() == "CS-100001"

    last = MagicMock()
    last.ticket_number = "CS-100005"
    db.query.return_value.order_by.return_value.first.return_value = last
    assert svc.generate_ticket_number() == "CS-100006"


def test_sla_status_calculation():
    db = MagicMock()
    svc = TicketService(db)
    now = datetime.now(timezone.utc)
    rule_id = uuid.uuid4()
    rule = MagicMock()
    rule.escalation_threshold_minutes = 60

    def make_record(resolution_deadline, breach_at=None, resolved_at=None, sla_rule_id=rule_id):
        ticket = MagicMock()
        ticket.resolved_at = resolved_at
        ticket.closed_at = None
        record = MagicMock()
        record.breach_at = breach_at
        record.resolution_deadline = resolution_deadline
        record.sla_rule_id = sla_rule_id
        return ticket, record

    # BREACHED: deadline passed
    t, r = make_record(now - timedelta(minutes=10))
    db.query.return_value.filter.return_value.first.side_effect = None
    db.query.return_value.filter.return_value.first.return_value = r
    assert svc.calculate_sla_status(t) == "BREACHED"

    # AT_RISK: deadline within threshold (need rule)
    t, r = make_record(now + timedelta(minutes=10))
    db.query.return_value.filter.return_value.first.side_effect = [r, rule]
    assert svc.calculate_sla_status(t) == "AT_RISK"

    # ON_TRACK: deadline far away
    t, r = make_record(now + timedelta(days=7))
    db.query.return_value.filter.return_value.first.side_effect = [r, rule]
    assert svc.calculate_sla_status(t) == "ON_TRACK"

    # COMPLETED: resolved
    t, r = make_record(now - timedelta(minutes=10), resolved_at=now)
    db.query.return_value.filter.return_value.first.side_effect = None
    db.query.return_value.filter.return_value.first.return_value = r
    assert svc.calculate_sla_status(t) == "COMPLETED"
