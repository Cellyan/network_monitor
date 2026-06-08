import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models import Device, NetworkInterface
from app.services.refresh import refresh_all_known


@pytest.fixture()
def db() -> Session:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(engine)


def test_refresh_all_only_pings_known_current_ips(monkeypatch: pytest.MonkeyPatch, db: Session) -> None:
    active = Device(name="Active")
    active.interfaces.append(NetworkInterface(mac_address="aa:bb:cc:dd:ee:ff", current_ip="192.168.1.10"))
    unknown = Device(name="Unknown")
    unknown.interfaces.append(NetworkInterface(mac_address="11:22:33:44:55:66"))
    maintenance = Device(name="Maintenance", maintenance_mode=True)
    maintenance.interfaces.append(NetworkInterface(mac_address="22:33:44:55:66:77", current_ip="192.168.1.11"))
    db.add_all([active, unknown, maintenance])
    db.commit()

    calls: list[str] = []

    class Outcome:
        status = "online"
        latency_ms = 1.2

    def fake_ping(ip: str) -> Outcome:
        calls.append(ip)
        return Outcome()

    monkeypatch.setattr("app.services.refresh.ping_ip", fake_ping)
    result = refresh_all_known(db)

    assert calls == ["192.168.1.10"]
    assert result == {"checked": 1, "online": 1, "offline": 0, "errors": 0}
