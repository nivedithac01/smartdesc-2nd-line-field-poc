"""Tests for network_diagnostics.py"""
import pytest
from network_diagnostics import NetworkDiagnostics, DiagnosticResult


class TestDNSCheck:
    def setup_method(self):
        self.nd = NetworkDiagnostics()

    def test_dns_success_returns_result_object(self):
        result = self.nd.check_dns("google.com")
        assert isinstance(result, DiagnosticResult)

    def test_dns_success_has_correct_type(self):
        result = self.nd.check_dns("google.com")
        assert result.check_type == "dns"

    def test_dns_success_target_matches(self):
        result = self.nd.check_dns("google.com")
        assert result.target == "google.com"

    def test_dns_invalid_host_fails(self):
        result = self.nd.check_dns("this.host.does.not.exist.invalid")
        assert result.success is False

    def test_dns_invalid_host_has_error_details(self):
        result = self.nd.check_dns("this.host.does.not.exist.invalid")
        assert "error" in result.details


class TestPortCheck:
    def setup_method(self):
        self.nd = NetworkDiagnostics()

    def test_port_check_returns_result(self):
        result = self.nd.check_port("8.8.8.8", 53, timeout=5.0)
        assert isinstance(result, DiagnosticResult)

    def test_port_check_type(self):
        result = self.nd.check_port("8.8.8.8", 53, timeout=5.0)
        assert result.check_type == "tcp_port"

    def test_closed_port_fails(self):
        # Port 9 (discard) on loopback should be refused
        result = self.nd.check_port("127.0.0.1", 19999, timeout=1.0)
        assert result.success is False

    def test_target_format(self):
        result = self.nd.check_port("example.com", 80, timeout=2.0)
        assert result.target == "example.com:80"


class TestSummarise:
    def setup_method(self):
        self.nd = NetworkDiagnostics()

    def test_summarise_empty(self):
        summary = self.nd.summarise([])
        assert summary["total"] == 0
        assert summary["passed"] == 0
        assert summary["failed"] == 0

    def test_summarise_all_pass(self):
        results = [
            DiagnosticResult("dns", "a.com", True, "ok"),
            DiagnosticResult("dns", "b.com", True, "ok"),
        ]
        summary = self.nd.summarise(results)
        assert summary["passed"] == 2
        assert summary["failed"] == 0
        assert summary["pass_rate_pct"] == 100.0

    def test_summarise_mixed(self):
        results = [
            DiagnosticResult("dns", "a.com", True, "ok"),
            DiagnosticResult("dns", "fail.invalid", False, "fail"),
        ]
        summary = self.nd.summarise(results)
        assert summary["passed"] == 1
        assert summary["failed"] == 1
        assert "fail.invalid" in summary["failures"]
