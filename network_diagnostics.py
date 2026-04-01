"""
network_diagnostics.py
----------------------
Network diagnostic utilities for MSP 2nd line field engineers.
Covers DNS resolution, TCP port connectivity, ping-style reachability,
and basic VPN endpoint checks.
"""

import socket
import subprocess
import platform
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class DiagnosticResult:
    """Result of a single diagnostic check."""
    check_type: str
    target: str
    success: bool
    message: str
    details: dict = field(default_factory=dict)


class NetworkDiagnostics:
    """Network diagnostic tools for field engineers."""

    def check_dns(self, hostname: str) -> DiagnosticResult:
        """Attempt to resolve a hostname via DNS."""
        try:
            ip = socket.gethostbyname(hostname)
            return DiagnosticResult(
                check_type="dns",
                target=hostname,
                success=True,
                message=f"DNS resolved: {hostname} -> {ip}",
                details={"resolved_ip": ip},
            )
        except socket.gaierror as e:
            return DiagnosticResult(
                check_type="dns",
                target=hostname,
                success=False,
                message=f"DNS resolution failed: {e}",
                details={"error": str(e)},
            )

    def check_port(self, host: str, port: int, timeout: float = 3.0) -> DiagnosticResult:
        """Test TCP connectivity to a host:port."""
        try:
            with socket.create_connection((host, port), timeout=timeout):
                return DiagnosticResult(
                    check_type="tcp_port",
                    target=f"{host}:{port}",
                    success=True,
                    message=f"TCP port {port} on {host} is open",
                    details={"host": host, "port": port},
                )
        except (socket.timeout, ConnectionRefusedError, OSError) as e:
            return DiagnosticResult(
                check_type="tcp_port",
                target=f"{host}:{port}",
                success=False,
                message=f"TCP port {port} on {host} unreachable: {e}",
                details={"host": host, "port": port, "error": str(e)},
            )

    def check_ping(self, host: str, count: int = 1) -> DiagnosticResult:
        """
        ICMP-style reachability check using system ping.
        Returns success/fail without raising exceptions.
        """
        param = "-n" if platform.system().lower() == "windows" else "-c"
        cmd = ["ping", param, str(count), host]
        try:
            result = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=10,
            )
            success = result.returncode == 0
            return DiagnosticResult(
                check_type="ping",
                target=host,
                success=success,
                message=f"Ping {'succeeded' if success else 'failed'} for {host}",
                details={"return_code": result.returncode},
            )
        except subprocess.TimeoutExpired:
            return DiagnosticResult(
                check_type="ping",
                target=host,
                success=False,
                message=f"Ping timed out for {host}",
                details={"error": "timeout"},
            )
        except FileNotFoundError:
            return DiagnosticResult(
                check_type="ping",
                target=host,
                success=False,
                message="ping command not found on this system",
                details={"error": "ping not found"},
            )

    def check_vpn_endpoint(self, host: str, port: int = 443) -> DiagnosticResult:
        """
        Basic VPN endpoint connectivity check (TCP port reachability).
        Typically port 443 (SSL VPN) or 1194 (OpenVPN).
        """
        result = self.check_port(host, port, timeout=5.0)
        result.check_type = "vpn_endpoint"
        result.message = result.message.replace("TCP port", "VPN endpoint port")
        return result

    def run_full_suite(self, targets: List[str]) -> List[DiagnosticResult]:
        """Run DNS + ping checks for a list of hostnames."""
        results = []
        for target in targets:
            results.append(self.check_dns(target))
            results.append(self.check_ping(target))
        return results

    def summarise(self, results: List[DiagnosticResult]) -> dict:
        """Summarise a list of diagnostic results."""
        total = len(results)
        passed = sum(1 for r in results if r.success)
        failed = total - passed
        return {
            "total": total,
            "passed": passed,
            "failed": failed,
            "pass_rate_pct": round(passed / total * 100, 1) if total else 0,
            "failures": [r.target for r in results if not r.success],
        }
