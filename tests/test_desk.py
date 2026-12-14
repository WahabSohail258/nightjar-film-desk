import hashlib
from http.client import HTTPConnection
import json
import os
import secrets
import socket
import sqlite3
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from pathlib import Path
from threading import Event, Thread
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

ORDER = json.loads(Path("examples/order.json").read_text())
ID = {"id": ORDER["id"]}


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@pytest.fixture
def config(tmp_path, monkeypatch):
    card = tmp_path / "card.json"
    card.write_bytes(Path("examples/card.json").read_bytes())
    registry = tmp_path / "identities.json"
    monkeypatch.setenv("DESK_STATE", str(tmp_path))
    monkeypatch.setenv("DESK_STUDIO", "a")
    monkeypatch.setenv("DESK_CATALOG", str(card))
    monkeypatch.setenv("DESK_IDENTITIES", str(registry))
    monkeypatch.setenv("DESK_PARTNER", f"http://127.0.0.1:{free_port()}")
    monkeypatch.setenv("DESK_HTTP_PORT", str(free_port()))
    return tmp_path


def cli(action, data, code=0, studio="a"):
    result = subprocess.run(
        ["./desk", action], input=data if isinstance(data, bytes) else json.dumps(data).encode(),
        capture_output=True, timeout=5, env={**os.environ, "DESK_STUDIO": studio},
    )
    assert result.returncode == code, result.stderr
    return json.loads(result.stdout)


def http(path, body=None, token=None, port=None):
    headers = {"Authorization": "Bearer " + token} if token else {}
    if isinstance(body, dict):
        body = json.dumps(body).encode()
    port = port or int(os.environ["DESK_HTTP_PORT"])
    with closing(HTTPConnection("127.0.0.1", port, timeout=5)) as conn:
        conn.request("GET" if body is None else "POST", path, body, headers)
        response = conn.getresponse()
        return response.status, json.loads(response.read())


@contextmanager
def server(command, health, port):
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT) as process:
        try:
            for _ in range(150):
                if process.poll() is not None:
                    pytest.fail(process.stdout.read().decode())
                try:
                    if http(health, port=port)[0] == 200:
                        break
                except OSError:
                    time.sleep(0.04)
            else:
                pytest.fail("Startup timeout")
            yield process
        finally:
            process.terminate()
            process.wait(timeout=5)


def partner_port():
    return int(os.environ["DESK_PARTNER"].rsplit(":", 1)[1])


def lab(directory, mode="normal"):
    return server(
        [sys.executable, "partner/lab.py", "--db", str(directory / "lab.sqlite"),
         "--port", str(partner_port()), "--mode", mode, "--message", "Lab says <ok>"],
        "/health", partner_port(),
    )


def counter():
    return server(["./counter"], "/live", int(os.environ["DESK_HTTP_PORT"]))


def test_invalid_and_no_route_leave_id_free(config):
    assert cli("book", b"{", 2) == {"error": "INVALID"}
    assert cli("book", ID, 2) == {"error": "INVALID"}
    assert cli("show", ORDER, 2) == {"error": "INVALID"}
    assert cli("book", dict(ORDER, format="rare"), 2) == {"error": "NO_ROUTE"}
    assert cli("estimate", ORDER) == {"lab": "LUNE", "cents": 420}
    assert cli("show", ID, 2) == {"error": "NOT_FOUND"}
    assert cli("advance", ID, 2) == {"error": "NOT_FOUND"}
    assert cli("book", ORDER)["state"] == "pending"
    with lab(config):
        assert cli("advance", ID)["state"] == "confirmed"


def test_lost_reply_restart_and_rate_change(config):
    with lab(config, "drop"):
        pending = cli("book", ORDER)
        assert pending["state"] == "pending"
    (config / "card.json").write_text('{"labs":[]}')
    assert cli("show", ID) == cli("book", ORDER) == pending
    assert cli("book", dict(ORDER, note="different"), 2) == {"error": "CONFLICT"}
    with lab(config, "full"):
        confirmed = cli("advance", ID)
        assert confirmed == {**pending, "state": "confirmed", "message": "Lab says <ok>"}
        assert confirmed["cents"] == 420
    assert cli("show", ID) == confirmed


def test_refusal_final_and_no_repeat_contact(config):
    with lab(config, "full") as process:
        result = cli("book", ORDER)
        assert result["state"] == "refused"
        assert cli("advance", ID) == cli("book", ORDER) == cli("show", ID) == result
        process.terminate()
        log = process.communicate(timeout=5)[0]
        assert log.count(b"POST /v1/orders") == 1


def test_concurrent_orders(config):
    with lab(config) as process:
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: cli("book", ORDER), range(12)))
        assert all(row["state"] in ("pending", "confirmed") for row in results)
        assert cli("show", ID)["state"] == "confirmed"
        process.terminate()
        log = process.communicate(timeout=5)[0]
        assert log.count(b"POST /v1/orders") == 1
    with closing(sqlite3.connect(config / "lab.sqlite")) as db:
        assert db.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 1


def test_interrupted_process(config):
    accepted = Event()

    class AcceptAndWait(BaseHTTPRequestHandler):
        def do_POST(self):
            self.rfile.read(int(self.headers["Content-Length"]))
            accepted.set()
            self.rfile.read(1)

    with HTTPServer(("127.0.0.1", partner_port()), AcceptAndWait) as stalled:
        worker = Thread(target=stalled.handle_request, daemon=True)
        worker.start()
        with subprocess.Popen(["./desk", "book"], stdin=subprocess.PIPE) as process:
            process.stdin.write(json.dumps(ORDER).encode())
            process.stdin.close()
            try:
                assert accepted.wait(4)
                assert cli("show", ID)["state"] == "pending"
            finally:
                process.kill()
                process.wait()
        worker.join(3)
    with lab(config):
        assert cli("advance", ID)["state"] == "confirmed"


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
