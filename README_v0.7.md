# SGWorks POC v0.7 — reconstructed release

**NEXUS / SGWorks, 24 December 2026 scope.** Reconstructed on 28 December 2026 from the historical founder briefing summaries. The original ZIP/source bytes and original individual test implementations were not accessible. This is a new, independently runnable implementation of the recovered cumulative scope with 58 newly authored tests, not a byte-for-byte restoration. Field names, interfaces, routing defaults and exact test cases are reconstruction choices.

## Run locally

Python 3.10+; standard library only; no API credentials or dependencies. Extract to a folder, open a terminal in that folder:

```sh
python -m unittest discover -v
python demo.py
```

Use `python3` if required by your system. The demo and tests use temporary SQLite files and synthetic staff; no residents are contacted and no external data is written. See test-results.txt and demo-results.txt for the actual run.

## Cumulative release map

| Historical release | Recovered capability | Reconstructed module | Tests added | Cumulative |
|---|---|---|---:|---:|
| 0.1 | Registration, permissions, audit, duplicate prevention | core.py | 8 | 8 |
| 0.2 | Durable fixed-row Sheets retry queue | sync.py | 6 | 14 |
| 0.3 | Roster vs attendance, timezone-aware shifts, availability | workforce.py | 12 | 26 |
| 0.4 | Persistent verified attendance, replacement and checkout | attendance.py | 9 | 35 |
| 0.5 | Attendance-confirmed dispatch and acknowledgement | dispatch.py | 9 | 44 |
| 0.6 | Report resolution, manager confirmation, closure, release | lifecycle.py | 8 | 52 |
| 0.7 | Persistent deduplicated overdue reminders | followup.py | 6 | 58 |

## Workflow and data

1. Register a complaint with a stable upstream event ID, reporter, category, location and description. Replays return the original case; conflicting payloads are rejected. Registration, audit entry and outbox reservation are one transaction.
2. Staff and shift records are stored separately. A roster does not imply attendance. Manager-verified check-in activates availability for the shift. A replacement must have the same function. UTC timestamps are used internally; pass timezone-aware datetimes.
3. A manager dispatches to an attendance-confirmed available staff member of the matching function. Candidate ordering is by staff ID; one active case per person. If no candidate is eligible, the case stays OPEN.
4. Assigned staff acknowledge and then report a resolution; the manager confirms closure. The reservation remains active until CLOSED. Audited transitions: OPEN → ASSIGNED → ACKNOWLEDGED → MANAGER_PENDING → CLOSED.
5. A follow-up scan persists one reminder per case/type, even across restarts. The scan returns newly created reminders only. Reminders are records, not sent messages.
6. A serial outbox worker writes case snapshots using fixed row numbers and RAW mode. The offline adapter simulates a lost response after commit. Retry overwrites the same row and uses bounded exponential delay. Row 1 is reserved for headers; the dedicated sheet must not be manually sorted, edited or have rows inserted/deleted. The code does not connect to Google Sheets; production adapter should use atomic fixed-range batch writes and confirm the target layout.

## Provisional follow-up policies

| Type | Default (min) | Configurable range | Clock starts |
|---|---:|---:|---|
| ACK_OVERDUE | 15 | 5–60 | Assignment |
| RESOLUTION_OVERDUE | 120 | 30–480 | Assignment |
| MANAGER_CONFIRMATION_OVERDUE | 60 | 15–240 | Resolution report |

Defaults are newly selected within the recovered ranges, not approved SGOA policies. Resolution reminders apply to assigned/acknowledged cases; closed cases are ignored. An old reminder remains stored for audit. Never-dispatched cases, cancellation and repeat/escalating notifications are not implemented.

## Integration and limitations

- Local trusted role/actor parameters are **not** authentication. No API server, production RBAC, tenant isolation, WhatsApp/Google credentials, live notifications or actual Sheet integration.
- Deterministic dispatch routing is provisional: water/electricity/lift/CMRL/misc → technician; parking/package delivery/resident → security; other categories match their own function. Confirm with the facility manager before deployment.
- One process should execute Sheet writes; concurrent remote outbox workers are not supported. Use managed backups and explicit sheet reconciliation before production. The local SQLite update paths use immediate transactions.
- No approval rejection/reopen, reassignment, cancellation, emergency handling, SLA escalation delivery, shift grace windows or production workforce imports. Attendance checkout does not auto-reassign open cases. Direct API use assumes trusted verified identifiers; actual manager and resident identities need authentication before deployment.
- These tests verify the offline behavior, not production readiness, live delivery or integration.

## Next demonstration

Use synthetic cases to show registration → durable row synchronization → attendance confirmation → dispatch → acknowledgement → resolution → manager confirmation → release, including a lost-response retry and the overdue reminders. Obtain approval for category mapping, thresholds, roster and actual integrations before enabling them.
