from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime


class TicketMetric(BaseModel):
    total_tickets: int
    open_tickets: int
    pending_tickets: int
    resolved_tickets: int
    escalated_tickets: int
    closed_tickets: int


class AgentMetric(BaseModel):
    agent_id: str
    agent_name: str
    assigned_tickets: int
    resolved_tickets: int
    avg_response_time_minutes: Optional[float] = None
    avg_resolution_time_minutes: Optional[float] = None


class SLAMetric(BaseModel):
    total_sla_records: int
    on_track: int
    at_risk: int
    breached: int
    completed: int


class AIMetric(BaseModel):
    total_conversations: int
    total_messages: int
    ai_responses: int
    human_escalations: int
    customer_confirmed_resolutions: int
    negative_feedback: int


class ReportData(BaseModel):
    ticket_metrics: TicketMetric
    agent_metrics: List[AgentMetric]
    sla_metrics: SLAMetric
    ai_metrics: AIMetric
    generated_at: datetime
