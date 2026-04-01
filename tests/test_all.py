"""
tests/test_all.py
-----------------
Pytest test suite for the MSP 2nd Line Field Support Toolkit.
Covers NetworkDiagnostics, ADManager, EndpointHealthChecker, and TicketManager.
"""

import sys
import os

# Ensure the project root is on sys.path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from network_diagnostics import NetworkDiagnostics, DiagnosticResult
from ad_manager import ADManager
from endpoint_health import EndpointHealthChecker
from ticket_manager import TicketManager


# ---------------------------------------------------------------------------
# NetworkDiagnostics tests
# ---------------------------------------------------------------------------

class TestNetworkDiagnostics:
    """Tests for NetworkDiagnostics class."""

    def setup_method(self):
        self.nd = NetworkDiagnostics()

    def test_check_dns_returns_diagnostic_result(self):
        """check_dns should return a DiagnosticResult regardless of resolution outcome."""
        result = self.nd.check_dns("localhost")
        assert isinstance(result, DiagnosticResult)
        assert result.check_type == "dns"
        assert result.target == "localhost"
        assert isinstance(result.success, bool)
        assert isinstance(result.message, str)
        assert isinstance(result.details, dict)

    def test_check_dns_invalid_host_returns_failure(self):
        """check_dns on an invalid hostname should return success=False."""
        result = self.nd.check_dns("this.hostname.does.not.exist.invalid")
        assert result.success is False
        assert result.check_type == "dns"

    def test_check_port_returns_diagnostic_result(self):
        """check_port should return a DiagnosticResult with correct shape."""
        result = self.nd.check_port("127.0.0.1", 9)  # port 9 (discard) unlikely to be open
        assert isinstance(result, DiagnosticResult)
        assert result.check_type == "tcp_port"
        assert "127.0.0.1:9" in result.target
        assert isinstance(result.success, bool)

    def test_summarise_counts_correctly(self):
        """summarise() should return correct pass/fail counts."""
        results = [
            DiagnosticResult("dns", "host1", True, "ok", {}),
            DiagnosticResult("dns", "host2", False, "fail", {}),
            DiagnosticResult("ping", "host3", True, "ok", {}),
        ]
        summary = self.nd.summarise(results)
        assert summary["total"] == 3
        assert summary["passed"] == 2
        assert summary["failed"] == 1
        assert "host2" in summary["failures"]

    def test_summarise_empty_results(self):
        """summarise() on empty list should return zeros without dividing by zero."""
        summary = self.nd.summarise([])
        assert summary["total"] == 0
        assert summary["pass_rate_pct"] == 0


# ---------------------------------------------------------------------------
# ADManager tests
# ---------------------------------------------------------------------------

class TestADManager:
    """Tests for ADManager class."""

    def setup_method(self):
        self.ad = ADManager(domain="test.local")

    def test_create_user_returns_user_with_correct_fields(self):
        """create_user should return an ADUser with the supplied attributes."""
        user = self.ad.create_user(
            username="jdoe",
            display_name="Jane Doe",
            department="IT",
            email="jdoe@test.local",
        )
        assert user.username == "jdoe"
        assert user.display_name == "Jane Doe"
        assert user.department == "IT"
        assert user.email == "jdoe@test.local"
        assert user.enabled is True

    def test_create_duplicate_user_raises_error(self):
        """Creating a user that already exists should raise ValueError."""
        self.ad.create_user("dupuser", "Dup User", "HR")
        with pytest.raises(ValueError):
            self.ad.create_user("dupuser", "Dup Again", "Finance")

    def test_disable_account_sets_enabled_false(self):
        """disable_user should set enabled=False for the specified user."""
        self.ad.create_user("alice", "Alice Smith", "Finance")
        user = self.ad.disable_user("alice")
        assert user.enabled is False

    def test_enable_account_restores_access(self):
        """enable_user should set enabled=True after a disable."""
        self.ad.create_user("bob", "Bob Jones", "Sales")
        self.ad.disable_user("bob")
        user = self.ad.enable_user("bob")
        assert user.enabled is True

    def test_get_user_returns_correct_user(self):
        """get_user should return the user created with the same username."""
        self.ad.create_user("charlie", "Charlie Brown", "Support")
        user = self.ad.get_user("charlie")
        assert user.username == "charlie"
        assert user.department == "Support"

    def test_get_nonexistent_user_raises_error(self):
        """get_user on unknown username should raise KeyError."""
        with pytest.raises(KeyError):
            self.ad.get_user("nobody")

    def test_reset_password_returns_string(self):
        """reset_password should return a non-empty string password."""
        self.ad.create_user("dave", "Dave Clark", "IT")
        new_pwd = self.ad.reset_password("dave")
        assert isinstance(new_pwd, str)
        assert len(new_pwd) > 0

    def test_audit_log_records_actions(self):
        """Audit log should grow with each AD action."""
        self.ad.create_user("eve", "Eve Online", "IT")
        self.ad.disable_user("eve")
        log = self.ad.get_audit_log()
        assert len(log) >= 2
        actions = [entry["action"] for entry in log]
        assert "CREATE_USER" in actions
        assert "DISABLE_USER" in actions


