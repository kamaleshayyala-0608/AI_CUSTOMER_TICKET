from typing import Optional, List
from uuid import UUID
from sqlalchemy.orm import Session
from app.models import TicketComment, TicketAttachment, TicketAssignment, TicketStatusHistory


class TicketCommentRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_ticket(self, ticket_id: UUID) -> List[TicketComment]:
        return (
            self.db.query(TicketComment)
            .filter(TicketComment.ticket_id == ticket_id)
            .order_by(TicketComment.created_at.asc())
            .all()
        )

    def create(self, comment: TicketComment) -> TicketComment:
        self.db.add(comment)
        self.db.commit()
        self.db.refresh(comment)
        return comment


class TicketAttachmentRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_ticket(self, ticket_id: UUID) -> List[TicketAttachment]:
        return self.db.query(TicketAttachment).filter(TicketAttachment.ticket_id == ticket_id).all()

    def create(self, attachment: TicketAttachment) -> TicketAttachment:
        self.db.add(attachment)
        self.db.commit()
        self.db.refresh(attachment)
        return attachment


class TicketAssignmentRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, assignment: TicketAssignment) -> TicketAssignment:
        self.db.add(assignment)
        self.db.commit()
        self.db.refresh(assignment)
        return assignment

    def get_active(self, ticket_id: UUID) -> Optional[TicketAssignment]:
        return (
            self.db.query(TicketAssignment)
            .filter(TicketAssignment.ticket_id == ticket_id, TicketAssignment.unassigned_at.is_(None))
            .first()
        )


class TicketStatusHistoryRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, history: TicketStatusHistory) -> TicketStatusHistory:
        self.db.add(history)
        self.db.commit()
        self.db.refresh(history)
        return history
