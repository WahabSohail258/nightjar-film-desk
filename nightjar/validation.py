import json
import re


class DeskError(Exception):
    """A request rejected by the desk."""


def unique_fields(pairs):
    fields = {}
    for name, value in pairs:
        if name in fields:
            raise ValueError("Duplicate JSON field")
        fields[name] = value
    return fields


def decode_json(raw):
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields)


def valid_id(value):
    return isinstance(value, str) and re.fullmatch("[a-z0-9-]{1,40}", value) is not None


def parse_object(raw):
    try:
        order = decode_json(raw)
        if not isinstance(order, dict):
            raise ValueError
        for value in order.values():
            if isinstance(value, str):
                value.encode("utf-8")
        return order
    except (ValueError, RecursionError) as exc:
        raise DeskError("INVALID") from exc


def parse(action, raw):
    order = parse_object(raw)
    try:
        if not valid_id(order.get("id")):
            raise ValueError
        if action in ("show", "advance"):
            if set(order) != {"id"}:
                raise ValueError
            return order
        handling = order.pop("handling", "ordinary")
        if handling not in ("ordinary", "sealed"):
            raise ValueError
        if set(order) != {"id", "format", "frames", "due_days", "note"}:
            raise ValueError
        if not isinstance(order["format"], str) or not order["format"]:
            raise ValueError
        for field in ("frames", "due_days"):
            if type(order[field]) is not int or not 1 <= order[field] <= 1_000_000:
                raise ValueError
        if not isinstance(order["note"], str) or len(order["note"]) > 2000:
            raise ValueError
        # Preserve the original five-field representation for ordinary bookings.
        if handling == "sealed":
            order["handling"] = handling
        return order
    except (ValueError, RecursionError) as exc:
        raise DeskError("INVALID") from exc
