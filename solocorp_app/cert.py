"""Self-signed certificate infrastructure for SoloCorp HTTPS (B4-HTTPS)."""

from __future__ import annotations

import hashlib
import ipaddress
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional, Tuple

from axis_mcp import paths

CERT_DIR_ENV = "SOLOCORP_CERT_DIR"
CERT_VALIDITY_DAYS = 365
RENEW_BEFORE_DAYS = 30
CERT_FILENAME = "solocorp.crt"
KEY_FILENAME = "solocorp.key"


def cert_dir() -> Path:
    override = os.environ.get(CERT_DIR_ENV, "").strip()
    if override:
        return Path(override)
    return paths.bus_dir() / "certs"


def cert_path() -> Path:
    return cert_dir() / CERT_FILENAME


def key_path() -> Path:
    return cert_dir() / KEY_FILENAME


def _lan_ip() -> str:
    try:
        from .network import get_lan_ip

        return get_lan_ip()
    except Exception:  # noqa: BLE001
        return "127.0.0.1"


class CertManager:
    """Manage a self-signed certificate on disk."""

    def __init__(self, base_dir=None):
        if base_dir is not None:
            self._base_dir = Path(base_dir)
        else:
            self._base_dir = None

    def cert_dir(self) -> Path:
        if self._base_dir is not None:
            return self._base_dir
        return cert_dir()

    def cert_path(self) -> Path:
        return self.cert_dir() / CERT_FILENAME

    def key_path(self) -> Path:
        return self.cert_dir() / KEY_FILENAME

    def generate(self, extra_ips=None):
        from cryptography import x509
        from cryptography.x509.oid import NameOID
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import rsa

        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

        subject = issuer = x509.Name(
            [
                x509.NameAttribute(NameOID.COMMON_NAME, "solocorp.local"),
                x509.NameAttribute(NameOID.ORGANIZATION_NAME, "SoloCorp"),
                x509.NameAttribute(NameOID.ORGANIZATIONAL_UNIT_NAME, "Local"),
            ]
        )

        now = datetime.now(timezone.utc)
        san_entries = [x509.DNSName("solocorp.local")]
        ip_set = {"127.0.0.1"}
        ip_set.add(_lan_ip())
        if extra_ips:
            for ip in extra_ips:
                ip_set.add(ip)

        for ip in ip_set:
            try:
                san_entries.append(x509.IPAddress(ipaddress.ip_address(ip)))
            except ValueError:
                continue

        seen = set()
        deduped = []
        for entry in san_entries:
            key_repr = repr(entry)
            if key_repr in seen:
                continue
            seen.add(key_repr)
            deduped.append(entry)

        builder = (
            x509.CertificateBuilder()
            .subject_name(subject)
            .issuer_name(issuer)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - timedelta(minutes=5))
            .not_valid_after(now + timedelta(days=CERT_VALIDITY_DAYS))
            .add_extension(x509.SubjectAlternativeName(deduped), critical=False)
            .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        )

        cert = builder.sign(key, hashes.SHA256())

        cdir = self.cert_dir()
        cdir.mkdir(parents=True, exist_ok=True)

        key_bytes = key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.TraditionalOpenSSL,
            encryption_algorithm=serialization.NoEncryption(),
        )
        cert_bytes = cert.public_bytes(serialization.Encoding.PEM)

        kp = self.key_path()
        cp = self.cert_path()
        kp.write_bytes(key_bytes)
        try:
            os.chmod(kp, 0o600)
        except OSError:
            pass
        cp.write_bytes(cert_bytes)
        try:
            os.chmod(cp, 0o644)
        except OSError:
            pass
        return cp, kp

    def load_cert(self):
        from cryptography import x509

        data = self.cert_path().read_bytes()
        return x509.load_pem_x509_certificate(data)

    def load_key(self):
        from cryptography.hazmat.primitives import serialization

        data = self.key_path().read_bytes()
        return serialization.load_pem_private_key(data, password=None)

    def has_cert(self) -> bool:
        return self.cert_path().is_file() and self.key_path().is_file()

    def not_valid_after(self):
        if not self.has_cert():
            return None
        try:
            cert = self.load_cert()
            nva = cert.not_valid_after_utc if hasattr(cert, "not_valid_after_utc") else cert.not_valid_after
            if nva.tzinfo is None:
                nva = nva.replace(tzinfo=timezone.utc)
            return nva
        except Exception:  # noqa: BLE001
            return None

    def is_expired(self) -> bool:
        nva = self.not_valid_after()
        if nva is None:
            return True
        return datetime.now(timezone.utc) > nva

    def needs_renewal(self) -> bool:
        if not self.has_cert():
            return True
        nva = self.not_valid_after()
        if nva is None:
            return True
        if self.is_expired():
            return True
        return datetime.now(timezone.utc) + timedelta(days=RENEW_BEFORE_DAYS) >= nva

    def ensure_cert(self, force=False):
        if force or not self.has_cert() or self.needs_renewal():
            return self.generate()
        return self.cert_path(), self.key_path()

    def ca_pem(self) -> bytes:
        self.ensure_cert()
        return self.cert_path().read_bytes()

    def _der_bytes(self) -> bytes:
        from cryptography import x509
        from cryptography.hazmat.primitives import serialization

        self.ensure_cert()
        cert = self.load_cert()
        return cert.public_bytes(serialization.Encoding.DER)

    def fingerprint(self) -> str:
        digest = hashlib.sha256(self._der_bytes()).hexdigest().upper()
        return ":".join(digest[i : i + 2] for i in range(0, len(digest), 2))

    def fingerprint_hex(self) -> str:
        return hashlib.sha256(self._der_bytes()).hexdigest()

    def info(self) -> dict:
        nva = self.not_valid_after()
        return {
            "cert_path": str(self.cert_path()),
            "key_path": str(self.key_path()),
            "exists": self.has_cert(),
            "expired": self.is_expired(),
            "needs_renewal": self.needs_renewal(),
            "not_valid_after": nva.isoformat() if nva else None,
            "fingerprint": self.fingerprint() if self.has_cert() else None,
        }


