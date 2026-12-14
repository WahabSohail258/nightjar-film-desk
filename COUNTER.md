# The counter

Two studios share one installation. Clerks at the counter reach the desk over HTTP. The counter and the `desk` commands act on the same bookings.

## The service

Provide an executable named `counter` at the root of your submission. It runs in the foreground and listens on `127.0.0.1` at the port in `DESK_HTTP_PORT`. It uses the same `DESK_STATE`, `DESK_CATALOG` and `DESK_PARTNER` as the desk commands. Our installation ends TLS in front of this loopback service.

## Who is calling

The operator mounts a registry at `DESK_IDENTITIES`, the absolute path of a JSON file with a `tokens` array. Each entry has four fields.

| Field | Meaning |
|---|---|
| `sha256` | Lowercase hexadecimal SHA-256 of the exact bytes of a bearer token |
| `studio` | The studio that token acts for |
| `principal` | The name of the person or program holding it |
| `role` | `clerk`, for now |

A client sends `Authorization: Bearer TOKEN`. The registry alone gives the caller's studio, principal and role.

- A missing, unknown or withdrawn token gets HTTP 401.
- A known caller who is not allowed to do what was asked gets HTTP 403.
- A change to the registry takes effect when the counter restarts.
- A bearer token never appears in a response or a log.

All tokens and notes in this exercise are synthetic. Put no credential in your submission.

## Routes

`POST /desk/estimate`, `/desk/book`, `/desk/show` and `/desk/advance` take and return the JSON described in [DESK.md](DESK.md).

| Result | HTTP status |
|---|---|
| Success | 200 |
| `INVALID` | 400 |
| `NOT_FOUND` | 404 |
| `CONFLICT` | 409 |
| `NO_ROUTE` | 422 |
| A request body over 65536 bytes | 413 |

`GET /live` returns 200 with `{"ok":true}` while the counter is serving.

`GET /ready` returns 200 with `{"ok":true}` when the counter can read its registry, the rate card and its saved bookings. Otherwise it returns 503 with `{"ok":false}`. A clerk can still read a saved booking while the lab is unreachable.

Maintenance belongs to the operator on the machine. No HTTP route performs maintenance or runs a command.

## Running it

The counter runs as a Linux process without root rights. Its installed files are read-only, its state is persistent and its configuration is mounted at run time. Supply one recipe that produces such an installation: a container build or an equivalent you can defend.

The next operator works from your instructions alone. They must be able to build, start, stop and restart the counter, replace a credential, know what to watch, tell a failure at the lab from a failure of the desk, and take the first step to recover. Exposure to the Internet is not part of this commission.
