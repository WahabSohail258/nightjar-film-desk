"""Communicate with the local lab using the original booking terms."""
import http.client
import json
import os
import sys
from urllib.parse import urlsplit

from .validation import decode_json


def place(row):
    origin = urlsplit(os.environ["DESK_PARTNER"])
    payload = {field: row[field] for field in ("studio", "id", "lab", "cents")}
    conn = http.client.HTTPConnection(origin.hostname, origin.port, timeout=1.5)
    try:
        conn.request("POST", "/v1/orders", json.dumps(payload), {"Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status != 200:
            print(f"Lab HTTP {response.status}, booking pending", file=sys.stderr)
            return None
        reply = decode_json(response.read())
        if isinstance(reply, dict) and reply.get("outcome") in ("confirmed", "refused"):
            if isinstance(reply.get("message"), str):
                reply["message"].encode("utf-8")
                return reply["outcome"], reply["message"]
    except (OSError, http.client.HTTPException, ValueError, RecursionError):
        pass
    finally:
        conn.close()
    print("No valid lab reply, booking pending", file=sys.stderr)
    return None
