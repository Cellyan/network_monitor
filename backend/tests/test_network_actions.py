from datetime import datetime, timezone

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models import NetworkActionLog
from app.routers.network import clear_actions


def test_clear_actions_removes_operation_log_entries() -> None:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    db: Session = sessionmaker(autocommit=False, autoflush=False, bind=engine)()
    try:
        db.add(NetworkActionLog(action_type="ping", started_at=datetime.now(timezone.utc), status="success"))
        db.commit()

        result = clear_actions(db)

        assert result.message == "Operation log cleared"
        assert result.detail == {"deleted": 1}
        assert db.scalar(select(func.count(NetworkActionLog.id))) == 0
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
