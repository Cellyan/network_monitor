# Technical Specification: Lightweight Lab Network Equipment Dashboard

## 1. Project Goal

Build a lightweight web application for documenting, visualizing, and manually checking lab network equipment.

The application must:

- Store lab equipment information.
- Store one or more MAC addresses per equipment item.
- Show a topology map of the lab network.
- Show last known IP address, subnet, and online/offline status.
- Allow editing equipment data directly from the web UI.
- Allow uploading or assigning a photo to each equipment item.
- Allow comments/notes for each equipment item.
- Provide manual network actions:
  - Ping one device.
  - Traceroute one device.
  - Refresh one device.
  - Refresh all known devices.
  - Rediscover IPs by scanning configured local subnets and reading the scanner host's ARP/neighbor table.
- Avoid background monitoring.
- Avoid automatic polling.
- Avoid accessing DHCP servers.
- Avoid accessing gateway/router ARP tables.
- Avoid using existing monitoring platforms such as Zabbix, LibreNMS, NetBox, etc.

The tool must be intentionally lightweight and only touch the network when the user explicitly presses a button.

## 2. Important Network Behavior Constraints

The application must **not** perform automatic scans.

The application must **not** continuously ping devices.

The application must **not** run background discovery.

The application must **not** access DHCP lease tables.

The application must **not** log into routers, gateways, or switches.

The application must only run network operations after explicit user action:

```text
Ping device
Traceroute device
Refresh device
Refresh all known devices
Rediscover IPs
```

All network operations must be rate-limited.

Default network action limits:

```text
Ping timeout: 1 second
Ping retries: 1
Refresh-all concurrency: 5
Delay between batches: 200 ms
Subnet rediscovery concurrency: 10
Subnet rediscovery timeout: 800 ms
No scan outside configured CIDR ranges
```

## 3. Target Deployment

Assume a small lab deployment.

Recommended stack:

```text
Backend: Python 3.11+ with FastAPI
Frontend: React + TypeScript
Database: SQLite for MVP
ORM: SQLAlchemy
Migrations: Alembic
Topology rendering: React Flow
API style: REST JSON
File uploads: local storage under /uploads
```

Alternative acceptable stack:

```text
Backend: Flask
Frontend: plain React or Vue
Database: SQLite
```

But prefer FastAPI + React + TypeScript.

## 4. Main Design Principle

The system must separate **manual inventory data** from **observed network state**.

Manual inventory data is edited by users.

Observed network state is updated only by manual network actions.

Example:

```text
Manual data:
- Device name
- MAC address
- Expected subnet
- Location
- Photo
- Comments
- Topology links

Observed data:
- Current IP
- Last ping status
- Last checked time
- Last latency
- Last traceroute output
- Last rediscovery result
```

## 5. User Roles

For MVP, implement simple authentication.

Roles:

```text
admin
editor
viewer
```

Permissions:

| Feature | Viewer | Editor | Admin |
|---|---:|---:|---:|
| View topology | yes | yes | yes |
| View equipment details | yes | yes | yes |
| Ping device | yes | yes | yes |
| Traceroute device | yes | yes | yes |
| Refresh device | yes | yes | yes |
| Refresh all | yes | yes | yes |
| Edit equipment | no | yes | yes |
| Edit topology | no | yes | yes |
| Upload photos | no | yes | yes |
| Delete equipment | no | no | yes |
| Rediscover IPs | no | yes | yes |
| Manage users | no | no | yes |

If authentication is too much for MVP, create the code structure for it but allow a single local admin mode.

## 6. Data Model

### 6.1 Device

Represents a physical piece of lab equipment.

Fields:

```text
id: UUID or integer primary key
name: string, required
display_name: string, optional
device_type: string, optional
vendor: string, optional
model: string, optional
serial_number: string, optional
location: string, optional
room: string, optional
rack: string, optional
owner: string, optional
description: text, optional
photo_path: string, optional
maintenance_mode: boolean, default false
created_at: datetime
updated_at: datetime
```

### 6.2 NetworkInterface

A device can have multiple MAC addresses.

Fields:

