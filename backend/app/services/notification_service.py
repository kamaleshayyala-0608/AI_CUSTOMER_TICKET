import uuid
from datetime import datetime, timezone
from typing import Optional, List

from app.repositories.ai import (
    AIConversationRepository, AIMessageRepository, AIFeedbackRepository, NotificationRepository
)
from app.models import AIConversation, AIMessage, AIFeedback, Notification
from app.services.ai_service import AIService


class NotificationService:
    def __init__(self, db):
        self.db = db
        self.notification_repo = NotificationRepository(db)

    def create(self, user_id=None, customer_id=None, type=None, title=None, content=None) -> Notification:
        n = Notification(
            id=uuid.uuid4(),
            user_id=user_id,
            customer_id=customer_id,
            type=type,
            title=title,
            content=content,
        )
        return self.notification_repo.create(n)

    def notify_ticket_created(self, ticket, customer):
        self.create(
            customer_id=customer.id,
            type="ticket_created",
            title=f"Ticket {ticket.ticket_number} created",
            content=f"Your support ticket '{ticket.subject}' has been created.",
        )

    def notify_ticket_assigned(self, ticket, agent, customer):
        # notify agent
        self.create(
            user_id=agent.user_id,
            type="ticket_assigned",
            title=f"Ticket {ticket.ticket_number} assigned",
            content=f"You have been assigned to ticket '{ticket.subject}'.",
        )
        # notify customer
        self.create(
            customer_id=customer.id,
            type="ticket_assigned",
            title=f"Ticket {ticket.ticket_number} assigned",
            content=f"Your ticket '{ticket.subject}' has been assigned to {agent.name}.",
        )

    def notify_sla_at_risk(self, ticket, agent=None):
        self.create(
            user_id=agent.user_id if agent and agent.user_id else None,
            type="sla_at_risk",
            title=f"SLA at risk: {ticket.ticket_number}",
            content=f"Ticket '{ticket.subject}' is approaching its SLA deadline.",
        )

    def notify_sla_breached(self, ticket, agent=None, manager_user_id=None):
        self.create(
            user_id=agent.user_id if agent and agent.user_id else None,
            type="sla_breached",
            title=f"SLA breached: {ticket.ticket_number}",
            content=f"Ticket '{ticket.subject}' has breached its SLA deadline.",
        )
        if manager_user_id:
            self.create(
                user_id=manager_user_id,
                type="sla_breached",
                title=f"SLA breached (escalation): {ticket.ticket_number}",
                content=f"Ticket '{ticket.subject}' has breached SLA and requires escalation.",
            )

    def notify_ticket_resolved(self, ticket, customer):
        self.create(
            customer_id=customer.id,
            type="ticket_resolved",
            title=f"Ticket {ticket.ticket_number} resolved",
            content=f"Your ticket '{ticket.subject}' has been marked resolved. Please provide feedback.",
        )

    def request_feedback(self, ticket, customer):
        self.create(
            customer_id=customer.id,
            type="feedback_request",
            title=f"Feedback for {ticket.ticket_number}",
            content=f"Was your issue with ticket '{ticket.subject}' resolved?",
        )
