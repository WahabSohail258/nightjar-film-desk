"""Communicate with the local lab using the original booking terms."""
import http.client
import json
import os
import sys
from urllib.parse import quote, urlsplit

from .validation import decode_json


def request_outcome(row):
    """Perform one intake or poll. Only an explicit outcome can settle a booking."""
    origin = urlsplit(os.environ["DESK_PARTNER"])
    ticket = row["ticket"]
    edition = row["edition"]
    issuing = edition == 2 and ticket is None
    conn = http.client.HTTPConnection(origin.hostname, origin.port, timeout=1.5)
    try:
        if ticket is not None:
            conn.request("GET", "/v2/tickets/" + quote(ticket, safe=""))
        else:
            payload = {field: row[field] for field in ("studio", "id", "lab", "cents")}
            conn.request("POST", f"/v{edition}/orders", json.dumps(payload),
                         {"Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status != (202 if issuing else 200):
            print(f"Lab HTTP {response.status}, booking pending", file=sys.stderr)
            return None
        reply = decode_json(response.read())
        if not isinstance(reply, dict) or not isinstance(reply.get("message"), str):
            raise ValueError
        message = reply["message"]
        message.encode("utf-8")
        if issuing:
            ticket = reply.get("ticket")
            if not isinstance(ticket, str) or not ticket or ticket in (".", ".."):
                raise ValueError
            ticket.encode("utf-8")
            return "pending", message, ticket
        outcome = reply.get("outcome")
        if outcome in ("confirmed", "refused") or (ticket and outcome == "pending"):
            return outcome, message, ticket
    except (OSError, http.client.HTTPException, ValueError, RecursionError):
        pass
    finally:
        conn.close()
    print("No valid lab reply, booking pending", file=sys.stderr)
    return None
