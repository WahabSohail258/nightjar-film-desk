import hashlib
import http.client
import json
import os
import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from urllib.parse import urlsplit

from .pricing import DeskError, estimate, parse, read_card

SCHEMA = """
CREATE TABLE IF NOT EXISTS bookings (
    studio TEXT NOT NULL,
    id TEXT NOT NULL,
    order_json TEXT NOT NULL,
    lab TEXT NOT NULL,
    cents INTEGER NOT NULL,
    state TEXT NOT NULL DEFAULT 'pending' CHECK(state IN ('pending','confirmed','refused')),
    message TEXT,
    PRIMARY KEY (studio, id)
)
"""


def connect():
    db = sqlite3.connect(Path(os.environ["DESK_STATE"]) / "desk.sqlite", timeout=1)
    db.row_factory = sqlite3.Row
    try:
        db.execute(SCHEMA)
    except sqlite3.Error:
        db.close()
        raise
    return db


def lookup(db, key):
    row = db.execute("SELECT * FROM bookings WHERE studio=? AND id=?", key).fetchone()
    if row is None:
        raise DeskError("NOT_FOUND")
    return row


def public(row):
    return {
        **json.loads(row["order_json"]),
        "lab": row["lab"], "cents": row["cents"],
        "state": row["state"], "message": row["message"],
    }


def list_bookings(studio):
    with closing(connect()) as db:
        rows = db.execute("SELECT * FROM bookings WHERE studio=? ORDER BY id", (studio,))
        return {"bookings": [public(row) for row in rows]}


def reserve(db, key, order):
    # Serialize competing first bookings, then commit before any network I/O.
    with db:
        db.execute("BEGIN IMMEDIATE")
        previous = db.execute(
            "SELECT order_json FROM bookings WHERE studio=? AND id=?", key
        ).fetchone()
        if previous:
            if json.loads(previous["order_json"]) != order:
                raise DeskError("CONFLICT")
            return False
        offer = estimate(order, read_card(os.environ["DESK_CATALOG"]))
        db.execute(
            "INSERT INTO bookings(studio,id,order_json,lab,cents) VALUES (?,?,?,?,?)",
            (*key, json.dumps(order), offer["lab"], offer["cents"]),
        )
    return True


def place(row):
    origin = urlsplit(os.environ["DESK_PARTNER"])
    payload = {field: row[field] for field in ("studio", "id", "lab", "cents")}
    conn = http.client.HTTPConnection(origin.hostname, origin.port, timeout=1.5)
    try:
        conn.request("POST", "/v1/orders", json.dumps(payload), {"Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status != 200:
            print(f"Lab HTTP {response.status}, booking pending", file=sys.stderr)
            return None
        reply = json.loads(response.read())
        if isinstance(reply, dict) and reply.get("outcome") in ("confirmed", "refused"):
            if isinstance(reply.get("message"), str):
                return reply["outcome"], reply["message"]
    except (OSError, http.client.HTTPException, ValueError, RecursionError):
        pass
    finally:
        conn.close()
    print("No valid lab reply, booking pending", file=sys.stderr)
    return None


def try_lock(file):
    # The OS releases this lock if a worker dies during a lab request.
    if os.name == "nt":
        import msvcrt
        try:
            msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            return False
    else:
        import fcntl
        try:
            fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return False
    return True


def advance(db, key):
    row = lookup(db, key)
    if row["state"] != "pending":
        return public(row)
    digest = hashlib.sha256(json.dumps(key).encode()).hexdigest()
    lock = Path(os.environ["DESK_STATE"]) / (digest + ".lock")
    with lock.open("a+b") as handle:
        if not try_lock(handle):
            return public(lookup(db, key))
        row = lookup(db, key)
        if row["state"] == "pending":
            result = place(row)
            if result:
                with db:
                    db.execute(
                        "UPDATE bookings SET state=?,message=? WHERE studio=? AND id=? AND state='pending'",
                        (*result, *key),
                    )
        return public(lookup(db, key))


def execute(action, studio, raw):
    order = parse(action, raw)
    if action == "estimate":
        return estimate(order, read_card(os.environ["DESK_CATALOG"]))
    key = studio, order["id"]
    with closing(connect()) as db:
        if action == "show":
            return public(lookup(db, key))
        if action == "book" and not reserve(db, key, order):
            return public(lookup(db, key))
        return advance(db, key)
