from app.services.neighbor_table import parse_arp_a_output, parse_ip_neigh_output


def test_parse_ip_neigh_output_uses_only_entries_with_mac() -> None:
    output = """
192.168.10.42 dev eth0 lladdr aa:bb:cc:dd:ee:ff REACHABLE
192.168.10.43 dev eth0 lladdr 11:22:33:44:55:66 STALE
192.168.10.44 dev eth0 FAILED
"""
    entries = parse_ip_neigh_output(output)

    assert len(entries) == 2
    assert entries[0].ip_address == "192.168.10.42"
    assert entries[0].mac_address == "aa:bb:cc:dd:ee:ff"
    assert entries[0].device == "eth0"
    assert entries[0].state == "REACHABLE"


def test_parse_arp_a_output() -> None:
    entries = parse_arp_a_output("? (192.168.10.50) at AA-BB-CC-DD-EE-FF [ether] on eth0")

    assert len(entries) == 1
    assert entries[0].ip_address == "192.168.10.50"
    assert entries[0].mac_address == "aa:bb:cc:dd:ee:ff"


def test_parse_windows_arp_a_output() -> None:
    output = """
Interface: 192.168.10.20 --- 0x6
  Internet Address      Physical Address      Type
  192.168.10.1          aa-bb-cc-dd-ee-ff     dynamic
  192.168.10.255        ff-ff-ff-ff-ff-ff     static
"""

    entries = parse_arp_a_output(output)

    assert len(entries) == 2
    assert entries[0].ip_address == "192.168.10.1"
    assert entries[0].mac_address == "aa:bb:cc:dd:ee:ff"
    assert entries[0].state == "dynamic"
