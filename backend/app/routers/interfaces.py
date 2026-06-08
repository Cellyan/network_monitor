from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import NetworkActionLog, NetworkInterface
from app.routers.devices import get_device_or_404
from app.schemas import ApiMessage, InterfaceCreate, InterfacePatch, InterfaceRead, PingResult
from app.services.ping import ping_ip
from app.services.refresh import refresh_interface
from app.services.traceroute import traceroute_ip

router = APIRouter(tags=["interfaces"])


def get_interface_or_404(db: Session, interface_id: int) -> NetworkInterface:
    interface = db.get(NetworkInterface, interface_id)
    if not interface:
        raise HTTPException(status_code=404, detail="Interface not found")
    return interface


@router.post("/api/devices/{device_id}/interfaces", response_model=InterfaceRead, status_code=201)
def create_interface(device_id: int, payload: InterfaceCreate, db: Session = Depends(get_db)) -> NetworkInterface:
    get_device_or_404(db, device_id)
    interface = NetworkInterface(device_id=device_id, **payload.model_dump())
    db.add(interface)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="MAC address already exists") from exc
    db.refresh(interface)
    return interface


@router.patch("/api/interfaces/{interface_id}", response_model=InterfaceRead)
def update_interface(interface_id: int, payload: InterfacePatch, db: Session = Depends(get_db)) -> NetworkInterface:
    interface = get_interface_or_404(db, interface_id)
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(interface, key, value)
    db.add(interface)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="MAC address already exists") from exc
    db.refresh(interface)
    return interface


@router.delete("/api/interfaces/{interface_id}", response_model=ApiMessage)
def delete_interface(interface_id: int, db: Session = Depends(get_db)) -> ApiMessage:
    interface = get_interface_or_404(db, interface_id)
    db.delete(interface)
    db.commit()
    return ApiMessage(message="Interface deleted")


@router.post("/api/interfaces/{interface_id}/ping", response_model=PingResult)
def ping_interface(interface_id: int, db: Session = Depends(get_db)) -> PingResult:
    interface = get_interface_or_404(db, interface_id)
    if not interface.current_ip:
        raise HTTPException(status_code=400, detail="No current IP address is known for this interface.")

    started = datetime.now(timezone.utc)
    log = NetworkActionLog(
        action_type="ping",
        target_device_id=interface.device_id,
        target_interface_id=interface.id,
        started_at=started,
    )
    db.add(log)
    db.flush()
    outcome = ping_ip(interface.current_ip)
    checked_at = datetime.now(timezone.utc)
    interface.last_status = outcome.status
    interface.last_checked_at = checked_at
    interface.last_latency_ms = outcome.latency_ms
    if outcome.status == "online":
        interface.last_seen_at = checked_at

    log.finished_at = checked_at
    log.status = "success" if outcome.status in {"online", "offline"} else "failed"
    log.summary = f"{interface.current_ip} is {outcome.status}"
    log.raw_output = outcome.raw_output or outcome.error
    db.add_all([interface, log])
    db.commit()
    db.refresh(interface)
    return PingResult(
        interface_id=interface.id,
        ip=interface.current_ip,
        status=interface.last_status,
        latency_ms=interface.last_latency_ms,
        checked_at=checked_at,
        raw_output=outcome.raw_output or outcome.error or "",
    )


@router.post("/api/interfaces/{interface_id}/refresh", response_model=InterfaceRead)
def refresh_one_interface(interface_id: int, db: Session = Depends(get_db)) -> NetworkInterface:
    interface = get_interface_or_404(db, interface_id)
    started = datetime.now(timezone.utc)
    log = NetworkActionLog(
        action_type="refresh_device",
        target_device_id=interface.device_id,
        target_interface_id=interface.id,
        started_at=started,
    )
    db.add(log)
    db.flush()
    refreshed = refresh_interface(db, interface)
    log.finished_at = datetime.now(timezone.utc)
    log.status = "success"
    log.summary = f"Refreshed {refreshed.mac_address}; last known status {refreshed.last_status}"
    db.add(log)
    db.commit()
    return get_interface_or_404(db, interface_id)


@router.post("/api/interfaces/{interface_id}/traceroute")
def traceroute_interface(interface_id: int, db: Session = Depends(get_db)) -> dict[str, str | int | None]:
    interface = get_interface_or_404(db, interface_id)
    if not interface.current_ip:
        raise HTTPException(status_code=400, detail="No current IP address is known for this interface.")

    started = datetime.now(timezone.utc)
    outcome = traceroute_ip(interface.current_ip)
    log = NetworkActionLog(
        action_type="traceroute",
        target_device_id=interface.device_id,
        target_interface_id=interface.id,
        started_at=started,
        finished_at=datetime.now(timezone.utc),
        status="success" if outcome.status == "success" else "failed",
        summary=outcome.error or f"Traceroute to {interface.current_ip}",
        raw_output=outcome.raw_output or outcome.error,
    )
    db.add(log)
    db.commit()
    return {
        "interface_id": interface.id,
        "ip": interface.current_ip,
        "status": outcome.status,
        "raw_output": outcome.raw_output or outcome.error or "",
    }