```text
id: UUID or integer primary key
device_id: foreign key to Device
label: string, optional
mac_address: string, required, unique
expected_ip: string, optional
current_ip: string, optional
expected_subnet: string, optional
current_subnet: string, optional
hostname: string, optional
last_seen_at: datetime, optional
last_checked_at: datetime, optional
last_status: enum
last_latency_ms: float, optional
notes: text, optional
created_at: datetime
updated_at: datetime
```

Allowed `last_status` values:

```text
not_checked
online
offline
unknown
ip_changed
maintenance
error
```

### 6.3 Subnet

Configured subnet that may be shown in topology and optionally scanned.

Fields:

```text
id
name
cidr
description
gateway_ip optional
vlan optional
location optional
scan_enabled boolean default false
created_at
updated_at
```

Important:

- Scanning must only be allowed for subnets where `scan_enabled = true`.
- The UI must warn the user before rediscovery scans.

### 6.4 TopologyNode

Represents visual topology nodes.

Fields:

```text
id
node_type enum: device, switch, router, subnet, group, other
device_id optional
subnet_id optional
label
x_position
y_position
metadata_json
created_at
updated_at
```

### 6.5 TopologyLink

Represents manually documented connections.

Fields:

```text
id
source_node_id
target_node_id
label optional
source_port optional
target_port optional
cable_id optional
notes optional
created_at
updated_at
```

### 6.6 Comment

Comments must be a timeline, not a single overwritten text box.

Fields:

```text
id
device_id
author
body
created_at
updated_at
```

### 6.7 NetworkActionLog

Every network action must be logged.

Fields:

```text
id
action_type enum: ping, traceroute, refresh_device, refresh_all, rediscover_ips
target_device_id optional
target_interface_id optional
requested_by optional
started_at
finished_at optional
status enum: running, success, partial_success, failed
summary text optional
raw_output text optional
metadata_json optional
```

## 7. Network Operation Details

### 7.1 Ping Device

Endpoint:

```http
POST /api/interfaces/{interface_id}/ping
```

Behavior:

1. Load interface by ID.
2. Use `current_ip` if available.
3. If no `current_ip`, return error:

```json
{
  "error": "No current IP address is known for this interface."
}
```

4. Run system ping with timeout and one retry.
5. Update:
   - `last_status`
   - `last_checked_at`
   - `last_latency_ms`
6. Create `NetworkActionLog`.
7. Return structured result.

Example response:

```json
{
  "interface_id": 12,
  "ip": "192.168.10.42",
  "status": "online",
  "latency_ms": 3.4,
  "checked_at": "2026-06-01T10:15:00+09:00",
  "raw_output": "..."
}
```

Linux implementation suggestion:

```bash
ping -c 1 -W 1 192.168.10.42
```

Do not allow arbitrary user-provided shell commands.

### 7.2 Traceroute Device

Endpoint:

```http
POST /api/interfaces/{interface_id}/traceroute
```

Behavior:

1. Use current known IP.
2. Run traceroute with a maximum hop limit.
3. Save output to `NetworkActionLog`.
4. Do not update online/offline status unless traceroute clearly reaches the host.

Linux implementation suggestion:

```bash
traceroute -m 12 -w 1 192.168.10.42
```

If `traceroute` is unavailable, return a clean error.

### 7.3 Refresh Device

Endpoint:

```http
POST /api/interfaces/{interface_id}/refresh
```

Behavior:

1. Ping current IP.
2. Read local ARP/neighbor table after ping.
3. Try to match observed MAC for the IP.
4. Update:
   - status
   - latency
   - checked timestamp
   - current IP unchanged unless rediscovery finds a new mapping

Linux ARP/neighbor table command:

```bash
ip neigh show
```

Fallback:

```bash
arp -a
```

### 7.4 Refresh All Known Devices

Endpoint:

```http
POST /api/network/refresh-all
```

Behavior:

1. Load all interfaces with `current_ip`.
2. Exclude interfaces where parent device is in maintenance mode unless user passes:

```json
{
  "include_maintenance": true
}
```

