import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.config import get_settings
from app.models import NetworkInterface
from app.services.neighbor_table import read_neighbor_table
from app.services.ping import ping_ip


def refresh_interface(db: Session, interface: NetworkInterface) -> NetworkInterface:
    if not interface.current_ip:
        interface.last_status = "unknown"
        interface.last_checked_at = datetime.now(timezone.utc)
        db.add(interface)
        db.commit()
        db.refresh(interface)
        return interface

    outcome = ping_ip(interface.current_ip)
    interface.last_status = outcome.status
    interface.last_latency_ms = outcome.latency_ms
    interface.last_checked_at = datetime.now(timezone.utc)

    for entry in read_neighbor_table():
        if entry.ip_address == interface.current_ip and entry.mac_address == interface.mac_address:
            interface.last_seen_at = interface.last_checked_at
            break

    db.add(interface)
    db.commit()
    db.refresh(interface)
    return interface


def refresh_all_known(db: Session, include_maintenance: bool = False) -> dict[str, int]:
    settings = get_settings()
    interfaces = list(
        db.scalars(
            select(NetworkInterface)
            .options(selectinload(NetworkInterface.device))
            .where(NetworkInterface.current_ip.is_not(None))
        )
    )
    targets = [
        interface
        for interface in interfaces
        if include_maintenance or not getattr(interface.device, "maintenance_mode", False)
    ]

    results: dict[int, tuple[str, float | None]] = {}
    with ThreadPoolExecutor(max_workers=settings.refresh_all_concurrency) as executor:
        future_map = {executor.submit(ping_ip, interface.current_ip): interface for interface in targets}
        completed_in_batch = 0
        for future in as_completed(future_map):
            interface = future_map[future]
            try:
                outcome = future.result()
                results[interface.id] = (outcome.status, outcome.latency_ms)
            except Exception:
                results[interface.id] = ("error", None)
            completed_in_batch += 1
            if completed_in_batch % settings.refresh_all_concurrency == 0:
                time.sleep(settings.refresh_all_batch_delay_ms / 1000)

    checked_at = datetime.now(timezone.utc)
    online = offline = errors = 0
    for interface in targets:
        status, latency = results.get(interface.id, ("error", None))
        interface.last_status = status
        interface.last_latency_ms = latency
        interface.last_checked_at = checked_at
        if status == "online":
            online += 1
            interface.last_seen_at = checked_at
        elif status == "offline":
            offline += 1
        else:
            errors += 1
        db.add(interface)
    db.commit()

    return {"checked": len(targets), "online": online, "offline": offline, "errors": errors}
