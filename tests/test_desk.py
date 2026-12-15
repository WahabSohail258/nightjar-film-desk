import json
import sqlite3
import subprocess
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Event, Thread

from tests.support import ID, ORDER, cli, lab, partner_port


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


def test_duplicate_fields_do_not_claim_an_id(config):
    raw = b'{"id":"other",' + json.dumps(ORDER).encode()[1:]
    assert cli("book", raw, 2) == {"error": "INVALID"}
    assert cli("show", ID, 2) == {"error": "NOT_FOUND"}


def test_unreliable_lab_responses_and_finality(config):
    replies = iter([
        (409, b'{"error":"original terms differ"}'),
        (200, b'{"outcome":"refused","outcome":"confirmed","message":"ambiguous"}'),
        (200, b'{"outcome":"confirmed","message":"\\ud800"}'),
        (200, b'{"outcome":"refused","message":"The text says confirmed"}'),
    ])
    requests = []

    class UnreliableLab(BaseHTTPRequestHandler):
        def do_POST(self):
            requests.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            status, body = next(replies)
            self.send_response(status)
            self.end_headers()
            self.wfile.write(body)

    with HTTPServer(("127.0.0.1", partner_port()), UnreliableLab) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            pending = cli("book", ORDER)
            assert pending["state"] == "pending"
            assert cli("show", ID) == pending
            for _ in range(2):
                assert cli("advance", ID) == pending
            final = cli("advance", ID)
            assert final["state"] == "refused"
            assert final["message"] == "The text says confirmed"
            assert cli("advance", ID) == final
        finally:
            server.shutdown()
            worker.join(3)
    assert requests == [{"studio": "a", "id": ORDER["id"], "lab": "LUNE", "cents": 420}] * 4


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