3. Ping only known current IPs.
4. Do not scan subnets.
5. Do not search for unknown devices.
6. Use low concurrency.
7. Update statuses.
8. Create one global action log plus per-interface status updates.

Response:

```json
{
  "checked": 47,
  "online": 39,
  "offline": 8,
  "errors": 0,
  "started_at": "...",
  "finished_at": "..."
}
```

### 7.5 Rediscover IPs

Endpoint:

```http
POST /api/network/rediscover-ips
```

Purpose:

Find current IPs for known MAC addresses by explicitly scanning configured subnets and reading the local scanner host's ARP/neighbor table.

Important limitations to show in UI:

```text
This method works best when the scanner host is on the same Layer 2 network as the devices.
For routed networks, MAC addresses may not be visible from the scanner host.
```

Behavior:

1. Load configured subnets where `scan_enabled = true`.
2. Confirm user explicitly requested the operation.
3. For each enabled subnet:
   - Generate IP list.
   - Skip network and broadcast addresses.
   - Send lightweight ping probes with low concurrency.
   - After probes, read local neighbor table.
   - Parse IP-to-MAC mappings.
   - Match MACs against known interfaces.
4. For each matched MAC:
   - If IP changed, update `current_ip`.
   - Set `last_seen_at`.
   - Set status to `ip_changed` or `online`, depending on result.
5. Store unmatched ARP entries as optional "observed unknown devices."

Do not scan subnets that are not configured.

Do not scan public IP ranges.

Reject non-private CIDRs by default unless admin explicitly allows them in configuration.

Private ranges allowed by default:

```text
10.0.0.0/8
172.16.0.0/12
192.168.0.0/16
169.254.0.0/16 optional
```

Example response:

```json
{
  "subnets_scanned": ["192.168.10.0/24"],
  "known_macs": 58,
  "matched": 43,
  "ip_changed": 12,
  "not_found": 15,
  "unknown_devices": 6,
  "duration_seconds": 18.4
}
```

## 8. ARP/Neighbor Table Parsing

Implement a backend module:

```text
backend/network/neighbor_table.py
```

Functions:

```python
def read_neighbor_table() -> list[NeighborEntry]:
    ...

def parse_ip_neigh_output(output: str) -> list[NeighborEntry]:
    ...

def normalize_mac(mac: str) -> str:
    ...
```

Expected Linux `ip neigh` format examples:

```text
192.168.10.42 dev eth0 lladdr aa:bb:cc:dd:ee:ff REACHABLE
192.168.10.43 dev eth0 lladdr 11:22:33:44:55:66 STALE
192.168.10.44 dev eth0 FAILED
```

Only entries with both IP and MAC should be used for MAC matching.

MAC normalization:

```text
AA-BB-CC-DD-EE-FF -> aa:bb:cc:dd:ee:ff
AA:BB:CC:DD:EE:FF -> aa:bb:cc:dd:ee:ff
aabb.ccdd.eeff -> aa:bb:cc:dd:ee:ff
```

## 9. Unknown Devices

Optional for MVP but recommended.

During rediscovery, if ARP table shows a MAC that does not match known interfaces, store it as an observed unknown device.

Table:

```text
ObservedUnknownDevice
- id
- mac_address
- ip_address
- subnet_id optional
- first_seen_at
- last_seen_at
- hostname optional
- ignored boolean default false
```

UI:

```text
Unknown devices panel:
- IP
- MAC
- First seen
- Last seen
- Register as equipment
- Ignore
```

## 10. UI Specification

### 10.1 Main Layout

Use a four-region layout:

```text
Top bar:
Search, filters, Refresh all known devices, Rediscover IPs

Left sidebar:
Device list, subnets, offline devices, stale devices, unknown devices

Center:
Interactive topology map

Right drawer:
Selected node details

Bottom drawer or panel:
Last operation log
```

### 10.2 Top Bar

Elements:

```text
Search input
Status filter
Subnet filter
Device type filter
[Refresh all known devices]
[Rediscover IPs]
[Edit topology]
```

### 10.3 Topology Map

Use React Flow.

Node types:

```text
device
switch
router
subnet
group
unknown
```

