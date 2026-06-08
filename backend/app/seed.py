import hashlib
import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Device, NetworkInterface, Subnet, TopologyLink, TopologyNode
from app.services.validation import validate_ip


INITIAL_TOPOLOGY_NODES = [
    {
        "key": "internet",
        "node_type": "router",
        "label": "Internet",
        "x_position": -900,
        "y_position": -40,
        "metadata_json": '{"subtitle": "External network"}',
    },
    {
        "key": "edge",
        "node_type": "router",
        "label": "Example edge router",
        "x_position": -620,
        "y_position": -40,
        "metadata_json": '{"ip": "192.0.2.1", "subtitle": "Reserved documentation IP"}',
    },
    {
        "key": "core",
        "node_type": "router",
        "label": "Example core network",
        "x_position": -330,
        "y_position": -40,
        "metadata_json": '{"subtitle": "Demo core"}',
    },
    {
        "key": "services",
        "node_type": "group",
        "label": "Example services",
        "x_position": -40,
        "y_position": -260,
        "metadata_json": '{"ip": "192.0.2.20", "subtitle": "Reserved documentation IP"}',
    },
    {
        "key": "service_a",
        "node_type": "other",
        "label": "Service segment A",
        "x_position": 250,
        "y_position": -360,
        "metadata_json": '{"ip": "192.0.2.21", "subtitle": "Reserved documentation IP"}',
    },
    {
        "key": "service_b",
        "node_type": "other",
        "label": "Service segment B",
        "x_position": 250,
        "y_position": -210,
        "metadata_json": '{"ip": "192.0.2.22", "subtitle": "Reserved documentation IP"}',
    },
    {
        "key": "admin_host",
        "node_type": "device",
        "label": "Example admin host",
        "x_position": 540,
        "y_position": -210,
        "metadata_json": '{"ip": "192.0.2.30", "subtitle": "Reserved documentation IP"}',
    },
    {
        "key": "remote_gateway_a",
        "node_type": "router",
        "label": "Remote path",
        "x_position": -40,
        "y_position": -20,
        "metadata_json": '{"ip": "198.51.100.5", "subtitle": "Reserved documentation IP"}',
    },
    {
        "key": "remote_gateway_b",
        "node_type": "router",
        "label": "Remote gateway",
        "x_position": 250,
        "y_position": -20,
        "metadata_json": '{"ip": "198.51.100.6", "subtitle": "Reserved documentation IP"}',
    },
    {
        "key": "remote_net",
        "node_type": "subnet",
        "label": "Example remote net",
        "x_position": 540,
        "y_position": -20,
        "metadata_json": '{"subtitle": "198.51.100.0/24"}',
    },
    {
        "key": "hidden_hops",
        "node_type": "group",
        "label": "Hidden hops",
        "x_position": -40,
        "y_position": 220,
        "metadata_json": '{"subtitle": "Unspecified routed path"}',
    },
    {
        "key": "dhcp",
        "node_type": "device",
        "label": "Example DHCP",
        "x_position": 250,
        "y_position": 130,
        "metadata_json": '{"ip": "203.0.113.10", "subtitle": "Reserved documentation IP"}',
    },
    {
        "key": "local_net",
        "node_type": "subnet",
        "label": "Example local net",
        "x_position": 250,
        "y_position": 300,
        "metadata_json": '{"subtitle": "203.0.113.0/24"}',
    },
    {
        "key": "lab_area",
        "node_type": "group",
        "label": "Example lab area",
        "x_position": 540,
        "y_position": 300,
        "metadata_json": '{"subtitle": "Replace this sample topology with your own inventory"}',
    },
]

INITIAL_TOPOLOGY_LINKS = [
    ("internet", "edge", "egress"),
    ("edge", "core", "uplink"),
    ("core", "services", "branch 1"),
    ("services", "service_a", None),
    ("services", "service_b", None),
    ("service_b", "admin_host", None),
    ("core", "remote_gateway_a", "branch 2"),
    ("remote_gateway_a", "remote_gateway_b", None),
    ("remote_gateway_b", "remote_net", None),
    ("core", "hidden_hops", "branch 3"),
    ("hidden_hops", "dhcp", None),
    ("hidden_hops", "local_net", None),
    ("local_net", "lab_area", "lab segment"),
]


