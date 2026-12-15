"""SLA monitoring service for automatic deadline checking and notifications.

This service can be run as a scheduled task (via FastAPI background tasks,
n8n workflow, or a dedicated worker) to monitor ticket SLA deadlines.
"""
from datetime import datetime, timezone, timedelta
from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.models import Ticket, SLARecord, TicketStatus, Agent, User, Role
from app.services.notification_service import NotificationService
from app.repositories.ticket import TicketRepository
from app.repositories.sla import SLARecordRepository
from app.core.config import settings


class SLAMonitoringService:
    """Service for monitoring SLA deadlines and sending notifications."""

    def __init__(self, db: Session):
        self.db = db
        self.notification_service = NotificationService(db)

    def _get_managers(self) -> List[User]:
        """Get all active managers and administrators."""
        return (
            self.db.query(User)
            .join(User.role)
            .filter(Role.name.in_(["Manager", "Administrator"]))
            .filter(User.is_active == True)
            .all()
        )

    def check_sla_deadlines(self) -> dict:
        """
        Check all active tickets for SLA deadlines and send notifications.

        Returns:
            dict with counts of actions taken.
        """
        results = {
            "approaching_24h": 0,
            "approaching_4h": 0,
            "approaching_1h": 0,
            "breached": 0,
            "errors": 0,
        }

        # Get all tickets that are not resolved or closed
        active_statuses = ["NEW", "ASSIGNED", "IN_PROGRESS", "WAITING_FOR_CUSTOMER", "REOPENED"]
        active_status_ids = (
            self.db.query(TicketStatus.id)
            .filter(TicketStatus.name.in_(active_statuses))
            .all()
        )
        active_status_ids = [s.id for s in active_status_ids]

        tickets = (
            self.db.query(Ticket)
            .filter(Ticket.status_id.in_(active_status_ids))
            .all()
        )

        managers = self._get_managers()
        manager_user_ids = [m.id for m in managers]

        now = datetime.now(timezone.utc)

        for ticket in tickets:
            sla_record = ticket.sla_record
            if not sla_record or not sla_record.resolution_deadline:
                continue

            deadline = sla_record.resolution_deadline
            time_remaining = deadline - now
            hours_remaining = time_remaining.total_seconds() / 3600

            # Check if already breached
            if sla_record.sla_status == "BREACHED":
                continue

            # Check for breach
            if hours_remaining <= 0:
                self._handle_breach(ticket, sla_record, managers)
                results["breached"] += 1
                continue

            # Check approaching deadlines
            agent = ticket.assigned_agent
            if not agent:
                continue

            # 24h warning
            if 23.5 < hours_remaining <= 24.5:
                if not self._already_notified(ticket, "SLA_APPROACHING_24H"):
                    self.notification_service.notify_sla_approaching(
                        ticket, agent, 24, manager_user_ids
                    )
                    results["approaching_24h"] += 1

            # 4h warning
            elif 3.5 < hours_remaining <= 4.5:
                if not self._already_notified(ticket, "SLA_APPROACHING_4H"):
                    self.notification_service.notify_sla_approaching(
                        ticket, agent, 4, manager_user_ids
                    )
                    results["approaching_4h"] += 1

            # 1h warning
            elif 0.5 < hours_remaining <= 1.5:
                if not self._already_notified(ticket, "SLA_APPROACHING_1H"):
                    self.notification_service.notify_sla_approaching(
                        ticket, agent, 1, manager_user_ids
                    )
                    results["approaching_1h"] += 1

        return results

    def _already_notified(self, ticket: Ticket, notification_type: str) -> bool:
        """Check if a notification of this type was already sent for this ticket recently."""
        from app.repositories.ai import EmailNotificationHistoryRepository
        from datetime import timedelta

        repo = EmailNotificationHistoryRepository(self.db)
        recent = repo.get_recent_reminders(ticket.id, notification_type, hours=2)
        return len(recent) > 0

    def _handle_breach(self, ticket: Ticket, sla_record: SLARecord, managers: List[User]):
        """Handle SLA breach for a ticket."""
        # Update SLA record
        sla_record.sla_status = "BREACHED"
        sla_record.breach_at = datetime.now(timezone.utc)
        self.db.commit()

        # Get manager user IDs
        manager_user_ids = [m.id for m in managers]

        # Send breach notification
        agent = ticket.assigned_agent
        self.notification_service.notify_sla_breached(ticket, agent, manager_user_ids[0] if manager_user_ids else None)

    def get_sla_approaching_tickets(self, hours: int = 24) -> List[Ticket]:
        """Get tickets with SLA deadlines approaching within specified hours."""
        now = datetime.now(timezone.utc)
        cutoff = now + timedelta(hours=hours)

        active_statuses = ["NEW", "ASSIGNED", "IN_PROGRESS", "WAITING_FOR_CUSTOMER", "REOPENED"]
        active_status_ids = (
            self.db.query(TicketStatus.id)
            .filter(TicketStatus.name.in_(active_statuses))
            .all()
        )
        active_status_ids = [s.id for s in active_status_ids]

        return (
            self.db.query(Ticket)
            .join(SLARecord, SLARecord.ticket_id == Ticket.id)
            .filter(Ticket.status_id.in_(active_status_ids))
            .filter(SLARecord.resolution_deadline != None)
            .filter(SLARecord.resolution_deadline <= cutoff)
            .filter(SLARecord.resolution_deadline > now)
            .filter(SLARecord.sla_status != "BREACHED")
            .all()
        )

    def get_sla_breached_tickets(self) -> List[Ticket]:
        """Get tickets with breached SLA."""
        active_statuses = ["NEW", "ASSIGNED", "IN_PROGRESS", "WAITING_FOR_CUSTOMER", "REOPENED"]
        active_status_ids = (
            self.db.query(TicketStatus.id)
            .filter(TicketStatus.name.in_(active_statuses))
            .all()
        )
        active_status_ids = [s.id for s in active_status_ids]

        return (
            self.db.query(Ticket)
            .join(SLARecord, SLARecord.ticket_id == Ticket.id)
            .filter(Ticket.status_id.in_(active_status_ids))
            .filter(SLARecord.sla_status == "BREACHED")
            .all()
        )

    def evaluate_and_create_sla_record(self, ticket: Ticket) -> Optional[SLARecord]:
        """Create or update SLA record for a ticket based on priority/category rules."""
        # Find matching SLA rule
        sla_rule = (
            self.db.query(SLARule)
            .filter(SLARule.priority_id == ticket.priority_id)
            .filter(SLARule.is_active == True)
            .first()
        )

        if not sla_rule:
            return None

        now = datetime.now(timezone.utc)
        response_deadline = now + timedelta(minutes=sla_rule.response_target_minutes)
        resolution_deadline = now + timedelta(minutes=sla_rule.resolution_target_minutes)

        # Check if SLA record already exists
        existing = (
            self.db.query(SLARecord)
            .filter(SLARecord.ticket_id == ticket.id)
            .first()
        )

        if existing:
            existing.sla_rule_id = sla_rule.id
            existing.response_deadline = response_deadline
            existing.resolution_deadline = resolution_deadline
            existing.sla_status = "ON_TRACK"
            existing.breach_at = None
            self.db.commit()
            return existing

        sla_record = SLARecord(
            id=UUID(),
            ticket_id=ticket.id,
            sla_rule_id=sla_rule.id,
            response_deadline=response_deadline,
            resolution_deadline=resolution_deadline,
            sla_status="ON_TRACK",
        )
        self.db.add(sla_record)
        self.db.commit()
        self.db.refresh(sla_record)
        return sla_record