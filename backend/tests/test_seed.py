from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models import NetworkInterface, Subnet, TopologyLink, TopologyNode
from app.seed import ensure_topology_nodes_have_devices, seed_initial_topology


def test_seed_initial_topology_creates_requested_map() -> None:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    db: Session = sessionmaker(autocommit=False, autoflush=False, bind=engine)()
    try:
        seed_initial_topology(db)

        labels = set(db.scalars(select(TopologyNode.label)))
        assert "Internet" in labels
        assert "Example edge router" in labels
        assert "Example core network" in labels
        assert "Example local net" in labels
        assert "Example lab area" in labels
        assert db.scalar(select(Subnet).where(Subnet.cidr == "203.0.113.0/24")).scan_enabled is False
        assert db.scalar(select(TopologyLink.id).limit(1)) is not None
        assert db.scalar(select(TopologyLink).limit(1)).color == "#66727f"
        assert db.scalar(select(TopologyLink).limit(1)).line_style == "solid"

        ensure_topology_nodes_have_devices(db)
        assert db.scalar(select(TopologyNode).where(TopologyNode.label == "Example core network")).device_id is not None
        edge = db.scalar(select(TopologyNode).where(TopologyNode.label == "Example edge router"))
        assert edge and edge.device_id is not None
        assert edge.device.device_type == "Router"
        assert db.scalar(select(NetworkInterface).where(NetworkInterface.device_id == edge.device_id)).current_ip == "192.0.2.1"

        subtitle_ip = TopologyNode(label="Subtitle IP", node_type="router", metadata_json='{"subtitle":"192.168.12.5"}')
        db.add(subtitle_ip)
        db.commit()
        ensure_topology_nodes_have_devices(db)
        assert db.scalar(select(NetworkInterface).where(NetworkInterface.device_id == subtitle_ip.device_id)).current_ip == "192.168.12.5"

        node_count = db.scalar(select(func.count(TopologyNode.id)))
        seed_initial_topology(db)
        ensure_topology_nodes_have_devices(db)
        assert db.scalar(select(func.count(TopologyNode.id))) == node_count
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
