# Nightjar operator and clerk guide

## Project map

| Location | Purpose |
| --- | --- |
| `desk` and `counter` | Executables for the import job and the loopback HTTP service |
| `clerk.py` and `configure.py` | Terminal menu and operator registry setup |
| `correspondent` and `examiner` | Separate authenticated clients for sending and reviewing a case |
| `model_tool.py` | Fetch, verify and serve the local language model |
| `nightjar/` | Shared input validation, pricing, booking storage, lab client and API |
| `examples/`, `legacy/`, `partner/` | Supplied examples, archived estimator and lab simulator |
| `tests/` | Pricing investigations, CLI and counter tests, plus shared fixtures |
| `evidence/` | Working record, AI use, verification, investigations, first use, sources and release note |

Read README.md together with NOTICE-1.md. For a repeatable check, run the two Docker commands below from the project root. The tests use a deterministic model stand-in, disposable credentials, temporary rate cards and separate databases. See **Agent handoff** for the real-model check.

## Upgrading from the first snapshot

Stop the earlier desk, counter and simulator before opening their data with this revision. Preserve a paired backup of the two stopped databases and the old registry. Keep the same state volume, lab database and lab port. If an old container named `nightjar` exists, stop it and give it a different name with `docker rename nightjar nightjar-previous` before creating its replacement. Run the new simulator below against that same database. Avoid running the earlier code on upgraded data.

The desk upgrades SQLite on first access. All previous jobs are ordinary and keep intake 1, including jobs that lost their first reply. Set `DESK_EDITION=2` to use tickets for new bookings. Unset or 1 selects the original intake. A saved job always uses its original intake and terms. On migration failure, check storage permissions and free space, then restart. For rollback, use the paired backup and reconcile later work first.

## Start on Windows with Docker Desktop

Use Linux containers. Open PowerShell in the project folder containing the Dockerfile. The build needs the Python image and pinned packages available in Docker's cache or through a package registry. The installed system runs entirely on loopback. The same two commands work in a Linux shell.

```powershell
docker build -t nightjar-desk:local .
docker run --rm --network none --read-only --tmpfs /tmp nightjar-desk:local python -m pytest -q -p no:cacheprovider
```

To move the built image to an offline Linux machine use `docker save -o nightjar.tar nightjar-desk:local` and then `docker load -i nightjar.tar` there. Keep the image outside the source ZIP.

### Configure two studios

Run once for a fresh setup. Use four distinct random printable ASCII tokens without spaces. The hidden prompts are for the north and south clerks, north correspondent `letters-one` and north examiner `review-one`, in that order. Store them privately with their respective operators. Only digests go into the registry.

```powershell
$configDir = Join-Path $env:LOCALAPPDATA 'NightjarNotice1'
New-Item -ItemType Directory -Path $configDir -ErrorAction Stop
Copy-Item examples/sealed-card.json (Join-Path $configDir 'card.json')
python configure.py $configDir --agents
```

For an upgrade, use the previous configuration directory instead. Preserve the clerk identities and current rate card. Add the two agent entries to the existing registry using distinct principals and SHA-256 digests as in COUNTER.md. Running `configure.py` replaces the entire registry. Use `--agents` and re-enter the original clerk tokens to retain the two demo clerks. Add `"sealed": true` only to approved rate-card rows.

### Start the counter and simulator

```powershell
docker run -d --name nightjar --network none --read-only --tmpfs /tmp -e DESK_EDITION=2 --mount "type=bind,source=$configDir,target=/config,readonly" --mount type=volume,source=nightjar-state,target=/state --mount type=volume,source=nightjar-lab,target=/lab nightjar-desk:local
docker exec -d nightjar python partner/lab_next.py --db /lab/lab.sqlite --port 8765
docker exec nightjar python -c "import urllib.request as u; print([u.urlopen('http://127.0.0.1:'+p,timeout=3).read().decode() for p in ('8766/live','8766/ready','8765/health')])"
docker exec -it nightjar python clerk.py
```

Expect two responses with `ok` true and the lab reporting `open`. The counter is the foreground process in the container. The simulator has its own database. For the shared installation, place the operator's TLS proxy in the same network namespace as the loopback counter. The local demonstration uses the terminal inside the container.

