"""Tests for ticket_queue.py"""
import pytest
from ticket_queue import TicketQueue, Ticket, VALID_PRIORITIES


@pytest.fixture
def queue():
    return TicketQueue()


class TestCreateTicket:
    def test_create_returns_ticket_id(self, queue):
        tid = queue.create_ticket("VPN not working", priority="high")
        assert tid.startswith("TKT-")

    def test_created_ticket_is_open(self, queue):
        tid = queue.create_ticket("VPN not working", priority="high")
        ticket = queue.get_ticket(tid)
        assert ticket.status == "open"

    def test_create_invalid_priority_raises(self, queue):
        with pytest.raises(ValueError):
            queue.create_ticket("VPN issue", priority="urgent")

    def test_create_all_valid_priorities(self, queue):
        for p in VALID_PRIORITIES:
            tid = queue.create_ticket(f"Test {p}", priority=p)
            ticket = queue.get_ticket(tid)
            assert ticket.priority == p

    def test_ticket_title_stored(self, queue):
        tid = queue.create_ticket("Printer offline", priority="low")
        ticket = queue.get_ticket(tid)
        assert ticket.title == "Printer offline"


class TestAssignTicket:
    def test_assign_sets_assignee(self, queue):
        tid = queue.create_ticket("Issue", priority="medium")
        queue.assign_ticket(tid, "niveditha")
        ticket = queue.get_ticket(tid)
        assert ticket.assignee == "niveditha"

    def test_assign_sets_in_progress(self, queue):
        tid = queue.create_ticket("Issue", priority="medium")
        queue.assign_ticket(tid, "niveditha")
        ticket = queue.get_ticket(tid)
        assert ticket.status == "in_progress"


class TestEscalateTicket:
    def test_escalate_sets_status(self, queue):
        tid = queue.create_ticket("Critical server down", priority="critical")
        queue.escalate_ticket(tid, "Exceeds 1hr SLA")
        ticket = queue.get_ticket(tid)
        assert ticket.status == "escalated"

    def test_escalate_stores_reason(self, queue):
        tid = queue.create_ticket("Critical server down", priority="critical")
        queue.escalate_ticket(tid, "Exceeds 1hr SLA")
        ticket = queue.get_ticket(tid)
        assert ticket.escalation_reason == "Exceeds 1hr SLA"

    def test_cannot_escalate_resolved_ticket(self, queue):
        tid = queue.create_ticket("Issue", priority="low")
        queue.resolve_ticket(tid, "Fixed")
        with pytest.raises(ValueError):
            queue.escalate_ticket(tid, "Too late")


class TestResolveClose:
    def test_resolve_sets_status(self, queue):
        tid = queue.create_ticket("Issue", priority="low")
        queue.resolve_ticket(tid, "Rebooted device")
        ticket = queue.get_ticket(tid)
        assert ticket.status == "resolved"

    def test_close_resolved_ticket(self, queue):
        tid = queue.create_ticket("Issue", priority="low")
        queue.resolve_ticket(tid, "Fixed")
        queue.close_ticket(tid)
        ticket = queue.get_ticket(tid)
        assert ticket.status == "closed"

    def test_close_non_resolved_raises(self, queue):
        tid = queue.create_ticket("Issue", priority="low")
        with pytest.raises(ValueError):
            queue.close_ticket(tid)


class TestQueueSummary:
    def test_summary_empty_queue(self, queue):
        summary = queue.queue_summary()
        assert summary["total"] == 0

    def test_summary_counts_tickets(self, queue):
        queue.create_ticket("A", priority="high")
        queue.create_ticket("B", priority="low")
        summary = queue.queue_summary()
        assert summary["total"] == 2

    def test_summary_by_priority(self, queue):
        queue.create_ticket("A", priority="high")
        queue.create_ticket("B", priority="high")
        queue.create_ticket("C", priority="low")
        summary = queue.queue_summary()
        assert summary["by_priority"]["high"] == 2
        assert summary["by_priority"]["low"] == 1


class TestListTickets:
    def test_list_by_status(self, queue):
        tid1 = queue.create_ticket("A", priority="high")
        tid2 = queue.create_ticket("B", priority="medium")
        queue.resolve_ticket(tid2, "Done")
        open_tickets = queue.list_tickets(status="open")
        assert all(t.status == "open" for t in open_tickets)
        assert len(open_tickets) == 1

    def test_list_by_assignee(self, queue):
        tid1 = queue.create_ticket("A", priority="high")
        tid2 = queue.create_ticket("B", priority="medium")
        queue.assign_ticket(tid1, "alice")
        queue.assign_ticket(tid2, "bob")
        alice_tickets = queue.list_tickets(assignee="alice")
        assert len(alice_tickets) == 1
        assert alice_tickets[0].assignee == "alice"

    def test_get_nonexistent_ticket_raises(self, queue):
        with pytest.raises(KeyError):
            queue.get_ticket("TKT-NOTREAL")


class TestAddNote:
    def test_add_note_stored(self, queue):
        tid = queue.create_ticket("Issue", priority="medium")
        queue.add_note(tid, "Checked device remotely", author="niveditha")
        ticket = queue.get_ticket(tid)
        assert any("Checked device remotely" in note for note in ticket.notes)
