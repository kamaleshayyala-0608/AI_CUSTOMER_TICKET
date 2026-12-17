import uuid

from app.core.database import get_db
from app.core.security import get_current_user, require_role
from app.models import (
    Agent,
    AuditLog,
    Customer,
    EmailNotificationHistory,
    KnowledgeDocument,
    Notification,
    Role,
    Ticket,
    TicketAssignment,
    TicketStatusHistory,
    User,
)
from app.repositories.customer import CustomerRepository
from app.repositories.user import RoleRepository, UserRepository
from app.schemas.auth import (
    RoleCreate,
    RoleOut,
    UserCreate,
    UserOut,
    UserUpdate,
)
from app.services.auth_service import hash_password
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

router = APIRouter()

@router.get("/agents", response_model=list[dict], dependencies=[Depends(require_role(["Administrator", "Manager"]))])
def list_agents(db: Session = Depends(get_db)):
    """Return active support agents available for ticket assignment."""
    agents = (
        db.query(Agent)
        .join(Agent.user)
        .filter(Agent.is_available == True, User.is_active == True)
        .all()
    )
    return [
        {
            "id": str(a.id),
            "user_id": str(a.user_id),
            "name": a.name or (a.user.full_name if a.user else None),
            "email": a.email or (a.user.email if a.user else None),
            "is_available": a.is_available,
        }
        for a in agents
    ]


@router.get("/", response_model=list[UserOut], dependencies=[Depends(require_role(["Administrator", "Manager"]))])
def list_users(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return UserRepository(db).get_all(skip, limit)


@router.post("/", response_model=UserOut, status_code=status.HTTP_201_CREATED,
             dependencies=[Depends(require_role(["Administrator"]))])
def create_user(user_in: UserCreate, db: Session = Depends(get_db)):
    """Administrator-controlled creation of a staff/customer account.

    This is the only backend path that can create Agent, Manager or
    Administrator accounts. Public self-registration (/auth/register) is
    restricted to the Customer role and ignores any client-supplied role.
    """
    repo = UserRepository(db)
    if repo.get_by_email(user_in.email):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
    try:
        role_id = uuid.UUID(user_in.role_id) if user_in.role_id else None
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid role")
    role = RoleRepository(db).get_by_id(role_id) if role_id else None
    if not role:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid role")
    user = User(
        email=user_in.email,
        password_hash=hash_password(user_in.password),
        full_name=user_in.full_name,
        role_id=role.id,
        is_active=True,
        is_verified=True,
    )
    created = repo.create(user)

    # Create the role-specific profile so the account is usable end-to-end.
    display_name = user_in.full_name or user_in.email
    if role.name == "Customer":
        if not CustomerRepository(db).get_by_user_id(created.id):
            CustomerRepository(db).create(Customer(
                user_id=created.id, name=display_name, email=user_in.email,
                account_status="active",
            ))
    elif role.name == "Agent":
        existing_agent = db.query(Agent).filter(Agent.user_id == created.id).first()
        if not existing_agent:
            db.add(Agent(
                user_id=created.id, name=display_name, email=user_in.email,
                is_available=True, max_concurrent_tickets=5,
            ))
            db.commit()
    return created


@router.get("/{user_id}", response_model=UserOut, dependencies=[Depends(require_role(["Administrator", "Manager"]))])
def get_user(user_id: str, db: Session = Depends(get_db)):
    user = UserRepository(db).get_by_id(uuid.UUID(user_id))
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user


@router.patch("/{user_id}", response_model=UserOut, dependencies=[Depends(require_role(["Administrator"]))])
def update_user(user_id: str, user_in: UserUpdate, db: Session = Depends(get_db)):
    repo = UserRepository(db)
    user = repo.get_by_id(uuid.UUID(user_id))
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    old_role_name = (
        db.query(Role.name).filter(Role.id == user.role_id).scalar() if user.role_id else None
    )

    data = user_in.model_dump(exclude_unset=True)
    if data.get("email"):
        existing = repo.get_by_email(data["email"])
        if existing and existing.id != user.id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
    if "role_id" in data:
        if data["role_id"]:
            try:
                role_id = uuid.UUID(data["role_id"])
            except ValueError:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid role")
            role = RoleRepository(db).get_by_id(role_id)
            if not role:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid role")
            data["role_id"] = role_id
        else:
            data["role_id"] = None
    for field, value in data.items():
        if value is None and field in ("email", "role_id"):
            continue
        setattr(user, field, value)

    new_role_name = (
        db.query(Role.name).filter(Role.id == user.role_id).scalar() if user.role_id else None
    )
    if new_role_name == "Agent" and not db.query(Agent.id).filter(
        Agent.user_id == user.id
    ).scalar():
        db.add(Agent(
            user_id=user.id,
            name=user.full_name or user.email,
            email=user.email,
            is_available=True,
            max_concurrent_tickets=5,
        ))
    elif old_role_name == "Agent" and new_role_name != "Agent":
        agent_id = db.query(Agent.id).filter(Agent.user_id == user.id).scalar()
        if agent_id:
            db.query(Ticket).filter(Ticket.assigned_agent_id == agent_id).update(
                {Ticket.assigned_agent_id: None}
            )
            db.query(TicketAssignment).filter(
                TicketAssignment.assigned_agent_id == agent_id
            ).delete()
            db.query(Agent).filter(Agent.id == agent_id).delete()

    if new_role_name == "Customer" and not db.query(Customer.id).filter(
        Customer.user_id == user.id
    ).scalar():
        db.add(Customer(
            user_id=user.id,
            name=user.full_name or user.email,
            email=user.email,
            account_status="active",
        ))

    return repo.update(user)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT,
              dependencies=[Depends(require_role(["Administrator"]))])
