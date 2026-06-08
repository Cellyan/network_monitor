from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.services.validation import normalize_mac, validate_cidr, validate_ip


Status = Literal["not_checked", "online", "offline", "unknown", "ip_changed", "maintenance", "error"]


class InterfaceBase(BaseModel):
    label: str | None = None
    mac_address: str
    expected_ip: str | None = None
    current_ip: str | None = None
    expected_subnet: str | None = None
    current_subnet: str | None = None
    hostname: str | None = None
    notes: str | None = None

    @field_validator("mac_address")
    @classmethod
    def normalize_mac_address(cls, value: str) -> str:
        return normalize_mac(value)

    @field_validator("expected_ip", "current_ip")
    @classmethod
    def validate_optional_ip(cls, value: str | None) -> str | None:
        return validate_ip(value) if value else value

    @field_validator("expected_subnet", "current_subnet")
    @classmethod
    def validate_optional_cidr(cls, value: str | None) -> str | None:
        return validate_cidr(value) if value else value


class InterfaceCreate(InterfaceBase):
    pass


class InterfacePatch(BaseModel):
    label: str | None = None
    mac_address: str | None = None
    expected_ip: str | None = None
    current_ip: str | None = None
    expected_subnet: str | None = None
    current_subnet: str | None = None
    hostname: str | None = None
    last_status: Status | None = None
    notes: str | None = None

    @field_validator("mac_address")
    @classmethod
    def normalize_mac_address(cls, value: str | None) -> str | None:
        return normalize_mac(value) if value else value

    @field_validator("expected_ip", "current_ip")
    @classmethod
    def validate_optional_ip(cls, value: str | None) -> str | None:
        return validate_ip(value) if value else value

    @field_validator("expected_subnet", "current_subnet")
    @classmethod
    def validate_optional_cidr(cls, value: str | None) -> str | None:
        return validate_cidr(value) if value else value


class InterfaceRead(InterfaceBase):
    id: int
    device_id: int
    last_seen_at: datetime | None = None
    last_checked_at: datetime | None = None
    last_status: str
    last_latency_ms: float | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DevicePortBase(BaseModel):
    port_number: int = Field(ge=1)
    label: str | None = None
    connected_to: str | None = None
    notes: str | None = None


class DevicePortPatch(BaseModel):
    label: str | None = None
    connected_to: str | None = None
    notes: str | None = None


class DevicePortRead(DevicePortBase):
    id: int
    device_id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DevicePortLayoutRequest(BaseModel):
    port_count: int = Field(ge=0, le=512)
    port_columns: int = Field(default=8, ge=1, le=64)


