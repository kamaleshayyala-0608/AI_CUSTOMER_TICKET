from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user, require_role
from app.repositories.customer import CustomerRepository
from app.models import Customer
from app.schemas.customers import CustomerCreate, CustomerOut, CustomerUpdate, CustomerProfile

router = APIRouter()


@router.post("/", response_model=CustomerOut, status_code=status.HTTP_201_CREATED)
def create_customer(customer_in: CustomerCreate, db: Session = Depends(get_db)):
    repo = CustomerRepository(db)
    if repo.get_by_email(customer_in.email):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
    customer = Customer(**customer_in.model_dump())
    return repo.create(customer)


@router.get("/me", response_model=CustomerProfile)
def my_profile(current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    repo = CustomerRepository(db)
    customer = repo.get_by_user_id(current_user.id)
    if not customer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer profile not found")
    return customer


@router.get("/{customer_id}", response_model=CustomerOut, dependencies=[Depends(require_role(["Administrator", "Manager", "Agent"]))])
def get_customer(customer_id: str, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    import uuid
    repo = CustomerRepository(db)
    customer = repo.get_by_id(uuid.UUID(customer_id))
    if not customer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found")
    # Customers only access their own
    if current_user.role and current_user.role.name == "Customer":
        cust = repo.get_by_user_id(current_user.id)
        if not cust or cust.id != customer.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your own record")
    return customer


@router.patch("/me", response_model=CustomerProfile)
def update_my_profile(customer_in: CustomerUpdate, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    repo = CustomerRepository(db)
    customer = repo.get_by_user_id(current_user.id)
    if not customer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer profile not found")
    for field, value in customer_in.model_dump(exclude_unset=True).items():
        setattr(customer, field, value)
    return repo.update(customer)
