import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models import Device, NetworkInterface, ObservedUnknownDevice, Subnet
from app.services.neighbor_table import NeighborEntry
from app.services.rediscovery import (
    _probe_subnet,
    _scan_hosts,
    build_arp_snapshot,
    is_observable_device_entry,
    match_neighbor_entries,
    rediscover_ips,
)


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


def test_match_neighbor_entries_splits_known_and_unknown(db: Session) -> None:
    device = Device(name="Scope")
    known = NetworkInterface(mac_address="aa:bb:cc:dd:ee:ff")
    device.interfaces.append(known)
    db.add(device)
    db.commit()

    matched, unknown = match_neighbor_entries(
        [known],
        [
            NeighborEntry("192.168.1.20", "aa:bb:cc:dd:ee:ff"),
            NeighborEntry("192.168.1.21", "11:22:33:44:55:66"),
        ],
    )

    assert matched[known.id].ip_address == "192.168.1.20"
    assert unknown[0].mac_address == "11:22:33:44:55:66"


def test_build_arp_snapshot_marks_known_and_unknown(db: Session) -> None:
    device = Device(name="Switch")
    known = NetworkInterface(mac_address="aa:bb:cc:dd:ee:ff", label="mgmt")
    device.interfaces.append(known)
    db.add(device)
    db.commit()
    db.refresh(known)

    snapshot = build_arp_snapshot(
        [
            NeighborEntry("192.168.1.20", "aa:bb:cc:dd:ee:ff", device="eth0", state="REACHABLE"),
            NeighborEntry("192.168.1.21", "11:22:33:44:55:66", device="eth0", state="STALE"),
        ],
        [known],
    )

    assert snapshot[0]["known"] is True
    assert snapshot[0]["device_name"] == "Switch"
    assert snapshot[0]["interface_label"] == "mgmt"
    assert snapshot[1]["known"] is False
    assert snapshot[1]["device_name"] is None


def test_build_arp_snapshot_deduplicates_entries(db: Session) -> None:
    snapshot = build_arp_snapshot(
        [
            NeighborEntry("192.168.1.21", "11:22:33:44:55:66"),
            NeighborEntry("192.168.1.21", "11:22:33:44:55:66"),
        ],
        [],
    )

    assert len(snapshot) == 1


def test_multicast_entries_are_not_observable_devices() -> None:
    assert not is_observable_device_entry(NeighborEntry("224.0.0.22", "01:00:5e:00:00:16"))
    assert is_observable_device_entry(NeighborEntry("192.168.1.22", "11:22:33:44:55:66"))


def test_probe_subnet_counts_probe_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    def failing_probe(ip: str, timeout_ms: int) -> None:
        raise RuntimeError(f"probe failed for {ip}")

    monkeypatch.setattr("app.services.rediscovery.ping_probe", failing_probe)

    assert _probe_subnet("192.168.1.0/30") == 2


def test_scan_hosts_limits_to_requested_span() -> None:
    hosts = _scan_hosts("192.168.1.0/29", start_ip="192.168.1.2", end_ip="192.168.1.4")

    assert [str(host) for host in hosts] == ["192.168.1.2", "192.168.1.3", "192.168.1.4"]


def test_scan_hosts_rejects_span_outside_subnet() -> None:
    with pytest.raises(ValueError):
        _scan_hosts("192.168.1.0/29", start_ip="192.168.2.2")


def test_rediscovery_scans_only_selected_enabled_subnet(monkeypatch: pytest.MonkeyPatch, db: Session) -> None:
    selected = Subnet(name="Selected", cidr="192.168.1.0/29", scan_enabled=True)
    other = Subnet(name="Other", cidr="192.168.2.0/29", scan_enabled=True)
    db.add_all([selected, other])
    db.commit()

    probed: list[tuple[str, str | None, str | None]] = []

    def fake_probe(cidr: str, start_ip: str | None = None, end_ip: str | None = None) -> int:
        probed.append((cidr, start_ip, end_ip))
        return 0

    monkeypatch.setattr("app.services.rediscovery._probe_subnet", fake_probe)
    monkeypatch.setattr("app.services.rediscovery.read_neighbor_table", lambda: [])

    result = rediscover_ips(db, subnet_id=selected.id, start_ip="192.168.1.2", end_ip="192.168.1.4")

    assert probed == [("192.168.1.0/29", "192.168.1.2", "192.168.1.4")]
    assert result["subnets_scanned"] == ["192.168.1.0/29"]
    assert result["scan_span"] == {"subnet_id": selected.id, "start_ip": "192.168.1.2", "end_ip": "192.168.1.4"}


def test_rediscovery_rejects_selected_disabled_subnet(db: Session) -> None:
    subnet = Subnet(name="Disabled", cidr="192.168.1.0/29", scan_enabled=False)
    db.add(subnet)
    db.commit()

    with pytest.raises(ValueError):
        rediscover_ips(db, subnet_id=subnet.id)


def test_rediscovery_skips_disabled_subnets(monkeypatch: pytest.MonkeyPatch, db: Session) -> None:
    device = Device(name="Analyzer")
    device.interfaces.append(NetworkInterface(mac_address="aa:bb:cc:dd:ee:ff", current_ip="192.168.1.9"))
    db.add_all([device, Subnet(name="Disabled", cidr="192.168.1.0/30", scan_enabled=False)])
    db.commit()

    probed: list[str] = []
    def fake_probe(cidr: str) -> int:
        probed.append(cidr)
        return 0

    monkeypatch.setattr("app.services.rediscovery._probe_subnet", fake_probe)
    monkeypatch.setattr(
        "app.services.rediscovery.read_neighbor_table",
        lambda: [NeighborEntry("192.168.1.10", "aa:bb:cc:dd:ee:ff"), NeighborEntry("192.168.1.11", "11:22:33:44:55:66")],
    )

    result = rediscover_ips(db)

    assert probed == []
    assert result["matched"] == 1
    assert result["ip_changed"] == 1
    assert result["probe_errors"] == 0
    assert result["arp_entries"][0]["known"] is True
    assert db.scalar(select(NetworkInterface)).current_ip == "192.168.1.10"
    assert db.scalar(select(ObservedUnknownDevice)).mac_address == "11:22:33:44:55:66"


def test_rediscovery_deduplicates_unknown_devices(monkeypatch: pytest.MonkeyPatch, db: Session) -> None:
    db.add(Subnet(name="Enabled", cidr="192.168.1.0/30", scan_enabled=True))
    db.commit()

    monkeypatch.setattr("app.services.rediscovery._probe_subnet", lambda *args, **kwargs: 0)
    monkeypatch.setattr(
        "app.services.rediscovery.read_neighbor_table",
        lambda: [
            NeighborEntry("192.168.1.11", "11:22:33:44:55:66"),
            NeighborEntry("192.168.1.11", "11:22:33:44:55:66"),
            NeighborEntry("224.0.0.22", "01:00:5e:00:00:16"),
        ],
    )

    result = rediscover_ips(db)

    assert result["unknown_devices"] == 1
    assert len(db.scalars(select(ObservedUnknownDevice)).all()) == 1
    assert db.scalar(select(ObservedUnknownDevice)).ip_address == "192.168.1.11"


def test_rediscovery_rejects_enabled_public_subnet(db: Session) -> None:
    db.add(Subnet(name="Public", cidr="8.8.8.0/30", scan_enabled=True))
    db.commit()

    with pytest.raises(ValueError):
        rediscover_ips(db)
