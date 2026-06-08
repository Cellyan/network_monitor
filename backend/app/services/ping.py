import re
import shutil
import subprocess
import platform
from dataclasses import dataclass

from app.config import get_settings
from app.services.validation import validate_ip


@dataclass
class PingOutcome:
    status: str
    latency_ms: float | None
    raw_output: str
    error: str | None = None


def parse_ping_latency(output: str) -> float | None:
    match = re.search(r"(?:time|時間)\s*[=<]\s*([0-9.]+)\s*ms", output, re.IGNORECASE)
    return float(match.group(1)) if match else None


def is_windows() -> bool:
    return platform.system().lower() == "windows"


def build_ping_command(ip: str, timeout_seconds: int, retries: int) -> list[str]:
    if is_windows():
        timeout_ms = max(1, int(timeout_seconds * 1000))
        return ["ping", "-n", str(retries), "-w", str(timeout_ms), ip]
    return ["ping", "-c", str(retries), "-W", str(timeout_seconds), ip]


def ping_ip(ip: str, timeout_seconds: int | None = None, retries: int | None = None) -> PingOutcome:
    ip = validate_ip(ip)
    settings = get_settings()
    timeout_seconds = timeout_seconds or settings.ping_timeout_seconds
    retries = retries or settings.ping_retries

    if not shutil.which("ping"):
        return PingOutcome(status="error", latency_ms=None, raw_output="", error="ping command is unavailable")

    try:
        completed = subprocess.run(
            build_ping_command(ip, timeout_seconds, retries),
            capture_output=True,
            text=True,
            timeout=max(5, timeout_seconds * retries + 3),
        )
    except subprocess.TimeoutExpired as exc:
        raw_output = ((exc.stdout or "") if isinstance(exc.stdout, str) else "") + (
            (exc.stderr or "") if isinstance(exc.stderr, str) else ""
        )
        return PingOutcome(status="error", latency_ms=None, raw_output=raw_output, error="ping command timed out")
    except OSError as exc:
        return PingOutcome(status="error", latency_ms=None, raw_output="", error=str(exc))
    raw_output = (completed.stdout or "") + (completed.stderr or "")
    if completed.returncode == 0:
        return PingOutcome(status="online", latency_ms=parse_ping_latency(raw_output), raw_output=raw_output)
    return PingOutcome(status="offline", latency_ms=None, raw_output=raw_output)


def ping_probe(ip: str, timeout_ms: int) -> None:
    timeout_seconds = max(1, round(timeout_ms / 1000))
    ping_ip(ip, timeout_seconds=timeout_seconds, retries=1)
