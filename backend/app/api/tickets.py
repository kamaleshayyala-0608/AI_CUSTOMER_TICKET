import math
import os
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_role
from app.core.config import settings
from app.services.ticket_service import TicketService
from app.services.notification_service import NotificationService
from app.services.file_service import validate_upload, save_upload
from app.repositories.ticket import TicketRepository
from app.repositories.customer import CustomerRepository
from app.repositories.ai import AIConversationRepository
from app.repositories.user import UserRepository
from app.repositories.ticket_related import (
    TicketCommentRepository, TicketAttachmentRepository,
    TicketAssignmentRepository, TicketStatusHistoryRepository,
)
from app.models import Ticket, TicketComment, TicketAttachment, TicketStatus, TicketAssignment, TicketStatusHistory, User, Customer, Agent
from app.schemas.tickets import (
    TicketCreate, TicketOut, TicketUpdate, TicketCommentCreate, TicketCommentOut,
    TicketAttachmentOut, TicketAssign, TicketStatusChange,
)
from app.schemas.auth import UserOut

router = APIRouter()


def _ts(db: Session) -> TicketService:
    return TicketService(db)


@router.post("/", response_model=TicketOut, status_code=status.HTTP_201_CREATED)
def create_ticket(
    ticket_in: TicketCreate,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    customer = CustomerRepository(db).get_by_user_id(current_user.id)
    if not customer:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Customer profile not found")
    ticket = _ts(db).create_ticket(customer.id, ticket_in.model_dump())
    NotificationService(db).notify_ticket_created(ticket, customer)
    return ticket


@router.get("/", response_model=dict)
def list_tickets(
    status: str = None,
    priority: str = None,
    category: str = None,
    agent: str = None,
    customer: str = None,
    sla_state: str = None,
    search: str = None,
    date_from: str = None,
    date_to: str = None,
    page: int = 1,
    page_size: int = 20,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    repo = TicketRepository(db)
    cust_repo = CustomerRepository(db)
    customer_id = None
    if current_user.role and current_user.role.name == "Customer":
        customer = cust_repo.get_by_user_id(current_user.id)
        if not customer:
            return {"items": [], "total": 0, "page": page, "page_size": page_size, "pages": 0}
        customer_id = customer.id
    elif customer:
        c = cust_repo.get_by_email(customer) if "@" in customer else cust_repo.get_by_id(uuid.UUID(customer))
        if c:
            customer_id = c.id

    items, total = repo.get_all(
        skip=(page - 1) * page_size,
        limit=page_size,
        customer_id=customer_id,
        status=status,
        priority=priority,
        category=category,
        agent=agent,
        sla_state=sla_state,
        search=search,
    )
    items_out = [TicketOut.model_validate(item) for item in items]
    return {
        "items": items_out,
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": math.ceil(total / page_size) if page_size else 0,
    }


@router.get("/{ticket_id}", response_model=TicketOut)
def get_ticket(ticket_id: str, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    repo = TicketRepository(db)
    ticket = repo.get_by_id(uuid.UUID(ticket_id))
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
    if current_user.role and current_user.role.name == "Customer":
        customer = CustomerRepository(db).get_by_user_id(current_user.id)
        if not customer or ticket.customer_id != customer.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your ticket")
    return ticket


@router.patch("/{ticket_id}", response_model=TicketOut)
def update_ticket(ticket_id: str, ticket_in: TicketUpdate, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    repo = TicketRepository(db)
    ticket = repo.get_by_id(uuid.UUID(ticket_id))
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
    for field, value in ticket_in.model_dump(exclude_unset=True).items():
        setattr(ticket, field, value)
    return repo.update(ticket)


@router.post("/{ticket_id}/assign")
def assign_ticket(ticket_id: str, assign: TicketAssign, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    repo = TicketRepository(db)
    ticket = repo.get_by_id(uuid.UUID(ticket_id))
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
    ticket.assigned_agent_id = uuid.UUID(assign.agent_id)
    repo.update(ticket)
    existing = TicketAssignmentRepository(db).get_active(ticket.id)
    if existing:
        existing.unassigned_at = datetime.now(timezone.utc)
        db.commit()
    TicketAssignmentRepository(db).create(TicketAssignment(
        id=uuid.uuid4(), ticket_id=ticket.id, assigned_agent_id=uuid.UUID(assign.agent_id),
        assigned_by_id=current_user.id, assigned_at=datetime.now(timezone.utc)
    ))
    agent = db.query(Agent).filter(Agent.id == uuid.UUID(assign.agent_id)).first()
    customer = CustomerRepository(db).get_by_id(ticket.customer_id)
    if customer and agent:
        NotificationService(db).notify_ticket_assigned(ticket, agent, customer)
    return {"message": "Ticket assigned"}


@router.post("/{ticket_id}/status")
def change_status(ticket_id: str, change: TicketStatusChange, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    repo = TicketRepository(db)
    ticket = repo.get_by_id(uuid.UUID(ticket_id))
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
    from_status_id = ticket.status_id
    ticket.status_id = uuid.UUID(change.status_id)
    s = db.query(TicketStatus).filter(TicketStatus.id == uuid.UUID(change.status_id)).first()
    if s and s.name.upper() == "RESOLVED":
        ticket.resolved_at = datetime.now(timezone.utc)
    repo.update(ticket)
    TicketStatusHistoryRepository(db).create(TicketStatusHistory(
        id=uuid.uuid4(), ticket_id=ticket.id, from_status_id=from_status_id,
        to_status_id=uuid.UUID(change.status_id), changed_by_id=current_user.id,
        changed_at=datetime.now(timezone.utc), reason=change.reason
    ))
    if s and s.name.upper() == "RESOLVED":
        customer = CustomerRepository(db).get_by_id(ticket.customer_id)
        if customer:
            NotificationService(db).notify_ticket_resolved(ticket, customer)
            NotificationService(db).request_feedback(ticket, customer)
    return {"message": "Status updated"}


@router.post("/{ticket_id}/comments", response_model=TicketCommentOut, status_code=status.HTTP_201_CREATED)
def add_comment(ticket_id: str, comment: TicketCommentCreate, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    repo = TicketRepository(db)
    ticket = repo.get_by_id(uuid.UUID(ticket_id))
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
    if current_user.role and current_user.role.name == "Customer":
        customer = CustomerRepository(db).get_by_user_id(current_user.id)
        if not customer or ticket.customer_id != customer.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your ticket")
    c = TicketComment(
        id=uuid.uuid4(), ticket_id=ticket.id, author_id=current_user.id,
        author_type=(current_user.role.name if current_user.role else "user"),
        content=comment.content, is_internal=comment.is_internal
    )
    return TicketCommentRepository(db).create(c)


@router.get("/{ticket_id}/comments", response_model=list[TicketCommentOut])
def list_comments(ticket_id: str, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    repo = TicketRepository(db)
    ticket = repo.get_by_id(uuid.UUID(ticket_id))
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
    if current_user.role and current_user.role.name == "Customer":
        customer = CustomerRepository(db).get_by_user_id(current_user.id)
        if not customer or ticket.customer_id != customer.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your ticket")
    comments = TicketCommentRepository(db).get_by_ticket(uuid.UUID(ticket_id))
    if current_user.role and current_user.role.name == "Customer":
        comments = [c for c in comments if not c.is_internal]
    return comments


@router.post("/{ticket_id}/attachments", response_model=TicketAttachmentOut, status_code=status.HTTP_201_CREATED)
def upload_attachment(ticket_id: str, file: UploadFile = File(...), current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    validate_upload(file)
    repo = TicketRepository(db)
    ticket = repo.get_by_id(uuid.UUID(ticket_id))
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
    if current_user.role and current_user.role.name == "Customer":
        customer = CustomerRepository(db).get_by_user_id(current_user.id)
        if not customer or ticket.customer_id != customer.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your ticket")
    stored_path = save_upload(file, ticket_id)
    att = TicketAttachment(
        id=uuid.uuid4(), ticket_id=ticket.id, uploaded_by_id=current_user.id,
        original_filename=file.filename, stored_filename=os.path.basename(stored_path),
        file_path=stored_path, mime_type=file.content_type, file_size=None
    )
    return TicketAttachmentRepository(db).create(att)
