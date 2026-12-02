import uuid
from datetime import datetime, timezone, timedelta
from typing import Optional

import sqlalchemy as sa
from app.repositories.ticket import TicketRepository
from app.repositories.sla import SLARuleRepository, SLARecordRepository
from app.repositories.ticket_related import TicketStatusHistoryRepository, TicketAssignmentRepository
from app.models import Ticket, SLARecord, TicketStatus, TicketPriority, TicketStatusHistory, TicketAssignment


class TicketService:
    def __init__(self, db):
        self.db = db
        self.ticket_repo = TicketRepository(db)
        self.sla_rule_repo = SLARuleRepository(db)
        self.sla_record_repo = SLARecordRepository(db)
        self.history_repo = TicketStatusHistoryRepository(db)
        self.assignment_repo = TicketAssignmentRepository(db)

    def generate_ticket_number(self) -> str:
        dialect = getattr(getattr(self.db, "bind", None), "dialect", None)
        if dialect is not None and getattr(dialect, "name", "") == "postgresql":
            try:
                row = self.db.execute(sa.text("SELECT nextval('ticket_number_seq')")).scalar()
                if row is not None:
                    return f"CS-{int(row)}"
            except Exception:
                self.db.rollback()
        # Fallback (SQLite / dev): pick the next free numeric suffix.
        try:
            rows = self.db.query(Ticket.ticket_number).all()
        except Exception:
            rows = []
        nums = []
        for (tn,) in rows:
            if tn and tn.startswith("CS-"):
                try:
                    nums.append(int(tn.split("-")[1]))
                except Exception:
                    pass
        num = max(nums) + 1 if nums else 100001
        return f"CS-{num}"

    def create_ticket(self, customer_id, data, assigned_agent_id=None, ai_conversation_id=None,
                      ai_summary=None, suggested_category=None, suggested_priority=None, source="customer"):
        ticket_number = self.generate_ticket_number()
        status_id = uuid.UUID(data["status_id"]) if data.get("status_id") else None
        if not status_id:
            default_status = (
                self.db.query(TicketStatus).filter(TicketStatus.name == "NEW").first()
            )
            status_id = default_status.id if default_status else None
        ticket = Ticket(
            id=uuid.uuid4(),
            ticket_number=ticket_number,
            customer_id=customer_id,
            category_id=uuid.UUID(data["category_id"]) if data.get("category_id") else None,
            priority_id=uuid.UUID(data["priority_id"]) if data.get("priority_id") else None,
            status_id=status_id,
            assigned_agent_id=assigned_agent_id,
            subject=data["subject"],
            description=data.get("description"),
            ai_summary=ai_summary,
            suggested_category=suggested_category,
            suggested_priority=suggested_priority,
            source=source,
        )
        self.ticket_repo.create(ticket)

        # Initialize SLA record
        self._initialize_sla(ticket)

        # Create initial status history
        if status_id:
            self.history_repo.create(
                TicketStatusHistory(
                    id=uuid.uuid4(),
                    ticket_id=ticket.id,
                    to_status_id=status_id,
                    changed_at=datetime.now(timezone.utc),
                )
            )

        # Create initial assignment if agent assigned
        if assigned_agent_id:
            self.assignment_repo.create(
                TicketAssignment(
                    id=uuid.uuid4(),
                    ticket_id=ticket.id,
                    assigned_agent_id=assigned_agent_id,
                    assigned_at=datetime.now(timezone.utc),
                )
            )

        return ticket

    def _initialize_sla(self, ticket: Ticket):
        rule = None
        if ticket.priority_id:
            rule = self.sla_rule_repo.get_by_priority(ticket.priority_id)
        now = datetime.now(timezone.utc)
        response_deadline = None
        resolution_deadline = None
        if rule:
            response_deadline = now + timedelta(minutes=rule.response_target_minutes)
            resolution_deadline = now + timedelta(minutes=rule.resolution_target_minutes)
        record = SLARecord(
            id=uuid.uuid4(),
            ticket_id=ticket.id,
            sla_rule_id=rule.id if rule else None,
            response_deadline=response_deadline,
            resolution_deadline=resolution_deadline,
            sla_status="ON_TRACK",
        )
        self.sla_record_repo.create(record)

        # Update ticket deadlines
        ticket.sla_response_deadline = response_deadline
        ticket.sla_resolution_deadline = resolution_deadline
        ticket.sla_status = "ON_TRACK"
        self.db.commit()

    def calculate_sla_status(self, ticket: Ticket):
        """Compute SLA status for a ticket and update records."""
        record = self.sla_record_repo.get_by_ticket(ticket.id)
        if not record:
            return
        now = datetime.now(timezone.utc)
        status = "ON_TRACK"

        if ticket.resolved_at or ticket.closed_at:
            status = "COMPLETED"
        elif record.breach_at:
            status = "BREACHED"
        else:
            # Check at-risk vs breached based on resolution deadline
            if record.resolution_deadline and now > record.resolution_deadline:
                status = "BREACHED"
                record.breach_at = now
            elif record.resolution_deadline:
                # at risk if within escalation threshold or close to deadline
                remaining = record.resolution_deadline - now
                if rule := self.sla_rule_repo.get_by_id(record.sla_rule_id) if record.sla_rule_id else None:
                    threshold = rule.escalation_threshold_minutes or 60
                    if remaining <= timedelta(minutes=threshold):
                        status = "AT_RISK"

        record.sla_status = status
        ticket.sla_status = status
        self.db.commit()
        return status
