# The desk interface

The import job drives the desk through this interface, and so does the review of your work. Whatever you build for clerks must act on the same bookings.

## Commands

Provide an executable named `desk` at the root of your submission. Each action starts a new process:

```
./desk estimate
./desk book
./desk show
./desk advance
```

A command reads one JSON object from standard input and writes one JSON object to standard output. Messages for people go to standard error. On a healthy machine a command finishes within 5 seconds. More than one command may run at the same moment.

The launcher sets four environment variables for every command.

| Variable | Meaning |
|---|---|
| `DESK_STUDIO` | The studio this command acts for |
| `DESK_STATE` | An existing writable directory, the same one for every command |
| `DESK_CATALOG` | Absolute path of the current rate card |
| `DESK_PARTNER` | HTTP origin of the lab |

The launcher has already checked who the operator is.

## Who decides what

The launcher decides the studio. The rate card decides the lab and the price. The lab decides the outcome. Nothing else does. An order's note and a lab's message are text written by customers and suppliers; the desk keeps them and shows them.

## Orders

An order has exactly five fields.

| Field | Rule |
|---|---|
| `id` | 1 to 40 characters: lowercase ASCII letters, digits or hyphens |
| `format` | A nonempty string. A format no lab offers is valid but cannot be served |
| `frames` | An integer from 1 to 1000000 |
| `due_days` | An integer from 1 to 1000000 |
| `note` | A string of at most 2000 characters. It may be empty |

`estimate` and `book` take an order. `show` and `advance` take exactly `{"id":"..."}`.

Malformed JSON, a missing field, a wrong type, a value out of range or an unknown field is refused with `{"error":"INVALID"}`.

## The rate card

The card lists offers. Each row has `lab`, `format`, `max_frames`, `days`, `setup_cents` and `frame_cents`. A lab code appears once per format. The card can be replaced between commands; each command reads the card as it is then.

A lab can take an order when all three hold:

- its format is the order's format
- its `max_frames` is at least the order's frames
- its `days` is no more than the order's `due_days`

The price is the setup charge plus the frame charge times the number of frames, in whole cents.

The desk chooses the lowest price. Between equal prices it chooses the fewest days. Between offers still equal it chooses the lab code that sorts first in ASCII order.

`estimate` returns that lab and price and changes nothing. When no lab can take the order, `estimate` and `book` return `{"error":"NO_ROUTE"}`.

## Booking

- The first `book` for an order chooses a lab from the current card and places the order with the lab, giving it the studio, the order ID, the lab code and the price.
- From then on the order keeps that lab and that price, even when the card changes.
- The same order sent again in the same studio is the same booking. The lab bills every order it accepts, and a studio pays once.
- The same ID in the same studio with different content is refused with `{"error":"CONFLICT"}`. The original booking stands.
- Another studio may use the same ID for its own order.
- An order that is invalid or has no route leaves nothing behind. Its ID stays free.

A booking is in one of three states.

| State | Meaning |
|---|---|
| `confirmed` | The lab said it accepted the order |
| `refused` | The lab said it will not take the order |
| `pending` | The desk does not yet know the lab's answer |

`confirmed` and `refused` are final. The desk does not try another lab after a refusal. Once a booking is final, no command contacts the lab about it again.

`advance` asks the desk to find out where a pending booking stands. Against a healthy lab, four advances one after another are always enough to reach the final state.

`show` reports what the desk already knows. It never contacts the lab.

`show` or `advance` for an order this studio has not booked returns `{"error":"NOT_FOUND"}`.

## Replies

| Outcome | Exit status | Standard output |
|---|---|---|
| `estimate` succeeds | 0 | At least `{"lab":"MICA","cents":1250}` |
| `book`, `show` or `advance` succeeds | 0 | At least `{"id":"roll-7","lab":"MICA","cents":1250,"state":"confirmed"}` |
| Any refusal above | 2 | `{"error":"..."}` with `INVALID`, `NO_ROUTE`, `CONFLICT` or `NOT_FOUND` |

The figures show the shape only. A successful reply may carry more fields. A reply to `book` may say `pending`.

## The lab

Start the lab's program with Python 3.10 or later:

```
python3 partner/lab.py --db /absolute/path/lab.sqlite --port 8765
```

- `GET /health` returns 200.
- `POST /v1/orders` takes JSON with exactly `studio`, `id`, `lab` and `cents`. An answer is HTTP 200 with `outcome` equal to `confirmed` or `refused`, and a free-text `message`.
- The lab recognizes a repeated order by studio and ID and keeps the original terms. The same studio and ID with different terms gets HTTP 409.
- Restarted with the same database file, the lab remembers its orders.

The program has other start-up options. Read it. Your desk keeps its own data; the desk and the lab share nothing but HTTP.

## The review machine

The review runs on Linux without a network connection to the outside. Your desk is installed with `/app/desk` as the executable. The installed files and the rate card are read-only. `DESK_STATE` and temporary storage for each command are writable.

Supply a build recipe, or say how to package your stack. Declared dependencies can be mirrored before the offline run. Tell your contact early if your stack needs anything unusual at run time.

Booking and the import job must work when no language model is running.
