# Firewall LAN Setup — SoloCorp App (port 8766)

> B3-Network: allow LAN access to SoloCorp App when `SOLOCORP_APP_BIND=lan`.
> Default bind remains loopback (127.0.0.1); LAN exposure requires explicit opt-in.

## Enable LAN bind

```bash
export SOLOCORP_APP_BIND=lan
export SOLOCORP_APP_PORT=8766   # optional
python -m solocorp_app
```

The app binds `0.0.0.0:8766`. Find your LAN IP:

```bash
python -c "from solocorp_app.network import get_lan_ip; print(get_lan_ip())"
```

## ufw (Ubuntu/Debian)

```bash
sudo ufw allow 8766/tcp comment "SoloCorp App LAN"
sudo ufw status
```

Restrict to a subnet (recommended):

```bash
sudo ufw allow from 192.168.0.0/16 to any port 8766 proto tcp
```

## iptables

```bash
sudo iptables -A INPUT -p tcp --dport 8766 -s 192.168.0.0/16 -j ACCEPT
sudo iptables -A INPUT -p tcp --dport 8766 -j DROP
```

Persist rules (example):

```bash
sudo netfilter-persistent save
```

## firewalld (RHEL/Fedora)

```bash
sudo firewall-cmd --permanent --add-port=8766/tcp
sudo firewall-cmd --reload
```

## Windows (PowerShell, admin)

```powershell
New-NetFirewallRule -DisplayName "SoloCorp App" -Direction Inbound -Protocol TCP -LocalPort 8766 -Action Allow
```

## macOS

System Settings → Network → Firewall → allow incoming connections for Python/uvicorn, or:

```bash
sudo /usr/libexec/ApplicationFirewall/socketfilterfw --add /usr/bin/python3
```

## Security notes

- LAN exposure requires auth token (B1) and pairing (B2); never expose without auth.
- Prefer binding to a specific LAN IP instead of 0.0.0.0 when possible.
- Revoke devices you no longer use via `/api/pairing/revoke`.
- Keep `SOLOCORP_APP_BIND=loopback` (default) unless you need remote access.
