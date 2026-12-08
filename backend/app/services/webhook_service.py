import hashlib
import hmac
import json
import logging
import time
from typing import Any, Dict, Optional

import httpx
from fastapi.background import BackgroundTasks

from app.core.config import settings

logger = logging.getLogger("css.webhook")


class WebhookService:
    """Emits HMAC-signed JSON events to n8n."""

    def __init__(self, background_tasks: Optional[BackgroundTasks] = None):
        self.background_tasks = background_tasks
        self.base_url = settings.N8N_WEBHOOK_BASE_URL
        self.secret = settings.N8N_WEBHOOK_SECRET
        self.timeout = 10.0
        self.max_retries = 3
        self.retry_delay = 1.0

    def _signed_headers(self, body: bytes) -> Dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.secret:
            signature = hmac.new(
                self.secret.encode(), body, hashlib.sha256
            ).hexdigest()
            headers["X-Hub-Signature-256"] = f"sha256={signature}"
        return headers

    def _post(self, url: str, body: bytes, headers: Dict[str, str]) -> None:
        last_error: Optional[Exception] = None
        for attempt in range(1, self.max_retries + 1):
            try:
                with httpx.Client(timeout=self.timeout) as client:
                    resp = client.post(url, content=body, headers=headers)
                    if resp.is_success:
                        return
                    logger.warning(
                        "webhook attempt %d failed: %s %s",
                        attempt, resp.status_code, resp.text[:200],
                    )
            except Exception as exc:  # httpx.RequestError etc.
                last_error = exc
                logger.warning("webhook attempt %d raised: %s", attempt, exc)
            if attempt < self.max_retries:
                time.sleep(self.retry_delay * attempt)
        logger.error(
            "webhook failed after %d attempts to %s: %s",
            self.max_retries, url, last_error,
        )

    def emit(self, event_type: str, payload: Dict[str, Any]) -> None:
        if not self.base_url:
            logger.debug("N8N_WEBHOOK_BASE_URL not configured; skipping event %s", event_type)
            return

        body = json.dumps({"event": event_type, "payload": payload}, default=str).encode()
        headers = self._signed_headers(body)
        url = f"{self.base_url.rstrip('/')}/{event_type}"

        def _send() -> None:
            self._post(url, body, headers)

        if self.background_tasks is not None:
            self.background_tasks.add_task(_send)
        else:
            _send()

    # Convenience emitters -------------------------------------------------
    def ticket_created(self, ticket, customer) -> None:
        self.emit("ticket.created", {
            "ticket_id": str(ticket.id),
            "ticket_number": ticket.ticket_number,
            "subject": ticket.subject,
            "status": ticket.status.name if ticket.status else None,
            "priority": ticket.priority.name if ticket.priority else None,
            "category": ticket.category.name if ticket.category else None,
            "customer_id": str(customer.id),
            "customer_email": customer.email,
            "created_at": ticket.created_at.isoformat() if ticket.created_at else None,
        })

    def ticket_assigned(self, ticket, agent, customer, assigned_by_id=None) -> None:
        self.emit("ticket.assigned", {
            "ticket_id": str(ticket.id),
            "ticket_number": ticket.ticket_number,
            "agent_id": str(agent.id),
            "agent_email": agent.email,
            "customer_id": str(customer.id),
            "assigned_by_id": str(assigned_by_id) if assigned_by_id else None,
            "assigned_at": time.time(),
        })

    def ticket_resolved(self, ticket, customer) -> None:
        self.emit("ticket.resolved", {
            "ticket_id": str(ticket.id),
            "ticket_number": ticket.ticket_number,
            "customer_id": str(customer.id),
            "resolved_at": ticket.resolved_at.isoformat() if ticket.resolved_at else None,
        })

    def sla_at_risk(self, ticket, agent=None) -> None:
        self.emit("sla.at_risk", {
            "ticket_id": str(ticket.id),
            "ticket_number": ticket.ticket_number,
            "agent_id": str(agent.id) if agent else None,
            "agent_email": agent.email if agent else None,
        })

    def sla_breached(self, ticket, agent=None) -> None:
        self.emit("sla.breached", {
            "ticket_id": str(ticket.id),
            "ticket_number": ticket.ticket_number,
            "agent_id": str(agent.id) if agent else None,
            "agent_email": agent.email if agent else None,
        })

    def ticket_unassigned_escalation(self, ticket, customer=None, manager_email=None) -> None:
        self.emit("ticket.unassigned_escalation", {
            "ticket_id": str(ticket.id),
            "ticket_number": ticket.ticket_number,
            "subject": ticket.subject,
            "customer_id": str(customer.id) if customer else None,
            "customer_email": customer.email if customer else None,
            "manager_email": manager_email,
            "reason": "No eligible support agent available for automatic assignment",
        })
