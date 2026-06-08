import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.routers.devices import create_device, update_device
from app.routers.devices import configure_ports, update_port
from app.routers.interfaces import create_interface, delete_interface
from app.schemas import DeviceCreate, DevicePatch, DevicePortLayoutRequest, DevicePortPatch, InterfaceCreate


@pytest.fixture()
def db() -> Session:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    session = sessionmaker(autocommit=False, autoflush=False, bind=engine)()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


def test_device_and_interface_crud(db: Session) -> None:
    device = create_device(
        DeviceCreate(
            name="Oscilloscope",
            device_type="instrument",
            interfaces=[InterfaceCreate(label="eth0", mac_address="AA-BB-CC-DD-EE-FF", current_ip="192.168.1.40")],
        ),
        db,
    )

    assert device.interfaces[0].mac_address == "aa:bb:cc:dd:ee:ff"

    patched = update_device(device.id, DevicePatch(location="Bench 2"), db)
    assert patched.location == "Bench 2"

    interface = create_interface(
        device.id,
        InterfaceCreate(label="wifi", mac_address="aabb.ccdd.ee11", expected_subnet="192.168.1.0/24"),
        db,
    )
    assert interface.mac_address == "aa:bb:cc:dd:ee:11"

    message = delete_interface(interface.id, db)
    assert message.message == "Interface deleted"


def test_device_port_layout_and_connections(db: Session) -> None:
    device = create_device(DeviceCreate(name="Lab switch", device_type="switch"), db)

    configured = configure_ports(device.id, DevicePortLayoutRequest(port_count=6, port_columns=3), db)
    assert configured.port_columns == 3
    assert [port.port_number for port in configured.ports] == [1, 2, 3, 4, 5, 6]

    patched = update_port(
        configured.id,
        configured.ports[0].id,
        DevicePortPatch(label="Gi1/0/1", connected_to="Example uplink"),
        db,
    )
    assert patched.label == "Gi1/0/1"
    assert patched.connected_to == "Example uplink"