# ---------------------------------------------------------------------------
# EndpointHealthChecker tests
# ---------------------------------------------------------------------------

class TestEndpointHealthChecker:
    """Tests for EndpointHealthChecker class."""

    def setup_method(self):
        self.checker = EndpointHealthChecker()

    def test_health_report_has_required_fields(self):
        """get_health_report should return a HealthReport with expected attributes."""
        report = self.checker.get_health_report()
        assert hasattr(report, "hostname")
        assert hasattr(report, "os_info")
        assert hasattr(report, "timestamp")
        assert hasattr(report, "disks")
        assert hasattr(report, "overall_status")
        assert report.overall_status in ("ok", "warning", "critical")

    def test_health_report_disk_list_not_empty(self):
        """Disk info list should contain at least one entry on real hardware."""
        report = self.checker.get_health_report()
        assert isinstance(report.disks, list)
        assert len(report.disks) >= 1

    def test_disk_info_fields(self):
        """Each DiskInfo should have total_gb, free_gb, usage_pct and a valid status."""
        report = self.checker.get_health_report()
        for disk in report.disks:
            assert disk.total_gb >= 0
            assert disk.free_gb >= 0
            assert 0 <= disk.usage_pct <= 100
            assert disk.status in ("ok", "warning", "critical")

    def test_alerts_is_list(self):
        """The alerts field should always be a list."""
        report = self.checker.get_health_report()
        assert isinstance(report.alerts, list)


# ---------------------------------------------------------------------------
# TicketManager tests
# ---------------------------------------------------------------------------

class TestTicketManager:
    """Tests for TicketManager class."""

    def setup_method(self):
        self.tm = TicketManager()

    def test_create_ticket_returns_string_id(self):
        """create_ticket should return a string ticket ID in INC-XXXXXXXX format."""
        tid = self.tm.create_ticket(
            title="Laptop won't connect to VPN",
            description="User cannot connect to Cisco AnyConnect VPN.",
            priority="P2",
            client="Acme Corp",
        )
        assert isinstance(tid, str)
        assert tid.startswith("INC-")

    def test_create_ticket_invalid_priority_raises(self):
        """create_ticket with an invalid priority should raise ValueError."""
        with pytest.raises(ValueError):
            self.tm.create_ticket("Test", "Desc", "P9", "Client")

    def test_update_status_changes_ticket_status(self):
        """update_status should change the ticket's status field."""
        tid = self.tm.create_ticket("Issue", "Details", "P3", "BetaCorp")
        self.tm.update_status(tid, "in_progress")
        ticket = self.tm.get_ticket(tid)
        assert ticket.status == "in_progress"

    def test_update_status_invalid_raises(self):
        """update_status with invalid status should raise ValueError."""
        tid = self.tm.create_ticket("Issue2", "Details2", "P4", "GammaCorp")
        with pytest.raises(ValueError):
            self.tm.update_status(tid, "flying")

    def test_sla_status_returns_correct_shape(self):
        """get_sla_status should return a dict with expected keys."""
        tid = self.tm.create_ticket("VPN Issue", "Cannot connect.", "P1", "DeltaCorp")
        sla = self.tm.get_sla_status(tid)
        assert "ticket_id" in sla
        assert "priority" in sla
        assert "sla_hours" in sla
        assert "elapsed_hours" in sla
        assert "breached" in sla
        assert sla["sla_hours"] == 4  # P1 = 4 hours

    def test_sla_not_breached_for_new_ticket(self):
        """A freshly created ticket should not be SLA-breached."""
        tid = self.tm.create_ticket("New Issue", "Just opened.", "P4", "EpsilonCorp")
        sla = self.tm.get_sla_status(tid)
        assert sla["breached"] is False

    def test_get_summary_returns_metrics(self):
        """get_summary should return a dict with total and status counts."""
        self.tm.create_ticket("T1", "Desc", "P1", "ClientA")
        self.tm.create_ticket("T2", "Desc", "P2", "ClientB")
        summary = self.tm.get_summary()
        assert "total" in summary
        assert summary["total"] == 2
        assert "open" in summary
        assert "breached_count" in summary
        assert "by_priority" in summary
        assert summary["by_priority"]["P1"] == 1
        assert summary["by_priority"]["P2"] == 1

    def test_resolved_ticket_not_breached(self):
        """A resolved ticket should never be marked as SLA-breached."""
        tid = self.tm.create_ticket("Old issue", "Fixed now.", "P1", "ZetaCorp")
        self.tm.update_status(tid, "resolved")
        sla = self.tm.get_sla_status(tid)
        assert sla["breached"] is False
