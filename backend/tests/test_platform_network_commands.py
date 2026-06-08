import subprocess

from app.services import ping, traceroute


def test_windows_ping_command_uses_windows_flags(monkeypatch):
    monkeypatch.setattr(ping.platform, "system", lambda: "Windows")

    command = ping.build_ping_command("192.168.1.10", timeout_seconds=2, retries=3)

    assert command == ["ping", "-n", "3", "-w", "2000", "192.168.1.10"]


def test_non_windows_ping_command_uses_unix_flags(monkeypatch):
    monkeypatch.setattr(ping.platform, "system", lambda: "Linux")

    command = ping.build_ping_command("192.168.1.10", timeout_seconds=2, retries=3)

    assert command == ["ping", "-c", "3", "-W", "2", "192.168.1.10"]


def test_ping_latency_parses_windows_output():
    output = "Reply from 192.168.1.10: bytes=32 time<1ms TTL=64"

    assert ping.parse_ping_latency(output) == 1.0


def test_ping_latency_parses_japanese_windows_output():
    output = "192.168.1.10 からの応答: バイト数 =32 時間<1ms TTL=64"

    assert ping.parse_ping_latency(output) == 1.0


def test_ping_ip_returns_error_on_timeout(monkeypatch):
    monkeypatch.setattr(ping.shutil, "which", lambda command: "ping")

    def fake_run(*args, **kwargs):
        raise subprocess.TimeoutExpired(cmd=args[0], timeout=1, output="partial")

    monkeypatch.setattr(ping.subprocess, "run", fake_run)

    outcome = ping.ping_ip("192.168.1.10", timeout_seconds=1, retries=1)

    assert outcome.status == "error"
    assert outcome.error == "ping command timed out"


def test_windows_traceroute_uses_tracert(monkeypatch):
    monkeypatch.setattr(traceroute.platform, "system", lambda: "Windows")

    command = traceroute.build_traceroute_command("192.168.1.10")

    assert command == ["tracert", "-d", "-h", "12", "-w", "1000", "192.168.1.10"]
    assert traceroute.traceroute_command_name() == "tracert"


def test_non_windows_traceroute_uses_traceroute(monkeypatch):
    monkeypatch.setattr(traceroute.platform, "system", lambda: "Linux")

    command = traceroute.build_traceroute_command("192.168.1.10")

    assert command == ["traceroute", "-m", "12", "-w", "1", "192.168.1.10"]
    assert traceroute.traceroute_command_name() == "traceroute"
