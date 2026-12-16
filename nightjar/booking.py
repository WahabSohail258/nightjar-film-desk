import hashlib
import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path

from .lab_client import request_outcome
from .pricing import estimate, read_card
from .validation import DeskError, parse

BOOKINGS = """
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


HANDOFFS = """
CREATE TABLE IF NOT EXISTS handoffs (
    studio TEXT NOT NULL,
    message TEXT NOT NULL,
    id TEXT NOT NULL,
    sender TEXT NOT NULL,
    recipient TEXT NOT NULL,
    summary TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'open' CHECK(state IN ('open','accepted','returned')),
    comment TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (studio, message),
    FOREIGN KEY (studio, id) REFERENCES bookings(studio, id)
)
"""


def migrate(db):
    if db.execute("PRAGMA user_version").fetchone()[0] >= 1:
        return
    with db:
        db.execute("BEGIN IMMEDIATE")
        # Another command may have upgraded the same database while we waited.
        if db.execute("PRAGMA user_version").fetchone()[0] == 0:
            db.execute(BOOKINGS)
            db.execute("ALTER TABLE bookings ADD COLUMN edition INTEGER NOT NULL DEFAULT 1")
            db.execute("ALTER TABLE bookings ADD COLUMN ticket TEXT")
            db.execute(HANDOFFS)
            db.execute("PRAGMA user_version = 1")


def connect():
    db = sqlite3.connect(Path(os.environ["DESK_STATE"]) / "desk.sqlite", timeout=1)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA foreign_keys = ON")
        migrate(db)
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
        edition = os.environ.get("DESK_EDITION", "1")
        if edition not in ("1", "2"):
            raise ValueError("Invalid edition")
        db.execute(
            "INSERT INTO bookings(studio,id,order_json,lab,cents,edition) VALUES (?,?,?,?,?,?)",
            (*key, json.dumps(order), offer["lab"], offer["cents"], int(edition)),
        )
    return True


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


def advance(db, key, *, initial=False):
    row = lookup(db, key)
    if row["state"] != "pending":
        return public(row)
    digest = hashlib.sha256(json.dumps(key).encode()).hexdigest()
    lock = Path(os.environ["DESK_STATE"]) / (digest + ".lock")
    with lock.open("a+b") as handle:
        if not try_lock(handle):
            return public(lookup(db, key))
        row = lookup(db, key)
        if row["state"] == "pending" and not (initial and row["ticket"]):
            result = request_outcome(row)
            if result:
                with db:
                    db.execute(
                        "UPDATE bookings SET state=?,message=?,ticket=? WHERE studio=? AND id=? AND state='pending'",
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
        return advance(db, key, initial=action == "book")
