from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user, require_role
from app.repositories.user import UserRepository, RoleRepository
from app.models import User, Role
from app.schemas.auth import UserCreate, UserOut, UserUpdate, RoleCreate, RoleOut, RoleUpdate

router = APIRouter()


@router.get("/", response_model=list[UserOut], dependencies=[Depends(require_role(["Administrator", "Manager"]))])
def list_users(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return UserRepository(db).get_all(skip, limit)


@router.post("/", response_model=UserOut, status_code=status.HTTP_201_CREATED,
             dependencies=[Depends(require_role(["Administrator"]))])
def create_user(user_in: UserCreate, db: Session = Depends(get_db)):
    repo = UserRepository(db)
    if repo.get_by_email(user_in.email):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
    user = User(email=user_in.email, password_hash="", full_name=user_in.full_name, role_id=user_in.role_id)
    return repo.create(user)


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
