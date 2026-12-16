"""Separate command-line clients. Shared state lives behind authenticated HTTP."""
import argparse
from contextlib import closing
from datetime import datetime, timezone
import getpass
import http.client
import json
import os
from pathlib import Path
import sys

from .model import COMMENTS, FOCUS, check
from .validation import decode_json, valid_id


class CounterError(Exception):
    pass


def post(token, path, payload):
    headers = {"Authorization": "Bearer " + token, "Content-Type": "application/json"}
    with closing(http.client.HTTPConnection("127.0.0.1", int(os.getenv("DESK_HTTP_PORT", "8766")), timeout=5)) as conn:
        conn.request("POST", path, json.dumps(payload), headers)
        response = conn.getresponse()
        if response.status != 200:
            raise CounterError(f"{path} returned HTTP {response.status}")
        return decode_json(response.read())


def run(args, token, trace):
    message = {"message": args.message}
    if args.action == "read":
        return post(token, "/handoffs/read", message)
    if args.action == "inbox":
        return post(token, "/handoffs/inbox", {})
    if args.action == "send":
        booking = post(token, "/desk/show", {"id": args.id})
        trace["model"] = args.mode
        focus = check("send", booking, args.mode)
        return post(token, "/handoffs/send", {
            **message, "id": args.id, "to": args.to, "summary": FOCUS[focus],
        })

    inbox = post(token, "/handoffs/inbox", {})["items"]
    item = next((item for item in inbox if item["message"] == args.message), None)
    if item is None:
        # A previous review might have committed just before a lost HTTP reply.
        receipt = post(token, "/handoffs/read", message)
        if receipt["state"] == "open":
            raise CounterError("Check the examiner inbox again")
        return receipt
    booking = post(token, "/desk/show", {"id": item["id"]})
    trace["model"] = args.mode
    decision = check("review", booking, args.mode)
    return post(token, "/handoffs/review", {
        **message, "decision": decision, "comment": COMMENTS[decision],
    })


def record(log, trace, status):
    entry = dict(trace, status=status, time=datetime.now(timezone.utc).isoformat())
    log.write(json.dumps(entry) + "\n")
    log.flush()
    os.fsync(log.fileno())


def main(role):
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("real", "stand-in"), default="real")
    parser.add_argument("--token-file", type=Path, help="Private file for this principal, or use the hidden prompt")
    commands = parser.add_subparsers(dest="action", required=True)
    if role == "correspondent":
        send = commands.add_parser("send")
        send.add_argument("message")
        send.add_argument("id")
        send.add_argument("to")
        commands.add_parser("read").add_argument("message")
    else:
        commands.add_parser("inbox").set_defaults(message=None)
        commands.add_parser("review").add_argument("message")
    args = parser.parse_args()
    if args.message is not None and not valid_id(args.message):
        parser.error("Invalid message ID")
    if args.action == "send" and not valid_id(args.id):
        parser.error("Invalid booking ID")
    trace = {"role": role, "action": args.action, "message": args.message, "model": "unused"}
    if args.action == "send":
        trace.update(id=args.id, to=args.to)
    log_path = Path(os.getenv("DESK_AGENT_LOG", str(Path.home() / ".nightjar-runs.jsonl")))
    try:
        with log_path.open("a", encoding="utf-8") as log:
            record(log, trace, "started")
            try:
                if args.token_file:
                    token = args.token_file.read_text(encoding="ascii").rstrip("\r\n")
                else:
                    token = getpass.getpass(f"{role} token: ")
                if not token or not token.isascii() or not token.isprintable() or " " in token:
                    raise ValueError("Invalid token format")
                result = run(args, token, trace)
            except (OSError, ValueError, KeyError, TypeError, http.client.HTTPException, CounterError) as error:
                record(log, trace, "stopped")
                detail = str(error) if isinstance(error, CounterError) else type(error).__name__
                print(json.dumps({**trace, "status": "stopped", "error": detail}), file=sys.stderr)
                return 1
            record(log, trace, result.get("state", "listed"))
            print(json.dumps({**trace, "result": result}))
            return 0
    except OSError:
        print("Check DESK_AGENT_LOG and read the existing receipt before retrying.", file=sys.stderr)
        return 1
