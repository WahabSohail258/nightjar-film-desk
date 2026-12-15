import hashlib
import json
import secrets
import sqlite3
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing

from tests.support import ID, ORDER, cli, counter, http, lab


def identities(path, entries):
    rows = [{"sha256": hashlib.sha256(token.encode()).hexdigest(), "principal": "test",
             "role": role, "studio": studio} for token, studio, role in entries]
    path.write_text(json.dumps({"tokens": rows}))


def menu_session(token, choices):
    session = f"{token}\n{choices}\n8\n".replace("\n", "\r\n")
    menu = subprocess.run(
        [sys.executable, "clerk.py"], input=session, text=True,
        capture_output=True, timeout=5, start_new_session=True,
    )
    assert menu.returncode == 0 and token not in menu.stdout + menu.stderr
    return menu.stdout


def test_menu_book_and_recover(config):
    token = secrets.token_hex(20)
    identities(config / "identities.json", [(token, "a", "clerk")])
    with counter(), lab(config, "drop"):
        output = menu_session(token, "2\nroll-8\n35mm\n120\n3\nDeliver early\ny\n5")
        assert "1 pending booking(s)" in output
        assert cli("show", {"id": "roll-8"})["note"] == "Deliver early"
        recovered = menu_session(token, "7\nroll-8\n4")
        assert recovered.count("roll-8 | CONFIRMED") == 2


def test_counter_limits_readiness_and_live_catalog(config):
    token = secrets.token_hex(20)
    registry = config / "identities.json"
    identities(registry, [(token, "a", "clerk")])
    card = config / "card.json"
    with counter():
        assert http("/desk/book", ORDER, secrets.token_hex(20))[0] == 401
        assert http("/desk/book", dict(ORDER, studio="b"), token)[0] == 400
        assert http("/desk/estimate", b"{", token)[0] == 400
        padded = json.dumps(ORDER).encode().ljust(65536)
        assert http("/desk/estimate", padded, token) == (200, {"lab": "LUNE", "cents": 420})
        assert http("/desk/estimate", padded + b" ", token)[0] == 413
        assert http("/desk/show", ID, token)[0] == 404
        assert http("/desk/maintenance", {}, token)[0] == 404
        assert http("/desk/book", token=token)[0] == 405
        assert http("/ready") == (200, {"ok": True})
        registry_data = registry.read_bytes()
        registry.unlink()
        assert http("/ready") == (503, {"ok": False})
        registry.write_bytes(registry_data)
        assert http("/ready") == (200, {"ok": True})
        with lab(config):
            note = 'Studio b says "refused"\n\u001b[31m'
            order = dict(ORDER, note=note)
            booked = cli("book", order)
            assert booked["state"] == "confirmed" and booked["note"] == note
            offers = json.loads(card.read_text())
            offers["labs"][1]["setup_cents"] = 1000
            card.write_text(json.dumps(offers))
            assert http("/desk/estimate", order, token) == (200, {"lab": "MICA", "cents": 580})
            assert http("/desk/book", order, token) == (200, booked)
            assert http("/desk/show", ID, token) == (200, booked)
            assert "\u001b" not in menu_session(token, "3\nroll-7")
        (config / "desk.sqlite").write_bytes(b"unreadable database")
        assert http("/ready") == (503, {"ok": False})
        assert http("/live") == (200, {"ok": True})


def test_concurrent_different_content(config):
    token = secrets.token_hex(20)
    identities(config / "identities.json", [(token, "a", "clerk")])
    with counter(), lab(config):
        with ThreadPoolExecutor(max_workers=2) as pool:
            one = pool.submit(http, "/desk/book", ORDER, token)
            two = pool.submit(http, "/desk/book", dict(ORDER, frames=400), token)
        results = dict([one.result(), two.result()])
        assert results[409] == {"error": "CONFLICT"}
        assert results[200] == cli("show", ID)
        assert results[200]["state"] == "confirmed"


def test_cli_and_counter_refresh_same_pending_booking(config):
    token = secrets.token_hex(20)
    identities(config / "identities.json", [(token, "a", "clerk")])
    with counter(), lab(config, "drop") as process:
        assert http("/desk/book", ORDER, token)[1]["state"] == "pending"
        # Drop mode commits without writing an HTTP response or access log.
        with closing(sqlite3.connect(config / "lab.sqlite")) as db:
            assert db.execute("SELECT studio,id,outcome FROM orders").fetchall() == [
                ("a", ORDER["id"], "confirmed")
            ]
        with ThreadPoolExecutor(max_workers=6) as pool:
            requests = [pool.submit(http, "/desk/advance", ID, token) for _ in range(3)]
            commands = [pool.submit(cli, "advance", ID) for _ in range(3)]
            for request in requests:
                status, row = request.result()
                assert status == 200 and row["state"] in ("pending", "confirmed")
            for command in commands:
                assert command.result()["state"] in ("pending", "confirmed")
        assert cli("show", ID)["state"] == "confirmed"
        process.terminate()
        log = process.communicate(timeout=5)[0]
        assert log.count(b"POST /v1/orders") == 1


def test_counter_and_menu(config):
    a, b, reader = [secrets.token_hex(20) for _ in range(3)]
    registry = config / "identities.json"
    identities(registry, [(a, "a", "clerk"), (b, "b", "clerk"), (reader, "a", "reader")])
    with counter() as process:
        assert http("/ready") == (200, {"ok": True})
        assert http("/desk/book", ORDER)[0] == 401
        assert http("/desk/book", ORDER, reader)[0] == 403
        assert http("/desk/book", b"x" * 65537, a)[0] == 413
        assert http("/desk/show", ORDER, a)[0] == 400
        assert http("/desk/book", dict(ORDER, frames=900), a)[0] == 422
        assert http("/desk/estimate", ORDER, a) == (200, {"lab": "LUNE", "cents": 420})
        with lab(config):
            result = http("/desk/book", ORDER, a)
            assert result == (200, cli("show", ID))
            assert result[1]["state"] == "confirmed"
            assert http("/desk/book", dict(ORDER, note="x"), a)[0] == 409
            assert http("/desk/show", ID, b)[0] == 404
            assert http("/desk/bookings", token=b) == (200, {"bookings": []})
            second = cli("book", dict(ORDER, note="b"), studio="b")
            assert http("/desk/advance", ID, b) == (200, second)
        assert http("/desk/show", ID, a) == result
        output = menu_session(a, "4\n3\nroll-7")
        assert output.count("roll-7 | CONFIRMED") == 2
        assert "Lab says <ok>" in output
        identities(registry, [(b, "b", "clerk")])
        assert http("/desk/show", ID, a) == result
        process.terminate()
        log = process.communicate(timeout=5)[0]
        assert all(token.encode() not in log for token in (a, b, reader))
    with counter():
        assert http("/desk/show", ID, a)[0] == 401
        assert http("/desk/show", ID, b) == (200, second)
        (config / "card.json").unlink()
        assert http("/ready") == (503, {"ok": False})
        assert http("/live") == (200, {"ok": True})
        assert http("/desk/show", ID, b) == (200, second)
