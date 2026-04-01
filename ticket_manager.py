"""
ticket_manager.py
-----------------
ITSM ticket queue manager for MSP 2nd line field engineers.
Tracks incidents with SLA thresholds, priority escalation,
and ServiceNow-style status lifecycle.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import uuid


# SLA thresholds by priority (hours to resolution)
SLA_THRESHOLDS = {
    "P1": 4,
    "P2": 8,
    "P3": 24,
    "P4": 72,
}

VALID_STATUSES = {"open", "in_progress", "pending", "resolved", "closed"}
VALID_PRIORITIES = set(SLA_THRESHOLDS.keys())


@dataclass
class Ticket:
    """Represents a single ITSM support ticket."""
    ticket_id: str
    title: str
    description: str
    priority: str
    client: str
    status: str = "open"
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    resolved_at: Optional[str] = None
    notes: List[str] = field(default_factory=list)


class TicketManager:
    """
    Manages a queue of ITSM support tickets with SLA tracking.
    Modelled on ServiceNow-style incident management for MSP environments.
    """

    def __init__(self):
        self._tickets: Dict[str, Ticket] = {}

    # --- Ticket Lifecycle ---

    def create_ticket(
        self,
        title: str,
        description: str,
        priority: str,
        client: str,
    ) -> str:
        """
        Create a new support ticket.

        Args:
            title: Short description of the issue.
            description: Full issue description.
            priority: One of P1, P2, P3, P4.
            client: Client/company name.

        Returns:
            ticket_id: Unique ticket identifier (e.g. 'INC-XXXXXXXX').
        """
        if priority not in VALID_PRIORITIES:
            raise ValueError(f"Invalid priority '{priority}'. Must be one of {sorted(VALID_PRIORITIES)}.")

        ticket_id = f"INC-{uuid.uuid4().hex[:8].upper()}"
        ticket = Ticket(
            ticket_id=ticket_id,
            title=title,
            description=description,
            priority=priority,
            client=client,
        )
        self._tickets[ticket_id] = ticket
        return ticket_id

    def update_status(self, ticket_id: str, status: str, note: Optional[str] = None) -> Ticket:
        """
        Update the status of an existing ticket.

        Args:
            ticket_id: The ticket to update.
            status: New status (open, in_progress, pending, resolved, closed).
            note: Optional progress note to append.

        Returns:
            Updated Ticket object.
        """
        ticket = self._get_ticket(ticket_id)
        if status not in VALID_STATUSES:
            raise ValueError(f"Invalid status '{status}'. Must be one of {sorted(VALID_STATUSES)}.")
        ticket.status = status
        ticket.updated_at = datetime.now().isoformat()
        if status in ("resolved", "closed"):
            ticket.resolved_at = datetime.now().isoformat()
        if note:
            ticket.notes.append(f"[{datetime.now().isoformat()}] {note}")
        return ticket

    def get_ticket(self, ticket_id: str) -> Ticket:
        """Retrieve a ticket by ID."""
        return self._get_ticket(ticket_id)

    # --- SLA Tracking ---

    def get_sla_status(self, ticket_id: str) -> dict:
        """
        Check SLA compliance for a ticket.

        Returns a dict with:
            - ticket_id
            - priority
            - sla_hours: the allowed resolution time
            - elapsed_hours: how long since creation
            - breached: True if elapsed > sla threshold and not yet resolved
            - status
        """
        ticket = self._get_ticket(ticket_id)
        created = datetime.fromisoformat(ticket.created_at)
        now = datetime.now()
        elapsed = (now - created).total_seconds() / 3600.0
        sla_hours = SLA_THRESHOLDS[ticket.priority]
        already_resolved = ticket.status in ("resolved", "closed")
        breached = not already_resolved and elapsed > sla_hours

        return {
            "ticket_id": ticket_id,
            "priority": ticket.priority,
            "sla_hours": sla_hours,
            "elapsed_hours": round(elapsed, 2),
            "breached": breached,
            "status": ticket.status,
        }

    # --- Reporting ---

    def get_summary(self) -> dict:
        """
        Return a high-level queue metrics summary.

        Returns:
            total, open, in_progress, resolved, closed, breached_count, by_priority
        """
        total = len(self._tickets)
        by_status: Dict[str, int] = {s: 0 for s in VALID_STATUSES}
        by_priority: Dict[str, int] = {p: 0 for p in VALID_PRIORITIES}
        breached_count = 0

        for ticket_id, ticket in self._tickets.items():
            by_status[ticket.status] = by_status.get(ticket.status, 0) + 1
            by_priority[ticket.priority] = by_priority.get(ticket.priority, 0) + 1
            sla = self.get_sla_status(ticket_id)
            if sla["breached"]:
                breached_count += 1

        return {
            "total": total,
            "open": by_status.get("open", 0),
            "in_progress": by_status.get("in_progress", 0),
            "pending": by_status.get("pending", 0),
            "resolved": by_status.get("resolved", 0),
            "closed": by_status.get("closed", 0),
            "breached_count": breached_count,
            "by_priority": by_priority,
        }

    def list_tickets(
        self,
        client: Optional[str] = None,
        priority: Optional[str] = None,
        status: Optional[str] = None,
    ) -> List[Ticket]:
        """Return tickets filtered by optional criteria."""
        tickets = list(self._tickets.values())
        if client:
            tickets = [t for t in tickets if t.client.lower() == client.lower()]
        if priority:
            tickets = [t for t in tickets if t.priority == priority]
        if status:
            tickets = [t for t in tickets if t.status == status]
        return tickets

    # --- Private Helpers ---

    def _get_ticket(self, ticket_id: str) -> Ticket:
        if ticket_id not in self._tickets:
            raise KeyError(f"Ticket '{ticket_id}' not found.")
        return self._tickets[ticket_id]
