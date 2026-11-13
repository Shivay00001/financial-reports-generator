# brain.md — Financial Reports Generator

## Project requirements
P&L + balance-sheet + cash-flow inputs in; printable report pack out: P&L, balance sheet with assets = liabilities + equity check, cash-flow summary with closing-cash cross-check, key ratios. Print-ready HTML + JSON export.

## Current architecture
- `app.py` — stdlib-only HTTP server (same pattern as the other free-ai-apps).
- Engine module — pure logic (`parse_inputs`, `build`, `export_text`); no I/O, no secrets, no external deps.
- `index.html` — fully functional standalone page: all compute in client-side JS (mirror of the engine), localStorage persistence, CSV/JSON export, no CDN.
- `storage.py` + `data/items.json` — local saved results, capped at 100.
- `test_sim.py` (engine maths) + `test_live.py` (real HTTP) + Node client-JS harness.
reports_engine.py: parse_inputs (3 sections), build (P&L chain, BS identity, cash-flow cross-check), export_text.

## Current state / progress
- Built, sim-tested, live-tested, client-JS verified. Private GitHub repo + Cloudflare Pages deploy: see final batch report (coordinator's tracker).
- Balance is checked with tolerance 0.01. A difference is flagged with the exact rupee amount; the report never silently adjusts inputs to balance.

## Important decisions
- Print stylesheet hides the form; the report card prints clean.
- Security: all user-rendered output escaped; security headers on every response; 1 MB body cap; row caps on all lists; no secrets anywhere.
- Scores/thresholds are labelled as aids / rules of thumb, never as ratings or advice.
- Never break existing code: engine changes are verified by re-running test_sim.py + test_live.py in the same run.
