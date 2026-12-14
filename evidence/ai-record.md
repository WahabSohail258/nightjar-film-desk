# AI assistance for the initial snapshot

OpenAI Codex, GPT-6 family, in the project conversation. The initial analysis preceded the implementation session, which identified its model as gpt-6.3-astra. This is a record of relevant excerpts and decisions. The candidate still needs to review the code and be able to explain and change it.

## Candidate prompts and relevant answer excerpts

> i have got this  folder in the form of assesment. analyze and tell  me our goal

> Our goal is to rebuild the Nightjar Film Desk so two studios can price film-processing jobs, book them once, and reliably check what the lab decided.

> I also reproduced how a cheaper lab’s frame limit could explain Noor’s 450-frame order.

Kept the capacity explanation as a hypothesis. The original routine and constructed card are exercised in test_noor_capacity.

> how can we make this project

> I recommend building this project as a **production-style Python backend with SQLite, a REST API, and a simple clerk interface**.

> Use short database transactions and per-booking synchronization to handle concurrent requests. Save the original terms before contacting the lab. Retry pending bookings using the same studio, ID, lab and price so the supplied lab can recognize duplicates.

The candidate selected “Guided terminal menu (recommended for a faster first submission)” and “Python and SQLite (recommended, already installed)” in response to the interface and stack questions. Browser dashboard and TypeScript alternatives were set aside.

## Implementation

Codex generated the application, tests, packaging, operating guide and draft evidence in this conversation. The original plan's broad components were retained. Lab transport and locking live with booking, and the registry loader lives with the HTTP handlers. FastAPI uses the same manually validated JSON as the CLI. The operator setup helper was added to make synthetic credentials easier to provision. Actual changes are reviewable in the included Git history.

> Windows line endings caused the clerk’s “yes” to register as a cancellation.

The first scripted Windows run failed. After correcting the terminal handling, the scripted menu booked through the mounted registry. The test suite covers both front doors and uses the supplied simulator. See verification.md for the observed failures and results. No independent human review or first-use evidence has been inferred from those tests.
