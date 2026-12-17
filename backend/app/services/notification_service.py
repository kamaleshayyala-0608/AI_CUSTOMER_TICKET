import logging
import uuid
from typing import List, Optional

from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.models import (
    Agent,
    Customer,
    EmailNotificationHistory,
    Notification,
    Role,
    User,
)
from app.repositories.ai import (
    EmailNotificationHistoryRepository,
    NotificationRepository,
)
from app.schemas.notifications import NotificationOut
from app.services.email_service import email_service
from app.services.websocket_manager import notification_manager

logger = logging.getLogger("css.notification")


class NotificationService:
    def __init__(self, db):
        self.db = db
        self.notification_repo = NotificationRepository(db)
        self.email_history_repo = EmailNotificationHistoryRepository(db)

    def _recipient_ids(self, user_id: Optional[uuid.UUID] = None, customer_id: Optional[uuid.UUID] = None) -> List[uuid.UUID]:
        recipient_ids: List[uuid.UUID] = []
        if user_id:
            recipient_ids.append(user_id)
        if customer_id:
            customer = self.db.query(Customer).filter(Customer.id == customer_id).first()
            if customer and customer.user_id and customer.user_id not in recipient_ids:
                recipient_ids.append(customer.user_id)
        return recipient_ids

    def _publish(self, notification: Notification) -> None:
        recipient_ids = self._recipient_ids(notification.user_id, notification.customer_id)
        if not recipient_ids:
            return
        payload = NotificationOut.model_validate(notification).model_dump(mode="json")
        for recipient_id in recipient_ids:
            notification_manager.publish(recipient_id, {"type": "notification", "notification": payload})

    def _notify(
        self,
        ticket,
        notification_type: str,
        title: str,
        content: str,
        user_id: Optional[uuid.UUID] = None,
        customer_id: Optional[uuid.UUID] = None,
        reminder_interval: Optional[str] = None,
    ) -> Optional[Notification]:
        recipient_id = user_id or customer_id
        if not recipient_id:
            return None
        dedup_key = f"{ticket.id}|{notification_type}|{recipient_id}|{reminder_interval or ''}"
        return self.create(
            user_id=user_id,
            customer_id=customer_id,
            ticket_id=ticket.id,
            type=notification_type,
            title=title,
            content=content,
            dedup_key=dedup_key,
        )

    def _manager_user_ids(self) -> List[uuid.UUID]:
        return [
            manager.id
            for manager in self.db.query(User)
            .join(User.role)
            .filter(Role.name.in_(["Manager", "Administrator"]))
            .filter(User.is_active == True)
            .all()
        ]

    def _generate_idempotency_key(self, ticket_id: uuid.UUID, notification_type: str, reminder_interval: str = None) -> str:
        """Generate a unique key to prevent duplicate notifications."""
        parts = [str(ticket_id), notification_type]
        if reminder_interval:
            parts.append(reminder_interval)
        return "|".join(parts)

    def _record_email_sent(
        self,
        ticket_id: uuid.UUID,
        recipient_email: str,
        notification_type: str,
        email_subject: str,
        trigger_event: str,
        delivery_status: str,
        recipient_user_id: Optional[uuid.UUID] = None,
        failure_reason: str = None,
        reminder_interval: str = None,
    ) -> EmailNotificationHistory:
        """Record an email notification in history."""
        idempotency_key = self._generate_idempotency_key(ticket_id, notification_type, reminder_interval)
        record = EmailNotificationHistory(
            id=uuid.uuid4(),
            ticket_id=ticket_id,
            recipient_email=recipient_email,
            recipient_user_id=recipient_user_id,
            notification_type=notification_type,
            email_subject=email_subject,
            trigger_event=trigger_event,
            delivery_status=delivery_status,
            failure_reason=failure_reason,
            reminder_interval=reminder_interval,
            idempotency_key=idempotency_key,
        )
        return self.email_history_repo.create(record)

    def _send_email_with_tracking(
        self,
        ticket,
        to_emails: List[str],
        notification_type: str,
        email_subject: str,
        trigger_event: str,
        send_func,
        recipient_user_ids: List[uuid.UUID] = None,
        reminder_interval: str = None,
    ) -> int:
        """Send email and track history for each recipient."""
        sent_count = 0
        for i, email in enumerate(to_emails):
            idempotency_key = self._generate_idempotency_key(ticket.id, notification_type, reminder_interval)
            existing = self.email_history_repo.get_by_idempotency_key(idempotency_key)
            if existing:
                logger.info(f"Duplicate email prevented for {notification_type} (key: {idempotency_key})")
                continue

            user_id = recipient_user_ids[i] if recipient_user_ids and i < len(recipient_user_ids) else None
            try:
                success = send_func()
                self._record_email_sent(
                    ticket_id=ticket.id,
                    recipient_email=email,
                    notification_type=notification_type,
                    email_subject=email_subject,
                    trigger_event=trigger_event,
                    delivery_status="SENT" if success else "FAILED",
                    recipient_user_id=user_id,
                    failure_reason=None if success else "SMTP send failed",
                    reminder_interval=reminder_interval,
                )
                if success:
                    sent_count += 1
            except Exception as e:
                logger.error(f"Email send error for {notification_type}: {e}")
                self._record_email_sent(
                    ticket_id=ticket.id,
                    recipient_email=email,
                    notification_type=notification_type,
                    email_subject=email_subject,
                    trigger_event=trigger_event,
                    delivery_status="FAILED",
                    recipient_user_id=user_id,
                    failure_reason=str(e),
                    reminder_interval=reminder_interval,
                )
        return sent_count

    def create(
        self,
        user_id=None,
        customer_id=None,
        type=None,
        title=None,
        content=None,
        ticket_id=None,
        dedup_key: Optional[str] = None,
    ) -> Notification:
        if dedup_key:
            existing = self.notification_repo.get_by_dedup_key(dedup_key)
            if existing:
                return existing
        n = Notification(
            id=uuid.uuid4(),
            user_id=user_id,
            customer_id=customer_id,
            ticket_id=ticket_id,
            type=type,
            title=title,
            content=content,
            dedup_key=dedup_key,
        )
        try:
            created = self.notification_repo.create(n)
        except IntegrityError:
            self.db.rollback()
            if dedup_key:
                existing = self.notification_repo.get_by_dedup_key(dedup_key)
                if existing:
                    return existing
            raise
        self._publish(created)
        return created

    def notify_ticket_created(self, ticket, customer):
        self._notify(
            ticket,
            "ticket_created",
            f"Ticket {ticket.ticket_number} created",
            f"Your support ticket '{ticket.subject}' has been created.",
            customer_id=customer.id,
        )
        managers = (
            self.db.query(User)
            .join(User.role)
            .filter(Role.name.in_(["Manager", "Administrator"]))
            .filter(User.is_active == True)
            .all()
        )
        for manager in managers:
            if manager.id == customer.user_id:
                continue
            self._notify(
                ticket,
                "ticket_created",
                f"Ticket {ticket.ticket_number} created",
                f"A new support ticket '{ticket.subject}' was created by {customer.name}.",
                user_id=manager.id,
            )
        # Send email to managers
        self._send_ticket_created_email(ticket, customer)

    def _send_ticket_created_email(self, ticket, customer):
        """Send email to managers when a new ticket is created."""
        from app.models import User, Role
        # Find managers/administrators
        managers = (
            self.db.query(User)
            .join(User.role)
            .filter(Role.name.in_(["Manager", "Administrator"]))
            .filter(User.is_active == True)
            .all()
        )
        if not managers:
            return

        manager_emails = [m.email for m in managers if m.email]
        if not manager_emails:
            return

        base_url = settings.FRONTEND_URL or settings.BACKEND_URL
        manager_url = f"{base_url}/manager/tickets/{ticket.id}"

        def send():
            return email_service.send_ticket_created(manager_emails, ticket, customer, manager_url)

        self._send_email_with_tracking(
            ticket=ticket,
            to_emails=manager_emails,
            notification_type="NEW_TICKET_CREATED",
            email_subject=f"New Support Ticket Created – {ticket.ticket_number}",
            trigger_event="ticket_created",
            send_func=send,
            recipient_user_ids=[m.id for m in managers],
        )

    def notify_ticket_assigned(self, ticket, agent, customer, assigned_by_name: str = None):
        # notify agent via in-app notification
        if agent.user_id:
            self._notify(
                ticket,
                "ticket_assigned",
                f"Ticket {ticket.ticket_number} assigned",
                f"You have been assigned to ticket '{ticket.subject}' by {assigned_by_name or 'a manager'}.",
                user_id=agent.user_id,
            )
        # notify customer
        self._notify(
            ticket,
            "ticket_assigned",
            f"Ticket {ticket.ticket_number} assigned",
            f"Your ticket '{ticket.subject}' has been assigned to {agent.name}.",
            customer_id=customer.id,
        )
        # Send email to agent
        self._send_ticket_assigned_email(ticket, agent, customer, assigned_by_name)

    def _send_ticket_assigned_email(self, ticket, agent, customer, assigned_by_name: str = None):
        if not agent.user or not agent.user.email:
            return

        base_url = settings.FRONTEND_URL or settings.BACKEND_URL
        agent_url = f"{base_url}/agent/tickets/{ticket.id}"

        def send():
            return email_service.send_ticket_assigned(
                [agent.user.email], ticket, agent, customer, assigned_by_name or "Manager", agent_url
            )

        self._send_email_with_tracking(
            ticket=ticket,
            to_emails=[agent.user.email],
            notification_type="TICKET_ASSIGNED",
            email_subject=f"New Ticket Assigned to You – {ticket.ticket_number}",
            trigger_event="ticket_assigned",
            send_func=send,
            recipient_user_ids=[agent.user_id],
        )

    def notify_ticket_reassigned(
        self,
        ticket,
        new_agent,
        previous_agent=None,
        customer=None,
        previous_agent_name: str = None,
        assigned_by_name: str = None,
    ):
        """Notify the new agent, customer, and previous agent about a reassignment."""
        if new_agent and new_agent.user_id:
            self._notify(
                ticket,
                "ticket_reassigned",
                f"Ticket {ticket.ticket_number} reassigned",
                f"You have been reassigned to ticket '{ticket.subject}' by {assigned_by_name or 'a manager'}.",
                user_id=new_agent.user_id,
            )
        if customer:
            self._notify(
                ticket,
                "ticket_reassigned",
                f"Ticket {ticket.ticket_number} reassigned",
                f"Your ticket '{ticket.subject}' has been reassigned to {new_agent.name if new_agent else 'another agent'}.",
                customer_id=customer.id,
            )
        if previous_agent and previous_agent.user_id:
            if not new_agent or previous_agent.user_id != new_agent.user_id:
                self._notify(
                    ticket,
                    "ticket_reassigned",
                    f"Ticket {ticket.ticket_number} reassigned",
                    f"Ticket '{ticket.subject}' has been reassigned away from you.",
                    user_id=previous_agent.user_id,
                )
        if not new_agent or not new_agent.user or not new_agent.user.email:
            return

        base_url = settings.FRONTEND_URL or settings.BACKEND_URL
        agent_url = f"{base_url}/agent/tickets/{ticket.id}"

        def send():
            return email_service.send_ticket_reassigned(
                [new_agent.user.email], ticket, new_agent, previous_agent_name or "Previous Agent", agent_url
            )

        self._send_email_with_tracking(
            ticket=ticket,
            to_emails=[new_agent.user.email],
            notification_type="TICKET_REASSIGNED",
            email_subject=f"Ticket Reassigned to You – {ticket.ticket_number}",
            trigger_event="ticket_reassigned",
            send_func=send,
            recipient_user_ids=[new_agent.user_id],
        )

    def notify_sla_at_risk(self, ticket, agent=None):
        if agent and agent.user_id:
            self._notify(
                ticket,
                "sla_at_risk",
                f"SLA at risk: {ticket.ticket_number}",
                f"Ticket '{ticket.subject}' is approaching its SLA deadline.",
                user_id=agent.user_id,
            )
        for manager_id in self._manager_user_ids():
            if agent and manager_id == agent.user_id:
                continue
            self._notify(
                ticket,
                "sla_at_risk",
                f"SLA at risk: {ticket.ticket_number}",
                f"Ticket '{ticket.subject}' is approaching its SLA deadline.",
                user_id=manager_id,
            )

    def notify_sla_approaching(self, ticket, agent, interval_hours: int, manager_user_ids: List[uuid.UUID] = None):
        """Send SLA approaching reminder at specific interval (24h, 4h, 1h)."""
        # In-app notification for agent
        notification_type = f"sla_approaching_{interval_hours}h"
        if agent and agent.user_id:
            self._notify(
                ticket,
                notification_type,
                f"SLA approaching ({interval_hours}h): {ticket.ticket_number}",
                f"Ticket '{ticket.subject}' SLA deadline is approaching in {interval_hours} hour(s).",
                user_id=agent.user_id,
                reminder_interval=f"{interval_hours}h",
            )
        for manager_id in manager_user_ids or []:
            if agent and manager_id == agent.user_id:
                continue
            self._notify(
                ticket,
                notification_type,
                f"SLA approaching ({interval_hours}h): {ticket.ticket_number}",
                f"Ticket '{ticket.subject}' SLA deadline is approaching in {interval_hours} hour(s).",
                user_id=manager_id,
                reminder_interval=f"{interval_hours}h",
            )

        # Email notifications
        recipient_emails = []
        recipient_user_ids = []

        if agent and agent.user and agent.user.email:
            recipient_emails.append(agent.user.email)
            recipient_user_ids.append(agent.user_id)

        if manager_user_ids:
            from app.models import User
            managers = self.db.query(User).filter(User.id.in_(manager_user_ids)).all()
            for m in managers:
                if m.email:
                    recipient_emails.append(m.email)
                    recipient_user_ids.append(m.id)

        if not recipient_emails:
            return

        base_url = settings.FRONTEND_URL or settings.BACKEND_URL
        manager_url = f"{base_url}/manager/tickets/{ticket.id}"

        def send():
            return email_service.send_sla_approaching(recipient_emails, ticket, agent, interval_hours, manager_url)

        self._send_email_with_tracking(
            ticket=ticket,
            to_emails=recipient_emails,
            notification_type=f"SLA_APPROACHING_{interval_hours}H",
            email_subject=f"Ticket SLA Deadline Approaching – {ticket.ticket_number}",
            trigger_event=f"sla_approaching_{interval_hours}h",
            send_func=send,
            recipient_user_ids=recipient_user_ids,
            reminder_interval=f"{interval_hours}h",
        )

    def notify_sla_breached(self, ticket, agent=None, manager_user_id=None):
        if agent and agent.user_id:
            self._notify(
                ticket,
                "sla_breached",
                f"SLA breached: {ticket.ticket_number}",
                f"Ticket '{ticket.subject}' has breached its SLA deadline.",
                user_id=agent.user_id,
            )
        if manager_user_id:
            self._notify(
                ticket,
                "sla_breached",
                f"SLA breached (escalation): {ticket.ticket_number}",
                f"Ticket '{ticket.subject}' has breached SLA and requires escalation.",
                user_id=manager_user_id,
            )

        # Send breach emails
        self._send_sla_breached_email(ticket, agent, manager_user_id)

    def _send_sla_breached_email(self, ticket, agent, manager_user_id):
        recipient_emails = []
        recipient_user_ids = []

        if agent and agent.user and agent.user.email:
            recipient_emails.append(agent.user.email)
            recipient_user_ids.append(agent.user_id)

        if manager_user_id:
            from app.models import User
            manager = self.db.query(User).filter(User.id == manager_user_id).first()
            if manager and manager.email:
                recipient_emails.append(manager.email)
                recipient_user_ids.append(manager.id)

        if not recipient_emails:
            return

        base_url = settings.FRONTEND_URL or settings.BACKEND_URL
        manager_url = f"{base_url}/manager/tickets/{ticket.id}"

        def send():
            return email_service.send_sla_breached(recipient_emails, ticket, agent, manager_url)

        self._send_email_with_tracking(
            ticket=ticket,
            to_emails=recipient_emails,
            notification_type="SLA_BREACHED",
            email_subject=f"URGENT: Ticket SLA Breached – {ticket.ticket_number}",
            trigger_event="sla_breached",
            send_func=send,
            recipient_user_ids=recipient_user_ids,
        )

    def notify_ticket_resolved(self, ticket, customer):
        self._notify(
            ticket,
            "ticket_resolved",
            f"Ticket {ticket.ticket_number} resolved",
            f"Your ticket '{ticket.subject}' has been marked resolved. Please provide feedback.",
            customer_id=customer.id,
        )

    def request_feedback(self, ticket, customer):
        self._notify(
            ticket,
            "feedback_request",
            f"Feedback for {ticket.ticket_number}",
            f"Was your issue with ticket '{ticket.subject}' resolved?",
            customer_id=customer.id,
        )

    def notify_ticket_status_changed(
        self,
        ticket,
        customer,
        old_status_name=None,
        new_status_name=None,
        exclude_user_id: Optional[uuid.UUID] = None,
    ):
        self._notify(
            ticket,
            "ticket_status_changed",
            f"Ticket {ticket.ticket_number} status updated",
            f"Your ticket '{ticket.subject}' status changed from {old_status_name or 'unknown'} to {new_status_name or 'unknown'}.",
            customer_id=customer.id,
        )
        agent = self.db.query(Agent).filter(Agent.id == ticket.assigned_agent_id).first()
        if agent and agent.user_id and agent.user_id != exclude_user_id:
            self._notify(
                ticket,
                "ticket_status_changed",
                f"Ticket {ticket.ticket_number} status updated",
                f"Ticket '{ticket.subject}' status changed from {old_status_name or 'unknown'} to {new_status_name or 'unknown'}.",
                user_id=agent.user_id,
            )

    def notify_ticket_priority_changed(
        self,
        ticket,
        customer,
        old_priority_name=None,
        new_priority_name=None,
        exclude_user_id: Optional[uuid.UUID] = None,
    ):
        self._notify(
            ticket,
            "ticket_priority_changed",
            f"Ticket {ticket.ticket_number} priority updated",
            f"Your ticket '{ticket.subject}' priority changed from {old_priority_name or 'unknown'} to {new_priority_name or 'unknown'}.",
            customer_id=customer.id,
        )
        agent = self.db.query(Agent).filter(Agent.id == ticket.assigned_agent_id).first()
        if agent and agent.user_id and agent.user_id != exclude_user_id:
            self._notify(
                ticket,
                "ticket_priority_changed",
                f"Ticket {ticket.ticket_number} priority updated",
                f"Ticket '{ticket.subject}' priority changed from {old_priority_name or 'unknown'} to {new_priority_name or 'unknown'}.",
                user_id=agent.user_id,
            )

    def notify_agent_response(self, ticket, customer, agent):
        self._notify(
            ticket,
            "agent_response",
            f"New reply on ticket {ticket.ticket_number}",
            f"{agent.name} has replied to your ticket '{ticket.subject}'.",
            customer_id=customer.id,
        )
        assigned_agent = self.db.query(Agent).filter(Agent.id == ticket.assigned_agent_id).first()
        if (
            assigned_agent
            and assigned_agent.user_id
            and assigned_agent.user_id != agent.user_id
        ):
            self._notify(
                ticket,
                "agent_response",
                f"New reply on ticket {ticket.ticket_number}",
                f"{agent.name} has replied to ticket '{ticket.subject}'.",
                user_id=assigned_agent.user_id,
            )

    def notify_customer_comment(self, ticket, customer, agent):
        if agent and agent.user_id:
            self._notify(
                ticket,
                "customer_comment",
                f"New customer reply on ticket {ticket.ticket_number}",
                f"{customer.name} replied to ticket '{ticket.subject}'.",
                user_id=agent.user_id,
            )