## Clerk shift

1. Start with `docker exec -it nightjar python clerk.py`. Paste your assigned token at the hidden prompt.
2. Choose **1** to estimate. For a practice job enter `roll-7`, `35mm`, `120`, `3` and an optional note. Expect LUNE, 420 cents on the example card. An estimate reserves nothing.
3. Choose **2** to book. Enter the job again and confirm with **y**. The current card applies at booking. Record the ID, lab, booked price and status.
4. Choose **3** with the same ID to look it up later. **4**, **5**, and **6** list your studio's confirmed, pending and refused jobs. **8** exits.
5. If the screen closes or a reply is lost, reopen and use **3**. For pending jobs use **7** with the original ID. After four attempts with a healthy lab, report any unresolved job to the operator. Keep using the original ID to avoid a second charge. A refusal is final. For a conflict, look up the original job and compare the details.
6. Notes and lab messages appear as quoted text with control characters escaped. The status line tells you the outcome.
7. For a sealed reel choose **9** for an estimate or **10** to book. Use a fresh ID and the same sample details. With the sealed sample card, only MICA qualifies at 580 cents. Ordinary jobs can still use LUNE. Switching handling on an existing ID causes a conflict.
8. On intake 2 the first reply is a ticket. Use **7** with the same ID. The simulator's first poll is pending, then the next poll returns its decision. A dropped first reply can require another refresh to recover the ticket. A clerk lookup never polls.

## Agent handoff

The demo assumes a saved north booking called `roll-7`. The counter can run independently of both agents and the model. For a deterministic rehearsal, skip the model setup and insert `--mode stand-in` immediately after each program name. Real mode is the default.

### Prepare the local model once

On Linux x86-64 or Docker Desktop using Linux containers, prepare these assets with network access before the offline run. The separate named volume holds the model, embedded tokenizer and runtime. Transfer the image and prepared volume separately when moving to an offline host. Versions, hashes, hardware and evaluation are in [the model record](evidence/model.md).

```powershell
docker build --target model -t nightjar-model:b8100 .
docker run --rm -v nightjar-model-b8100:/model nightjar-model:b8100 prepare /model
```

With the counter running, share its isolated loopback network. Wait for the log to say the model has loaded.

```powershell
docker run -d --rm --name nightjar-ai --network container:nightjar --read-only --tmpfs /tmp -v nightjar-model-b8100:/model:ro nightjar-model:b8100
docker logs --tail 12 nightjar-ai
docker exec -e NIGHTJAR_TEST_MODE=real nightjar python -m pytest -q -p no:cacheprovider tests/test_handoffs.py
```

The tests use their own temporary counter, registry and data. Stop the model with `docker stop nightjar-ai` before stopping or restarting its counter. Start it again with the same run command after restarting the counter.

### Send, find, decide and read

Each command below is a new process. Enter the correspondent token for the first and last commands. Use the examiner token for the middle two. Each client also accepts `--token-file PATH` before the action for a separately mounted private credential.

```powershell
docker exec -it nightjar ./correspondent send m-1 roll-7 review-one
docker exec -it nightjar ./examiner inbox
docker exec -it nightjar ./examiner review m-1
docker exec -it nightjar ./correspondent read m-1
docker exec nightjar tail -n 10 /state/agent-runs.jsonl
```

The examiner's inbox lists unanswered messages in ID order. Reviewing reads the booking under the examiner's own token. The demo policy accepts a confirmed record and returns a pending or refused one for follow-up. This only changes the receipt. To request another check after the booking changes, use a fresh message ID.

If a program stops, check the run log for its message ID. An examiner can use `inbox` and the sender can use `read` even while the model is down. A clerk can also POST the message ID to `/handoffs/read` in the same studio. For an open message, restore the model and retry the same review. If the send failed before a receipt appeared, retry the original send with the same ID, booking and examiner. For a conflict, inspect the existing receipt before proceeding. Model disagreement requires human review. An operator can use the examiner's authorized review route to submit a considered decision. Keep tokens out of logs.

