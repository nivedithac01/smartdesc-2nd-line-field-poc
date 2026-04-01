"""
ticket_queue.py
---------------
ITSM ticket queue manager for MSP 2nd line field engineers.
Supports ticket creation, prioritisation, SLA tracking, assignment,
escalation, and closure — aligned to ITIL-based workflows.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import uuid


# SLA response/resolution targets (in minutes) per priority
SLA_TARGETS = {
    "critical": {"response": 15, "resolution": 60},
    "high":     {"response": 30, "resolution": 240},
    "medium":   {"response": 120, "resolution": 480},
    "low":      {"response": 480, "resolution": 1440},
}

VALID_STATUSES = {"open", "in_progress", "escalated", "resolved", "closed"}
VALID_PRIORITIES = {"critical", "high", "medium", "low"}


@dataclass
class Ticket:
    """Represents an ITSM support ticket."""
    ticket_id: str
    title: str
    description: str
    priority: str
    status: str = "open"
    assignee: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    resolved_at: Optional[datetime] = None
    escalation_reason: Optional[str] = None
    notes: List[str] = field(default_factory=list)

    @property
    def sla_response_deadline(self) -> datetime:
        minutes = SLA_TARGETS.get(self.priority, {}).get("response", 120)
        return self.created_at + timedelta(minutes=minutes)

    @property
    def sla_resolution_deadline(self) -> datetime:
        minutes = SLA_TARGETS.get(self.priority, {}).get("resolution", 480)
        return self.created_at + timedelta(minutes=minutes)

    @property
    def is_sla_breached(self) -> bool:
        now = datetime.now()
        if self.status in {"resolved", "closed"}:
            if self.resolved_at:
                return self.resolved_at > self.sla_resolution_deadline
            return False
        return now > self.sla_resolution_deadline

    @property
    def age_minutes(self) -> float:
        return (datetime.now() - self.created_at).total_seconds() / 60


class TicketQueue:
    """
    ITIL-aligned ticket queue for 2nd line MSP support.
    Manages the full lifecycle: open -> in_progress -> resolved -> closed,
    with escalation paths and SLA breach detection.
    """

    def __init__(self):
        self._tickets: Dict[str, Ticket] = {}

    # --- Ticket Lifecycle ---

    def create_ticket(
        self,
        title: str,
        description: str = "",
        priority: str = "medium",
        assignee: Optional[str] = None,
    ) -> str:
        """Create a new ticket. Returns the ticket ID."""
        priority = priority.lower()
        if priority not in VALID_PRIORITIES:
            raise ValueError(f"Invalid priority '{priority}'. Must be one of: {VALID_PRIORITIES}")

        ticket_id = f"TKT-{uuid.uuid4().hex[:8].upper()}"
        ticket = Ticket(
            ticket_id=ticket_id,
            title=title,
            description=description,
            priority=priority,
            assignee=assignee,
        )
        self._tickets[ticket_id] = ticket
        return ticket_id

    def assign_ticket(self, ticket_id: str, engineer: str) -> Ticket:
        """Assign a ticket to a field engineer and set status to in_progress."""
        ticket = self._get_ticket(ticket_id)
        ticket.assignee = engineer
        ticket.status = "in_progress"
        ticket.updated_at = datetime.now()
        ticket.notes.append(f"Assigned to {engineer}")
        return ticket

    def add_note(self, ticket_id: str, note: str, author: str = "system") -> Ticket:
        """Add a work note to a ticket."""
        ticket = self._get_ticket(ticket_id)
        ticket.notes.append(f"[{datetime.now().strftime('%H:%M')}] {author}: {note}")
        ticket.updated_at = datetime.now()
        return ticket

    def escalate_ticket(self, ticket_id: str, reason: str) -> Ticket:
        """Escalate a ticket (e.g., to 3rd line or management)."""
        ticket = self._get_ticket(ticket_id)
        if ticket.status in {"resolved", "closed"}:
            raise ValueError(f"Cannot escalate a {ticket.status} ticket.")
        ticket.status = "escalated"
        ticket.escalation_reason = reason
        ticket.updated_at = datetime.now()
        ticket.notes.append(f"ESCALATED: {reason}")
        return ticket

    def resolve_ticket(self, ticket_id: str, resolution_note: str) -> Ticket:
        """Mark a ticket as resolved with a resolution note."""
        ticket = self._get_ticket(ticket_id)
        ticket.status = "resolved"
        ticket.resolved_at = datetime.now()
        ticket.updated_at = datetime.now()
        ticket.notes.append(f"RESOLVED: {resolution_note}")
        return ticket

    def close_ticket(self, ticket_id: str) -> Ticket:
        """Close a resolved ticket after confirmation."""
        ticket = self._get_ticket(ticket_id)
        if ticket.status != "resolved":
            raise ValueError(f"Only resolved tickets can be closed. Current status: {ticket.status}")
        ticket.status = "closed"
        ticket.updated_at = datetime.now()
        return ticket

    # --- Query & Reporting ---

    def get_ticket(self, ticket_id: str) -> Ticket:
        return self._get_ticket(ticket_id)

    def list_tickets(
        self,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        assignee: Optional[str] = None,
    ) -> List[Ticket]:
        """List tickets, optionally filtered."""
        tickets = list(self._tickets.values())
        if status:
            tickets = [t for t in tickets if t.status == status]
        if priority:
            tickets = [t for t in tickets if t.priority == priority]
        if assignee:
            tickets = [t for t in tickets if t.assignee == assignee]
        # Sort by priority then age
        priority_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        tickets.sort(key=lambda t: (priority_order.get(t.priority, 99), t.created_at))
        return tickets

    def get_sla_breached(self) -> List[Ticket]:
        """Return all open/in_progress tickets that have breached SLA."""
        return [
            t for t in self._tickets.values()
            if t.status in {"open", "in_progress"} and t.is_sla_breached
        ]

    def queue_summary(self) -> dict:
        """Return a summary of the current ticket queue."""
        all_tickets = list(self._tickets.values())
        by_status: Dict[str, int] = {}
        by_priority: Dict[str, int] = {}
        for t in all_tickets:
            by_status[t.status] = by_status.get(t.status, 0) + 1
            by_priority[t.priority] = by_priority.get(t.priority, 0) + 1
        breached = self.get_sla_breached()
        return {
            "total": len(all_tickets),
            "by_status": by_status,
            "by_priority": by_priority,
            "sla_breached_count": len(breached),
        }

    # --- Private ---

    def _get_ticket(self, ticket_id: str) -> Ticket:
        if ticket_id not in self._tickets:
            raise KeyError(f"Ticket '{ticket_id}' not found.")
        return self._tickets[ticket_id]
