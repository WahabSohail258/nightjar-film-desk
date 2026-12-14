# Sources and observations

The supplied documents and code are versioned by baseline commit c430c17. SHA256SUMS.txt identifies the individual originals.

- README.md, “What the owner wants”, “How the work proceeds”, “Use by someone else” and “What to send back” define the clerk tasks, snapshots, trial and evidence.
- DESK.md, “Orders”, “The rate card”, “Booking”, “Replies”, “The lab” and “The review machine” define the CLI, accepted data, retry rules and deployment target. The tests exercise the sample price, boundary cases, persisted state, isolation and lab outcomes.
- COUNTER.md, “Who is calling”, “Routes” and “Running it” define identity, health and installation. Verified token withdrawal on restart, access boundaries, size checks, health responses and an offline non-root container.
- NOTEBOOK.md and legacy/estimate.py lines 2–11 supply the four complaints and historical algorithm. See investigations.md for the observations and constructed cases.
- partner/lab.py lines 45–60 and 62–73 implement duplicate recognition, commits before dropped replies and lab modes. The drop test retries after restarting the simulator with its original database.
- ASSISTANT.md, “Where it runs” and “What the operator needs” define future local model operation. Model work awaits the next notice.

Design choices about locking and recovery were checked experimentally with SQLite 3.46.1 and Python 3.14.4 on Linux. See verification.md for limits.