The per-process log records the action, message ID, selected model on inference, and outcome. `unused` means the action completed or stopped before inference. Outside Docker set `DESK_AGENT_LOG` to a private writable file for each operator. The default is `~/.nightjar-runs.jsonl`.

## Stop, restart and recover

Stop with `docker stop nightjar`. Use `docker start nightjar` to resume, then repeat the simulator start and health check above. The two named volumes hold separate persistent databases. A counter restart also stops the simulator started via docker exec.

- To withdraw or rotate access, remove the matching identity or replace its SHA-256 digest in the mounted registry. Retain the principal so outstanding messages stay accessible. Restart the container and simulator, then check that the previous token is rejected and the replacement works. The service loads identities at startup.
- Replace the mounted card atomically. Saved bookings retain their original terms. Monitor `docker logs nightjar`, the three health checks and the pending list.
- A missing live response indicates the counter process needs attention. For ready status 503, check the registry, card and state volume permissions. Restore valid configuration and restart after registry repairs.
- If only the lab health check fails, keep serving saved jobs. Restart the lab with its original volume. Refresh pending jobs using **7**. For repeated lab HTTP 409, investigate the original terms and database pairing before taking further action.
- For backups stop writes and stop the container. Snapshot both named volumes together and keep a copy of the configuration separately. For damaged storage, preserve the damaged volumes, restore a matching pair into fresh volumes and check known IDs before reopening. Reconcile work since the backup with the lab. Starting with empty storage can lose the record of a billable order.

## Import and Linux review

The image runs as UID 10001. Root executables are `/app/desk` and `/app/counter`. Supply the environment from DESK.md and COUNTER.md, with writable persistent state and temporary storage. The launcher controls DESK_STUDIO for each trusted import process. A PowerShell example reads the same north studio data as the clerk.

```powershell
Get-Content -Raw examples/order.json | docker exec -i -e DESK_STUDIO=north nightjar /app/desk estimate
'{"id":"roll-7"}' | docker exec -i -e DESK_STUDIO=north nightjar /app/desk show
```

On Linux with Python 3.14 and venv, the equivalent local checks are below. Use a local Linux filesystem for DESK_STATE. All workers must share the same directory and support file locking. Keep the installed code read-only for the service account.

```sh
chmod +x desk counter correspondent examiner
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
sha256sum -c SHA256SUMS.txt
python -m pytest -q -p no:cacheprovider
```

For offline pip installation, mirror the wheels for Linux and Python 3.14 in advance with `python -m pip download -r requirements.txt -d /path/to/wheels` and add `--no-index --find-links /path/to/wheels` to pip install. The CLI itself uses only the standard library. Operational failures return UNAVAILABLE with exit 1 or HTTP 503. The clerk list uses authenticated `GET /desk/bookings` and returns a bookings array for that studio.

For a native Linux demonstration, activate the environment above and run these commands as an ordinary user in a fresh shell. Keep this shell open. The last command launches the counter in the foreground.

```sh
export DESK_STATE="$(mktemp -d)"
export DESK_IDENTITIES="$DESK_STATE/identities.json"
export DESK_CATALOG="$PWD/examples/sealed-card.json"
export DESK_EDITION=2
export DESK_PARTNER=http://127.0.0.1:8765 DESK_HTTP_PORT=8766
python configure.py "$DESK_STATE" --agents
python partner/lab_next.py --db "$DESK_STATE/lab.sqlite" --port 8765 &
lab_pid=$!
./counter
```

From another terminal in the project root run `python3 clerk.py` and follow **Clerk shift**. Press Ctrl+C in the first terminal to stop the counter and run `kill "$lab_pid"` to stop the simulator. To resume that demonstration, reuse the same directory and environment. For persistent installations, use dedicated storage for each database as shown in the container setup.

## Revisions

Verify the separate archive checksum with `Get-FileHash -Algorithm SHA256` or `sha256sum`. From the extracted folder run `git clone history.bundle ../nightjar-history` to review the original package and subsequent commits. Compare `git -C ../nightjar-history rev-parse --short HEAD` with the supplied revision identifier.
