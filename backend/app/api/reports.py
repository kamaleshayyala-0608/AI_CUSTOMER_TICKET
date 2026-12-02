from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user, require_role
from app.core.config import settings
from app.repositories.ticket import TicketRepository
from app.repositories.ai import AIConversationRepository, AIFeedbackRepository, AIMessageRepository
from app.models import Ticket, AIConversation, AIFeedback, Agent
from app.schemas.reports import ReportData
from datetime import datetime, timezone

import httpx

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

    # agent metrics with avg response/resolution minutes
    agents = db.query(Agent).all()
    agent_metrics = []
    for a in agents:
        at = [t for t in tickets if t.assigned_agent_id == a.id]
        response_times = []
        resolution_times = []
        for t in at:
            if t.first_response_at and t.created_at:
                response_times.append((t.first_response_at - t.created_at).total_seconds() / 60.0)
            if t.resolved_at and t.created_at:
                resolution_times.append((t.resolved_at - t.created_at).total_seconds() / 60.0)
        agent_metrics.append({
            "agent_id": str(a.id),
            "agent_name": a.name,
            "assigned_tickets": len(at),
            "resolved_tickets": sum(1 for t in at if t.status and t.status.name.upper() == "RESOLVED"),
            "avg_response_time_minutes": round(sum(response_times) / len(response_times), 2) if response_times else None,
            "avg_resolution_time_minutes": round(sum(resolution_times) / len(resolution_times), 2) if resolution_times else None,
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
        generated_at=datetime.now(timezone.utc),
    )


def _powerbi_configured() -> bool:
    return all([
        settings.POWERBI_TENANT_ID,
        settings.POWERBI_CLIENT_ID,
        settings.POWERBI_CLIENT_SECRET,
        settings.POWERBI_EMBED_URL,
    ])


@router.get("/powerbi/embed-token", dependencies=[Depends(require_role(["Administrator", "Manager"]))])
def powerbi_embed_token(current_user=Depends(get_current_user)):
    """Return a Power BI embed token. Returns 501 when Power BI settings are not configured."""
    if not _powerbi_configured():
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Power BI is not configured. Set POWERBI_TENANT_ID, POWERBI_CLIENT_ID, "
                   "POWERBI_CLIENT_SECRET and POWERBI_EMBED_URL.",
        )
    try:
        token_url = f"https://login.microsoftonline.com/{settings.POWERBI_TENANT_ID}/oauth2/v2.0/token"
        data = {
            "grant_type": "client_credentials",
            "client_id": settings.POWERBI_CLIENT_ID,
            "client_secret": settings.POWERBI_CLIENT_SECRET,
            "scope": "https://analysis.windows.net/powerbi/api/.default",
        }
        with httpx.Client(timeout=15.0) as client:
            resp = client.post(token_url, data=data)
            resp.raise_for_status()
            access_token = resp.json()["access_token"]

            embed_url = f"{settings.POWERBI_EMBED_URL.rstrip('/')}/generateToken"
            headers = {"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"}
            body = {
                "accessLevel": "View",
                "datasetId": settings.POWERBI_DATASET_ID,
                "reportId": settings.POWERBI_REPORT_ID,
            }
            resp = client.post(embed_url, headers=headers, json=body)
            resp.raise_for_status()
            return resp.json()
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Power BI token request failed: {exc}",
        )
