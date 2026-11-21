# Financial Reports Generator

Built by [VisionQuantech](https://visionquantech.com) — AI agents, apps & tools for small businesses.

Trial-balance / P&L inputs in — a printable report pack out: P&L, balance sheet with the balancing check, cash-flow summary and key ratios.

> No secrets, no external requests, no paid service. Stdlib-only Python server for local runs; the page itself computes everything in the browser, so it also works as a static page.

## Quick start

```bash
python3 app.py            # serves on http://localhost:8000
PORT=9001 python3 app.py  # custom port
```

Open http://localhost:8000, fill in your numbers, and calculate. Or open `index.html` directly from any static host — all compute runs in client-side JavaScript, inputs persist in `localStorage`, and CSV/JSON export downloads locally. Nothing you enter is sent anywhere.

## Inputs

| Field | Format | Notes |
|---|---|---|
| `business_name`, `period` | strings | Optional |
| `pnl` | `{revenue, other_income, cogs, operating_expenses, interest, tax}` | All required, ≥ 0 |
| `balance_sheet` | `{cash, receivables, inventory, other_current_assets, fixed_assets, payables, short_term_loans, long_term_loans, capital, retained_earnings}` | All required, ≥ 0 |
| `cash_flow` | `{operating, investing, financing, opening_cash}` | Net flows; investing/financing may be negative |

## Outputs

P&L (total income, gross profit, operating profit, profit before/after tax, gross and net margin); balance sheet (current/total assets, liabilities, equity, and the assets = liabilities + equity identity check with the difference flagged); cash-flow summary (net change, closing cash, cross-check against balance-sheet cash); key ratios (current ratio, debt-to-equity, margins); print-ready HTML and JSON export.

## Rules used

- Gross profit = revenue − COGS. Operating profit = gross profit + other income − operating expenses. PBT = operating profit − interest. PAT = PBT − tax.
- The balance sheet balances only when |assets − (liabilities + equity)| < 0.01. Any difference is flagged — fix the input entries, not the report.
- Closing cash = opening cash + operating + investing + financing flows, and must match the cash asset on the balance sheet.

## Design generations

Applied the Main Researcher System method (Divergence → Convergence → Validation; Sourced track where tests exist, Heilmeier gate where no benchmark exists). Three generations, no gut-feel picks:

- **Generation 1 — P&L only (Design Thinking prototype).** Revenue and costs in, profit out. Sourced-track verdict: a P&L alone cannot catch a wrong trial balance — failed the Stage-Gate.
- **Generation 2 — balance-sheet identity (First Principles: the one invariant that must hold).** Added the full balance sheet with the assets = liabilities + equity check and the difference flagged. Sourced-track verdict: sim tests cover a balanced sheet, an unbalanced sheet (+100,000) and a cash mismatch.
- **Generation 3 — cash-flow cross-check + print pack (Stage-Gate + production-readiness audit).** Added the cash-flow summary with its own cross-check against balance-sheet cash, print-ready HTML (print stylesheet hides the form), JSON export, client-side JS mirror, localStorage, security headers, escaping. Heilmeier gate: the report adds no judgement — it only assembles and checks numbers the user entered.

## Architecture

```mermaid
flowchart LR
    subgraph Browser["Browser (static page)"]
        UI["index.html form + print view"]
        JS["Client JS report build"]
        LS["localStorage inputs"]
    end
    subgraph Local["Local run (optional)"]
        PY["app.py stdlib server"]
        EN["reports_engine.py"]
        ST["storage.py → data/items.json"]
    end
    UI --> JS
    JS --> LS
    UI -. "POST /api/calc (local only)" .-> PY
    PY --> EN
    PY --> ST
```

## Production-readiness snapshot

| Domain | Status | Evidence |
|---|---|---|
| Functionality | PASS | sim + live tests (see below); client JS verified against the engine in Node |
| Security | PASS | No secrets; no external deps/CDN; all user-rendered output escaped; security headers on every response (`_headers` for the static deploy too); 1 MB body cap; row caps |
| Validation | PASS | Strict input validation in engine and client; bad input returns 400, never a crash |
| Data integrity | PASS | Pure functions over user inputs; saved results capped at 100, newest last |
| Testing | PASS | `test_sim.py` (real maths) + `test_live.py` (real HTTP) + Node client-JS harness |
| Deployment | PASS | Static `index.html` deploys to Cloudflare Pages; `app.py` is the optional local server |
| Cost | PASS | ₹0 — stdlib only, no paid service |

## Files

- `app.py` — stdlib-only HTTP server (`GET /`, `/api/status`, `/api/items`, `/api/item/<id>`, `/api/export/<id>`, `POST /api/calc`, `/api/save`, `/api/delete`)
- `reports_engine.py` — pure logic: `parse_inputs`, `build`, `export_text`
- `index.html` — fully functional standalone page (client-side compute, localStorage, CSV/JSON export)
- `storage.py` — local JSON storage under `data/`
- `test_sim.py`, `test_live.py` — tests (see below)
- `brain.md` — project memory (requirements, architecture, decisions)

## Tests

```bash
python3 test_sim.py   # engine maths, no server
python3 test_live.py  # boots app.py, exercises the real HTTP endpoints
node /tmp/verify_client.js  # client-side JS vs engine (batch harness, run from the batch root)
```

All figures come only from the numbers you enter. Scores and thresholds are labelled as aids / rules of thumb, never as ratings or advice.