Device node should show only:

```text
Device name
Current IP
Last known status indicator
Small icon/type
```

Do not show full MAC/comment/photo on the main map.

Color/status convention:

```text
green border: online at last check
red border: offline at last check
gray border: never checked
yellow border: stale status
blue badge: IP changed during last rediscovery
purple/gray: maintenance mode
```

Do not rely only on color. Also show an icon or text badge.

Examples:

```text
Online
Offline
Stale
Unknown
Maintenance
IP changed
```

### 10.4 Device Details Drawer

Clicking a device opens a right-side drawer.

Show:

```text
Photo
Name
Type
Location
Owner
MAC addresses
Current IP
Expected subnet
Current subnet
Last known status
Last checked time
Last latency
Maintenance mode
Comments timeline
Action buttons
Edit button
```

Buttons:

```text
Ping
Refresh device
Traceroute
Open web UI
Copy IP
Copy MAC
Add comment
Edit
```

`Open web UI` should only appear if current IP exists.

Default URL:

```text
http://{current_ip}
```

Allow user to configure protocol and port later.

### 10.5 Subnet Details Drawer

Clicking a subnet node shows:

```text
Subnet name
CIDR
Gateway IP if manually configured
VLAN if manually configured
Scan enabled: yes/no
Devices assigned to this subnet
Last rediscovery result
```

### 10.6 Confirm Dialogs

Before `Refresh all known devices`:

```text
This will ping saved IP addresses for known equipment only.
It will not scan subnets or search for unknown devices.
```

Before `Rediscover IPs`:

```text
This will probe enabled configured subnets and read the scanner host's local ARP/neighbor table.
It does not access DHCP servers, routers, or gateway ARP tables.
This works best for devices on the same Layer 2 network as the scanner.
```

## 11. Editing Requirements

All device data must be editable from the UI.

Editable fields:

```text
name
display name
device type
vendor
model
serial number
location
room
rack
owner
description
photo
maintenance mode
interfaces
MAC addresses
expected subnet
expected IP
topology position
topology links
comments
```

Use forms with validation.

MAC address validation:

```text
Accept common formats.
Store normalized lowercase colon-separated format.
Reject invalid MAC addresses.
```

IP validation:

```text
Use Python ipaddress module on backend.
Reject malformed IPs and CIDRs.
```

## 12. API Endpoints

### Devices

```http
GET    /api/devices
POST   /api/devices
GET    /api/devices/{device_id}
PATCH  /api/devices/{device_id}
DELETE /api/devices/{device_id}
```

### Interfaces

```http
POST   /api/devices/{device_id}/interfaces
PATCH  /api/interfaces/{interface_id}
DELETE /api/interfaces/{interface_id}
POST   /api/interfaces/{interface_id}/ping
POST   /api/interfaces/{interface_id}/refresh
POST   /api/interfaces/{interface_id}/traceroute
```

### Comments

```http
GET    /api/devices/{device_id}/comments
POST   /api/devices/{device_id}/comments
PATCH  /api/comments/{comment_id}
DELETE /api/comments/{comment_id}
```

### Photos

```http
POST   /api/devices/{device_id}/photo
DELETE /api/devices/{device_id}/photo
```

### Subnets

```http
GET    /api/subnets
POST   /api/subnets
PATCH  /api/subnets/{subnet_id}
DELETE /api/subnets/{subnet_id}
```

### Topology

```http
GET    /api/topology
POST   /api/topology/nodes
PATCH  /api/topology/nodes/{node_id}
DELETE /api/topology/nodes/{node_id}

POST   /api/topology/links
PATCH  /api/topology/links/{link_id}
DELETE /api/topology/links/{link_id}
```

### Network Actions

```http
POST   /api/network/refresh-all
POST   /api/network/rediscover-ips
GET    /api/network/actions
GET    /api/network/actions/{action_id}
```

### Unknown Devices

```http
GET    /api/unknown-devices
POST   /api/unknown-devices/{unknown_id}/register
POST   /api/unknown-devices/{unknown_id}/ignore
```

## 13. Backend Module Structure

