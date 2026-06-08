from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Subnet
from app.schemas import ApiMessage, SubnetCreate, SubnetPatch, SubnetRead

router = APIRouter(prefix="/api/subnets", tags=["subnets"])


def get_subnet_or_404(db: Session, subnet_id: int) -> Subnet:
    subnet = db.get(Subnet, subnet_id)
    if not subnet:
        raise HTTPException(status_code=404, detail="Subnet not found")
    return subnet


@router.get("", response_model=list[SubnetRead])
def list_subnets(db: Session = Depends(get_db)) -> list[Subnet]:
    return list(db.scalars(select(Subnet).order_by(Subnet.name)))


@router.post("", response_model=SubnetRead, status_code=201)
def create_subnet(payload: SubnetCreate, db: Session = Depends(get_db)) -> Subnet:
    subnet = Subnet(**payload.model_dump())
    db.add(subnet)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="CIDR already exists") from exc
    db.refresh(subnet)
    return subnet


@router.patch("/{subnet_id}", response_model=SubnetRead)
def update_subnet(subnet_id: int, payload: SubnetPatch, db: Session = Depends(get_db)) -> Subnet:
    subnet = get_subnet_or_404(db, subnet_id)
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(subnet, key, value)
    db.add(subnet)
    db.commit()
    db.refresh(subnet)
    return subnet


@router.delete("/{subnet_id}", response_model=ApiMessage)
def delete_subnet(subnet_id: int, db: Session = Depends(get_db)) -> ApiMessage:
    subnet = get_subnet_or_404(db, subnet_id)
    db.delete(subnet)
    db.commit()
    return ApiMessage(message="Subnet deleted")
