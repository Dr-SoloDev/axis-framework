"""B3-Network bind/port/firewall (SOLOCORP-REMOTE-ACCESS-D1 §5/§8)."""

from __future__ import annotations

from pathlib import Path

import pytest

from solocorp_app.__main__ import resolve_binding, EXIT_BAD_CONFIG, main
from solocorp_app.network import get_lan_ip, network_info


def test_loopback_default():
    assert resolve_binding(env={}, argv=[]) == ("127.0.0.1", 8766)


def test_lan_bind_returns_0_0_0_0():
    assert resolve_binding(env={"SOLOCORP_APP_BIND": "lan"}, argv=[]) == ("0.0.0.0", 8766)
    assert resolve_binding(env={}, argv=["--bind", "lan"]) == ("0.0.0.0", 8766)


def test_invalid_bind_raises():
    with pytest.raises(ValueError, match="invalid bind mode"):
        resolve_binding(env={"SOLOCORP_APP_BIND": "bogus"}, argv=[])
    with pytest.raises(ValueError, match="invalid bind mode"):
        resolve_binding(env={}, argv=["--bind", "nope"])


def test_port_config():
    assert resolve_binding(env={"SOLOCORP_APP_BIND": "lan", "SOLOCORP_APP_PORT": "9000"}, argv=[]) == ("0.0.0.0", 9000)
    assert resolve_binding(env={}, argv=["--bind", "lan", "--port", "9100"]) == ("0.0.0.0", 9100)


def test_firewall_guide_exists():
    guide = Path("docs/runbooks/FIREWALL-LAN-SETUP.md")
    assert guide.is_file()
    text = guide.read_text(encoding="utf-8")
    assert "8766" in text
    assert "ufw" in text.lower()


def test_network_info_shape():
    info = network_info()
    assert "bind_mode" in info
    assert "lan_ip" in info
    assert "port" in info


def test_main_invalid_bind_exit_code(capsys):
    code = main(["--bind", "bogus"])
    assert code == EXIT_BAD_CONFIG
    assert "invalid bind mode" in capsys.readouterr().err
