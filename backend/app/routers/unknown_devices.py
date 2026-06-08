from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Device, NetworkInterface, ObservedUnknownDevice
from app.schemas import ApiMessage, RegisterUnknownRequest, UnknownDeviceRead

router = APIRouter(prefix="/api/unknown-devices", tags=["unknown-devices"])


def get_unknown_or_404(db: Session, unknown_id: int) -> ObservedUnknownDevice:
    unknown = db.get(ObservedUnknownDevice, unknown_id)
    if not unknown:
        raise HTTPException(status_code=404, detail="Unknown device not found")
    return unknown


@router.get("", response_model=list[UnknownDeviceRead])
def list_unknown_devices(db: Session = Depends(get_db)) -> list[ObservedUnknownDevice]:
    return list(
        db.scalars(
            select(ObservedUnknownDevice)
            .where(ObservedUnknownDevice.ignored.is_(False))
            .order_by(ObservedUnknownDevice.last_seen_at.desc())
        )
    )


@router.post("/{unknown_id}/register")
def register_unknown(
    unknown_id: int, payload: RegisterUnknownRequest, db: Session = Depends(get_db)
) -> dict[str, int]:
    unknown = get_unknown_or_404(db, unknown_id)
    device = Device(name=payload.name, device_type=payload.device_type, location=payload.location, owner=payload.owner)
    device.interfaces.append(
        NetworkInterface(
            label=payload.interface_label,
            mac_address=unknown.mac_address,
            current_ip=unknown.ip_address,
            last_status="online",
            last_seen_at=datetime.now(timezone.utc),
        )
    )
    unknown.ignored = True
    db.add_all([device, unknown])
    db.commit()
    db.refresh(device)
    return {"device_id": device.id}


@router.post("/{unknown_id}/ignore", response_model=ApiMessage)
def ignore_unknown(unknown_id: int, db: Session = Depends(get_db)) -> ApiMessage:
    unknown = get_unknown_or_404(db, unknown_id)
    unknown.ignored = True
    db.add(unknown)
    db.commit()
    return ApiMessage(message="Unknown device ignored")
