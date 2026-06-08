from pathlib import Path
from shutil import copyfileobj

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.config import get_settings
from app.database import get_db
from app.models import Device, DevicePort, NetworkInterface, TopologyNode
from app.schemas import ApiMessage, DeviceCreate, DevicePatch, DevicePortLayoutRequest, DevicePortPatch, DevicePortRead, DeviceRead

router = APIRouter(prefix="/api/devices", tags=["devices"])


def get_device_or_404(db: Session, device_id: int) -> Device:
    device = db.scalar(
        select(Device)
        .options(selectinload(Device.interfaces), selectinload(Device.ports))
        .where(Device.id == device_id)
    )
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    return device


def apply_patch(model: object, values: dict) -> None:
    for key, value in values.items():
        setattr(model, key, value)


@router.get("", response_model=list[DeviceRead])
def list_devices(db: Session = Depends(get_db)) -> list[Device]:
    return list(
        db.scalars(
            select(Device)
            .options(selectinload(Device.interfaces), selectinload(Device.ports))
            .order_by(Device.name)
        )
    )


@router.post("", response_model=DeviceRead, status_code=201)
def create_device(payload: DeviceCreate, db: Session = Depends(get_db)) -> Device:
    data = payload.model_dump(exclude={"interfaces"})
    device = Device(**data)
    for interface in payload.interfaces:
        device.interfaces.append(NetworkInterface(**interface.model_dump()))
    db.add(device)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="MAC address already exists") from exc
    db.refresh(device)
    return get_device_or_404(db, device.id)


@router.get("/{device_id}", response_model=DeviceRead)
def get_device(device_id: int, db: Session = Depends(get_db)) -> Device:
    return get_device_or_404(db, device_id)


@router.patch("/{device_id}", response_model=DeviceRead)
def update_device(device_id: int, payload: DevicePatch, db: Session = Depends(get_db)) -> Device:
    device = get_device_or_404(db, device_id)
    apply_patch(device, payload.model_dump(exclude_unset=True))
    db.add(device)
    db.commit()
    db.refresh(device)
    return get_device_or_404(db, device_id)


@router.delete("/{device_id}", response_model=ApiMessage)
def delete_device(device_id: int, db: Session = Depends(get_db)) -> ApiMessage:
    device = get_device_or_404(db, device_id)
    for node in db.scalars(select(TopologyNode).where(TopologyNode.device_id == device.id)):
        db.delete(node)
    db.delete(device)
    db.commit()
    return ApiMessage(message="Device deleted")


@router.post("/{device_id}/photo", response_model=DeviceRead)
def upload_photo(device_id: int, photo: UploadFile = File(...), db: Session = Depends(get_db)) -> Device:
    device = get_device_or_404(db, device_id)
    settings = get_settings()
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    extension = Path(photo.filename or "").suffix.lower() or ".bin"
    filename = f"device-{device.id}{extension}"
    target = settings.upload_dir / filename
    with target.open("wb") as handle:
        copyfileobj(photo.file, handle)
    device.photo_path = f"/uploads/{filename}"
    db.add(device)
    db.commit()
    db.refresh(device)
    return get_device_or_404(db, device_id)


@router.delete("/{device_id}/photo", response_model=DeviceRead)
def delete_photo(device_id: int, db: Session = Depends(get_db)) -> Device:
    device = get_device_or_404(db, device_id)
    device.photo_path = None
    db.add(device)
    db.commit()
    db.refresh(device)
    return get_device_or_404(db, device_id)


@router.put("/{device_id}/ports/layout", response_model=DeviceRead)
def configure_ports(device_id: int, payload: DevicePortLayoutRequest, db: Session = Depends(get_db)) -> Device:
    device = get_device_or_404(db, device_id)
    device.port_columns = payload.port_columns
    existing_by_number = {port.port_number: port for port in device.ports}

    for port_number in range(1, payload.port_count + 1):
        if port_number not in existing_by_number:
            db.add(DevicePort(device_id=device.id, port_number=port_number))

    for port in list(device.ports):
        if port.port_number > payload.port_count:
            db.delete(port)

    db.add(device)
    db.commit()
    return get_device_or_404(db, device_id)


@router.patch("/{device_id}/ports/{port_id}", response_model=DevicePortRead)
def update_port(device_id: int, port_id: int, payload: DevicePortPatch, db: Session = Depends(get_db)) -> DevicePort:
    get_device_or_404(db, device_id)
    port = db.get(DevicePort, port_id)
    if not port or port.device_id != device_id:
        raise HTTPException(status_code=404, detail="Device port not found")
    apply_patch(port, payload.model_dump(exclude_unset=True))
    db.add(port)
    db.commit()
    db.refresh(port)
    return port
