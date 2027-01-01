"""Network helpers for SoloCorp remote access (B3-Network)."""

from __future__ import annotations

import os
import socket
from typing import Any


def get_lan_ip() -> str:
    """Best-effort LAN IP of this host (falls back to 127.0.0.1)."""

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("8.8.8.8", 80))
            ip = sock.getsockname()[0]
            if ip and not ip.startswith("127."):
                return ip
    except OSError:
        pass
    try:
        return socket.gethostbyname(socket.gethostname())
    except OSError:
        return "127.0.0.1"


def bind_mode() -> str:
    value = os.environ.get("SOLOCORP_APP_BIND", "loopback").strip().lower()
    return value if value in {"loopback", "lan"} else value


def network_info() -> dict[str, Any]:
    mode = bind_mode()
    host = os.environ.get("SOLOCORP_APP_HOST", "")
    port_raw = os.environ.get("SOLOCORP_APP_PORT", "8766")
    try:
        port = int(port_raw)
    except ValueError:
        port = 8766
    return {
        "bind_mode": mode,
        "host": host or ("0.0.0.0" if mode == "lan" else "127.0.0.1"),
        "port": port,
        "lan_ip": get_lan_ip(),
        "loopback": mode != "lan",
    }
