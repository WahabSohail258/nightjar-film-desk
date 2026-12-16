from pathlib import Path

from .validation import DeskError, decode_json


def read_card(path):
    offers = decode_json(Path(path).read_bytes())["labs"]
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
        if order.get("handling") == "sealed" and row.get("sealed") is not True:
            continue
        if row["format"] != order["format"] or row["max_frames"] < order["frames"]:
            continue
        if row["days"] <= order["due_days"]:
            cents = row["setup_cents"] + row["frame_cents"] * order["frames"]
            candidates.append((cents, row["days"], row["lab"]))
    if not candidates:
        raise DeskError("NO_ROUTE")
    cents, _, lab = min(candidates)
    return {"lab": lab, "cents": cents}