class DeviceBase(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    display_name: str | None = None
    device_type: str | None = None
    vendor: str | None = None
    model: str | None = None
    serial_number: str | None = None
    location: str | None = None
    room: str | None = None
    rack: str | None = None
    owner: str | None = None
    description: str | None = None
    maintenance_mode: bool = False
    port_columns: int = Field(default=8, ge=1, le=64)


class DeviceCreate(DeviceBase):
    interfaces: list[InterfaceCreate] = []


class DevicePatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    display_name: str | None = None
    device_type: str | None = None
    vendor: str | None = None
    model: str | None = None
    serial_number: str | None = None
    location: str | None = None
    room: str | None = None
    rack: str | None = None
    owner: str | None = None
    description: str | None = None
    maintenance_mode: bool | None = None
    port_columns: int | None = Field(default=None, ge=1, le=64)


class DeviceRead(DeviceBase):
    id: int
    photo_path: str | None = None
    interfaces: list[InterfaceRead] = []
    ports: list[DevicePortRead] = []
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SubnetBase(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    cidr: str
    description: str | None = None
    gateway_ip: str | None = None
    vlan: str | None = None
    location: str | None = None
    scan_enabled: bool = False

    @field_validator("cidr")
    @classmethod
    def validate_subnet_cidr(cls, value: str) -> str:
        return validate_cidr(value)

    @field_validator("gateway_ip")
    @classmethod
    def validate_gateway(cls, value: str | None) -> str | None:
        return validate_ip(value) if value else value


class SubnetCreate(SubnetBase):
    pass


class SubnetPatch(BaseModel):
    name: str | None = None
    cidr: str | None = None
    description: str | None = None
    gateway_ip: str | None = None
    vlan: str | None = None
    location: str | None = None
    scan_enabled: bool | None = None

    @field_validator("cidr")
    @classmethod
    def validate_subnet_cidr(cls, value: str | None) -> str | None:
        return validate_cidr(value) if value else value

    @field_validator("gateway_ip")
    @classmethod
    def validate_gateway(cls, value: str | None) -> str | None:
        return validate_ip(value) if value else value


class SubnetRead(SubnetBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TopologyNodeBase(BaseModel):
    node_type: str = "device"
    device_id: int | None = None
    subnet_id: int | None = None
    label: str
    x_position: float = 0
    y_position: float = 0
    metadata_json: str | None = None


class TopologyNodeCreate(TopologyNodeBase):
    pass


class TopologyNodePatch(BaseModel):
    node_type: str | None = None
    device_id: int | None = None
    subnet_id: int | None = None
    label: str | None = None
    x_position: float | None = None
    y_position: float | None = None
    metadata_json: str | None = None


class TopologyNodeRead(TopologyNodeBase):
    id: int
    created_at: datetime
    updated_at: datetime
    device: DeviceRead | None = None
    subnet: SubnetRead | None = None

    model_config = ConfigDict(from_attributes=True)


class TopologyLinkBase(BaseModel):
    source_node_id: int
    target_node_id: int
    label: str | None = None
    source_port: str | None = None
    target_port: str | None = None
    cable_id: str | None = None
    color: str | None = "#66727f"
    line_style: Literal["solid", "dotted"] = "solid"
    notes: str | None = None


class TopologyLinkCreate(TopologyLinkBase):
    pass


class TopologyLinkPatch(BaseModel):
    source_node_id: int | None = None
    target_node_id: int | None = None
    label: str | None = None
    source_port: str | None = None
    target_port: str | None = None
    cable_id: str | None = None
    color: str | None = None
    line_style: Literal["solid", "dotted"] | None = None
    notes: str | None = None


class TopologyLinkRead(TopologyLinkBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TopologyRead(BaseModel):
    nodes: list[TopologyNodeRead]
    links: list[TopologyLinkRead]


class CommentBase(BaseModel):
    author: str = "local-admin"
    body: str = Field(min_length=1)


class CommentCreate(CommentBase):
    pass


class CommentPatch(BaseModel):
    author: str | None = None
    body: str | None = Field(default=None, min_length=1)


class CommentRead(CommentBase):
    id: int
    device_id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class NetworkActionRead(BaseModel):
    id: int
    action_type: str
    target_device_id: int | None = None
    target_interface_id: int | None = None
    requested_by: str | None = None
    started_at: datetime
    finished_at: datetime | None = None
    status: str
    summary: str | None = None
    raw_output: str | None = None
    metadata_json: str | None = None

    model_config = ConfigDict(from_attributes=True)


class PingResult(BaseModel):
    interface_id: int
    ip: str
    status: str
    latency_ms: float | None = None
    checked_at: datetime
    raw_output: str


class RefreshAllRequest(BaseModel):
    include_maintenance: bool = False


class RefreshAllResult(BaseModel):
    checked: int
    online: int
    offline: int
    errors: int
    started_at: datetime
    finished_at: datetime


class RediscoverRequest(BaseModel):
    confirmed: bool = False
    subnet_id: int | None = None
    start_ip: str | None = None
    end_ip: str | None = None

    @field_validator("start_ip", "end_ip")
    @classmethod
    def validate_optional_scan_ip(cls, value: str | None) -> str | None:
        return validate_ip(value) if value else value


class RediscoverResult(BaseModel):
    subnets_scanned: list[str]
    known_macs: int
    matched: int
    ip_changed: int
    not_found: int
    unknown_devices: int
    duration_seconds: float
    probe_errors: int = 0


class ArpTableEntryRead(BaseModel):
    ip_address: str
    mac_address: str
    known: bool
    scanner_interface: str | None = None
    state: str | None = None
    device_id: int | None = None
    device_name: str | None = None
    interface_id: int | None = None
    interface_label: str | None = None


class LastArpTableRead(BaseModel):
    scanned_at: datetime | None = None
    subnets_scanned: list[str] = []
    entries: list[ArpTableEntryRead] = []


class UnknownDeviceRead(BaseModel):
    id: int
    mac_address: str
    ip_address: str
    subnet_id: int | None = None
    first_seen_at: datetime
    last_seen_at: datetime
    hostname: str | None = None
    ignored: bool

    model_config = ConfigDict(from_attributes=True)


class RegisterUnknownRequest(BaseModel):
    name: str
    device_type: str | None = None
    location: str | None = None
    owner: str | None = None
    interface_label: str | None = "discovered"


class ApiMessage(BaseModel):
    message: str
    detail: Any | None = None
