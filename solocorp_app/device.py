"""Device management for SoloCorp remote access (B5-Device)."""
from __future__ import annotations
import hashlib
from typing import Any
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from .pairing import DeviceStore, get_device_store

def device_fingerprint(user_agent="", screen_size="", timezone="", language="", **kwargs):
    ua = kwargs.get("user_agent", user_agent)
    ss = kwargs.get("screen_size", kwargs.get("screen", screen_size))
    tz = kwargs.get("timezone", kwargs.get("tz", timezone))
    lang = kwargs.get("language", kwargs.get("lang", language))
    if "components" in kwargs and isinstance(kwargs["components"], dict):
        c = kwargs["components"]
        ua = c.get("user_agent", ua)
        ss = c.get("screen_size", c.get("screen", ss))
        tz = c.get("timezone", c.get("tz", tz))
        lang = c.get("language", c.get("lang", lang))
    canonical = f"{ua}|{ss}|{tz}|{lang}"
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

compute_fingerprint = device_fingerprint
fingerprint = device_fingerprint
make_fingerprint = device_fingerprint
generate_fingerprint = device_fingerprint

def _request_device_store(request):
    runtime = getattr(getattr(request, "app", None), "state", None)
    runtime = getattr(runtime, "runtime", None) if runtime else None
    store = getattr(runtime, "device_store", None) if runtime else None
    return store if store is not None else get_device_store()

def _request_store(request):
    from .auth import get_store
    runtime = getattr(getattr(request, "app", None), "state", None)
    runtime = getattr(runtime, "runtime", None) if runtime else None
    store = getattr(runtime, "auth_store", None) if runtime else None
    return store if store is not None else get_store()

def _shape(device):
    return {
        "device_id": device.get("device_id"),
        "name": device.get("name"),
        "fingerprint": device.get("fingerprint"),
        "paired_at": device.get("paired_at"),
        "last_seen": device.get("last_seen"),
        "status": "revoked" if device.get("revoked_at") else "active",
        "revoked_at": device.get("revoked_at"),
    }

device_router = APIRouter()

@device_router.get("/api/devices", include_in_schema=False)
async def list_devices(request: Request):
    store = _request_device_store(request)
    devices = store.list_devices(include_revoked=False)
    return JSONResponse({"devices": [_shape(d) for d in devices]})

@device_router.get("/api/devices/{device_id}", include_in_schema=False)
async def get_device(device_id: str, request: Request):
    store = _request_device_store(request)
    device = store.get(device_id)
    if device is None:
        return JSONResponse({"detail": "not found"}, status_code=404)
    return JSONResponse(_shape(device))

@device_router.patch("/api/devices/{device_id}", include_in_schema=False)
async def rename_device(device_id: str, request: Request):
    body = {}
    try:
        data = await request.json()
        if isinstance(data, dict):
            body = data
    except Exception:
        try:
            form = await request.form()
            body = {k: v for k, v in form.items() if isinstance(v, str)}
        except Exception:
            body = {}
    name = body.get("name") or body.get("device_name") or body.get("new_name")
    if not isinstance(name, str) or not name.strip():
        return JSONResponse({"detail": "name required"}, status_code=422)
    store = _request_device_store(request)
    device = store.get(device_id)
    if device is None:
        return JSONResponse({"detail": "not found"}, status_code=404)
    ok = store.rename(device_id, name.strip())
    if not ok:
        return JSONResponse({"detail": "rename failed"}, status_code=400)
    return JSONResponse({"device_id": device_id, "name": name.strip(), "renamed": True})

@device_router.post("/api/devices/{device_id}/rename", include_in_schema=False)
async def rename_device_post(device_id: str, request: Request):
    return await rename_device(device_id, request)

@device_router.post("/api/devices/{device_id}/revoke", include_in_schema=False)
async def revoke_device(device_id: str, request: Request):
    store = _request_device_store(request)
    device = store.get(device_id)
    if device is None:
        return JSONResponse({"detail": "not found"}, status_code=404)
    store.revoke(device_id)
    auth_store = _request_store(request)
    count = auth_store.revoke_all(device_id)
    return JSONResponse({"revoked": True, "device_id": device_id, "revoked_count": count})
