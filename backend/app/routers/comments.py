from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Comment
from app.routers.devices import get_device_or_404
from app.schemas import ApiMessage, CommentCreate, CommentPatch, CommentRead

router = APIRouter(tags=["comments"])


def get_comment_or_404(db: Session, comment_id: int) -> Comment:
    comment = db.get(Comment, comment_id)
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")
    return comment


@router.get("/api/devices/{device_id}/comments", response_model=list[CommentRead])
def list_comments(device_id: int, db: Session = Depends(get_db)) -> list[Comment]:
    get_device_or_404(db, device_id)
    return list(db.scalars(select(Comment).where(Comment.device_id == device_id).order_by(Comment.created_at.desc())))


@router.post("/api/devices/{device_id}/comments", response_model=CommentRead, status_code=201)
def create_comment(device_id: int, payload: CommentCreate, db: Session = Depends(get_db)) -> Comment:
    get_device_or_404(db, device_id)
    comment = Comment(device_id=device_id, **payload.model_dump())
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment


@router.patch("/api/comments/{comment_id}", response_model=CommentRead)
def update_comment(comment_id: int, payload: CommentPatch, db: Session = Depends(get_db)) -> Comment:
    comment = get_comment_or_404(db, comment_id)
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(comment, key, value)
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment


@router.delete("/api/comments/{comment_id}", response_model=ApiMessage)
def delete_comment(comment_id: int, db: Session = Depends(get_db)) -> ApiMessage:
    comment = get_comment_or_404(db, comment_id)
    db.delete(comment)
    db.commit()
    return ApiMessage(message="Comment deleted")
