import math
import os
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_role
from app.core.config import settings
from app.services.ticket_service import TicketService
from app.services.notification_service import NotificationService
from app.services.webhook_service import WebhookService
from app.services.status_transition_service import TicketStatusTransitionService, StatusTransitionError
from app.services.file_service import validate_upload, save_upload
from app.repositories.ticket import TicketRepository
from app.repositories.customer import CustomerRepository
from app.repositories.ai import AIConversationRepository
from app.repositories.user import UserRepository
from app.repositories.ticket_related import (
    TicketCommentRepository, TicketAttachmentRepository,
    TicketAssignmentRepository, TicketStatusHistoryRepository,
)
from app.models import Ticket, TicketComment, TicketAttachment, TicketStatus, TicketAssignment, TicketStatusHistory, User, Customer, Agent, TicketCategory, TicketPriority, SLARecord
from app.schemas.tickets import (
    TicketCreate, TicketOut, TicketUpdate, TicketCommentCreate, TicketCommentOut,
    TicketAttachmentOut, TicketAssign, TicketStatusChange,
)
from app.schemas.auth import UserOut

router = APIRouter()


def _ts(db: Session) -> TicketService:
    return TicketService(db)


def _enforce_agent_ticket_scope(ticket, current_user):
    role_name = current_user.role.name if current_user.role else None
    if role_name == "Agent":
        agent_id = current_user.agent.id if current_user.agent else None
        if ticket.assigned_agent_id != agent_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your ticket")


@router.post("/", response_model=TicketOut, status_code=status.HTTP_201_CREATED)
def create_ticket(
    ticket_in: TicketCreate,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
    background_tasks: BackgroundTasks = None,
):
    customer = CustomerRepository(db).get_by_user_id(current_user.id)
    if not customer:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Customer profile not found")
    ticket = _ts(db).create_ticket(customer.id, ticket_in.model_dump())
    NotificationService(db).notify_ticket_created(ticket, customer)
    WebhookService(background_tasks).ticket_created(ticket, customer)
    return ticket


