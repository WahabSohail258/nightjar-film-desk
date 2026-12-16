import json
import os
import socket
import subprocess
import sys
import time
from contextlib import closing, contextmanager
from http.client import HTTPConnection
from pathlib import Path

import pytest

ORDER = json.loads(Path("examples/order.json").read_text())
ID = {"id": ORDER["id"]}


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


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


def lab(directory, mode="normal", *, program="lab_next.py"):
    return server(
        [sys.executable, "partner/" + program, "--db", str(directory / "lab.sqlite"),
         "--port", str(partner_port()), "--mode", mode, "--message", "Lab says <ok>"],
        "/health", partner_port(),
    )


def counter():
    return server(["./counter"], "/live", int(os.environ["DESK_HTTP_PORT"]))
