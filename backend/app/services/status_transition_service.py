"""Ticket status transition validation service.

Centralizes all business rules for ticket status transitions based on user roles.
"""
from typing import Optional, Set, Tuple
from uuid import UUID

from app.models import User, Ticket, TicketStatus


class StatusTransitionError(Exception):
    """Raised when a status transition is not allowed."""
    def __init__(self, message: str, current_status: str = None, requested_status: str = None):
        super().__init__(message)
        self.current_status = current_status
        self.requested_status = requested_status


class TicketStatusTransitionService:
    """Validates and enforces ticket status transition rules."""

    # Agent allowed transitions: from_status -> set of allowed to_status names
    AGENT_ALLOWED_TRANSITIONS = {
        "ASSIGNED": {"IN_PROGRESS"},
        "IN_PROGRESS": {"WAITING_FOR_CUSTOMER", "RESOLVED"},
        "WAITING_FOR_CUSTOMER": {"IN_PROGRESS"},
        "RESOLVED": {"REOPENED"},  # authorized reopening workflow
    }

    # Statuses agents can NEVER set (regardless of current status)
    AGENT_FORBIDDEN_STATUSES = {"NEW", "ASSIGNED", "CLOSED"}

    # Manager allowed transitions (more permissive)
    MANAGER_ALLOWED_TRANSITIONS = {
        "NEW": {"ASSIGNED", "IN_PROGRESS"},
        "ASSIGNED": {"IN_PROGRESS", "NEW"},  # can reassign
        "IN_PROGRESS": {"WAITING_FOR_CUSTOMER", "RESOLVED", "ASSIGNED"},  # can reassign
        "WAITING_FOR_CUSTOMER": {"IN_PROGRESS", "RESOLVED"},
        "RESOLVED": {"REOPENED", "CLOSED"},
        "REOPENED": {"IN_PROGRESS", "ASSIGNED"},
    }

    # Customer can only reopen resolved tickets (if business rules allow)
    CUSTOMER_ALLOWED_TRANSITIONS = {
        "RESOLVED": {"REOPENED"},
    }

    # Administrator can do everything (no restrictions)
    ADMIN_ALLOWED_TRANSITIONS = None  # None means no restrictions

    def __init__(self, db):
        self.db = db

    def _get_status_name(self, status_id: UUID) -> Optional[str]:
        """Get status name from ID."""
        status = self.db.query(TicketStatus).filter(TicketStatus.id == status_id).first()
        return status.name if status else None

    def _get_status_id(self, status_name: str) -> Optional[UUID]:
        """Get status ID from name."""
        status = self.db.query(TicketStatus).filter(TicketStatus.name == status_name).first()
        return status.id if status else None

    def validate_transition(
        self,
        current_user: User,
        ticket: Ticket,
        new_status_id: UUID,
    ) -> Tuple[bool, Optional[str]]:
        """
        Validate if a status transition is allowed.

        Returns:
            (is_allowed, error_message)
        """
        role_name = current_user.role.name if current_user.role else None
        current_status_name = self._get_status_name(ticket.status_id)
        new_status_name = self._get_status_name(new_status_id)

        if not current_status_name or not new_status_name:
            return False, "Invalid status"

        # No change needed
        if current_status_name == new_status_name:
            return True, None

        # Administrator has no restrictions
        if role_name == "Administrator":
            return True, None

        # Customer permissions
        if role_name == "Customer":
            allowed = self.CUSTOMER_ALLOWED_TRANSITIONS.get(current_status_name, set())
            if new_status_name not in allowed:
                return False, f"Customers cannot change status from {current_status_name} to {new_status_name}"
            return True, None

        # Agent permissions
        if role_name == "Agent":
            # Check if agent owns this ticket
            agent_id = current_user.agent.id if current_user.agent else None
            if ticket.assigned_agent_id != agent_id:
                return False, "Agents can only update their own assigned tickets"

            # Check forbidden statuses
            if new_status_name in self.AGENT_FORBIDDEN_STATUSES:
                return False, f"Agents cannot set ticket status to {new_status_name}"

            # Check allowed transitions
            allowed = self.AGENT_ALLOWED_TRANSITIONS.get(current_status_name, set())
            if new_status_name not in allowed:
                return False, f"Agents cannot transition from {current_status_name} to {new_status_name}. Allowed: {', '.join(sorted(allowed))}"
            return True, None

        # Manager permissions
        if role_name == "Manager":
            allowed = self.MANAGER_ALLOWED_TRANSITIONS.get(current_status_name, set())
            if new_status_name not in allowed:
                return False, f"Managers cannot transition from {current_status_name} to {new_status_name}. Allowed: {', '.join(sorted(allowed))}"
            return True, None

        # Unknown role
        return False, f"Unknown role: {role_name}"

    def get_allowed_next_statuses(self, current_user: User, ticket: Ticket) -> Set[str]:
        """Get the set of status names the user can transition to."""
        role_name = current_user.role.name if current_user.role else None
        current_status_name = self._get_status_name(ticket.status_id)

        if not current_status_name:
            return set()

        if role_name == "Administrator":
            # Return all statuses
            all_statuses = self.db.query(TicketStatus.name).all()
            return {s.name for s in all_statuses}

        if role_name == "Customer":
            return self.CUSTOMER_ALLOWED_TRANSITIONS.get(current_status_name, set())

        if role_name == "Agent":
            # Check ownership
            agent_id = current_user.agent.id if current_user.agent else None
            if ticket.assigned_agent_id != agent_id:
                return set()
            allowed = self.AGENT_ALLOWED_TRANSITIONS.get(current_status_name, set())
            # Remove forbidden
            return allowed - self.AGENT_FORBIDDEN_STATUSES

        if role_name == "Manager":
            return self.MANAGER_ALLOWED_TRANSITIONS.get(current_status_name, set())

        return set()

    def get_agent_allowed_statuses_for_dropdown(self, current_user: User, ticket: Ticket) -> list:
        """Get statuses formatted for frontend dropdown (agent view)."""
        allowed = self.get_allowed_next_statuses(current_user, ticket)
        statuses = self.db.query(TicketStatus).filter(TicketStatus.name.in_(allowed)).all() if allowed else []
        return [{"id": str(s.id), "name": s.name} for s in statuses]