import platform
import shutil
import subprocess
from dataclasses import dataclass

from app.services.validation import validate_ip


@dataclass
class TracerouteOutcome:
    status: str
    raw_output: str
    error: str | None = None


def is_windows() -> bool:
    return platform.system().lower() == "windows"


def traceroute_command_name() -> str:
    return "tracert" if is_windows() else "traceroute"


def build_traceroute_command(ip: str) -> list[str]:
    if is_windows():
        return ["tracert", "-d", "-h", "12", "-w", "1000", ip]
    return ["traceroute", "-m", "12", "-w", "1", ip]


def traceroute_ip(ip: str) -> TracerouteOutcome:
    ip = validate_ip(ip)
    command_name = traceroute_command_name()
    if not shutil.which(command_name):
        return TracerouteOutcome(status="error", raw_output="", error=f"{command_name} command is unavailable")

    completed = subprocess.run(
        build_traceroute_command(ip),
        capture_output=True,
        text=True,
        timeout=45,
    )
    raw_output = (completed.stdout or "") + (completed.stderr or "")
    status = "success" if completed.returncode == 0 else "failed"
    return TracerouteOutcome(status=status, raw_output=raw_output)
