import ipaddress
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.config import get_settings
from app.models import NetworkInterface, ObservedUnknownDevice, Subnet
from app.services.neighbor_table import NeighborEntry, read_neighbor_table
from app.services.ping import ping_probe
from app.services.validation import is_private_or_link_local_cidr


ScanHost = ipaddress.IPv4Address | ipaddress.IPv6Address


def match_neighbor_entries(
    interfaces: list[NetworkInterface], entries: list[NeighborEntry]
) -> tuple[dict[int, NeighborEntry], list[NeighborEntry]]:
    known_by_mac = {interface.mac_address: interface for interface in interfaces}
    matched: dict[int, NeighborEntry] = {}
    unknown: list[NeighborEntry] = []
    for entry in entries:
        interface = known_by_mac.get(entry.mac_address)
        if interface:
            matched[interface.id] = entry
        else:
            unknown.append(entry)
    return matched, unknown


def build_arp_snapshot(entries: list[NeighborEntry], interfaces: list[NetworkInterface]) -> list[dict[str, object]]:
    known_by_mac = {interface.mac_address: interface for interface in interfaces}
    snapshot: list[dict[str, object]] = []
    seen: set[tuple[str, str]] = set()
    for entry in sorted(entries, key=lambda item: item.ip_address):
        key = (entry.ip_address, entry.mac_address)
        if key in seen:
            continue
        seen.add(key)
        interface = known_by_mac.get(entry.mac_address)
        snapshot.append(
            {
                "ip_address": entry.ip_address,
                "mac_address": entry.mac_address,
                "known": interface is not None,
                "scanner_interface": entry.device,
                "state": entry.state,
                "device_id": interface.device_id if interface else None,
                "device_name": interface.device.name if interface and interface.device else None,
                "interface_id": interface.id if interface else None,
                "interface_label": interface.label if interface else None,
            }
        )
    return snapshot


def is_observable_device_entry(entry: NeighborEntry) -> bool:
    try:
        ip = ipaddress.ip_address(entry.ip_address)
    except ValueError:
        return False
    return not (ip.is_multicast or ip.is_unspecified or ip.is_loopback)


def _scan_hosts(
    cidr: str, start_ip: str | None = None, end_ip: str | None = None, max_hosts: int | None = None
) -> list[ScanHost]:
    network = ipaddress.ip_network(cidr, strict=False)
    start = ipaddress.ip_address(start_ip) if start_ip else None
    end = ipaddress.ip_address(end_ip) if end_ip else None

    if (start and start.version != network.version) or (end and end.version != network.version):
        raise ValueError("Scan span IP version must match the selected subnet.")
    if start and start not in network:
        raise ValueError(f"Start IP {start} is outside {cidr}.")
    if end and end not in network:
        raise ValueError(f"End IP {end} is outside {cidr}.")
    if start and end and int(start) > int(end):
        raise ValueError("Start IP must be lower than or equal to end IP.")

    hosts: list[ScanHost] = []
    for host in network.hosts():
        if start and int(host) < int(start):
            continue
        if end and int(host) > int(end):
            continue
        hosts.append(host)
        if max_hosts is not None and len(hosts) > max_hosts:
            raise ValueError(f"Selected scan span has more than {max_hosts} hosts.")
    return hosts


def _probe_subnet(cidr: str, start_ip: str | None = None, end_ip: str | None = None) -> int:
    settings = get_settings()
    hosts = _scan_hosts(cidr, start_ip, end_ip, max_hosts=settings.rediscovery_max_hosts)
    with ThreadPoolExecutor(max_workers=settings.rediscovery_concurrency) as executor:
        futures = [executor.submit(ping_probe, str(host), settings.rediscovery_timeout_ms) for host in hosts]
        probe_errors = 0
        for future in as_completed(futures):
            try:
                future.result()
            except Exception:
                probe_errors += 1
        return probe_errors


def rediscover_ips(
    db: Session, subnet_id: int | None = None, start_ip: str | None = None, end_ip: str | None = None
) -> dict[str, object]:
    settings = get_settings()
    started = time.monotonic()
    query = select(Subnet).where(Subnet.scan_enabled.is_(True))
    if subnet_id is not None:
        query = query.where(Subnet.id == subnet_id)
    subnets = list(db.scalars(query))
    if subnet_id is not None and not subnets:
        raise ValueError("Selected subnet is not configured for scanning.")
    for subnet in subnets:
        if not settings.allow_public_subnet_scans and not is_private_or_link_local_cidr(subnet.cidr):
            raise ValueError(f"Public subnet scans are disabled: {subnet.cidr}")

    probe_errors = 0
    for subnet in subnets:
        probe_errors += _probe_subnet(
            subnet.cidr,
            start_ip if subnet_id is not None else None,
            end_ip if subnet_id is not None else None,
        )

    entries = read_neighbor_table()
    interfaces = list(db.scalars(select(NetworkInterface).options(selectinload(NetworkInterface.device))))
    matched, unknown_entries = match_neighbor_entries(interfaces, entries)

    now = datetime.now(timezone.utc)
    ip_changed = 0
    for interface in interfaces:
        entry = matched.get(interface.id)
        if not entry:
            continue
        if interface.current_ip and interface.current_ip != entry.ip_address:
            interface.last_status = "ip_changed"
            ip_changed += 1
        else:
            interface.last_status = "online"
        interface.current_ip = entry.ip_address
        interface.last_seen_at = now
        interface.last_checked_at = now
        db.add(interface)

    known_macs = {interface.mac_address for interface in interfaces}
    unknown_count = 0
    unknown_seen: set[tuple[str, str]] = set()
    for entry in unknown_entries:
        if entry.mac_address in known_macs:
            continue
        if not is_observable_device_entry(entry):
            continue
        unknown_key = (entry.mac_address, entry.ip_address)
        if unknown_key in unknown_seen:
            continue
        unknown_seen.add(unknown_key)
        existing = db.scalar(
            select(ObservedUnknownDevice).where(
                ObservedUnknownDevice.mac_address == entry.mac_address,
                ObservedUnknownDevice.ip_address == entry.ip_address,
            )
        )
        if existing:
            existing.last_seen_at = now
            db.add(existing)
        else:
            db.add(ObservedUnknownDevice(mac_address=entry.mac_address, ip_address=entry.ip_address))
            unknown_count += 1

    db.commit()
    return {
        "subnets_scanned": [subnet.cidr for subnet in subnets],
        "known_macs": len(interfaces),
        "matched": len(matched),
        "ip_changed": ip_changed,
        "not_found": max(0, len(interfaces) - len(matched)),
        "unknown_devices": unknown_count,
        "duration_seconds": round(time.monotonic() - started, 2),
        "probe_errors": probe_errors,
        "scan_span": {"subnet_id": subnet_id, "start_ip": start_ip, "end_ip": end_ip},
        "arp_entries": build_arp_snapshot(entries, interfaces),
    }
