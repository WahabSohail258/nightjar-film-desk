"""Durable, studio-scoped review receipts. No lab operations run here."""
from contextlib import closing

from .booking import connect, lookup
from .validation import DeskError, parse_object, valid_id

FIELDS = {
    "send": {"message", "id", "to", "summary"},
    "inbox": set(),
    "review": {"message", "decision", "comment"},
    "read": {"message"},
}
DECISIONS = {"accept": "accepted", "return": "returned"}
RECEIPT = 'message, id, sender, recipient AS "to", summary, state, comment'


def validate(action, raw):
    data = parse_object(raw)
    if set(data) != FIELDS[action]:
        raise DeskError("INVALID")
    for name, value in data.items():
        if not isinstance(value, str) or not value:
            raise DeskError("INVALID")
        if name in ("message", "id") and not valid_id(value):
            raise DeskError("INVALID")
        if name in ("summary", "comment") and len(value) > 1000:
            raise DeskError("INVALID")
    if action == "review" and data["decision"] not in DECISIONS:
        raise DeskError("INVALID")
    return data


def find(db, key):
    return db.execute(
        f"SELECT {RECEIPT} FROM handoffs WHERE studio=? AND message=?", key
    ).fetchone()


def send(db, key, sender, data, existing, examiners):
    if existing:
        if existing["sender"] != sender or any(existing[k] != v for k, v in data.items()):
            raise DeskError("CONFLICT")
        return dict(existing)
    studio, message = key
    if (studio, data["to"]) not in examiners:
        raise DeskError("NOT_FOUND")
    lookup(db, (studio, data["id"]))
    db.execute(
        "INSERT INTO handoffs(studio,message,id,sender,recipient,summary) VALUES (?,?,?,?,?,?)",
        (studio, message, data["id"], sender, data["to"], data["summary"]),
    )
    return dict(find(db, key))


def review(db, key, principal, data, existing):
    if not existing or existing["to"] != principal:
        raise DeskError("NOT_FOUND")
    state = DECISIONS[data["decision"]]
    if existing["state"] != "open":
        if existing["state"] != state or existing["comment"] != data["comment"]:
            raise DeskError("CONFLICT")
        return dict(existing)
    db.execute(
        "UPDATE handoffs SET state=?, comment=? WHERE studio=? AND message=?",
        (state, data["comment"], *key),
    )
    return dict(find(db, key))


def execute_handoff(action, identity, raw, examiners):
    data = validate(action, raw)
    studio, principal = identity["studio"], identity["principal"]
    with closing(connect()) as db, db:
        if action == "inbox":
            rows = db.execute(
                f"SELECT {RECEIPT} FROM handoffs "
                "WHERE studio=? AND recipient=? AND state='open' ORDER BY message",
                (studio, principal),
            )
            return {"items": [dict(row) for row in rows]}
        key = studio, data["message"]
        if action != "read":
            # Lock before the lookup so competing sends/reviews see the first receipt.
            db.execute("BEGIN IMMEDIATE")
        existing = find(db, key)
        if action == "send":
            return send(db, key, principal, data, existing, examiners)
        if action == "review":
            return review(db, key, principal, data, existing)
        if not existing:
            raise DeskError("NOT_FOUND")
        role = identity["role"]
        if role == "correspondent" and existing["sender"] != principal:
            raise DeskError("NOT_FOUND")
        if role == "examiner" and existing["to"] != principal:
            raise DeskError("NOT_FOUND")
        return dict(existing)
