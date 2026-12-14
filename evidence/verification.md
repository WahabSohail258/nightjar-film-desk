# Verification, initial snapshot

Recorded command and output excerpts. User paths and generated tokens are omitted. Commands ran from the source root unless specified. The Linux checks used a Python 3.14.4 virtual environment in WSL Ubuntu 26.04, followed by a Linux Docker image with Python 3.14.4 and SQLite 3.46.1.

## Baseline and environment

- `git status --short --branch` initially printed `fatal: not a git repository (or any of the parent directories): .git`. Created the baseline with git init and committed the ten supplied files.
- `sha256sum -c SHA256SUMS.txt` printed OK for ASSISTANT.md, COUNTER.md, DESK.md, NOTEBOOK.md, README.md, the two example JSON files, legacy/estimate.py and partner/lab.py.
- `docker version` failed to connect to dockerDesktopLinuxEngine. `docker desktop start --detach` printed “Starting Docker Desktop”. Server OS then printed linux.
- The first WSL virtual environment under /tmp vanished before pip freeze, which printed “No such file or directory”. Recreated it in /var/tmp, froze the versions in requirements.txt and ran `python -m pip check` with the pip wheel on PYTHONPATH. Output was “No broken requirements found.”

## Investigation and implementation

A Python stdin probe imported legacy.estimate.estimate and used the scenarios in investigations.md. Output excerpts follow.

```text
Sample legacy: {'lab': 'MICA', 'cents': 580}
Carla deadline boundary: None
Idris setup-fee ranking: {'lab': 'MICA', 'cents': 1500}
May row order: [{'lab': 'MICA', 'cents': 580}, {'lab': 'LUNE', 'cents': 580}]
Noor capacity: [{'lab': 'MICA', 'cents': 500}, {'lab': 'LUNE', 'cents': 1200}]
```

The replacement desk estimate returned `{"lab": "LUNE", "cents": 420}` for examples/order.json. The reproducible tests are in tests/test_pricing.py.

WSL, `python -m pytest -q -p no:cacheprovider`, with bytecode writes disabled.

```text
AttributeError: 'function' object has no attribute 'client'
6 failed, 17 passed in 1.77s
23 passed in 6.96s
25 passed in 8.88s
```

The first six failures came from an HTTP helper shadowing the module in the tests. Imported HTTPConnection directly. The last run includes two added cases for scripted menu recovery and a same-ID race with different content.

## Packaged installation

Built the initial image with `docker build --quiet -t nightjar-desk:c5eec3e .`. Running the suite with network none and read-only root printed “25 passed in 16.67s”. Used temporary Docker volumes for /state and /lab and a temporary registry. Started the lab via docker exec. UID, readiness and lab health reported `10001`, `{"ok":true}` and `{"status": "open"}`. Sent examples/order.json through `docker exec -i -e DESK_STUDIO=demo nightjar-smoke-2b72335 ./desk book`.

```text
{"id": "roll-7", "format": "35mm", "frames": 120, "due_days": 3, "note": "Please call the front desk on arrival.", "lab": "LUNE", "cents": 420, "state": "confirmed", "message": "Received at the counter."}
```

A Python subprocess harness on Windows ran configure.main with two generated tokens via mocked getpass, checked the hashes and mounted the temporary registry and card read-only. The harness piped the north token followed by menu selections 2, roll-7, 35mm, 120, 3, Call desk, y, 8 to `docker exec -i <container> python clerk.py`. First run and diagnostic retry failed the confirmation assertion. Diagnostic output read “Book at the current rate? [y/N] Cancelled.” The noninteractive pipe also caused a getpass warning about echo. Corrected Windows line ending handling and tested CRLF input.

```text
docker build --quiet -t nightjar-desk:local .
sha256:e26bc0253f5b7714fbd4ffdcfed18ad48e227580eafb327296c2a83ec462d8e7
```

The repeated harness printed “Order roll-7 | CONFIRMED”, “Lab message: \"Received at the counter.\"” and “Mounted registry and clerk booking OK”.

```text
docker run --rm --network none --read-only --tmpfs /tmp nightjar-desk:local python -m pytest -q -p no:cacheprovider
25 passed in 16.53s
docker run --rm --network none --read-only --tmpfs /tmp nightjar-desk:local python -m pytest -q -p no:cacheprovider tests/test_pricing.py -k "carla or idris or may or noor"
4 passed, 13 deselected in 0.02s
```

Tests exercise the real entrypoints, restart and replay against the same simulator database, forced client interruption against a waiting test server, one lab request across 12 concurrent identical submissions, conflicting requests, token withdrawal, health and isolation. The direct simulator database count is test instrumentation only.

## Open checks

Independent first use, restoration from physical storage failure, prolonged load, the operator's external TLS proxy, later snapshot migrations and future model evaluation remain unverified. The lab simulator and a single local Linux installation are the tested environment.
