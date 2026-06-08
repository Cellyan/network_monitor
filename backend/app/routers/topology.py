from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.models import Device, TopologyLink, TopologyNode
from app.schemas import (
    ApiMessage,
    TopologyLinkCreate,
    TopologyLinkPatch,
    TopologyLinkRead,
    TopologyNodeCreate,
    TopologyNodePatch,
    TopologyNodeRead,
    TopologyRead,
)

router = APIRouter(prefix="/api/topology", tags=["topology"])


def get_node_or_404(db: Session, node_id: int) -> TopologyNode:
    node = db.get(TopologyNode, node_id)
    if not node:
        raise HTTPException(status_code=404, detail="Topology node not found")
    return node


def get_link_or_404(db: Session, link_id: int) -> TopologyLink:
    link = db.get(TopologyLink, link_id)
    if not link:
        raise HTTPException(status_code=404, detail="Topology link not found")
    return link


@router.get("", response_model=TopologyRead)
def get_topology(db: Session = Depends(get_db)) -> TopologyRead:
    nodes = list(
        db.scalars(
            select(TopologyNode)
            .options(
                selectinload(TopologyNode.device).selectinload(Device.interfaces),
                selectinload(TopologyNode.subnet),
            )
            .order_by(TopologyNode.id)
        )
    )
    links = list(db.scalars(select(TopologyLink).order_by(TopologyLink.id)))
    return TopologyRead(nodes=nodes, links=links)


@router.post("/nodes", response_model=TopologyNodeRead, status_code=201)
def create_node(payload: TopologyNodeCreate, db: Session = Depends(get_db)) -> TopologyNode:
    node = TopologyNode(**payload.model_dump())
    db.add(node)
    db.commit()
    db.refresh(node)
    return node


@router.patch("/nodes/{node_id}", response_model=TopologyNodeRead)
def update_node(node_id: int, payload: TopologyNodePatch, db: Session = Depends(get_db)) -> TopologyNode:
    node = get_node_or_404(db, node_id)
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(node, key, value)
    db.add(node)
    db.commit()
    db.refresh(node)
    return node


@router.delete("/nodes/{node_id}", response_model=ApiMessage)
def delete_node(node_id: int, db: Session = Depends(get_db)) -> ApiMessage:
    node = get_node_or_404(db, node_id)
    db.delete(node)
    db.commit()
    return ApiMessage(message="Topology node deleted")


@router.post("/links", response_model=TopologyLinkRead, status_code=201)
def create_link(payload: TopologyLinkCreate, db: Session = Depends(get_db)) -> TopologyLink:
    link = TopologyLink(**payload.model_dump())
    db.add(link)
    db.commit()
    db.refresh(link)
    return link


@router.patch("/links/{link_id}", response_model=TopologyLinkRead)
def update_link(link_id: int, payload: TopologyLinkPatch, db: Session = Depends(get_db)) -> TopologyLink:
    link = get_link_or_404(db, link_id)
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(link, key, value)
    db.add(link)
    db.commit()
    db.refresh(link)
    return link


@router.delete("/links/{link_id}", response_model=ApiMessage)
def delete_link(link_id: int, db: Session = Depends(get_db)) -> ApiMessage:
    link = get_link_or_404(db, link_id)
    db.delete(link)
    db.commit()
    return ApiMessage(message="Topology link deleted")
