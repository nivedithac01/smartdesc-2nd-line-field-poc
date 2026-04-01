"""
endpoint_health.py
------------------
Windows endpoint health checker for MSP field engineers.
Reports disk usage, memory, uptime, and service status.
Uses only the Python standard library for maximum portability.
"""

import os
import platform
import subprocess
import shutil
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Dict, List, Optional


@dataclass
class DiskInfo:
    path: str
    total_gb: float
    used_gb: float
    free_gb: float
    usage_pct: float
    status: str  # "ok", "warning", "critical"


@dataclass
class HealthReport:
    hostname: str
    os_info: str
    timestamp: str
    disks: List[DiskInfo] = field(default_factory=list)
    memory_total_mb: float = 0.0
    memory_available_mb: float = 0.0
    memory_usage_pct: float = 0.0
    uptime_hours: float = 0.0
    services: Dict[str, str] = field(default_factory=dict)  # name -> status
    alerts: List[str] = field(default_factory=list)
    overall_status: str = "ok"  # "ok", "warning", "critical"


class EndpointHealthChecker:
    """
    Collects health metrics from the local Windows or Linux endpoint.
    Designed for use by MSP field engineers doing onsite health checks.
    """

    DISK_WARNING_PCT = 80.0
    DISK_CRITICAL_PCT = 90.0
    MEMORY_WARNING_PCT = 85.0
    MEMORY_CRITICAL_PCT = 95.0

    def get_health_report(
        self,
        check_services: Optional[List[str]] = None,
    ) -> HealthReport:
        """
        Collect a full endpoint health report.
        check_services: list of Windows service names to check (optional).
        """
        report = HealthReport(
            hostname=platform.node(),
            os_info=f"{platform.system()} {platform.release()} {platform.version()}",
            timestamp=datetime.now().isoformat(),
        )

        report.disks = self._check_disks()
        self._check_memory(report)
        report.uptime_hours = self._get_uptime_hours()

        if check_services:
            report.services = self._check_services(check_services)

        report.alerts = self._generate_alerts(report)
        report.overall_status = self._overall_status(report)
        return report

    def _check_disks(self) -> List[DiskInfo]:
        """Check all mounted disk partitions."""
        disks = []
        if platform.system().lower() == "windows":
            drives = self._get_windows_drives()
        else:
            drives = ["/"]

        for drive in drives:
            try:
                total, used, free = shutil.disk_usage(drive)
                total_gb = total / (1024 ** 3)
                used_gb = used / (1024 ** 3)
                free_gb = free / (1024 ** 3)
                usage_pct = (used / total * 100) if total > 0 else 0.0

                if usage_pct >= self.DISK_CRITICAL_PCT:
                    status = "critical"
                elif usage_pct >= self.DISK_WARNING_PCT:
                    status = "warning"
                else:
                    status = "ok"

                disks.append(DiskInfo(
                    path=drive,
                    total_gb=round(total_gb, 2),
                    used_gb=round(used_gb, 2),
                    free_gb=round(free_gb, 2),
                    usage_pct=round(usage_pct, 1),
                    status=status,
                ))
            except (PermissionError, FileNotFoundError):
                pass

        return disks

    def _get_windows_drives(self) -> List[str]:
        """Return a list of available Windows drive letters."""
        drives = []
        for letter in "CDEFGHIJKLMNOPQRSTUVWXYZ":
            drive = f"{letter}:\\"
            if os.path.exists(drive):
                drives.append(drive)
        return drives if drives else ["C:\\"]

    def _check_memory(self, report: HealthReport) -> None:
        """Populate memory stats in the report."""
        system = platform.system().lower()
        if system == "windows":
            self._check_memory_windows(report)
        elif system == "linux":
            self._check_memory_linux(report)
        else:
            # Fallback: mark as unknown
            report.memory_total_mb = 0
            report.memory_available_mb = 0
            report.memory_usage_pct = 0

    def _check_memory_windows(self, report: HealthReport) -> None:
        try:
            result = subprocess.run(
                ["wmic", "OS", "get", "TotalVisibleMemorySize,FreePhysicalMemory", "/Value"],
                capture_output=True, text=True, timeout=10,
            )
            total_kb = 0
            free_kb = 0
            for line in result.stdout.splitlines():
                if "TotalVisibleMemorySize" in line:
                    total_kb = int(line.split("=")[1].strip())
                elif "FreePhysicalMemory" in line:
                    free_kb = int(line.split("=")[1].strip())
            report.memory_total_mb = round(total_kb / 1024, 1)
            report.memory_available_mb = round(free_kb / 1024, 1)
            used_kb = total_kb - free_kb
            report.memory_usage_pct = round(used_kb / total_kb * 100, 1) if total_kb else 0
        except Exception:
            pass

    def _check_memory_linux(self, report: HealthReport) -> None:
        try:
            with open("/proc/meminfo") as f:
                lines = f.readlines()
            info = {}
            for line in lines:
                parts = line.split()
                if len(parts) >= 2:
                    info[parts[0].rstrip(":")] = int(parts[1])
            total_kb = info.get("MemTotal", 0)
            avail_kb = info.get("MemAvailable", 0)
            report.memory_total_mb = round(total_kb / 1024, 1)
            report.memory_available_mb = round(avail_kb / 1024, 1)
            used_kb = total_kb - avail_kb
            report.memory_usage_pct = round(used_kb / total_kb * 100, 1) if total_kb else 0
        except Exception:
            pass

    def _get_uptime_hours(self) -> float:
        """Return system uptime in hours."""
        system = platform.system().lower()
        try:
            if system == "windows":
                result = subprocess.run(
                    ["net", "statistics", "workstation"],
                    capture_output=True, text=True, timeout=10,
                )
                for line in result.stdout.splitlines():
                    if "Statistics since" in line:
                        # Parse date from line (basic)
                        return 0.0  # placeholder
                return 0.0
            elif system == "linux":
                with open("/proc/uptime") as f:
                    uptime_seconds = float(f.read().split()[0])
                return round(uptime_seconds / 3600, 1)
        except Exception:
            pass
        return 0.0

    def _check_services(self, service_names: List[str]) -> Dict[str, str]:
        """Check status of named Windows services."""
        statuses = {}
        if platform.system().lower() != "windows":
            return {svc: "skipped (non-Windows)" for svc in service_names}
        for svc in service_names:
            try:
                result = subprocess.run(
                    ["sc", "query", svc],
                    capture_output=True, text=True, timeout=10,
                )
                if "RUNNING" in result.stdout:
                    statuses[svc] = "running"
                elif "STOPPED" in result.stdout:
                    statuses[svc] = "stopped"
                else:
                    statuses[svc] = "unknown"
            except Exception as e:
                statuses[svc] = f"error: {e}"
        return statuses

    def _generate_alerts(self, report: HealthReport) -> List[str]:
        """Generate alert messages based on collected metrics."""
        alerts = []
        for disk in report.disks:
            if disk.status == "critical":
                alerts.append(f"CRITICAL: Disk {disk.path} at {disk.usage_pct}% usage ({disk.free_gb:.1f} GB free)")
            elif disk.status == "warning":
                alerts.append(f"WARNING: Disk {disk.path} at {disk.usage_pct}% usage ({disk.free_gb:.1f} GB free)")

        if report.memory_usage_pct >= self.MEMORY_CRITICAL_PCT:
            alerts.append(f"CRITICAL: Memory usage at {report.memory_usage_pct}%")
        elif report.memory_usage_pct >= self.MEMORY_WARNING_PCT:
            alerts.append(f"WARNING: Memory usage at {report.memory_usage_pct}%")

        for svc, status in report.services.items():
            if status == "stopped":
                alerts.append(f"WARNING: Service '{svc}' is stopped")

        return alerts

    def _overall_status(self, report: HealthReport) -> str:
        """Derive overall health status from alerts."""
        if any("CRITICAL" in a for a in report.alerts):
            return "critical"
        if any("WARNING" in a for a in report.alerts):
            return "warning"
        return "ok"
