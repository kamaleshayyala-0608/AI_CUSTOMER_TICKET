"""Seed data for development. Run with: python -m scripts.seed"""
import uuid
from datetime import datetime, timezone, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.core.config import settings
from app.models import (
    Base, Role, User, Customer, Agent, TicketCategory, TicketPriority,
    TicketStatus, SLARule, KnowledgeDocument,
)
from app.services.auth_service import hash_password

ROLES = ["Administrator", "Manager", "Agent", "Customer"]
STATUSES = ["NEW", "ASSIGNED", "IN_PROGRESS", "PENDING", "RESOLVED", "CLOSED", "REOPENED", "ESCALATED"]
PRIORITIES = [("LOW", 1), ("MEDIUM", 2), ("HIGH", 3), ("CRITICAL", 4)]
CATEGORIES = ["Product Issue", "Technical Issue", "Billing", "Account", "Access/Login", "General Query", "Complaint", "Other"]

SLA_RULES = [
    ("CRITICAL", 15, 240, 30),
    ("HIGH", 60, 480, 120),
    ("MEDIUM", 240, 1440, 360),
    ("LOW", 480, 2880, 720),
]

KNOWLEDGE = [
    ("Password Reset", "To reset your password, go to the login page and click 'Forgot Password'. Enter your email address and follow the reset link sent to your inbox.", "Account", "FAQ", "APPROVED"),
    ("Billing Inquiry", "You can view your invoices in the Billing section of your account portal. For disputes, contact billing support with your invoice number.", "Billing", "FAQ", "APPROVED"),
    ("Login Issues", "If you cannot log in, ensure your account is active and you are using the correct email. Clear your browser cache or try incognito mode.", "Access/Login", "Troubleshooting", "APPROVED"),
    ("Product Features", "Our platform supports ticket management, AI chat, SLA tracking, and reporting dashboards for support teams.", "Product Issue", "Product Guide", "APPROVED"),
    ("Technical Troubleshooting", "For technical errors, check your internet connection, disable browser extensions, and ensure you are using a supported browser version.", "Technical Issue", "Troubleshooting", "APPROVED"),
    ("Refund Policy", "Refund requests must be submitted within 30 days of purchase with proof of payment.", "Billing", "Policy", "DRAFT"),
]


def seed():
    engine = create_engine(settings.DATABASE_URL)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    db = Session()

    # Roles
    role_objs = {}
    for name in ROLES:
        r = db.query(Role).filter(Role.name == name).first()
        if not r:
            r = Role(id=uuid.uuid4(), name=name, description=f"{name} role")
            db.add(r)
            db.commit()
        role_objs[name] = r

    def get_user(email):
        return db.query(User).filter(User.email == email).first()

    def create_user(email, password, full_name, role_name):
        u = get_user(email)
        if not u:
            u = User(
                id=uuid.uuid4(), email=email, password_hash=hash_password(password),
                full_name=full_name, role_id=role_objs[role_name].id, is_active=True, is_verified=True,
            )
            db.add(u)
            db.commit()
        return u

    admin = create_user("admin@example.com", "Admin123!", "System Administrator", "Administrator")
    manager = create_user("manager@example.com", "Manager123!", "Support Manager", "Manager")
    agent = create_user("agent@example.com", "Agent123!", "Support Agent", "Agent")
    customer = create_user("customer@example.com", "Customer123!", "Demo Customer", "Customer")

    # Customer profile
    if not db.query(Customer).filter(Customer.email == "customer@example.com").first():
        db.add(Customer(id=uuid.uuid4(), user_id=customer.id, name="Demo Customer",
                        email="customer@example.com", phone="+1-555-0100", account_status="active"))

    # Agent profile
    if not db.query(Agent).filter(Agent.email == "agent@example.com").first():
        db.add(Agent(id=uuid.uuid4(), user_id=agent.id, employee_id="AGT-001", name="Support Agent",
                     email="agent@example.com", is_available=True))
    db.commit()

    # Statuses
    status_objs = {}
    for name in STATUSES:
        s = db.query(TicketStatus).filter(TicketStatus.name == name).first()
        if not s:
            s = TicketStatus(id=uuid.uuid4(), name=name, description=f"{name} status")
            db.add(s)
            db.commit()
        status_objs[name] = s

    # Priorities
    priority_objs = {}
    for name, level in PRIORITIES:
        p = db.query(TicketPriority).filter(TicketPriority.name == name).first()
        if not p:
            p = TicketPriority(id=uuid.uuid4(), name=name, level=level, description=f"{name} priority")
            db.add(p)
            db.commit()
        priority_objs[name] = p

    # Categories
    category_objs = {}
    for name in CATEGORIES:
        c = db.query(TicketCategory).filter(TicketCategory.name == name).first()
        if not c:
            c = TicketCategory(id=uuid.uuid4(), name=name, description=f"{name} category")
            db.add(c)
            db.commit()
        category_objs[name] = c

    # SLA rules
    for pname, resp, res, esc in SLA_RULES:
        p = priority_objs[pname]
        exists = db.query(SLARule).filter(SLARule.priority_id == p.id).first()
        if not exists:
            db.add(SLARule(id=uuid.uuid4(), priority_id=p.id, response_target_minutes=resp,
                           resolution_target_minutes=res, escalation_threshold_minutes=esc))
    db.commit()

    # Knowledge
    for title, content, cat, dtype, status in KNOWLEDGE:
        exists = db.query(KnowledgeDocument).filter(KnowledgeDocument.title == title).first()
        if not exists:
            doc = KnowledgeDocument(
                id=uuid.uuid4(), title=title, content=content, category=cat,
                document_type=dtype, status=status, version="1.0", created_by_id=admin.id,
            )
            db.add(doc)
            db.commit()
            if status == "APPROVED" and content:
                from app.services.rag_service import RAGService
                RAGService(db=db).ingest_document(doc, content)

    db.close()
    print("Seed data created.")
    print("Credentials: admin@example.com / Admin123! (Administrator)")
    print("             manager@example.com / Manager123! (Manager)")
    print("             agent@example.com / Agent123! (Agent)")
    print("             customer@example.com / Customer123! (Customer)")


if __name__ == "__main__":
    seed()