@router.get("/", response_model=dict)
def list_tickets(
    status: str = None,
    priority: str = None,
    category: str = None,
    agent: str = None,
    assigned_agent_id: str = None,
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
    agent_filter_id = None
    if current_user.role and current_user.role.name == "Customer":
        customer = cust_repo.get_by_user_id(current_user.id)
        if not customer:
            return {"items": [], "total": 0, "page": page, "page_size": page_size, "pages": 0}
        customer_id = customer.id
    elif current_user.role and current_user.role.name == "Agent":
        # Strict agent isolation: only tickets assigned to this agent.
        agent_profile = getattr(current_user, "agent", None)
        if agent_profile:
            agent_filter_id = agent_profile.id
        else:
            return {"items": [], "total": 0, "page": page, "page_size": page_size, "pages": 0}
    elif customer:
        c = cust_repo.get_by_email(customer) if "@" in customer else cust_repo.get_by_id(uuid.UUID(customer))
        if c:
            customer_id = c.id

    # Handle assigned_agent_id filter: 'null' = unassigned, 'not_null' = assigned, else UUID.
    resolved_assigned_agent_id = None
    assigned_agent_is_null = False
    assigned_agent_is_not_null = False
    if assigned_agent_id == 'null':
        assigned_agent_is_null = True
    elif assigned_agent_id == 'not_null':
        assigned_agent_is_not_null = True
    else:
        try:
            resolved_assigned_agent_id = uuid.UUID(assigned_agent_id) if assigned_agent_id else None
        except (ValueError, AttributeError):
            resolved_assigned_agent_id = None

    items, total = repo.get_all(
        skip=(page - 1) * page_size,
        limit=page_size,
        customer_id=customer_id,
        assigned_agent_id=agent_filter_id,
        status=status,
        priority=priority,
        category=category,
        agent=agent,
        sla_state=sla_state,
        search=search,
        assigned_agent_filter_id=resolved_assigned_agent_id,
        assigned_agent_is_null=assigned_agent_is_null,
        assigned_agent_is_not_null=assigned_agent_is_not_null,
    )
    items_out = [TicketOut.model_validate(item) for item in items]
    return {
        "items": items_out,
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": math.ceil(total / page_size) if page_size else 0,
    }


@router.get("/meta/lookups", response_model=dict)
def ticket_lookups(db: Session = Depends(get_db)):
    categories = db.query(TicketCategory).order_by(TicketCategory.name).all()
    priorities = db.query(TicketPriority).order_by(TicketPriority.name).all()
    statuses = db.query(TicketStatus).order_by(TicketStatus.name).all()
    return {
        "categories": [{"id": str(c.id), "name": c.name} for c in categories],
        "priorities": [{"id": str(p.id), "name": p.name} for p in priorities],
        "statuses": [{"id": str(s.id), "name": s.name} for s in statuses],
    }


@router.get("/{ticket_id}/allowed-statuses", response_model=list[dict])
def get_allowed_statuses(ticket_id: str, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    """Get allowed next statuses for the current user on this ticket."""
    repo = TicketRepository(db)
    ticket = repo.get_by_id(uuid.UUID(ticket_id))
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")

    # Check access
    role_name = current_user.role.name if current_user.role else None
    if role_name == "Customer":
        customer = CustomerRepository(db).get_by_user_id(current_user.id)
        if not customer or ticket.customer_id != customer.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your ticket")
    elif role_name == "Agent":
        _enforce_agent_ticket_scope(ticket, current_user)

    transition_service = TicketStatusTransitionService(db)
    allowed_statuses = transition_service.get_agent_allowed_statuses_for_dropdown(current_user, ticket)
    return allowed_statuses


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
    elif current_user.role and current_user.role.name == "Agent":
        _enforce_agent_ticket_scope(ticket, current_user)
    return ticket


@router.patch("/{ticket_id}", response_model=TicketOut,
              dependencies=[Depends(require_role(["Agent", "Manager", "Administrator"]))])
def update_ticket(ticket_id: str, ticket_in: TicketUpdate, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    repo = TicketRepository(db)
    ticket = repo.get_by_id(uuid.UUID(ticket_id))
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
    _enforce_agent_ticket_scope(ticket, current_user)
    data = ticket_in.model_dump(exclude_unset=True)

    # Validate status transition if status_id is being changed
    if "status_id" in data:
        transition_service = TicketStatusTransitionService(db)
        is_allowed, error_msg = transition_service.validate_transition(current_user, ticket, uuid.UUID(data["status_id"]))
        if not is_allowed:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=error_msg)

    old_priority_id = ticket.priority_id
    old_priority = db.query(TicketPriority).filter(TicketPriority.id == old_priority_id).first() if old_priority_id else None
    for field, value in data.items():
        setattr(ticket, field, value)
    repo.update(ticket)
    new_priority = db.query(TicketPriority).filter(TicketPriority.id == ticket.priority_id).first() if ticket.priority_id else None
    if "priority_id" in data and old_priority and new_priority and old_priority.name != new_priority.name:
        customer = CustomerRepository(db).get_by_id(ticket.customer_id)
        if customer:
            NotificationService(db).notify_ticket_priority_changed(
                ticket, customer, old_priority.name, new_priority.name, exclude_user_id=current_user.id
            )
    return ticket


@router.post("/{ticket_id}/assign",
             dependencies=[Depends(require_role(["Administrator", "Manager"]))])
def assign_ticket(ticket_id: str, assign: TicketAssign, current_user=Depends(get_current_user), db: Session = Depends(get_db), background_tasks: BackgroundTasks = None):
    repo = TicketRepository(db)
    ticket = repo.get_by_id(uuid.UUID(ticket_id))
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
    previous_agent_id = ticket.assigned_agent_id
    previous_agent = db.query(Agent).filter(Agent.id == previous_agent_id).first() if previous_agent_id else None
    ticket.assigned_agent_id = uuid.UUID(assign.agent_id)
    # Move ticket to ASSIGNED status if it is currently unassigned/NEW.
    assigned_status = db.query(TicketStatus).filter(TicketStatus.name == "ASSIGNED").first()
    if assigned_status and (not ticket.status or ticket.status.name in ("NEW", "REOPENED")):
        from_status_id = ticket.status_id
        ticket.status_id = assigned_status.id
        TicketStatusHistoryRepository(db).create(TicketStatusHistory(
            id=uuid.uuid4(), ticket_id=ticket.id, from_status_id=from_status_id,
            to_status_id=assigned_status.id, changed_by_id=current_user.id,
            changed_at=datetime.now(timezone.utc), reason="Assigned by manager"
        ))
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
        if previous_agent and previous_agent.id != agent.id:
            NotificationService(db).notify_ticket_reassigned(
                ticket,
                agent,
                previous_agent=previous_agent,
                customer=customer,
                assigned_by_name=current_user.full_name,
            )
        else:
            NotificationService(db).notify_ticket_assigned(ticket, agent, customer)
        WebhookService(background_tasks).ticket_assigned(ticket, agent, customer, assigned_by_id=current_user.id)
    return {"message": "Ticket assigned"}


@router.post("/{ticket_id}/status",
             dependencies=[Depends(require_role(["Agent", "Manager", "Administrator"]))])
def change_status(ticket_id: str, change: TicketStatusChange, current_user=Depends(get_current_user), db: Session = Depends(get_db), background_tasks: BackgroundTasks = None):
    repo = TicketRepository(db)
    ticket = repo.get_by_id(uuid.UUID(ticket_id))
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
    _enforce_agent_ticket_scope(ticket, current_user)

    # Validate status transition using centralized service
    transition_service = TicketStatusTransitionService(db)
    is_allowed, error_msg = transition_service.validate_transition(current_user, ticket, uuid.UUID(change.status_id))
    if not is_allowed:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=error_msg)

    from_status_id = ticket.status_id
    from_status = db.query(TicketStatus).filter(TicketStatus.id == from_status_id).first() if from_status_id else None
    ticket.status_id = uuid.UUID(change.status_id)
    s = db.query(TicketStatus).filter(TicketStatus.id == uuid.UUID(change.status_id)).first()
    if s:
        name = s.name.upper()
        if name == "RESOLVED":
            ticket.resolved_at = datetime.now(timezone.utc)
        elif name == "REOPENED":
            ticket.resolved_at = None
    repo.update(ticket)
    TicketStatusHistoryRepository(db).create(TicketStatusHistory(
        id=uuid.uuid4(), ticket_id=ticket.id, from_status_id=from_status_id,
        to_status_id=uuid.UUID(change.status_id), changed_by_id=current_user.id,
        changed_at=datetime.now(timezone.utc), reason=change.reason
    ))
    customer = CustomerRepository(db).get_by_id(ticket.customer_id)
    new_status_name = s.name if s else None
    old_status_name = from_status.name if from_status else None
    if customer:
        NotificationService(db).notify_ticket_status_changed(
            ticket, customer, old_status_name, new_status_name, exclude_user_id=current_user.id
        )
        if s and s.name.upper() == "RESOLVED":
            NotificationService(db).notify_ticket_resolved(ticket, customer)
            NotificationService(db).request_feedback(ticket, customer)
            WebhookService(background_tasks).ticket_resolved(ticket, customer)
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
    elif current_user.role and current_user.role.name == "Agent":
        _enforce_agent_ticket_scope(ticket, current_user)
    c = TicketComment(
        id=uuid.uuid4(), ticket_id=ticket.id, author_id=current_user.id,
        author_type=(current_user.role.name if current_user.role else "user"),
        content=comment.content, is_internal=comment.is_internal
    )
    created = TicketCommentRepository(db).create(c)
    if (
        current_user.role
        and current_user.role.name != "Customer"
        and not comment.is_internal
        and not ticket.first_response_at
    ):
        ticket.first_response_at = datetime.now(timezone.utc)
        repo.update(ticket)
    # Notify customer when an agent/staff member adds a public reply.
    if (
        current_user.role
        and current_user.role.name != "Customer"
        and not comment.is_internal
    ):
        ticket_customer = CustomerRepository(db).get_by_id(ticket.customer_id)
        agent = db.query(Agent).filter(Agent.user_id == current_user.id).first()
        if ticket_customer and agent:
            NotificationService(db).notify_agent_response(ticket, ticket_customer, agent)
    # Notify the assigned agent when a customer adds a public reply.
    if current_user.role and current_user.role.name == "Customer" and not comment.is_internal:
        ticket_customer = CustomerRepository(db).get_by_id(ticket.customer_id)
        agent = db.query(Agent).filter(Agent.id == ticket.assigned_agent_id).first()
        if ticket_customer and agent:
            NotificationService(db).notify_customer_comment(ticket, ticket_customer, agent)
    return created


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
    elif current_user.role and current_user.role.name == "Agent":
        _enforce_agent_ticket_scope(ticket, current_user)
    comments = TicketCommentRepository(db).get_by_ticket(uuid.UUID(ticket_id))
    if current_user.role and current_user.role.name == "Customer":
        comments = [c for c in comments if not c.is_internal]
    return comments


@router.post("/{ticket_id}/attachments", response_model=TicketAttachmentOut, status_code=status.HTTP_201_CREATED)
def upload_attachment(ticket_id: str, file: UploadFile = File(...), current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    try:
        validate_upload(file)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    max_size = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if file.size is not None and file.size > max_size:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                            detail=f"File exceeds {settings.MAX_UPLOAD_SIZE_MB} MB limit")
    repo = TicketRepository(db)
    ticket = repo.get_by_id(uuid.UUID(ticket_id))
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
    if current_user.role and current_user.role.name == "Customer":
        customer = CustomerRepository(db).get_by_user_id(current_user.id)
        if not customer or ticket.customer_id != customer.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your ticket")
    elif current_user.role and current_user.role.name == "Agent":
        _enforce_agent_ticket_scope(ticket, current_user)
    stored_path = save_upload(file, ticket_id)
    att = TicketAttachment(
        id=uuid.uuid4(), ticket_id=ticket.id, uploaded_by_id=current_user.id,
        original_filename=file.filename, stored_filename=os.path.basename(stored_path),
        file_path=stored_path, mime_type=file.content_type, file_size=file.size
    )
    return TicketAttachmentRepository(db).create(att)


@router.get("/sla/approaching", dependencies=[Depends(require_role(["Manager", "Administrator"]))])
def get_sla_approaching_tickets(
    hours: int = 24,
    page: int = 1,
    page_size: int = 20,
    db: Session = Depends(get_db),
):
    """Get tickets with SLA deadlines approaching within specified hours (Manager/Admin)."""
    from app.services.sla_monitoring_service import SLAMonitoringService
    service = SLAMonitoringService(db)
    tickets = service.get_sla_approaching_tickets(hours=hours)
    
    # Paginate
    total = len(tickets)
    start = (page - 1) * page_size
    end = start + page_size
    paginated = tickets[start:end]
    
    return {
        "items": paginated,
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": (total + page_size - 1) // page_size,
    }


@router.get("/sla/breached", dependencies=[Depends(require_role(["Manager", "Administrator"]))])
def get_sla_breached_tickets(
    page: int = 1,
    page_size: int = 20,
    db: Session = Depends(get_db),
):
    """Get tickets with breached SLA (Manager/Admin)."""
    from app.services.sla_monitoring_service import SLAMonitoringService
    service = SLAMonitoringService(db)
    tickets = service.get_sla_breached_tickets()
    
    # Paginate
    total = len(tickets)
    start = (page - 1) * page_size
    end = start + page_size
    paginated = tickets[start:end]
    
    return {
        "items": paginated,
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": (total + page_size - 1) // page_size,
    }


@router.post("/sla/check", dependencies=[Depends(require_role(["Manager", "Administrator"]))])
def trigger_sla_check(db: Session = Depends(get_db)):
    """Manually trigger SLA deadline check (Manager/Admin)."""
    from app.services.sla_monitoring_service import SLAMonitoringService
    service = SLAMonitoringService(db)
    results = service.check_sla_deadlines()
    return {"message": "SLA check completed", "results": results}
