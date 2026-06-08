import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import NetworkActionLog
from app.schemas import (
    ApiMessage,
    LastArpTableRead,
    NetworkActionRead,
    RediscoverRequest,
    RediscoverResult,
    RefreshAllRequest,
    RefreshAllResult,
)
from app.services.rediscovery import rediscover_ips
from app.services.refresh import refresh_all_known

router = APIRouter(prefix="/api/network", tags=["network"])


@router.post("/refresh-all", response_model=RefreshAllResult)
def refresh_all(payload: RefreshAllRequest | None = None, db: Session = Depends(get_db)) -> RefreshAllResult:
    started = datetime.now(timezone.utc)
    payload = payload or RefreshAllRequest()
    log = NetworkActionLog(action_type="refresh_all", started_at=started)
    db.add(log)
    db.flush()
    counts = refresh_all_known(db, include_maintenance=payload.include_maintenance)
    finished = datetime.now(timezone.utc)
    log.finished_at = finished
    log.status = "success" if counts["errors"] == 0 else "partial_success"
    log.summary = (
        f"Checked {counts['checked']} known saved IPs; "
        f"{counts['online']} online, {counts['offline']} offline, {counts['errors']} errors"
    )
    log.metadata_json = json.dumps(counts)
    db.add(log)
    db.commit()
    return RefreshAllResult(started_at=started, finished_at=finished, **counts)


@router.post("/rediscover-ips", response_model=RediscoverResult)
def rediscover(payload: RediscoverRequest, db: Session = Depends(get_db)) -> RediscoverResult:
    if not payload.confirmed:
        raise HTTPException(status_code=400, detail="Rediscovery requires explicit confirmation.")

    started = datetime.now(timezone.utc)
    log = NetworkActionLog(action_type="rediscover_ips", started_at=started)
    db.add(log)
    db.flush()
    try:
        result = rediscover_ips(db, subnet_id=payload.subnet_id, start_ip=payload.start_ip, end_ip=payload.end_ip)
    except ValueError as exc:
        db.rollback()
        failed_log = NetworkActionLog(
            action_type="rediscover_ips",
            started_at=started,
            finished_at=datetime.now(timezone.utc),
            status="failed",
            summary=str(exc),
        )
        db.add(failed_log)
        db.commit()
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        db.rollback()
        failed_log = NetworkActionLog(
            action_type="rediscover_ips",
            started_at=started,
            finished_at=datetime.now(timezone.utc),
            status="failed",
            summary=f"Rediscovery failed: {exc}",
        )
        db.add(failed_log)
        db.commit()
        raise HTTPException(status_code=500, detail=f"Rediscovery failed: {exc}") from exc

    log.finished_at = datetime.now(timezone.utc)
    log.status = "success" if result.get("probe_errors", 0) == 0 else "partial_success"
    span = result.get("scan_span") or {}
    span_text = ""
    if span.get("start_ip") or span.get("end_ip"):
        span_text = f" ({span.get('start_ip') or 'first host'} - {span.get('end_ip') or 'last host'})"
    log.summary = (
        f"Scanned {len(result['subnets_scanned'])} enabled subnets; "
        f"matched {result['matched']} known MACs; "
        f"{result.get('probe_errors', 0)} probe errors"
        f"{span_text}"
    )
    log.metadata_json = json.dumps(result)
    db.add(log)
    db.commit()
    return RediscoverResult(**result)


@router.get("/actions", response_model=list[NetworkActionRead])
def list_actions(db: Session = Depends(get_db)) -> list[NetworkActionLog]:
    return list(db.scalars(select(NetworkActionLog).order_by(NetworkActionLog.started_at.desc()).limit(100)))


@router.get("/last-arp-table", response_model=LastArpTableRead)
def last_arp_table(db: Session = Depends(get_db)) -> LastArpTableRead:
    action = db.scalar(
        select(NetworkActionLog)
        .where(NetworkActionLog.action_type == "rediscover_ips")
        .where(NetworkActionLog.status.in_(["success", "partial_success"]))
        .order_by(NetworkActionLog.started_at.desc())
        .limit(1)
    )
    if not action or not action.metadata_json:
        return LastArpTableRead()

    try:
        metadata = json.loads(action.metadata_json)
    except json.JSONDecodeError:
        return LastArpTableRead(scanned_at=action.finished_at or action.started_at)

    return LastArpTableRead(
        scanned_at=action.finished_at or action.started_at,
        subnets_scanned=metadata.get("subnets_scanned", []),
        entries=metadata.get("arp_entries", []),
    )


@router.delete("/actions", response_model=ApiMessage)
def clear_actions(db: Session = Depends(get_db)) -> ApiMessage:
    actions = list(db.scalars(select(NetworkActionLog)))
    count = len(actions)
    for action in actions:
        db.delete(action)
    db.commit()
    return ApiMessage(message="Operation log cleared", detail={"deleted": count})


@router.get("/actions/{action_id}", response_model=NetworkActionRead)
def get_action(action_id: int, db: Session = Depends(get_db)) -> NetworkActionLog:
    action = db.get(NetworkActionLog, action_id)
    if not action:
        raise HTTPException(status_code=404, detail="Network action not found")
    return action
