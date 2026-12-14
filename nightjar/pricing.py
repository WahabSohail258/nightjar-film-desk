import json
import re
from pathlib import Path


class DeskError(Exception):
    """A request rejected by the desk."""


def parse(action, raw):
    try:
        order = json.loads(raw.decode("utf-8"))
        if not isinstance(order, dict):
            raise ValueError
        for value in order.values():
            if isinstance(value, str):
                value.encode("utf-8")
        order_id = order.get("id")
        if not isinstance(order_id, str) or not re.fullmatch("[a-z0-9-]{1,40}", order_id):
            raise ValueError
        if action in ("show", "advance"):
            if set(order) != {"id"}:
                raise ValueError
            return order
        if set(order) != {"id", "format", "frames", "due_days", "note"}:
            raise ValueError
        if not isinstance(order["format"], str) or not order["format"]:
            raise ValueError
        for field in ("frames", "due_days"):
            if type(order[field]) is not int or not 1 <= order[field] <= 1_000_000:
                raise ValueError
        if not isinstance(order["note"], str) or len(order["note"]) > 2000:
            raise ValueError
        return order
    except (ValueError, RecursionError) as exc:
        raise DeskError("INVALID") from exc


def read_card(path):
    offers = json.loads(Path(path).read_text(encoding="utf-8"))["labs"]
    if not isinstance(offers, list):
        raise ValueError("Invalid catalog")
    for row in offers:
        for field in ("lab", "format"):
            if not isinstance(row[field], str) or not row[field]:
                raise ValueError("Invalid offer")
        for field in ("max_frames", "days", "setup_cents", "frame_cents"):
            if type(row[field]) is not int or row[field] < 0:
                raise ValueError("Invalid offer")
    return offers


def estimate(order, offers):
    candidates = []
    for row in offers:
        if row["format"] != order["format"] or row["max_frames"] < order["frames"]:
            continue
        if row["days"] <= order["due_days"]:
            cents = row["setup_cents"] + row["frame_cents"] * order["frames"]
            candidates.append((cents, row["days"], row["lab"]))
    if not candidates:
        raise DeskError("NO_ROUTE")
    cents, _, lab = min(candidates)
    return {"lab": lab, "cents": cents}
