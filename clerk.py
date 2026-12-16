"""Guided terminal client for a local Nightjar counter."""
import getpass
import http.client
import json
import os
from contextlib import closing

MENU = """
Nightjar Film Desk
  1  Estimate a job       4  Confirmed bookings
  2  Book a job           5  Pending bookings
  3  Find a booking       6  Refused bookings
  7  Refresh pending      8  Exit
  9  Estimate sealed     10  Book sealed"""
FILTERS = {"4": "confirmed", "5": "pending", "6": "refused"}
ACTIONS = {"1": "estimate", "2": "book", "3": "show", "7": "advance", "9": "estimate", "10": "book"}
ERRORS = {
    "INVALID": "Check the fields and try again.",
    "NO_ROUTE": "No lab meets the handling, format, size and deadline.",
    "NOT_FOUND": "No booking found for this ID in your studio.",
    "CONFLICT": "This ID already has different details. Use Find to check it.",
    "UNAUTHORIZED": "Token rejected. Restart with a valid clerk token.",
    "FORBIDDEN": "This account lacks clerk access.",
}


def request(token, action, data=None):
    headers = {"Authorization": "Bearer " + token, "Content-Type": "application/json"}
    port = int(os.environ.get("DESK_HTTP_PORT", "8766"))
    with closing(http.client.HTTPConnection("127.0.0.1", port, timeout=5)) as conn:
        body = json.dumps(data) if data is not None else None
        conn.request("GET" if body is None else "POST", "/desk/" + action, body, headers)
        response = conn.getresponse()
        result = json.loads(response.read())
        if response.status != 200:
            raise ValueError(ERRORS.get(result.get("error"), "Check counter readiness and find the ID."))
        return result


def display(record):
    price = record["cents"]
    print(f"Lab {record['lab']} | Price {price // 100}.{price % 100:02d} ({price} cents)")
    if "state" in record:
        print(f"Order {record['id']} | {record['state'].upper()}")
        print("Handling:", record.get("handling", "ordinary"))
        print("Note:", json.dumps(record["note"]))
        if record["message"] is not None:
            print("Lab message:", json.dumps(record["message"]))
        if record["state"] == "pending":
            print("Outcome unknown. Use 7 with this same ID to refresh.")


def handle(choice, token):
    if choice in FILTERS:
        rows = request(token, "bookings")["bookings"]
        matches = [row for row in rows if row["state"] == FILTERS[choice]]
        print(f"{len(matches)} {FILTERS[choice]} booking(s)")
        for row in matches:
            display(row)
        return
    if choice not in ACTIONS:
        print("Choose 1 through 10.")
        return
    order = {"id": input("Order ID (lowercase, digits, hyphens): ").strip()}
    if choice in ("9", "10"):
        order["handling"] = "sealed"
    if ACTIONS[choice] in ("estimate", "book"):
        order["format"] = input("Film format (e.g. 35mm): ").strip()
        order["frames"] = int(input("Number of frames: "))
        order["due_days"] = int(input("Due in how many days? "))
        order["note"] = input("Customer note (optional): ").removesuffix("\r")
        if ACTIONS[choice] == "book" and input("Book at the current rate? [y/N] ").strip().lower() != "y":
            print("Cancelled.")
            return
    display(request(token, ACTIONS[choice], order))


def main():
    token = getpass.getpass("Clerk token: ").removesuffix("\r")
    while True:
        print(MENU)
        choice = input("Choice: ").strip()
        if choice == "8":
            return
        try:
            handle(choice, token)
        except ValueError as error:
            print(error)
        except (OSError, http.client.HTTPException):
            print("Counter unavailable. Check the original ID with Find when service returns.")


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print()
