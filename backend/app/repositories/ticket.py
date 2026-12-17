from typing import Optional, List, Tuple
from uuid import UUID
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_, func, desc, and_
from app.models import Ticket, TicketStatus, TicketPriority, TicketCategory, Agent


class TicketRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, ticket_id: UUID) -> Optional[Ticket]:
        return (
            self.db.query(Ticket)
            .options(
                joinedload(Ticket.category),
                joinedload(Ticket.priority),
                joinedload(Ticket.status),
                joinedload(Ticket.assigned_agent),
                joinedload(Ticket.comments),
                joinedload(Ticket.attachments),
            )
            .filter(Ticket.id == ticket_id)
            .first()
        )

    def get_by_number(self, ticket_number: str) -> Optional[Ticket]:
        return self.db.query(Ticket).filter(Ticket.ticket_number == ticket_number).first()

    def get_all(
        self,
        skip: int = 0,
        limit: int = 100,
        customer_id: Optional[UUID] = None,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        category: Optional[str] = None,
        agent: Optional[str] = None,
        assigned_agent_id: Optional[UUID] = None,
        assigned_agent_filter_id: Optional[UUID] = None,
        assigned_agent_is_null: bool = False,
        assigned_agent_is_not_null: bool = False,
        sla_state: Optional[str] = None,
        search: Optional[str] = None,
        date_from=None,
        date_to=None,
    ) -> Tuple[List[Ticket], int]:
        query = self.db.query(Ticket).options(
            joinedload(Ticket.category),
            joinedload(Ticket.priority),
            joinedload(Ticket.status),
            joinedload(Ticket.assigned_agent),
        )

        if customer_id:
            query = query.filter(Ticket.customer_id == customer_id)
        if assigned_agent_id:
            query = query.filter(Ticket.assigned_agent_id == assigned_agent_id)
        if assigned_agent_filter_id:
            query = query.filter(Ticket.assigned_agent_id == assigned_agent_filter_id)
        if assigned_agent_is_null:
            query = query.filter(Ticket.assigned_agent_id.is_(None))
        if assigned_agent_is_not_null:
            query = query.filter(Ticket.assigned_agent_id.isnot(None))
        if status:
            query = query.join(TicketStatus).filter(TicketStatus.name == status)
        if priority:
            query = query.join(TicketPriority).filter(TicketPriority.name == priority)
        if category:
            query = query.join(TicketCategory).filter(TicketCategory.name == category)
        if agent:
            query = query.join(Agent).filter(Agent.name.ilike(f"%{agent}%"))
        if sla_state:
            query = query.filter(Ticket.sla_status == sla_state)
        if search:
            query = query.filter(
                or_(
                    Ticket.ticket_number.ilike(f"%{search}%"),
                    Ticket.subject.ilike(f"%{search}%"),
                )
            )
        if date_from:
            query = query.filter(Ticket.created_at >= date_from)
        if date_to:
            query = query.filter(Ticket.created_at <= date_to)

        total = query.count()
        items = query.order_by(desc(Ticket.created_at)).offset(skip).limit(limit).all()
        return items, total

    def create(self, ticket: Ticket) -> Ticket:
        self.db.add(ticket)
        self.db.commit()
        self.db.refresh(ticket)
        return ticket

    def update(self, ticket: Ticket) -> Ticket:
        self.db.commit()
        self.db.refresh(ticket)
        return ticket

    def delete(self, ticket: Ticket) -> None:
        self.db.delete(ticket)
        self.db.commit()