Suggested structure:

```text
backend/
  app/
    main.py
    config.py
    database.py
    models/
      device.py
      interface.py
      subnet.py
      topology.py
      comment.py
      action_log.py
      unknown_device.py
    schemas/
      device.py
      interface.py
      subnet.py
      topology.py
      comment.py
      network.py
    routers/
      devices.py
      interfaces.py
      subnets.py
      topology.py
      comments.py
      network.py
      unknown_devices.py
    services/
      ping.py
      traceroute.py
      neighbor_table.py
      rediscovery.py
      refresh.py
      validation.py
    tests/
      test_mac_normalization.py
      test_neighbor_table_parser.py
      test_ping_parser.py
      test_rediscovery_matching.py
```

## 14. Frontend Structure

Suggested structure:

```text
frontend/
  src/
    api/
      client.ts
      devices.ts
      network.ts
      topology.ts
    components/
      TopBar.tsx
      Sidebar.tsx
      TopologyMap.tsx
      DeviceNode.tsx
      SubnetNode.tsx
      DeviceDrawer.tsx
      SubnetDrawer.tsx
      StatusBadge.tsx
      ConfirmDialog.tsx
      CommentTimeline.tsx
      OperationLog.tsx
    pages/
      DashboardPage.tsx
      DevicesPage.tsx
      SettingsPage.tsx
    types/
      device.ts
      topology.ts
      network.ts
    utils/
      status.ts
      formatting.ts
```

## 15. Status Staleness

The UI must distinguish current-looking status from last-known status.

Use wording:

```text
Last known status
Last checked
```

Never simply show:

```text
Status: Online
```

Instead:

```text
Last known: Online
Checked: 2026-06-01 10:15
```

Staleness rule:

```text
If last_checked_at is older than 24 hours, show status as stale.
```

Configurable setting:

```text
STATUS_STALE_AFTER_HOURS=24
```

## 16. Security Requirements

The frontend must never send arbitrary shell commands.

Bad design:

```http
POST /api/run-command
{
  "command": "ping 192.168.10.42"
}
```

Do not implement this.

Good design:

```http
POST /api/interfaces/12/ping
```

The backend must:

- Validate IP addresses.
- Validate CIDR ranges.
- Validate MAC addresses.
- Reject scans outside configured subnets.
- Reject scans of public IP ranges by default.
- Use subprocess without shell injection.
- Use argument lists, not shell strings.

Example:

```python
subprocess.run(
    ["ping", "-c", "1", "-W", "1", ip],
    capture_output=True,
    text=True,
    timeout=3,
)
```

Do not use:

```python
subprocess.run(f"ping {ip}", shell=True)
```

Because that is how software becomes a very small disaster generator.

## 17. Configuration

Use environment variables:

```text
DATABASE_URL=sqlite:///./labnet.db
UPLOAD_DIR=./uploads
PING_TIMEOUT_SECONDS=1
PING_RETRIES=1
REFRESH_ALL_CONCURRENCY=5
REDISCOVERY_CONCURRENCY=10
REDISCOVERY_TIMEOUT_MS=800
STATUS_STALE_AFTER_HOURS=24
ALLOW_PUBLIC_SUBNET_SCANS=false
```

## 18. MVP Acceptance Criteria

The MVP is complete when:

1. User can create/edit/delete devices.
2. User can add/edit/delete MAC addresses.
3. User can upload a device photo.
4. User can add comments to a device.
5. User can create/edit topology nodes and links.
6. Topology map displays devices and links.
7. Device node shows last known status and current IP.
8. Clicking device opens details drawer.
9. Ping button works for one device.
10. Refresh device works.
11. Traceroute button works.
12. Refresh all pings only known current IPs.
13. Rediscover IPs scans only enabled configured subnets.
14. Rediscover IPs reads local ARP/neighbor table.
15. Rediscover IPs matches known MACs and updates current IPs.
16. Network actions are logged.
17. No automatic scanning happens on page load.
18. No background polling happens.
19. UI clearly says statuses are last-known, not real-time.
20. Tests exist for MAC normalization and ARP table parsing.

