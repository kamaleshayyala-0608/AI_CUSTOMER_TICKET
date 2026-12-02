from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user, require_role
from app.repositories.ticket import TicketRepository
from app.repositories.ai import AIConversationRepository, AIFeedbackRepository, AIMessageRepository
from app.models import Ticket, AIConversation, AIFeedback
from app.schemas.reports import ReportData
from datetime import datetime

router = APIRouter()


@router.get("/dashboard", response_model=ReportData,
            dependencies=[Depends(require_role(["Administrator", "Manager"]))])
def dashboard(current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    ticket_repo = TicketRepository(db)
    tickets, _ = ticket_repo.get_all(limit=10000)
    total = len(tickets)
    open_tickets = sum(1 for t in tickets if t.status and t.status.name.upper() not in ("RESOLVED", "CLOSED"))
    resolved = sum(1 for t in tickets if t.status and t.status.name.upper() == "RESOLVED")
    closed = sum(1 for t in tickets if t.status and t.status.name.upper() == "CLOSED")
    pending = sum(1 for t in tickets if t.status and t.status.name.upper() == "PENDING")
    escalated = sum(1 for t in tickets if t.status and t.status.name.upper() == "ESCALATED")

    # agent metrics (simple)
    agents = db.query(__import__("app.models", fromlist=["Agent"]).Agent).all()
    agent_metrics = []
    for a in agents:
        at = [t for t in tickets if t.assigned_agent_id == a.id]
        agent_metrics.append({
            "agent_id": str(a.id),
            "agent_name": a.name,
            "assigned_tickets": len(at),
            "resolved_tickets": sum(1 for t in at if t.status and t.status.name.upper() == "RESOLVED"),
            "avg_response_time_minutes": None,
            "avg_resolution_time_minutes": None,
        })

    # SLA metrics
    from app.repositories.sla import SLARecordRepository
    sla_records = SLARecordRepository(db).get_all()
    sla_metrics = {
        "total_sla_records": len(sla_records),
        "on_track": sum(1 for r in sla_records if r.sla_status == "ON_TRACK"),
        "at_risk": sum(1 for r in sla_records if r.sla_status == "AT_RISK"),
        "breached": sum(1 for r in sla_records if r.sla_status == "BREACHED"),
        "completed": sum(1 for r in sla_records if r.sla_status == "COMPLETED"),
    }

    # AI metrics
    from app.services.sla_service import AIAnalyticsService
    ai_metrics = AIAnalyticsService(db).metrics()

    return ReportData(
        ticket_metrics={
            "total_tickets": total,
            "open_tickets": open_tickets,
            "pending_tickets": pending,
            "resolved_tickets": resolved,
            "escalated_tickets": escalated,
            "closed_tickets": closed,
        },
        agent_metrics=agent_metrics,
        sla_metrics=sla_metrics,
        ai_metrics=ai_metrics,
        generated_at=datetime.utcnow(),
    )