def seed_initial_topology(db: Session) -> None:
    if db.scalar(select(TopologyNode.id).limit(1)):
        return

    subnets_by_cidr: dict[str, Subnet] = {}
    for name, cidr in [
        ("Example remote net", "198.51.100.0/24"),
        ("Example local net", "203.0.113.0/24"),
    ]:
        subnet = db.scalar(select(Subnet).where(Subnet.cidr == cidr))
        if not subnet:
            subnet = Subnet(
                name=name,
                cidr=cidr,
                description="Seeded initial topology subnet. Scanning is disabled by default.",
                scan_enabled=False,
            )
            db.add(subnet)
            db.flush()
        subnets_by_cidr[cidr] = subnet

    nodes_by_key: dict[str, TopologyNode] = {}
    for node_data in INITIAL_TOPOLOGY_NODES:
        key = node_data["key"]
        payload = {field: value for field, value in node_data.items() if field != "key"}
        if key == "remote_net":
            payload["subnet_id"] = subnets_by_cidr["198.51.100.0/24"].id
        if key == "local_net":
            payload["subnet_id"] = subnets_by_cidr["203.0.113.0/24"].id
        node = TopologyNode(**payload)
        db.add(node)
        db.flush()
        nodes_by_key[key] = node

    for source_key, target_key, label in INITIAL_TOPOLOGY_LINKS:
        db.add(
            TopologyLink(
                source_node_id=nodes_by_key[source_key].id,
                target_node_id=nodes_by_key[target_key].id,
                label=label,
            )
        )

    db.commit()


def _metadata(node: TopologyNode) -> dict[str, str]:
    if not node.metadata_json:
        return {}
    try:
        parsed = json.loads(node.metadata_json)
    except json.JSONDecodeError:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _metadata_ip(metadata: dict[str, str]) -> str | None:
    for key in ("ip", "subtitle"):
        candidate = metadata.get(key)
        if not candidate or "/" in candidate:
            continue
        try:
            return validate_ip(candidate)
        except ValueError:
            continue
    return None


def _display_type(node_type: str) -> str:
    return node_type[:1].upper() + node_type[1:] if node_type else "Device"


def _synthetic_mac(seed: str) -> str:
    digest = hashlib.sha256(seed.encode("utf-8")).hexdigest()
    return "02:" + ":".join(digest[index : index + 2] for index in range(0, 10, 2))


def _unique_synthetic_mac(db: Session, seed: str) -> str:
    suffix = 0
    while True:
        mac = _synthetic_mac(seed if suffix == 0 else f"{seed}:{suffix}")
        existing = db.scalar(select(NetworkInterface.id).where(NetworkInterface.mac_address == mac))
        if not existing:
            return mac
        suffix += 1


def ensure_topology_nodes_have_devices(db: Session) -> None:
    """Make seeded/intermediate topology nodes editable as ordinary inventory devices."""
    changed = False
    nodes = list(db.scalars(select(TopologyNode).order_by(TopologyNode.id)))
    for node in nodes:
        metadata = _metadata(node)
        device = node.device
        if device is None:
            location = "Example lab area" if node.label.lower() == "example lab area" else "Example external area"
            device = Device(
                name=node.label,
                display_name=node.label,
                device_type=_display_type(node.node_type),
                location=location,
                description="Topology node represented as inventory equipment.",
                maintenance_mode=False,
            )
            db.add(device)
            db.flush()
            node.device_id = device.id
            changed = True
        elif device.device_type == node.node_type:
            device.device_type = _display_type(node.node_type)
            changed = True

        ip_address = _metadata_ip(metadata)
        if ip_address and not any(interface.current_ip == ip_address for interface in device.interfaces):
            device.interfaces.append(
                NetworkInterface(
                    label="topology",
                    mac_address=_unique_synthetic_mac(db, f"topology-node:{node.id}:{ip_address}"),
                    current_ip=ip_address,
                    expected_ip=ip_address,
                    notes="Generated inventory interface for a topology node with a known IP.",
                )
            )
            changed = True

    if changed:
        db.commit()