## 19. Tests to Implement

### Backend Unit Tests

Test MAC normalization:

```text
AA:BB:CC:DD:EE:FF -> aa:bb:cc:dd:ee:ff
AA-BB-CC-DD-EE-FF -> aa:bb:cc:dd:ee:ff
aabb.ccdd.eeff -> aa:bb:cc:dd:ee:ff
```

Test invalid MAC rejection.

Test CIDR validation.

Test private subnet validation.

Test `ip neigh` parser.

Test matching known MACs to discovered IPs.

Test that disabled subnets are not scanned.

Test that public subnets are rejected unless explicitly allowed.

Test that refresh-all only pings known current IPs.

### Frontend Tests

Test:

```text
Device drawer opens on node click.
StatusBadge renders online/offline/stale/unknown correctly.
Refresh all confirmation dialog appears.
Rediscover warning dialog appears.
Device edit form validates MAC address.
```

## 20. Suggested Implementation Order

Implement in this order:

```text
1. Backend models and database migrations
2. Basic devices CRUD
3. Interfaces/MAC CRUD
4. Subnets CRUD
5. Basic frontend device list
6. Device drawer
7. Ping endpoint
8. Refresh device endpoint
9. Refresh all endpoint
10. Neighbor table parser
11. Rediscover IPs endpoint
12. Topology models
13. React Flow topology UI
14. Comments
15. Photo upload
16. Unknown devices
17. Polish UI and operation logs
18. Tests
```

## 21. Create AGENTS.md for Codex

Create this file at the repository root:

```markdown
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
- Alembic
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
```

## 22. Suggested First Codex Prompt

Paste this to Codex after creating the repo:

```text
Build the MVP for the lightweight lab network equipment dashboard described in AGENTS.md.

Start with the backend.

Use FastAPI, SQLAlchemy, SQLite, Alembic, and Pytest.

Implement:
1. Device model and CRUD endpoints.
2. NetworkInterface model and CRUD endpoints.
3. Subnet model and CRUD endpoints.
4. MAC address normalization and validation.
5. Basic ping endpoint for one interface.
6. Unit tests for MAC normalization, MAC validation, and device/interface CRUD.

Do not implement background scanning.
Do not implement automatic polling.
Do not implement arbitrary command execution.
```

## 23. Suggested Second Codex Prompt

```text
Continue the MVP.

Implement:
1. Refresh one interface.
2. Refresh all known interfaces.
3. NetworkActionLog model.
4. Safe subprocess wrappers for ping and traceroute.
5. Tests proving refresh-all only checks interfaces with known current_ip.
6. Tests proving no subnet scan is triggered by refresh-all.

Keep all network actions explicit and user-triggered.
```

## 24. Suggested Third Codex Prompt

```text
Implement rediscover IPs.

Requirements:
1. Only scan subnets where scan_enabled is true.
2. Reject public CIDRs unless ALLOW_PUBLIC_SUBNET_SCANS=true.
3. Probe IPs with low concurrency and timeout.
4. Read the local Linux neighbor table using "ip neigh show".
5. Parse IP-to-MAC mappings.
6. Match discovered MACs against known NetworkInterface records.
7. Update current_ip when a known MAC is found at a new IP.
8. Store unknown observed MAC/IP pairs.
9. Create a NetworkActionLog summary.
10. Add tests for neighbor table parsing and rediscovery matching.

Do not access DHCP.
Do not access routers.
Do not access gateway ARP tables.
```

## 25. Suggested Fourth Codex Prompt

```text
Build the frontend MVP.

Use React, TypeScript, and React Flow.

Implement:
1. Dashboard layout with top bar, sidebar, topology map, right details drawer.
2. Device list and search.
3. Device details drawer.
4. StatusBadge component using "Last known status".
5. Device edit form.
6. Interface/MAC edit form.
7. Buttons for Ping, Refresh device, Traceroute.
8. Refresh all button with confirmation dialog.
9. Rediscover IPs button with warning dialog explaining local ARP limitations.
10. Operation log panel.

Do not add automatic polling.
Do not call refresh endpoints on page load.
```
