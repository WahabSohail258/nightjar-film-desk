import json
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import sqlite3

import pytest

from tests.support import ID, ORDER, cli, lab


@pytest.mark.parametrize("handling", [None, "", True, 1, "Sealed", [], {}])
def test_invalid_handling(config, handling):
    assert cli("book", dict(ORDER, handling=handling), 2) == {"error": "INVALID"}


def test_sealed_route_and_ordinary_equivalence(config):
    sealed = dict(ORDER, handling="sealed")
    assert cli("book", sealed, 2) == {"error": "NO_ROUTE"}
    card = config / "card.json"
    rates = json.loads(card.read_text())
    rates["labs"][0]["sealed"] = True
    rates["labs"][1]["sealed"] = 1
    card.write_text(json.dumps(rates))
    assert cli("estimate", sealed) == {"lab": "MICA", "cents": 580}
    assert cli("estimate", dict(sealed, frames=401), 2) == {"error": "NO_ROUTE"}
    with lab(config):
        saved = cli("book", sealed)
        assert saved["handling"] == "sealed"
        assert cli("show", ID) == cli("advance", ID) == saved
        assert cli("book", ORDER, 2) == {"error": "CONFLICT"}
        ordinary = cli("book", ORDER, studio="b")
        assert ordinary["cents"] == 420
        assert cli("book", dict(ORDER, handling="ordinary"), studio="b") == ordinary
        assert cli("book", sealed, 2, studio="b") == {"error": "CONFLICT"}


@pytest.mark.parametrize("mode,final", [("normal", "confirmed"), ("drop", "confirmed"), ("full", "refused")])
def test_ticket_durability(config, monkeypatch, mode, final):
    monkeypatch.setenv("DESK_EDITION", "2")
    with lab(config, mode) as process:
        pending = cli("book", ORDER)
        assert pending["state"] == "pending"
        assert cli("book", ORDER) == cli("show", ID) == pending
        if mode == "drop":
            assert pending["message"] is None
            pending = cli("advance", ID)
        assert pending["message"] == "Lab says <ok>"
        process.terminate()
        log = process.communicate(timeout=5)[0]
        assert b"GET /v2/tickets/" not in log
    monkeypatch.setenv("DESK_EDITION", "1")
    (config / "card.json").write_text('{"labs":[]}')
    assert cli("show", ID) == pending
    with lab(config) as process:
        assert cli("advance", ID)["state"] == "pending"
        result = cli("advance", ID)
        assert result["state"] == final and result["cents"] == 420
        assert cli("advance", ID) == cli("book", ORDER) == result
        process.terminate()
        log = process.communicate(timeout=5)[0]
        assert b"POST" not in log and log.count(b"GET /v2/tickets/") == 2


def test_original_database_upgrade(config, monkeypatch):
    # Reproduce the exact schema before Notice 1, including a lost first reply.
    with lab(config, "drop", program="lab.py"):
        assert cli("book", ORDER)["state"] == "pending"
    with closing(sqlite3.connect(config / "desk.sqlite")) as db, db:
        db.execute("ALTER TABLE bookings DROP COLUMN edition")
        db.execute("ALTER TABLE bookings DROP COLUMN ticket")
        db.execute("DROP TABLE handoffs")
        db.execute("PRAGMA user_version=0")
    monkeypatch.setenv("DESK_EDITION", "2")
    (config / "card.json").write_text('{"labs":[]}')
    with lab(config, "full"):
        with ThreadPoolExecutor(max_workers=4) as pool:
            rows = list(pool.map(lambda _: cli("show", ID), range(4)))
        assert all(row["state"] == "pending" for row in rows)
        result = cli("advance", ID)
        assert (result["lab"], result["cents"], result["state"]) == ("LUNE", 420, "confirmed")
        assert cli("book", dict(ORDER, handling="ordinary")) == result
        assert cli("book", dict(ORDER, handling="sealed"), 2) == {"error": "CONFLICT"}
