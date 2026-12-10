from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import create_access_token, get_current_user, require_role
from app.services.auth_service import hash_password, verify_password
from app.repositories.user import UserRepository, RoleRepository
from app.repositories.customer import CustomerRepository
from app.repositories.ai import AuditLogRepository
from app.models import User, Role, Customer, Agent, AuditLog
from app.schemas.auth import UserCreate, UserOut, RoleOut
from app.schemas import Token
from uuid import uuid4
from datetime import datetime, timezone

router = APIRouter()


@router.post("/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    repo = UserRepository(db)
    user = repo.get_by_email(form_data.username)
    if not user or not verify_password(form_data.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect email or password")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Inactive user")
    token = create_access_token({"sub": str(user.id), "email": user.email})
    return {"access_token": token, "token_type": "bearer"}


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(user_in: UserCreate, db: Session = Depends(get_db)):
    repo = UserRepository(db)
    if repo.get_by_email(user_in.email):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
    # Public self-registration is limited to the Customer role. Any client-supplied
    # role is ignored and never honored: Agent/Manager/Administrator accounts are
    # created only by an administrator (/users) or through the secure bootstrap
    # endpoint (/auth/bootstrap).
    customer_role = db.query(Role).filter(Role.name == "Customer").first()
    if not customer_role:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Customer role not configured")
    user = User(
        email=user_in.email,
        password_hash=hash_password(user_in.password),
        full_name=user_in.full_name,
        role_id=customer_role.id,
    )
    created = repo.create(user)
    display_name = user_in.full_name or user_in.email
    CustomerRepository(db).create(Customer(
        user_id=created.id, name=display_name, email=user_in.email,
        account_status="active",
    ))
    return created


@router.post("/bootstrap", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def bootstrap_administrator(user_in: UserCreate, db: Session = Depends(get_db)):
    """Secure initial setup: create the first Administrator account.

    Only allowed when no Administrator account exists yet. After the first
    administrator is created, this endpoint is permanently locked and all
    further administrator accounts must be created by an existing
    administrator through /users (Administrator-only).
    """
    admin_role = db.query(Role).filter(Role.name == "Administrator").first()
    if not admin_role:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Administrator role not configured",
        )
    existing_admin = (
        db.query(User).join(User.role).filter(Role.name == "Administrator").first()
    )
    if existing_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="An administrator account already exists. Bootstrap is disabled.",
        )
    if not user_in.password or len(user_in.password) < 6:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Password must be at least 6 characters")
    user = User(
        email=user_in.email,
        password_hash=hash_password(user_in.password),
        full_name=user_in.full_name,
        role_id=admin_role.id,
        is_active=True,
        is_verified=True,
    )
    created = UserRepository(db).create(user)
    AuditLogRepository(db).create(
        AuditLog(
            id=uuid4(), user_id=created.id, action="bootstrap_administrator",
            entity_type="user", entity_id=str(created.id),
            metadata_={"email": created.email},
            timestamp=datetime.now(timezone.utc),
        )
    )
    return created


@router.get("/roles", response_model=list[RoleOut])
def list_roles_public(db: Session = Depends(get_db)):
    return RoleRepository(db).get_all()


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    return current_user
