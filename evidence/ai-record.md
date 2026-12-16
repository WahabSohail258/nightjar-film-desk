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

## 15 December review

Candidate prompts in this conversation included the following.

> tell me how can i tett

> has the assesment been completed?

> makse sure the  project structure is organized test everything as i haev to submit adn after everytrhing tell me how to submit.

> brtuhh do not send email or make  zip yourself

Relevant excerpts from Codex responses follow.

> The first stage is complete. The overall assessment is still in progress.

> Two new tests caught real issues. An order with two `id` fields could reserve a booking, and a lab reply with conflicting outcomes could be marked confirmed.

> All 29 tests passed in both the offline container and a fresh Linux environment installed from local packages.

Codex reorganized modules and tests, implemented the duplicate-field and invalid-message handling, expanded the operating guide and recorded the verification results. A proposed archive check was set aside at the candidate's request. The candidate controls packaging and submission. One proposed test expected two log entries from a dropped reply and retry. Inspection of the supplied simulator showed the dropped reply bypasses response logging. The revised test verifies the initial saved order directly and counts the single response during recovery.

## Notice 1, 16 December 2026

The candidate attached the supplied notice, simulator and checksums in the same Codex conversation. Relevant candidate messages were:

> i have got the file

> do it

Relevant assistant excerpts follow.

> I’ll implement Notice 1 on top of `d434b52`, including the offline agents, then test the upgrade against bookings from your previous submission.

> The first real-model run found a problem the stand-in missed. The examiner returned every case, including confirmed bookings.

> I also stopped the model during a review, verified the message stayed in the examiner’s inbox, and finished the review after restarting the model.

Codex wrote the upgrade, validation, counter routes, menu changes, client programs, tests, model preparation tool and draft records. The previous instruction to leave packaging and delivery to the candidate still applies. The client-side choice of a narrow review policy is an assumption to confirm. The initial chat-style examiner prompt was discarded after raw output testing. Its return-everything behavior would have left confirmed jobs for manual follow-up. The chosen prompts and repeatable evaluation appear in nightjar/model.py and model.md. The project uses Qwen as its local runtime model, separate from the development assistant. The candidate should review the policy and implementation before handing it in.
