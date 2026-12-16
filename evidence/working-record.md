# Initial snapshot, 14 December 2026

1. Read the five supplied documents and traced the sample and three lab modes. Verified the nine original digests, exercised the archived routine with the sample and four complaint scenarios, and preserved the original folder at c430c17.
2. The candidate chose Python with SQLite and a guided terminal menu. The machine had Python 3.14.4 and WSL Ubuntu. Docker Desktop was initially stopped. Chose Linux as the review environment. Used a separate WSL Python environment with pinned dependencies. A temporary environment under /tmp disappeared between WSL sessions, so the replacement went under /var/tmp.
3. At c5eec3e implemented one booking service for both callers. Save original terms before calling the lab. Keep a per-booking OS lock during delivery and rely on the lab's studio and ID deduplication after a crash. A repeated book returns the existing state. Advance retries pending work. Added authenticated GET /desk/bookings for the clerk's lists. Assume a local filesystem shared by processes on one Linux machine. A lab terms mismatch stays pending for operator investigation.
4. At 2b72335 added repeatable notebook cases, command and HTTP integration tests and a non-root image. Fixed a test name collision, checked offline operation and tested the installed executables. See verification.md.
5. At e438636 added registry setup and instructions. A scripted Windows session exposed a carriage return in confirmation input. Fixed input handling and added CRLF coverage. Verified the registry mount and menu booking.
6. This first delivery contains the original brief only. No numbered notice has arrived. Keep the original schema and support existing orders when adding later work. The language model task awaits the notice defining its job. Booking and import have no model dependency. The human first-use trial remains open.

## Submission review, 15 December 2026

7. Reviewed snapshot 42027f9 against the original brief. Split common input checks and the lab client into separate modules. Grouped CLI, counter and pricing tests around their public entry points with shared fixtures. Preserved the supplied package files and root launchers.
8. At 4d1405a the new tests exposed two ambiguous inputs. A repeated order key is now an INVALID request. Duplicate lab outcome fields or a message that cannot be stored as UTF-8 leave a booking pending. These are conservative interpretations of the required field counts and lab authority. The client retries with the saved terms.
9. Rechecked the earlier database with the updated desk, offline execution, a fresh local dependency install and a container restart. Added a project map and native Linux demonstration to OPERATIONS.md. The candidate will package and submit the revision. The independent first-use record is still pending.

## Notice 1, 16 December 2026

10. Checked the two new files against the supplied checksums and reviewed the interface against d434b52. Implementation revision 0814507 preserves both lab programs. The original example card stays usable. A separate sealed example allows MICA for sealed 35mm jobs. An explicit ordinary value is normalized to the earlier five fields so existing retries compare equal.
11. Added a transactional SQLite upgrade which defaults existing bookings to intake 1. Save the intake with the first reservation and persist a ticket before returning it as pending. Repost the original terms only while a ticket is unknown. Poll a stored ticket on advance. An unanswered or malformed response cannot finalize a booking.
12. Kept reviews in their own table. Studio plus message ID identifies a receipt. The registry sets principal and role, with writes serialized before comparing existing content. An examiner is identified by studio and principal, so credential rotation can preserve the inbox. Separate processes communicate over the counter only.
13. The notice gives no rule for accepting a review. For this snapshot an examiner accepts a confirmed booking record and returns pending or refused work for follow-up. A correspondent selects a review request matching handling. The local model is restricted to those decisions, and the desk independently checks permissions. Scripted decision checks guard model mistakes. See model.md for failed prompts and the final measurements.
14. Tested a real upgrade using the prior executable and original simulator, then the new simulator over the same databases. Tested the real model in WSL and an isolated Docker network, including an outage and recovery. One more notice is expected. Independent first use of the finished desk remains open.

### Reply to sales

Thank you for suggesting reel photos and a courier map. Both would need new storage or location data, permission rules and support time. The current budget covers the approved desk changes. We will defer both requests. Please bring the most important clerk or customer use case to the next planning discussion so the owner can weigh its cost and priority.
