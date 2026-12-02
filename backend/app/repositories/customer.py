from typing import Optional, List
from uuid import UUID
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_, func, desc
from app.models import Customer, Ticket


class CustomerRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, customer_id: UUID) -> Optional[Customer]:
        return (
            self.db.query(Customer)
            .options(joinedload(Customer.tickets))
            .filter(Customer.id == customer_id)
            .first()
        )

    def get_by_user_id(self, user_id: UUID) -> Optional[Customer]:
        return self.db.query(Customer).filter(Customer.user_id == user_id).first()

    def get_by_email(self, email: str) -> Optional[Customer]:
        return self.db.query(Customer).filter(Customer.email == email).first()

    def get_all(self, skip: int = 0, limit: int = 100) -> List[Customer]:
        return self.db.query(Customer).offset(skip).limit(limit).all()

    def create(self, customer: Customer) -> Customer:
        self.db.add(customer)
        self.db.commit()
        self.db.refresh(customer)
        return customer

    def update(self, customer: Customer) -> Customer:
        self.db.commit()
        self.db.refresh(customer)
        return customer

    def get_with_tickets(self, customer_id: UUID) -> Optional[Customer]:
        return (
            self.db.query(Customer)
            .options(joinedload(Customer.tickets))
            .filter(Customer.id == customer_id)
            .first()
        )
