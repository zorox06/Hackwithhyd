"""Stateless deployment helpers. The browser holds only an opaque workspace ID."""

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from collections import OrderedDict
from contextvars import ContextVar

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse

workspace = ContextVar("workspace", default=None)
COOKIE = "__Host-governmind"
_limits = OrderedDict()


def signature(value):
    key = os.environ["SESSION_SIGNING_KEY"].encode()
    return hmac.new(key, value.encode(), hashlib.sha256).hexdigest()


def pack(ticket, size, proposal):
    # Keep only the fields required when a steward later commits a review.
    snapshot = {
        key: proposal[key]
        for key in (
            "recommendation",
            "rationale",
            "options",
            "conflicts_with_precedent",
        )
    }
    snapshot["memory_citations"] = [
        {"id": m["id"], "outcome": m["outcome"]} for m in proposal["memory_citations"]
    ]
    raw = json.dumps([ticket, size, snapshot, time.time()]).encode()
    payload = base64.urlsafe_b64encode(raw).decode()
    return payload + "." + signature(f"review:{workspace.get()}:{payload}")


def unpack(ticket, token):
    payload, _, mac = token.partition(".")
    expected = signature(f"review:{workspace.get()}:{payload}")
    if not secrets.compare_digest(mac.encode(), expected.encode()):
        return None
    saved, size, proposal, issued = json.loads(base64.urlsafe_b64decode(payload))
    if saved != ticket or time.time() - issued > 3600:
        return None
    return token, size, proposal


def limited(request):
    # Bound provider traffic per warm function. Vendor quotas still apply.
    address = request.headers.get("x-vercel-forwarded-for") or request.client.host
    key = (address, int(time.time() // 60))
    _limits[key] = _limits.get(key, 0) + 1
    if len(_limits) > 2048:
        _limits.popitem(last=False)
    return _limits[key] > 36


def install(app):
    @app.middleware("http")
    async def isolate(request: Request, call_next):
        if not os.getenv("SESSION_SIGNING_KEY"):
            return JSONResponse({"detail": "Deployment needs configuration."}, 503)
        if request.url.path.startswith("/band/wake/"):
            return await call_next(request)
        if (
            request.method == "POST"
            and request.headers.get("sec-fetch-site") == "cross-site"
        ):
            return JSONResponse({"detail": "Open the review queue first."}, 403)
        if request.url.path.startswith(("/items/", "/audit/", "/memory/")) and limited(
            request
        ):
            return JSONResponse(
                {"detail": "Please wait a minute before trying again."}, 429
            )
        sid, _, mac = request.cookies.get(COOKIE, "").partition(".")
        fresh = len(sid) != 32 or not secrets.compare_digest(
            mac.encode(), signature("session:" + sid).encode()
        )
        if fresh:
            sid = secrets.token_hex(16)
        handle = workspace.set(signature("bank:" + sid)[:32])
        try:
            response = await call_next(request)
            if fresh:
                response.set_cookie(
                    COOKIE,
                    sid + "." + signature("session:" + sid),
                    max_age=86400 * 7,
                    httponly=True,
                    secure=True,
                    samesite="lax",
                )
            response.headers["Cache-Control"] = "private, no-store"
            return response
        finally:
            workspace.reset(handle)

    @app.get("/health")
    def health():
        return {
            "configured": {
                name: bool(os.getenv(name + "_API_KEY"))
                for name in ("GROQ", "HINDSIGHT", "BAND")
            }
        }

    @app.post("/band/wake/{key}")
    async def wake(key: str):
        # The URL capability can only trigger authenticated retrieval from Band.
        # Never trust room IDs or messages from the incoming HTTP request.
        secret = os.getenv("BAND_WAKE_SECRET")
        if not secret or not secrets.compare_digest(
            key.encode(), hashlib.sha256(secret.encode()).hexdigest().encode()
        ):
            raise HTTPException(404)
        from .band_agent import wake_once

        handle = workspace.set("band")
        try:
            return await wake_once()
        finally:
            workspace.reset(handle)
