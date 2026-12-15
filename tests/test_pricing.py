import json
from pathlib import Path

import pytest

from legacy.estimate import estimate as original
from nightjar.pricing import estimate, read_card
from nightjar.validation import DeskError, parse

ORDER = json.loads(Path("examples/order.json").read_text())
MICA, LUNE, RILL = read_card("examples/card.json")


def test_carla_deadline():
    order = dict(ORDER, format="16mm", due_days=1)
    assert original(order, {"labs": [RILL]}) is None
    assert estimate(order, [RILL]) == {"lab": "RILL", "cents": 320}


def test_idris_total():
    order = dict(ORDER, frames=350, due_days=4)
    assert original(order, {"labs": [MICA, LUNE]}) == {"lab": "MICA", "cents": 1500}
    assert estimate(order, [MICA, LUNE]) == {"lab": "LUNE", "cents": 650}


def test_may_row_order():
    twin = dict(MICA, lab="LUNE")
    for rows in ([MICA, twin], [twin, MICA]):
        assert original(ORDER, {"labs": rows})["lab"] == rows[0]["lab"]
        assert estimate(ORDER, rows)["lab"] == "LUNE"
    assert estimate(ORDER, [dict(twin, days=3), MICA])["lab"] == "MICA"


def test_noor_capacity():
    rows = [dict(MICA, frame_cents=1), dict(LUNE, frame_cents=2)]
    for frames, lab, cents in [(400, "MICA", 500), (450, "LUNE", 1200)]:
        order = dict(ORDER, frames=frames, due_days=4)
        assert original(order, {"labs": rows}) == estimate(order, rows) == {"lab": lab, "cents": cents}


@pytest.mark.parametrize("change", [
    {"id": ""}, {"id": "Ä"}, {"id": "a" * 41}, {"note": "x" * 2001}, {"note": None},
    {"frames": True}, {"frames": 0}, {"frames": 1000001}, {"due_days": 1.0},
    {"due_days": 0}, {"format": ""}, {"studio": "other"},
])
def test_invalid(change):
    with pytest.raises(DeskError, match="INVALID"):
        parse("book", json.dumps({**ORDER, **change}).encode())


def test_valid_limits():
    order = dict(ORDER, frames=1000000, due_days=1000000, note="a" * 2000, id="a" * 40)
    assert parse("book", json.dumps(order).encode()) == order
