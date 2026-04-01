# MSP 2nd Line Field Support Toolkit

A Python toolkit demonstrating automation capabilities for MSP 2nd line field engineers. Covers network diagnostics, Active Directory user management simulation, Windows endpoint health checking, and ticket queue management — all core competencies for a Smartdesc 2nd Line Field Engineer role.

## Modules

| Module | Description |
|--------|-------------|
| `network_diagnostics.py` | DNS lookups, ping checks, port connectivity tests, VPN endpoint validation |
| `ad_manager.py` | Active Directory user management simulation (create, disable, reset password, group membership) |
| `endpoint_health.py` | Windows endpoint health checker: disk, memory, uptime, pending updates, service status |
| `ticket_queue.py` | ITSM ticket queue manager with SLA tracking, prioritisation, and escalation logic |

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```python
from network_diagnostics import NetworkDiagnostics
from ad_manager import ADManager
from endpoint_health import EndpointHealthChecker
from ticket_queue import TicketQueue

# Network diagnostics
nd = NetworkDiagnostics()
result = nd.check_dns("google.com")
print(result)

# AD management
ad = ADManager()
ad.create_user("jdoe", "John Doe", "IT Department")

# Endpoint health
health = EndpointHealthChecker()
report = health.get_health_report()

# Ticket management
queue = TicketQueue()
ticket_id = queue.create_ticket("Laptop not connecting to VPN", priority="high")
queue.escalate_ticket(ticket_id, reason="Exceeds 2hr SLA")
```

## Running Tests

```bash
python -m pytest tests/ -q --no-header -p no:asyncio
```

## Tech Stack

- Python 3.8+
- socket, subprocess, platform (standard library)
- pytest for testing

## Relevance to Smartdesc 2nd Line Field Engineer Role

- **Network diagnostics**: DNS/TCP/IP/VPN troubleshooting aligned to LAN/WAN/DNS/Firewall requirements
- **Active Directory**: User provisioning, deprovisioning, and access management
- **Endpoint health**: Windows 10/11 system health checks supporting onsite field support
- **Ticket queue**: ITIL-aligned SLA tracking and escalation management

---
*POC project by Niveditha Cherukuri — demonstrating 2nd line MSP field engineering automation skills*
