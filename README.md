# SGWorks v0.8 — Interactive Operations Simulator

A local web application for Shanti Gulmohar, built on the independently reconstructed v0.7 backend you validated. All 58 original reconstructed tests remain unchanged. 19 new simulator and HTTP tests added (77 total). No external services or account credentials are required.

## Windows quick start

1. Extract this ZIP into a **new folder**, such as E:\SG\SGWorks_v0.8.
2. Double-click `START_SGWORKS.bat` (or open PowerShell in the extracted folder and execute `python .\app.py`).
3. Open **http://localhost:8000** in Chrome or Edge. Leave the server window running.
4. To stop the server, press Ctrl+C in the server window. Your simulation is saved in `sgworks_sim.db`.

If port 8000 is already occupied: `python .\app.py --port 8001`, then open http://localhost:8001. Python 3.10+ is required, no pip installation. The simulation works offline.

## Demonstrate an entire shift

1. Start in Command Centre, the default Home screen. Click Home or the SGWorks logo at any time to return there. The simulation begins at 8:00 AM IST, 28 Dec 2026, with 10 synthetic staff and four scheduled for the current shift. Nobody is checked in.
2. In Resident Simulator, submit the example Water complaint. It is OPEN because no eligible technician is confirmed.
3. In Staff Simulator, check in TECH-01. The case is automatically assigned.
4. Advance the virtual clock +15m, and see the overdue acknowledgement in Automation Monitor.
5. Return to Staff Simulator, select TECH-01, acknowledge the assignment and report what was fixed.
6. In Facility Manager, inspect the resolution. Before closing, try advancing one hour to trigger the manager reminder. Approve closure. The technician becomes available immediately or is allocated the next matching queued complaint.
7. Submit another example complaint. Check in the matching security, housekeeping or gardening staff. Watch the command centre update.
8. In Automation Monitor, try **Lose response** before the first sync. A row appears in the mock sheet, but the outbox shows Retry Due. Advance 15 minutes, select Sync Now and observe that the row is overwritten rather than duplicated.
9. Advance eight hours to the next shift. Staff from the new roster need check-in; staff from the previous shift can check out after any outstanding case is closed. The clock never progresses automatically.

The automatic dispatch engine runs on new complaint intake, check-in, closure, time advance, or explicit Run automatic dispatch. Reminders are scanned on virtual time advance or Scan now. Sheets sync is manually triggered and only writes to a local mock table.

## Key decisions and limitations

- This is a **synthetic local POC**, not a production web application. No identity verification, login, tenant isolation, WhatsApp, real Google Sheets, emergency escalation or network-facing deployment. Do not enter real resident data.
- Synthetic repeating staff roster: three 8-hour shifts each for technicians, security and housekeeping, one daytime gardener. No attendance is inferred from roster; the manager verifies check-in. Checkout is blocked while a case remains assigned. No automated handover, shift-overrun policy, reassignment, cancellation or attendance correction.
- Acknowledgement, resolution and manager-confirmation thresholds use provisional defaults of 15, 120 and 60 minutes respectively (see v0.7 README).
- Fixed-row retry and mock remote writes persist across restarts. All actual writes are SQLite, not Google Sheets. One local browser-user/server is assumed. 
- To start a fresh scenario without touching existing data, stop the server and run `python .\app.py --db second_sim.db`. Use a new unused filename. Do not point the simulator at an existing v0.7 or production database.
- Browser UI is plain HTML/CSS/JS with no build step. HTTP endpoints and assets were tested automatically, and JS syntax checked. A full graphical browser smoke test could not be run in the build environment because its browser executable was unavailable. Please report any UI behavior issues when you run locally.
- Refer to README_v0.7.md for engine-level assumptions. No production integrations are implemented.

## Tests

Run `python -m unittest discover -v` or double-click `RUN_TESTS.bat`. Expected: 77 tests, OK. See test-results.txt for verified results. The earlier `python demo.py` remains usable as a CLI demonstration and is independent of the web simulator.

## Files

- app.py — local HTTP server, JSON API
- simulator.py — virtual clock, persistent synthetic roster, automatic dispatch, mock sync adapter, timeline
- static/index.html, style.css, app.js — five-screen browser interface
- core.py, sync.py, workforce.py, attendance.py, dispatch.py, lifecycle.py, followup.py — retained v0.7 engine
- test_simulator.py, test_web.py — new tests
- test_*.py — retained engine tests

## Vercel hosted demo
Deploy the repository on Vercel (framework: Other). The hosted entrypoint uses the same Python engine, replaying a bounded synthetic action journal in an isolated in-memory SQLite database per request. The browser stores the journal locally, not in a shared cloud database. Refresh keeps progress in that browser; Reset demo clears it. Different devices/users have independent simulations. Maximum 200 actions / 128 KB: reset when the limit is reached. The local Windows mode is unchanged. Do not enter real resident or staff data in the hosted demo; no authentication or production integration is present. No paid database service is required.
