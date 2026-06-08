import pytest

from app.services.validation import is_private_or_link_local_cidr, normalize_mac, validate_cidr


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("AA:BB:CC:DD:EE:FF", "aa:bb:cc:dd:ee:ff"),
        ("AA-BB-CC-DD-EE-FF", "aa:bb:cc:dd:ee:ff"),
        ("aabb.ccdd.eeff", "aa:bb:cc:dd:ee:ff"),
    ],
)
def test_normalize_mac(raw: str, expected: str) -> None:
    assert normalize_mac(raw) == expected


@pytest.mark.parametrize("raw", ["not-a-mac", "aa:bb:cc", "gg:bb:cc:dd:ee:ff", "aabb.ccdd"])
def test_invalid_mac_rejected(raw: str) -> None:
    with pytest.raises(ValueError):
        normalize_mac(raw)


def test_validate_cidr_normalizes() -> None:
    assert validate_cidr("192.168.10.99/24") == "192.168.10.0/24"


def test_private_subnet_detection() -> None:
    assert is_private_or_link_local_cidr("10.10.0.0/16")
    assert is_private_or_link_local_cidr("172.16.0.0/12")
    assert is_private_or_link_local_cidr("192.168.1.0/24")
    assert is_private_or_link_local_cidr("169.254.2.0/24")
    assert is_private_or_link_local_cidr("100.64.1.0/24")
    assert is_private_or_link_local_cidr("100.64.0.0/10")
    assert not is_private_or_link_local_cidr("8.8.8.0/24")
    assert not is_private_or_link_local_cidr("100.128.0.0/24")
