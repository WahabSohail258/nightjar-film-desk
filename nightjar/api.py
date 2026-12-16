import hashlib
import os
import re
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from .booking import connect, execute, list_bookings
from .handoffs import execute_handoff
from .pricing import read_card
from .validation import DeskError, decode_json

STATUS = {"INVALID": 400, "NOT_FOUND": 404, "CONFLICT": 409, "NO_ROUTE": 422}
UNAVAILABLE = (OSError, ValueError, TypeError, KeyError, sqlite3.Error)
READERS = {"clerk", "correspondent", "examiner"}
PERMISSIONS = {
    "desk": {
        "estimate": {"clerk"}, "book": {"clerk"}, "advance": {"clerk"},
        "bookings": {"clerk"}, "show": READERS,
    },
    "handoffs": {
        "send": {"correspondent"}, "inbox": {"examiner"},
        "review": {"examiner"}, "read": READERS,
    },
}


def registry():
    tokens = decode_json(Path(os.environ["DESK_IDENTITIES"]).read_bytes())["tokens"]
    if not isinstance(tokens, list):
        raise ValueError
    identities = {}
    for row in tokens:
        if not isinstance(row, dict) or set(row) != {"sha256", "studio", "principal", "role"}:
            raise ValueError
        if not all(isinstance(value, str) and value for value in row.values()):
            raise ValueError
        digest = row["sha256"]
        if digest in identities or not re.fullmatch("[a-f0-9]{64}", digest):
            raise ValueError
        identities[digest] = row
    return identities


def create_app():
    app = FastAPI(openapi_url=None, redirect_slashes=False)
    try:
        identities = registry()
    except UNAVAILABLE:
        identities = None
        print("Registry unavailable at startup. Repair and restart.", file=sys.stderr)
    examiners = {
        (entry["studio"], entry["principal"])
        for entry in (identities or {}).values() if entry["role"] == "examiner"
    }

    @app.get("/live")
    def live():
        return {"ok": True}

    @app.get("/ready")
    def ready():
        try:
            registry()
            if identities is None:
                raise ValueError
            read_card(os.environ["DESK_CATALOG"])
            with closing(connect()) as db:
                db.execute("SELECT studio,id,order_json,lab,cents,state,message,edition,ticket FROM bookings LIMIT 1").fetchone()
                db.execute("SELECT message FROM handoffs LIMIT 1").fetchone()
        except UNAVAILABLE:
            return JSONResponse({"ok": False}, status_code=503)
        return {"ok": True}

    @app.api_route("/{group}/{action}", methods=["GET", "POST"])
    async def dispatch(group: str, action: str, request: Request):
        roles = PERMISSIONS.get(group, {}).get(action)
        if not roles:
            return JSONResponse({"error": "NOT_FOUND"}, status_code=404)
        headers = request.headers.getlist("authorization")
        scheme, _, token = headers[0].partition(" ") if len(headers) == 1 else ("", "", "")
        identity = None
        if scheme.lower() == "bearer" and token and identities is not None:
            digest = hashlib.sha256(token.encode("latin-1")).hexdigest()
            identity = identities.get(digest)
        if not identity:
            return JSONResponse({"error": "UNAUTHORIZED"}, status_code=401)
        if identity["role"] not in roles:
            return JSONResponse({"error": "FORBIDDEN"}, status_code=403)
        if (request.method == "GET") != (action == "bookings"):
            return JSONResponse({"error": "METHOD_NOT_ALLOWED"}, status_code=405)
        body = bytearray()
        async for chunk in request.stream():
            if len(body) + len(chunk) > 65536:
                return JSONResponse({"error": "TOO_LARGE"}, status_code=413)
            body.extend(chunk)
        try:
            if group == "handoffs":
                return await run_in_threadpool(execute_handoff, action, identity, body, examiners)
            if action == "bookings":
                return await run_in_threadpool(list_bookings, identity["studio"])
            return await run_in_threadpool(execute, action, identity["studio"], body)
        except DeskError as error:
            return JSONResponse({"error": str(error)}, status_code=STATUS[str(error)])
        except UNAVAILABLE:
            print("Desk storage or configuration unavailable", file=sys.stderr)
            return JSONResponse({"error": "UNAVAILABLE"}, status_code=503)

    return app
