from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any

from app.repositories.sla import SLARecordRepository, SLARuleRepository
from app.repositories.ticket import TicketRepository
from app.repositories.ai import AIConversationRepository, AIFeedbackRepository, AIMessageRepository
from app.models import SLARecord, Ticket, AIConversation, AIFeedback, AIMessage, Agent
from app.services.webhook_service import WebhookService


class SLAService:
    def __init__(self, db):
        self.db = db
        self.sla_record_repo = SLARecordRepository(db)
        self.sla_rule_repo = SLARuleRepository(db)
        self.ticket_repo = TicketRepository(db)
        self.conv_repo = AIConversationRepository(db)
        self.feedback_repo = AIFeedbackRepository(db)
        self.message_repo = AIMessageRepository(db)

    def evaluate_all(self) -> List[Dict[str, Any]]:
        """Evaluate SLA status for all open tickets. Returns list of changed records."""
        results = []
        # Fetch tickets that are not resolved/closed
        tickets = self.db.query(Ticket).filter(
            Ticket.status_id.isnot(None),
            Ticket.resolved_at.is_(None),
            Ticket.closed_at.is_(None),
        ).all()
        for t in tickets:
            status = self._evaluate_ticket(t)
            results.append({"ticket_id": str(t.id), "ticket_number": t.ticket_number, "sla_status": status})
        return results

    def _evaluate_ticket(self, ticket: Ticket) -> str:
        record = self.sla_record_repo.get_by_ticket(ticket.id)
        if not record:
            return "ON_TRACK"
        now = datetime.now(timezone.utc)
        status = "ON_TRACK"
        if ticket.resolved_at or ticket.closed_at:
            status = "COMPLETED"
        elif record.breach_at:
            status = "BREACHED"
        else:
            resolution_deadline = record.resolution_deadline
            # SQLite stores timezone-aware datetimes as naive; normalize for comparison.
            if resolution_deadline is not None and resolution_deadline.tzinfo is None:
                resolution_deadline = resolution_deadline.replace(tzinfo=timezone.utc)
            if resolution_deadline and now > resolution_deadline:
                status = "BREACHED"
                record.breach_at = now
            elif resolution_deadline:
                rule = self.sla_rule_repo.get_by_id(record.sla_rule_id) if record.sla_rule_id else None
                threshold = rule.escalation_threshold_minutes if rule else 60
                remaining = resolution_deadline - now
                if remaining <= timedelta(minutes=threshold):
                    status = "AT_RISK"
        previous = record.sla_status
        record.sla_status = status
        ticket.sla_status = status
        self.db.commit()

        # Emit n8n webhooks on status transitions
        if status != previous:
            agent = None
            if ticket.assigned_agent_id:
                agent = self.db.query(Agent).filter(
                    Agent.id == ticket.assigned_agent_id
                ).first()
            webhook = WebhookService()
            if status == "AT_RISK":
                webhook.sla_at_risk(ticket, agent)
            elif status == "BREACHED":
                webhook.sla_breached(ticket, agent)
        return status

    def get_at_risk(self) -> List[SLARecord]:
        return self.sla_record_repo.get_by_status("AT_RISK")

    def get_breached(self) -> List[SLARecord]:
        return self.sla_record_repo.get_by_status("BREACHED")


class AIAnalyticsService:
    def __init__(self, db):
        self.db = db
        self.conv_repo = AIConversationRepository(db)
        self.feedback_repo = AIFeedbackRepository(db)
        self.message_repo = AIMessageRepository(db)

    def metrics(self) -> Dict[str, Any]:
        total_convs = self.db.query(AIConversation).count()
        total_msgs = self.db.query(AIMessage).count()
        ai_responses = self.db.query(AIMessage).filter(AIMessage.role == "assistant").count()
        escalated = self.db.query(AIConversation).filter(AIConversation.escalated == True).count()  # noqa
        feedback = self.db.query(AIFeedback).all()
        confirmed = sum(1 for f in feedback if f.resolved is True)
        negative = sum(1 for f in feedback if f.helpful is False)
        return {
            "total_conversations": total_convs,
            "total_messages": total_msgs,
            "ai_responses": ai_responses,
            "human_escalations": escalated,
            "customer_confirmed_resolutions": confirmed,
            "negative_feedback": negative,
        }
