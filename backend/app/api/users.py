from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user, require_role
from app.services.auth_service import hash_password
from app.repositories.user import UserRepository, RoleRepository
from app.repositories.customer import CustomerRepository
from app.models import User, Role, Customer, Agent
from app.schemas.auth import UserCreate, UserOut, UserUpdate, RoleCreate, RoleOut, RoleUpdate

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
from app.schemas.auth import UserCreate, UserOut, UserUpdate, RoleCreate, RoleOut, RoleUpdate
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
    role = RoleRepository(db).get_by_id(user_in.role_id) if user_in.role_id else None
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
    import uuid
    user = UserRepository(db).get_by_id(uuid.UUID(user_id))
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user


@router.patch("/{user_id}", response_model=UserOut, dependencies=[Depends(require_role(["Administrator"]))])
def update_user(user_id: str, user_in: UserUpdate, db: Session = Depends(get_db)):
    import uuid
    repo = UserRepository(db)
    user = repo.get_by_id(uuid.UUID(user_id))
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    for field, value in user_in.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    return repo.update(user)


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
