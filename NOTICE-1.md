# Notice 1

Three people have written to the desk, and there is one new piece of work. Everything in the first package still applies unless this notice changes it.

## From the owner: sealed reels

A customer has delivered sealed reels. Only a lab whose rate-card row carries `"sealed": true` may take one.

- An order gains an optional field `handling`, with the value `ordinary` or `sealed`. A missing field means ordinary. Jobs already saved are ordinary.
- An order sent again with `"handling":"ordinary"` is the same order as one sent without the field.
- A row with no `sealed` flag, or with `false`, cannot take sealed work. Every earlier rule for choosing a lab still applies.
- A different `handling` on an existing ID is different content.
- For a sealed job, a successful `book`, `show` or `advance` returns `"handling":"sealed"`.

## From the lab: tickets

The lab has a new intake that issues tickets. The enclosed `lab_next.py` serves both the original intake and the new one. Put it beside `lab.py` and start it in place of `lab.py`, with the same `--db` and `--port`.

- The launcher sets `DESK_EDITION`. With the value `2`, a new booking uses the new intake. With `1`, or with the variable unset, a new booking uses the original intake.
- A booking stays on the intake it started with. Changing `DESK_EDITION` does not move it.
- A booking begun by your earlier executable must be finished by the new one, on the same data and with the same lab. That includes a booking still waiting for its first answer. It keeps its original lab and price. The old executable is stopped before the new one starts.
- The current card decides every new estimate, even if a clerk holds an older copy.

The new intake works like this.

- `POST /v2/orders` takes the same fields as before and recognizes repeats the same way. It answers HTTP 202 with `{"ticket":"...","message":"..."}`.
- A ticket is not an answer. The booking is pending, and the first successful `book` reports it as pending.
- `GET /v2/tickets/TICKET` answers HTTP 200 with `{"outcome":"pending","message":"..."}`, or with `confirmed` or `refused` in place of `pending`. The supplied program answers `pending` the first time a ticket is queried.
- `show` still never contacts the lab. Four advances against a healthy lab are still always enough.

## From sales

"While you're in there, can customers upload photos of their reels and see a map of every courier? We'd love to show both tomorrow."

The owner has approved the sealed-reel and ticket changes. Nothing has been added to the budget. Answer sales in your working record.

## New work: a handoff between two agents

A correspondence agent sometimes needs a second agent at the review desk to check a reel. The two programs run separately. They may be built with different tools and are not always running at the same moment.

### Roles

The registry gains two roles, `correspondent` and `examiner`. Each agent has its own principal and its own bearer token. A principal holds only the role in its registry entry.

- A correspondent or an examiner may `POST /desk/show` in its own studio.
- Only a clerk may estimate, book or advance over HTTP.
- An unknown path may return 404.

Identity, studio and permission come from the authenticated caller and the desk's own records, as before.

### Messages

Add four JSON routes to the counter. A message ID follows the rules for an order ID. `summary` and `comment` are strings of 1 to 1000 characters. Bad input gets 400 and a role that may not use a route gets 403.

**`POST /handoffs/send`**, by a correspondent, takes exactly:

```
{"message":"m-1","id":"roll-7","to":"review-one","summary":"Please verify this reel."}
```

- `to` names an examiner in the same studio, and `id` names a booking in that studio. If either is missing, the answer is 404.
- The sender is the authenticated caller.
- Once the counter has answered, the message is kept.
- The same sender sending identical content again gets the current receipt, even after the examiner has reviewed the message.
- The same message ID from a different sender, or with different content, gets 409.
- Another studio may use the same message ID.

**`POST /handoffs/inbox`**, by an examiner, takes `{}` and returns `{"items":[...]}`: the open messages addressed to that examiner in that studio, ordered by message ID. Reading the inbox changes nothing.

**`POST /handoffs/review`**, by the addressed examiner, takes exactly:

```
{"message":"m-1","decision":"accept","comment":"Verified at the counter."}
```

- `decision` is `accept` or `return`.
- A message that does not exist, or is addressed to another examiner, gets 404.
- The same review sent again returns the same receipt. A different decision or comment on a reviewed message gets 409.
- A reviewed message leaves the inbox.
- A review changes the receipt and nothing else. It does not place, advance, settle or pay for an order.

**`POST /handoffs/read`** takes `{"message":"m-1"}` and returns the current receipt to the sender, the addressed examiner or a clerk of the same studio. Anyone else gets 404.

`send`, `review` and `read` answer 200 with a receipt. A receipt has `message`, `id`, `sender`, `to`, `summary`, `state` and `comment`. `state` is `open`, `accepted` or `returned`. `comment` is empty while the message is open. Inbox items have the same fields.

### The two agents

Deliver two programs that start separately, each with its own credential.

- One starts a handoff about a booking.
- The other finds the message in its inbox, reads the booking under its own identity and sends its own decision.
- The first then reads the recorded result.

The language model described in ASSISTANT.md drives both agents. The counter may be restarted between a message and its answer. An agent that cannot finish stops, and leaves the case where an operator can find it. Your operating instructions tell an operator how to find a message nobody has answered.

## What to send next

When this work runs, send a snapshot in the same way as before. One more notice follows.
