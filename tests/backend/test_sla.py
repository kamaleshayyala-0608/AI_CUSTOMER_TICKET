from datetime import datetime, timezone, timedelta
from unittest.mock import MagicMock
from app.services.sla_service import SLAService


def test_sla_evaluate_breached():
    db = MagicMock()
    svc = SLAService(db)

    ticket = MagicMock()
    ticket.resolved_at = None
    ticket.closed_at = None
    ticket.id = "t1"
    ticket.ticket_number = "CS-100001"
    ticket.sla_status = None
    ticket.status = MagicMock()
    ticket.status.name = "NEW"

    record = MagicMock()
    record.breach_at = None
    record.resolution_deadline = datetime.now(timezone.utc) - timedelta(minutes=5)
    record.sla_status = "ON_TRACK"
    record.sla_rule_id = None
    db.query.return_value.filter.return_value.first.return_value = record
    db.query.return_value.filter.return_value.all.return_value = [ticket]

    results = svc.evaluate_all()
    assert results[0]["sla_status"] == "BREACHED"