_default_manager = None


def get_cert_manager():
    global _default_manager
    if _default_manager is None:
        _default_manager = CertManager()
    return _default_manager


def reset_default_cert_manager():
    global _default_manager
    _default_manager = None


def generate_cert(*args, **kwargs):
    return get_cert_manager().generate(*args, **kwargs)


def generate_certificate(*args, **kwargs):
    return generate_cert(*args, **kwargs)


def create_cert(*args, **kwargs):
    return generate_cert(*args, **kwargs)


def create_certificate(*args, **kwargs):
    return generate_cert(*args, **kwargs)


def ensure_cert(force=False):
    return get_cert_manager().ensure_cert(force=force)


def ensure_certificate(force=False):
    return ensure_cert(force=force)


def load_cert():
    return get_cert_manager().load_cert()


def get_cert():
    return load_cert()


def read_cert():
    return load_cert()


def is_expired() -> bool:
    return get_cert_manager().is_expired()


def cert_expired() -> bool:
    return is_expired()


def check_expiry() -> bool:
    return is_expired()


def needs_renewal() -> bool:
    return get_cert_manager().needs_renewal()


def should_renew() -> bool:
    return needs_renewal()


def cert_fingerprint() -> str:
    return get_cert_manager().fingerprint()


def fingerprint() -> str:
    return cert_fingerprint()


def get_fingerprint() -> str:
    return cert_fingerprint()


# FastAPI router
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response

cert_router = APIRouter()


def _request_cert_manager(request: Request) -> CertManager:
    runtime = getattr(getattr(request, "app", None), "state", None)
    runtime = getattr(runtime, "runtime", None) if runtime else None
    mgr = getattr(runtime, "cert_manager", None) if runtime else None
    return mgr if mgr is not None else get_cert_manager()


@cert_router.get("/api/cert/ca", include_in_schema=False)
async def ca_download(request: Request):
    mgr = _request_cert_manager(request)
    pem = mgr.ca_pem()
    return Response(
        content=pem,
        media_type="application/x-pem-file",
        headers={
            "Content-Disposition": 'attachment; filename="solocorp.crt"',
            "Cache-Control": "no-store",
        },
    )


@cert_router.get("/api/cert/fingerprint", include_in_schema=False)
async def fingerprint_endpoint(request: Request):
    mgr = _request_cert_manager(request)
    info = mgr.info()
    return JSONResponse(
        {
            "fingerprint": mgr.fingerprint(),
            "fingerprint_hex": mgr.fingerprint_hex(),
            "not_valid_after": info["not_valid_after"],
            "expired": info["expired"],
            "needs_renewal": info["needs_renewal"],
        }
    )


@cert_router.get("/trust", include_in_schema=False)
async def trust_page(request: Request):
    mgr = _request_cert_manager(request)
    fp = mgr.fingerprint()
    html = (
        "<!doctype html><html><head><title>SoloCorp Trust</title></head>"
        "<body><h1>SoloCorp Trust Setup</h1>"
        f"<p>Certificate fingerprint (SHA-256): <code>{fp}</code></p>"
        "<p>Download CA: <a href='/api/cert/ca'>solocorp.crt</a></p>"
        "<h2>Android</h2><p>Settings - Security - Install from storage.</p>"
        "<h2>iOS</h2><p>Open the downloaded profile in Settings - General - VPN and Device Management.</p>"
        "</body></html>"
    )
    return HTMLResponse(html)
