#!/usr/bin/env python3
"""Sim tests for financial-reports-generator (no server). Run: python3 test_sim.py"""
import sys

import reports_engine as E

PASSED = 0
FAILED = []


def check(name, cond, extra=""):
    global PASSED
    if cond:
        PASSED += 1
    else:
        FAILED.append("%s %s" % (name, extra))


def approx(a, b, tol=0.01):
    return a is not None and abs(a - b) <= tol


def balanced(**kw):
    d = {
        "business_name": "Test Traders",
        "period": "Apr 2026",
        "pnl": {"revenue": 1000000, "other_income": 20000, "cogs": 600000,
                "operating_expenses": 250000, "interest": 30000, "tax": 28000},
        # assets: cash 200000 + receivables 150000 + inventory 100000
        #         + other CA 50000 + fixed 500000 = 1000000
        # L+E: payables 120000 + ST loans 80000 + LT loans 300000
        #      + capital 400000 + retained 100000 = 1000000
        "balance_sheet": {"cash": 200000, "receivables": 150000,
                          "inventory": 100000, "other_current_assets": 50000,
                          "fixed_assets": 500000, "payables": 120000,
                          "short_term_loans": 80000, "long_term_loans": 300000,
                          "capital": 400000, "retained_earnings": 100000},
        # closing cash must equal BS cash 200000: opening 150000 + net 50000
        "cash_flow": {"operating": 120000, "investing": -50000,
                      "financing": -20000, "opening_cash": 150000},
    }
    d.update(kw)
    return d


def main():
    r = E.build(E.parse_inputs(balanced()))
    p, b, c = r["profit_and_loss"], r["balance_sheet"], r["cash_flow"]
    check("total income 1020000", p["total_income"] == 1020000.0)
    check("gross profit 400000", p["gross_profit"] == 400000.0)
    check("operating profit 170000", p["operating_profit"] == 170000.0)
    check("PBT 140000", p["profit_before_tax"] == 140000.0)
    check("PAT 112000", p["profit_after_tax"] == 112000.0)
    check("gross margin 40%", approx(p["gross_margin_pct"], 40.0))
    check("net margin 10.98%", approx(p["net_margin_pct"], 112000 / 1020000 * 100), str(p["net_margin_pct"]))
    check("current assets 500000", b["current_assets"] == 500000.0)
    check("total assets 1000000", b["total_assets"] == 1000000.0)
    check("total liab 500000", b["total_liabilities"] == 500000.0)
    check("total equity 500000", b["total_equity"] == 500000.0)
    check("L+E 1000000", b["liabilities_plus_equity"] == 1000000.0)
    check("difference 0", b["difference"] == 0.0)
    check("balances True", b["balances"] is True)
    check("net change 50000", c["net_change_in_cash"] == 50000.0)
    check("closing cash 200000", c["closing_cash"] == 200000.0)
    check("cash matches", c["cash_matches_balance_sheet"] is True)
    check("current ratio 2.5", approx(r["ratios"]["current_ratio"], 2.5))
    check("debt/equity 1.0", approx(r["ratios"]["debt_to_equity"], 1.0))
    check("no flags", r["flags"] == [])
    check("title has business", "Test Traders" in r["title"] and "Apr 2026" in r["title"])
    # unbalanced sheet: cash +100000 -> assets 1100000, diff +100000
    bs = balanced()["balance_sheet"]
    bs["cash"] = 300000
    r2 = E.build(E.parse_inputs(balanced(balance_sheet=bs)))
    check("unbalanced diff 100000", r2["balance_sheet"]["difference"] == 100000.0)
    check("unbalanced flag", r2["balance_sheet"]["balances"] is False)
    check("flag mentions NOT balance", any("does NOT balance" in f for f in r2["flags"]))
    # cash mismatch: opening cash changed
    cf = balanced()["cash_flow"]
    cf["opening_cash"] = 100000
    r3 = E.build(E.parse_inputs(balanced(cash_flow=cf)))
    check("cash mismatch flagged", r3["cash_flow"]["cash_matches_balance_sheet"] is False)
    check("cash diff -50000", r3["cash_flow"]["cash_difference"] == -50000.0)
    check("cash flag present", any("Cash-flow" in f for f in r3["flags"]))
    # loss case
    pnl = balanced()["pnl"]
    pnl["operating_expenses"] = 500000
    r4 = E.build(E.parse_inputs(balanced(pnl=pnl)))
    check("loss PAT negative", r4["profit_and_loss"]["profit_after_tax"] < 0)
    check("loss flagged", any("Net loss" in f for f in r4["flags"]))
    # validation
    for bad, why in [
        (balanced(pnl={"revenue": -1, "other_income": 0, "cogs": 0, "operating_expenses": 0, "interest": 0, "tax": 0}), "negative revenue"),
        (balanced(balance_sheet={"cash": 1}), "missing BS fields"),
        (balanced(cash_flow={"operating": 1}), "missing CF fields"),
        ("nope", "non-dict"),
    ]:
        try:
            E.parse_inputs(bad)
            check("reject: " + why, False, "no ValueError")
        except ValueError:
            check("reject: " + why, True)
    md = E.export_text(r, "md")
    check("export has PAT", "112,000" in md)
    check("export txt BALANCES", "BALANCES" in E.export_text(r, "txt"))
    print("%d passed, %d failed" % (PASSED, len(FAILED)))
    for f in FAILED:
        print("FAIL:", f)
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
