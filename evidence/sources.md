# Sources and observations

The supplied documents and code are versioned by baseline commit c430c17. SHA256SUMS.txt identifies the individual originals.

- README.md, “What the owner wants”, “How the work proceeds”, “Use by someone else” and “What to send back” define the clerk tasks, snapshots, trial and evidence.
- DESK.md, “Orders”, “The rate card”, “Booking”, “Replies”, “The lab” and “The review machine” define the CLI, accepted data, retry rules and deployment target. The tests exercise the sample price, boundary cases, persisted state, isolation and lab outcomes.
- COUNTER.md, “Who is calling”, “Routes” and “Running it” define identity, health and installation. Verified token withdrawal on restart, access boundaries, size checks, health responses and an offline non-root container.
- NOTEBOOK.md and legacy/estimate.py lines 2–11 supply the four complaints and historical algorithm. See investigations.md for the observations and constructed cases.
- partner/lab.py lines 45–60 and 62–73 implement duplicate recognition, commits before dropped replies and lab modes. The drop test retries after restarting the simulator with its original database.
- ASSISTANT.md, “Where it runs” and “What the operator needs” define future local model operation. Model work awaits the next notice.

Design choices about locking and recovery were checked experimentally with SQLite 3.46.1 and Python 3.14.4 on Linux. See verification.md for limits.

## Notice 1

- NOTICE-1.md, “From the owner”, “From the lab”, “Roles”, “Messages” and “The two agents” set the new contracts. Verified file SHA-256 `fb25a0c2bec330f6e53160032cd01451cc3ede05647cbee372ed22282eff9e26`.
- partner/lab_next.py, TicketLab.do_POST and do_GET, defines the ticket URL and first pending poll. Verified file SHA-256 `4fc35f742642faee23d976dc6b4435489bf4fd3cc6aa8d423c9141c91404782b`. Exercised both intakes against the same simulator database.
- ASSISTANT.md, “What we need to run the same model” and “What the operator needs”, guides the reproducibility record. See [model.md](model.md) for pinned upstream sources, license, hashes and the local evaluation.
