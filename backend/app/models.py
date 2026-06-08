from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class Device(TimestampMixin, Base):
    __tablename__ = "devices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    display_name: Mapped[str | None] = mapped_column(String(160))
    device_type: Mapped[str | None] = mapped_column(String(80), index=True)
    vendor: Mapped[str | None] = mapped_column(String(120))
    model: Mapped[str | None] = mapped_column(String(120))
    serial_number: Mapped[str | None] = mapped_column(String(120))
    location: Mapped[str | None] = mapped_column(String(160))
    room: Mapped[str | None] = mapped_column(String(80))
    rack: Mapped[str | None] = mapped_column(String(80))
    owner: Mapped[str | None] = mapped_column(String(120))
    description: Mapped[str | None] = mapped_column(Text)
    photo_path: Mapped[str | None] = mapped_column(String(300))
    maintenance_mode: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    port_columns: Mapped[int] = mapped_column(Integer, default=8, nullable=False)

    interfaces: Mapped[list["NetworkInterface"]] = relationship(
        back_populates="device", cascade="all, delete-orphan"
    )
    ports: Mapped[list["DevicePort"]] = relationship(back_populates="device", cascade="all, delete-orphan")
    comments: Mapped[list["Comment"]] = relationship(back_populates="device", cascade="all, delete-orphan")
    topology_nodes: Mapped[list["TopologyNode"]] = relationship(back_populates="device")


class NetworkInterface(TimestampMixin, Base):
    __tablename__ = "network_interfaces"
    __table_args__ = (UniqueConstraint("mac_address", name="uq_network_interfaces_mac_address"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"), index=True)
    label: Mapped[str | None] = mapped_column(String(120))
    mac_address: Mapped[str] = mapped_column(String(17), nullable=False, index=True)
    expected_ip: Mapped[str | None] = mapped_column(String(64))
    current_ip: Mapped[str | None] = mapped_column(String(64), index=True)
    expected_subnet: Mapped[str | None] = mapped_column(String(64))
    current_subnet: Mapped[str | None] = mapped_column(String(64))
    hostname: Mapped[str | None] = mapped_column(String(160))
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_status: Mapped[str] = mapped_column(String(40), default="not_checked", nullable=False)
    last_latency_ms: Mapped[float | None] = mapped_column(Float)
    notes: Mapped[str | None] = mapped_column(Text)

    device: Mapped[Device] = relationship(back_populates="interfaces")


class DevicePort(TimestampMixin, Base):
    __tablename__ = "device_ports"
    __table_args__ = (UniqueConstraint("device_id", "port_number", name="uq_device_ports_device_port"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"), index=True)
    port_number: Mapped[int] = mapped_column(Integer, nullable=False)
    label: Mapped[str | None] = mapped_column(String(80))
    connected_to: Mapped[str | None] = mapped_column(String(200))
    notes: Mapped[str | None] = mapped_column(Text)

    device: Mapped[Device] = relationship(back_populates="ports")


class Subnet(TimestampMixin, Base):
    __tablename__ = "subnets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    cidr: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(Text)
    gateway_ip: Mapped[str | None] = mapped_column(String(64))
    vlan: Mapped[str | None] = mapped_column(String(64))
    location: Mapped[str | None] = mapped_column(String(160))
    scan_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class TopologyNode(TimestampMixin, Base):
    __tablename__ = "topology_nodes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    node_type: Mapped[str] = mapped_column(String(40), default="device", nullable=False)
    device_id: Mapped[int | None] = mapped_column(ForeignKey("devices.id", ondelete="SET NULL"))
    subnet_id: Mapped[int | None] = mapped_column(ForeignKey("subnets.id", ondelete="SET NULL"))
    label: Mapped[str] = mapped_column(String(160), nullable=False)
    x_position: Mapped[float] = mapped_column(Float, default=0, nullable=False)
    y_position: Mapped[float] = mapped_column(Float, default=0, nullable=False)
    metadata_json: Mapped[str | None] = mapped_column(Text)

    device: Mapped[Device | None] = relationship(back_populates="topology_nodes")
    subnet: Mapped[Subnet | None] = relationship()


class TopologyLink(TimestampMixin, Base):
    __tablename__ = "topology_links"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    source_node_id: Mapped[int] = mapped_column(ForeignKey("topology_nodes.id", ondelete="CASCADE"))
    target_node_id: Mapped[int] = mapped_column(ForeignKey("topology_nodes.id", ondelete="CASCADE"))
    label: Mapped[str | None] = mapped_column(String(160))
    source_port: Mapped[str | None] = mapped_column(String(80))
    target_port: Mapped[str | None] = mapped_column(String(80))
    cable_id: Mapped[str | None] = mapped_column(String(120))
    color: Mapped[str | None] = mapped_column(String(32), default="#66727f")
    line_style: Mapped[str] = mapped_column(String(24), default="solid", nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)

    source_node: Mapped[TopologyNode] = relationship(foreign_keys=[source_node_id])
    target_node: Mapped[TopologyNode] = relationship(foreign_keys=[target_node_id])


class Comment(TimestampMixin, Base):
    __tablename__ = "comments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"), index=True)
    author: Mapped[str] = mapped_column(String(120), default="local-admin", nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)

    device: Mapped[Device] = relationship(back_populates="comments")


class NetworkActionLog(Base):
    __tablename__ = "network_action_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    action_type: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    target_device_id: Mapped[int | None] = mapped_column(ForeignKey("devices.id", ondelete="SET NULL"))
    target_interface_id: Mapped[int | None] = mapped_column(ForeignKey("network_interfaces.id", ondelete="SET NULL"))
    requested_by: Mapped[str | None] = mapped_column(String(120), default="local-admin")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(40), default="running", nullable=False)
    summary: Mapped[str | None] = mapped_column(Text)
    raw_output: Mapped[str | None] = mapped_column(Text)
    metadata_json: Mapped[str | None] = mapped_column(Text)


class ObservedUnknownDevice(Base):
    __tablename__ = "observed_unknown_devices"
    __table_args__ = (UniqueConstraint("mac_address", "ip_address", name="uq_unknown_mac_ip"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    mac_address: Mapped[str] = mapped_column(String(17), nullable=False, index=True)
    ip_address: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    subnet_id: Mapped[int | None] = mapped_column(ForeignKey("subnets.id", ondelete="SET NULL"))
    first_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    hostname: Mapped[str | None] = mapped_column(String(160))
    ignored: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
