from typing import Optional, List
from uuid import UUID
from sqlalchemy import or_, func
from sqlalchemy.orm import Session
from app.models import (
    AIConversation, AIMessage, AIFeedback, Notification,
    EmailNotificationHistory, AuditLog,
)


class AIConversationRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, conv_id: UUID) -> Optional[AIConversation]:
        return self.db.query(AIConversation).filter(AIConversation.id == conv_id).first()

    def get_by_customer(self, customer_id: UUID, skip: int = 0, limit: int = 50) -> List[AIConversation]:
        return (
            self.db.query(AIConversation)
            .filter(AIConversation.customer_id == customer_id)
            .order_by(AIConversation.updated_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    def create(self, conv: AIConversation) -> AIConversation:
        self.db.add(conv)
        self.db.commit()
        self.db.refresh(conv)
        return conv

    def update(self, conv: AIConversation) -> AIConversation:
        self.db.commit()
        self.db.refresh(conv)
        return conv


class AIMessageRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_conversation(self, conv_id: UUID) -> List[AIMessage]:
        return (
            self.db.query(AIMessage)
            .filter(AIMessage.conversation_id == conv_id)
            .order_by(AIMessage.created_at.asc())
            .all()
        )

    def create(self, msg: AIMessage) -> AIMessage:
        self.db.add(msg)
        self.db.commit()
        self.db.refresh(msg)
        return msg


class AIFeedbackRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, feedback: AIFeedback) -> AIFeedback:
        self.db.add(feedback)
        self.db.commit()
        self.db.refresh(feedback)
        return feedback


class NotificationRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, notification: Notification) -> Notification:
        self.db.add(notification)
        self.db.commit()
        self.db.refresh(notification)
        return notification

    def _scope(self, user_id: UUID, customer_ids: Optional[List[UUID]] = None):
        conditions = [Notification.user_id == user_id]
        if customer_ids:
            conditions.append(Notification.customer_id.in_(customer_ids))
        return self.db.query(Notification).filter(or_(*conditions))

    def get_for_user(
        self,
        user_id: UUID,
        customer_ids: Optional[List[UUID]] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> List[Notification]:
        return (
            self._scope(user_id, customer_ids)
            .order_by(Notification.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    def get_unread_count(self, user_id: UUID, customer_ids: Optional[List[UUID]] = None) -> int:
        return (
            self._scope(user_id, customer_ids)
            .filter(Notification.is_read == False)
            .count()
        )

    def mark_read(
        self,
        notification_ids: List[UUID],
        user_id: UUID,
        customer_ids: Optional[List[UUID]] = None,
    ) -> int:
        if not notification_ids:
            return 0
        count = (
            self._scope(user_id, customer_ids)
            .filter(Notification.id.in_(notification_ids), Notification.is_read == False)
            .update(
                {Notification.is_read: True, Notification.read_at: func.now()},
                synchronize_session=False,
            )
        )
        self.db.commit()
        return count

    def mark_all_read(self, user_id: UUID, customer_ids: Optional[List[UUID]] = None) -> int:
        count = (
            self._scope(user_id, customer_ids)
            .filter(Notification.is_read == False)
            .update(
                {Notification.is_read: True, Notification.read_at: func.now()},
                synchronize_session=False,
            )
        )
        self.db.commit()
        return count

    def get_one_for_user(
        self,
        notification_id: UUID,
        user_id: UUID,
        customer_ids: Optional[List[UUID]] = None,
    ) -> Optional[Notification]:
        return (
            self._scope(user_id, customer_ids)
            .filter(Notification.id == notification_id)
            .first()
        )

    def get_by_dedup_key(self, dedup_key: str) -> Optional[Notification]:
        return self.db.query(Notification).filter(Notification.dedup_key == dedup_key).first()


class AuditLogRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, log: AuditLog) -> AuditLog:
        self.db.add(log)
        self.db.commit()
        self.db.refresh(log)
        return log

    def get_all(self, skip: int = 0, limit: int = 100) -> List[AuditLog]:
        return (
            self.db.query(AuditLog)
            .order_by(AuditLog.timestamp.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )


class EmailNotificationHistoryRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, record: EmailNotificationHistory) -> EmailNotificationHistory:
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record

    def get_by_idempotency_key(self, key: str) -> Optional[EmailNotificationHistory]:
        return self.db.query(EmailNotificationHistory).filter(EmailNotificationHistory.idempotency_key == key).first()

    def get_by_ticket_and_type(self, ticket_id: UUID, notification_type: str) -> List[EmailNotificationHistory]:
        return (
            self.db.query(EmailNotificationHistory)
            .filter(EmailNotificationHistory.ticket_id == ticket_id)
            .filter(EmailNotificationHistory.notification_type == notification_type)
            .all()
        )

    def get_recent_reminders(self, ticket_id: UUID, notification_type: str, hours: int = 24) -> List[EmailNotificationHistory]:
        from datetime import datetime, timezone, timedelta
        cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
        return (
            self.db.query(EmailNotificationHistory)
            .filter(EmailNotificationHistory.ticket_id == ticket_id)
            .filter(EmailNotificationHistory.notification_type == notification_type)
            .filter(EmailNotificationHistory.created_at >= cutoff)
            .all()
        )