def delete_user(user_id: str, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    repo = UserRepository(db)
    user = repo.get_by_id(uuid.UUID(user_id))
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    if user.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot delete your own account",
        )

    if user.role and user.role.name == "Administrator":
        active_admins = (
            db.query(User)
            .join(User.role)
            .filter(Role.name == "Administrator", User.is_active.is_(True))
            .count()
        )
        remaining_admins = active_admins - (1 if user.is_active else 0)
        if remaining_admins <= 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot delete the last active administrator",
            )

    def _nullify_related(model, column, value) -> None:
        if inspect(db.get_bind()).has_table(model.__tablename__):
            db.query(model).filter(column == value).update({column: None})

    _nullify_related(Notification, Notification.user_id, user.id)
    _nullify_related(EmailNotificationHistory, EmailNotificationHistory.recipient_user_id, user.id)
    _nullify_related(AuditLog, AuditLog.user_id, user.id)
    _nullify_related(KnowledgeDocument, KnowledgeDocument.created_by_id, user.id)
    _nullify_related(KnowledgeDocument, KnowledgeDocument.approved_by_id, user.id)
    _nullify_related(TicketStatusHistory, TicketStatusHistory.changed_by_id, user.id)
    _nullify_related(TicketAssignment, TicketAssignment.assigned_by_id, user.id)

    try:
        agent_id = db.query(Agent.id).filter(Agent.user_id == user.id).scalar()
        if agent_id:
            db.query(Ticket).filter(Ticket.assigned_agent_id == agent_id).update(
                {Ticket.assigned_agent_id: None}
            )
            db.query(TicketAssignment).filter(
                TicketAssignment.assigned_agent_id == agent_id
            ).delete()
            db.query(Agent).filter(Agent.id == agent_id).delete()

        customer_id = db.query(Customer.id).filter(Customer.user_id == user.id).scalar()
        if customer_id:
            db.query(Customer).filter(Customer.id == customer_id).delete()

        db.query(User).filter(User.id == user.id).delete()
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User is still referenced by other records",
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/roles/", response_model=list[RoleOut], dependencies=[Depends(require_role(["Administrator", "Manager"]))])
def list_roles(db: Session = Depends(get_db)):
    return RoleRepository(db).get_all()


@router.post("/roles/", response_model=RoleOut, status_code=status.HTTP_201_CREATED,
             dependencies=[Depends(require_role(["Administrator"]))])
def create_role(role_in: RoleCreate, db: Session = Depends(get_db)):
    repo = RoleRepository(db)
    if repo.get_by_name(role_in.name):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Role already exists")
    role = Role(name=role_in.name, description=role_in.description)
    return repo.create(role)
