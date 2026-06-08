import re
import shutil
import subprocess
from dataclasses import dataclass

from app.services.validation import normalize_mac


@dataclass(frozen=True)
class NeighborEntry:
    ip_address: str
    mac_address: str
    device: str | None = None
    state: str | None = None


def parse_ip_neigh_output(output: str) -> list[NeighborEntry]:
    entries: list[NeighborEntry] = []
    for line in output.splitlines():
        parts = line.split()
        if not parts:
            continue
        if "lladdr" not in parts:
            continue
        lladdr_index = parts.index("lladdr")
        if lladdr_index + 1 >= len(parts):
            continue
        try:
            mac_address = normalize_mac(parts[lladdr_index + 1])
        except ValueError:
            continue

        device = None
        if "dev" in parts:
            dev_index = parts.index("dev")
            if dev_index + 1 < len(parts):
                device = parts[dev_index + 1]

        state = parts[-1] if len(parts) > lladdr_index + 2 else None
        entries.append(NeighborEntry(ip_address=parts[0], mac_address=mac_address, device=device, state=state))
    return entries


def parse_arp_a_output(output: str) -> list[NeighborEntry]:
    entries: list[NeighborEntry] = []
    unix_pattern = re.compile(r"\((?P<ip>[^)]+)\)\s+at\s+(?P<mac>[0-9a-fA-F:.-]+)")
    windows_pattern = re.compile(
        r"^\s*(?P<ip>(?:\d{1,3}\.){3}\d{1,3})\s+(?P<mac>[0-9a-fA-F]{2}(?:-[0-9a-fA-F]{2}){5})\s+(?P<state>\w+)",
        re.MULTILINE,
    )
    for match in unix_pattern.finditer(output):
        try:
            entries.append(NeighborEntry(ip_address=match.group("ip"), mac_address=normalize_mac(match.group("mac"))))
        except ValueError:
            continue
    for match in windows_pattern.finditer(output):
        try:
            entries.append(
                NeighborEntry(
                    ip_address=match.group("ip"),
                    mac_address=normalize_mac(match.group("mac")),
                    state=match.group("state"),
                )
            )
        except ValueError:
            continue
    return entries


def read_neighbor_table() -> list[NeighborEntry]:
    try:
        if shutil.which("ip"):
            completed = subprocess.run(["ip", "neigh", "show"], capture_output=True, text=True, timeout=3)
            return parse_ip_neigh_output(completed.stdout)

        if shutil.which("arp"):
            completed = subprocess.run(["arp", "-a"], capture_output=True, text=True, timeout=3)
            return parse_arp_a_output(completed.stdout)
    except (OSError, subprocess.TimeoutExpired):
        return []

    return []
