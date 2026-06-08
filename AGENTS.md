# AGENTS.md

## Project

This project is a lightweight lab network equipment dashboard.

It stores manual lab equipment inventory and performs explicit user-triggered network checks.

The application must not perform background scanning or continuous monitoring.

## Stack

Backend:
- Python 3.11+
- FastAPI
- SQLAlchemy
- SQLite
- Alembic-ready structure
- Pytest

Frontend:
- React
- TypeScript
- React Flow
- REST API client

## Network Safety Rules

Never implement arbitrary command execution.

Never scan networks automatically.

Never scan networks on page load.

Never scan networks in background jobs.

Only run network actions when explicitly requested by the user.

Only scan configured subnets where scan_enabled is true.

Reject public IP ranges by default.

Use subprocess with argument lists, not shell=True.

## Main Network Actions

- Ping one interface
- Traceroute one interface
- Refresh one interface
- Refresh all known current IPs
- Rediscover IPs by probing configured local subnets and reading the scanner host's local ARP/neighbor table

## Important Limitation

Local ARP/neighbor table MAC matching works best only for devices on the same Layer 2 network as the scanner host.

For routed networks, the scanner may only see the gateway MAC.

The UI must show this limitation before rediscovery.

## Testing

Add unit tests for:
- MAC normalization
- MAC validation
- CIDR validation
- Neighbor table parsing
- Rediscovery matching
- Refresh-all behavior

Run tests before finalizing changes.

## UI Language

Use the phrase "Last known status" instead of "Status".

The UI must make clear that online/offline indicators are historical and are not real-time monitoring.
