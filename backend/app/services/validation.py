import ipaddress
import re

from fastapi import HTTPException


MAC_COLON_RE = re.compile(r"^[0-9a-f]{2}(:[0-9a-f]{2}){5}$")
SHARED_ADDRESS_SPACE = ipaddress.ip_network("100.64.0.0/10")


def normalize_mac(mac: str) -> str:
    cleaned = mac.strip().lower()
    if "." in cleaned:
        parts = cleaned.split(".")
        if len(parts) != 3 or any(len(part) != 4 for part in parts):
            raise ValueError("Invalid MAC address")
        cleaned = "".join(parts)
    else:
        cleaned = cleaned.replace("-", "").replace(":", "")

    if len(cleaned) != 12 or not re.fullmatch(r"[0-9a-f]{12}", cleaned):
        raise ValueError("Invalid MAC address")

    normalized = ":".join(cleaned[index : index + 2] for index in range(0, 12, 2))
    if not MAC_COLON_RE.fullmatch(normalized):
        raise ValueError("Invalid MAC address")
    return normalized


def normalize_mac_or_422(mac: str) -> str:
    try:
        return normalize_mac(mac)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


def validate_ip(ip: str) -> str:
    try:
        return str(ipaddress.ip_address(ip))
    except ValueError as exc:
        raise ValueError("Invalid IP address") from exc


def validate_cidr(cidr: str) -> str:
    try:
        return str(ipaddress.ip_network(cidr, strict=False))
    except ValueError as exc:
        raise ValueError("Invalid CIDR range") from exc


def is_private_or_link_local_cidr(cidr: str) -> bool:
    network = ipaddress.ip_network(cidr, strict=False)
    return network.is_private or network.is_link_local or network.subnet_of(SHARED_ADDRESS_SPACE)
