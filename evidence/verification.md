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

## 15 December review of 4d1405a

The following are excerpts from the additional local checks. Paths to temporary environments and generated tokens are omitted.

- `sha256sum -c SHA256SUMS.txt` printed OK for all nine original files. `git ls-files -s desk counter` showed mode 100755 for both. `git diff --cached --check` produced no errors.
- Docker Desktop initially stopped responding on the Linux engine pipe. `docker desktop start --detach` returned “Starting Docker Desktop” and the server reported linux.
- `python -m pytest -q -p no:cacheprovider --tb=short -k 'duplicate_fields or unreliable_lab or counter_limits'` initially printed “2 failed, 1 passed, 25 deselected”. A repeated ID started a pending order and the ambiguous reply produced confirmed. After implementing the shared decoder, the full suite printed “28 passed in 7.00s”.
- `docker build --network=none --quiet -t nightjar-desk:review .` failed with exit 1 at pip install. A build needs its dependencies available. `docker build --quiet -t nightjar-desk:review .` succeeded with normal build networking. The tests run with networking disabled.
- Added concurrent CLI and HTTP advances. Both suites printed “1 failed, 28 passed”. The test expected two HTTP access logs and found one. In partner/lab.py lines 54–58 a dropped reply closes the connection before response logging. The corrected test checks the original database row and one logged successful retry. The focused rerun printed “1 passed, 28 deselected”.

Final Linux runs used a fresh Python 3.14 virtual environment. WSL supplied pip through a separate wheel on PYTHONPATH. The download ran before the offline install. Docker pip check also warned its cache directory was unwritable, then reported no broken requirements.

```text
python -m pip download -q -r requirements.txt -d "$wheels"
python -m pip install --no-index --find-links "$wheels" -r requirements.txt -q
python -m pip check
No broken requirements found.
python -m pytest -q -p no:cacheprovider --tb=short
29 passed in 7.73s
docker run --rm --network none --read-only --tmpfs /tmp nightjar-desk:review python -m pytest -q -p no:cacheprovider
29 passed in 16.16s
```

Additional Python stdin checks ran against temporary directories, with synthetic values only.

1. A clean checkout of 42027f9 created one order in each simulator mode. Stopped the simulator, replaced the card with an empty one, copied the two closed databases to a fresh directory and called the updated desk's show for every original ID. Restarted the copied lab in full mode and advanced the dropped order. Output was “Restored 3 bookings from 42027f9, resolved pending and verified 3 lab records.” All three retained LUNE at 420 cents. This exercised a controlled restore.
2. Ran configure.main with mocked getpass input. Checked both exact digests and attempted replacement with empty, duplicate and space-containing tokens. Output was “Registry hashes verified. 3 invalid replacements preserved both original entries.”
3. Ran `docker build --quiet -t nightjar-desk:local .` and the procedure in OPERATIONS.md with disposable volumes and a temporary registry. Booked roll-7 for north, checked isolation for south, ran `docker restart`, read roll-7 while the lab was down and booked roll-8. Started the lab and used menu option 7 for roll-8. Output was “UID 10001, two studios, restart, offline lookup, pending and recovery passed.”

These checks cover the working source and container. Packaging and sending the reviewed revision are left to the candidate. The independent first use and other open checks above remain outstanding.

## Notice 1 implementation 0814507

The SHA-256 values from Get-FileHash on both incoming files matched the supplied manifest and their copies in the project. The nine original checksums still passed. The old quote probe printed “None {'lab': 'LUNE', 'cents': 420}”, “ordinary INVALID” and “sealed INVALID” before implementing the new fields.

The first regression run using the updated simulator printed “29 passed in 12.97s”. The expanded suite next printed “45 passed in 29.48s”. Final checks included agent policy disagreement and the six combinations described in model.md.

```text
python -m pytest -q -p no:cacheprovider --tb=short
52 passed in 31.36s
docker build --quiet -t nightjar-desk:notice1 .
docker run --rm --network none --read-only --tmpfs /tmp nightjar-desk:notice1 python -m pytest -q -p no:cacheprovider --tb=short
52 passed in 53.20s
NIGHTJAR_TEST_MODE=real python -m pytest -q -p no:cacheprovider --tb=short tests/test_handoffs.py
11 passed in 17.77s
```

### Earlier snapshot

A Python subprocess harness called the clean d434b52 checkout's ./desk book against the original lab.py with IDs normal, full and drop, each using the corresponding mode. It changed LUNE setup to 900 cents, set DESK_EDITION=2 and used lab_next.py --mode full with the same database. The new desk advanced each job, replayed with explicit ordinary handling, and booked a new sealed job through intake 2. Switching the environment back to intake 1 before the last two advances exercised the saved edition. The original mode, observed state, lab and cents were:

```text
d434b52 normal confirmed
d434b52 full refused
d434b52 drop pending
upgrade normal confirmed LUNE 420
upgrade full refused LUNE 420
upgrade drop confirmed LUNE 420
lab rows [('drop', 1, 420, 0), ('full', 1, 420, 0), ('normal', 1, 420, 0), ('roll-7', 2, 580, 2)]
```

The tuples show ID, edition, cents and polls. The permanent test_original_database_upgrade also exercises simultaneous startup on the previous schema.

### Model setup, failures and recovery

Native Linux setup used the verified GGUF and b8100 tarball outside the repository. `python3 model_tool.py prepare MODEL_DIRECTORY` verified both SHA-256 values. The first serve failed with “make_cpu_buft_list: no CPU backend found”. ldd reported “libgomp.so.1 => not found”. Ran `apt-get download libgomp1` and extracted the local Ubuntu package 16-20260322-1ubuntu1 into a temporary directory with dpkg-deb. Adding its usr/lib/x86_64-linux-gnu directory to LD_LIBRARY_PATH for the server loaded the icelake CPU backend. The Docker model target installs its own libgomp1.

The first examiner prompt returned the label return for every status. Four alternative requests to the local /completion endpoint were compared in confirmed, pending, refused order. Their outputs were [accept, accept, accept], [accept, accept, accept], [accept, return, return], [return, accept, accept]. The third prompt passed the matrix in model.md. These prompts were tuned on the known states.

```text
docker build --target model -t nightjar-model:b8100 .
docker run --rm -v nightjar-model-b8100:/model nightjar-model:b8100 prepare /model
Verified qwen.gguf 74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db
Verified runtime.tar.gz b3904681289ef2e380f9bbe9649a1ade7944b79ac6b05376bdd4505caaa410cd
docker exec -e NIGHTJAR_TEST_MODE=real CONTAINER python -m pytest -q -p no:cacheprovider tests/test_handoffs.py
11 passed in 20.35s
```

The 11 cases rerun the handoff suite with real inference enabled, including API and guard checks. For a separate offline end-to-end run a temporary container used --network none, a read-only root, both data volumes and a separate local model container sharing loopback. It booked a sealed job, advanced twice, sent a case and stopped the model. After restarting the counter, review stopped while the case stayed open. Restarting the model allowed review and the original sender retrieved the receipt. The test also checked that generated tokens were absent from the agent log.

```text
corr send real open
exam review real stopped
exam inbox unused list
exam review real accepted
corr read unused accepted
exam inbox unused list
Offline Docker round trip, model outage, restart and run log verified.
```

Independent human first use, handling of actual film, sustained load, a separate physical offline host and future notice behavior remain unchecked.
