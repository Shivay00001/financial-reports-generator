#!/usr/bin/env python3
"""Financial Reports Generator engine — pure logic, stdlib only.

Inputs (all from the user):
  business_name (optional), period (e.g. "Apr 2026"), currency note fixed Rs.
  pnl: {revenue, other_income, cogs, operating_expenses, interest, tax}
  balance_sheet: {cash, receivables, inventory, other_current_assets,
                  fixed_assets,
                  payables, short_term_loans, long_term_loans,
                  capital, retained_earnings}
  cash_flow: {operating, investing, financing, opening_cash}
  (cash-flow lines are net flows the user enters.)

Outputs: P&L (gross profit, operating profit, PBT, PAT), balance sheet
with the assets = liabilities + equity identity check (difference flagged),
cash-flow summary (net change, closing cash, and a check against the
cash asset on the balance sheet), key ratios.
"""
import math


def _num(v, name):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise ValueError("%s must be a number" % name)
    if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
        raise ValueError("%s must be finite" % name)
    return float(v)


def _str(v, name, maxlen=200):
    if not isinstance(v, str) or not v.strip():
        raise ValueError("%s must be a non-empty string" % name)
    return v.strip()[:maxlen]


def _section(payload, key, fields):
    sec = payload.get(key)
    if not isinstance(sec, dict):
        raise ValueError("%s must be an object" % key)
    out = {}
    for f in fields:
        if f not in sec:
            raise ValueError("missing field: %s.%s" % (key, f))
        out[f] = _num(sec[f], "%s.%s" % (key, f))
    return out


def parse_inputs(payload):
    if not isinstance(payload, dict):
        raise ValueError("input must be a JSON object")
    pnl = _section(payload, "pnl", ["revenue", "other_income", "cogs",
                                    "operating_expenses", "interest", "tax"])
    bs = _section(payload, "balance_sheet",
                  ["cash", "receivables", "inventory", "other_current_assets",
                   "fixed_assets", "payables", "short_term_loans",
                   "long_term_loans", "capital", "retained_earnings"])
    cf = _section(payload, "cash_flow",
                  ["operating", "investing", "financing", "opening_cash"])
    for sec_name, sec in (("pnl", pnl), ("balance_sheet", bs), ("cash_flow", cf)):
        for k, v in sec.items():
            if v < 0 and k not in ("investing", "financing"):
                # negative costs are not meaningful; negative flows are fine
                if sec_name in ("pnl", "balance_sheet"):
                    raise ValueError("%s.%s must be >= 0" % (sec_name, k))
    name = payload.get("business_name", "")
    if name is not None and not isinstance(name, str):
        raise ValueError("business_name must be a string")
    period = payload.get("period", "")
    if period is not None and not isinstance(period, str):
        raise ValueError("period must be a string")
    return {"business_name": (name or "").strip()[:200],
            "period": (period or "").strip()[:100],
            "pnl": pnl, "balance_sheet": bs, "cash_flow": cf}


def build(inp):
    p, b, c = inp["pnl"], inp["balance_sheet"], inp["cash_flow"]
    gross_profit = p["revenue"] - p["cogs"]
    operating_profit = gross_profit + p["other_income"] - p["operating_expenses"]
    pbt = operating_profit - p["interest"]
    pat = pbt - p["tax"]
    total_income = p["revenue"] + p["other_income"]
    pnl = {"total_income": total_income, "gross_profit": gross_profit,
           "operating_profit": operating_profit,
           "profit_before_tax": pbt, "profit_after_tax": pat,
           "gross_margin_pct": (gross_profit / p["revenue"] * 100.0) if p["revenue"] else None,
           "net_margin_pct": (pat / total_income * 100.0) if total_income else None}
    current_assets = b["cash"] + b["receivables"] + b["inventory"] + b["other_current_assets"]
    total_assets = current_assets + b["fixed_assets"]
    current_liab = b["payables"] + b["short_term_loans"]
    total_liab = current_liab + b["long_term_loans"]
    total_equity = b["capital"] + b["retained_earnings"]
    liab_equity = total_liab + total_equity
    diff = total_assets - liab_equity
    balances = abs(diff) < 0.01
    bs = {"current_assets": current_assets, "fixed_assets": b["fixed_assets"],
          "total_assets": total_assets, "current_liabilities": current_liab,
          "long_term_loans": b["long_term_loans"],
          "total_liabilities": total_liab, "total_equity": total_equity,
          "liabilities_plus_equity": liab_equity, "difference": diff,
          "balances": balances}
    net_change = c["operating"] + c["investing"] + c["financing"]
    closing_cash = c["opening_cash"] + net_change
    cash_diff = closing_cash - b["cash"]
    cash_matches = abs(cash_diff) < 0.01
    cf = {"net_change_in_cash": net_change, "closing_cash": closing_cash,
          "balance_sheet_cash": b["cash"], "cash_difference": cash_diff,
          "cash_matches_balance_sheet": cash_matches}
    ratios = {
        "current_ratio": (current_assets / current_liab) if current_liab else None,
        "debt_to_equity": (total_liab / total_equity) if total_equity else None,
        "gross_margin_pct": pnl["gross_margin_pct"],
        "net_margin_pct": pnl["net_margin_pct"],
    }
    flags = []
    if not balances:
        flags.append("Balance sheet does NOT balance: assets exceed liabilities + equity by Rs.%s (check your entries)." % format(round(diff, 2), ",.2f") if diff > 0 else
                     "Balance sheet does NOT balance: liabilities + equity exceed assets by Rs.%s (check your entries)." % format(round(-diff, 2), ",.2f"))
    if not cash_matches:
        flags.append("Cash-flow closing cash (Rs.%s) does not match balance-sheet cash (Rs.%s) — difference Rs.%s." % (
            format(round(closing_cash, 2), ",.2f"), format(round(b["cash"], 2), ",.2f"),
            format(round(cash_diff, 2), ",.2f")))
    if pat < 0:
        flags.append("Net loss for the period: Rs.%s." % format(round(-pat, 2), ",.2f"))
    title = "Financial Reports — %s" % (inp["business_name"] or "Your Business")
    if inp["period"]:
        title += " (%s)" % inp["period"]
    return {
        "title": title,
        "business_name": inp["business_name"], "period": inp["period"],
        "profit_and_loss": pnl, "balance_sheet": bs, "cash_flow": cf,
        "ratios": ratios, "flags": flags,
        "footnotes": [
            "Every figure comes only from the trial-balance / P&L inputs you entered; nothing is estimated.",
            "Balance-sheet identity checked: total assets must equal total liabilities + total equity. Any difference is flagged above — fix the input entries, not the report.",
            "Cash-flow closing cash is opening cash plus operating, investing and financing flows, and is cross-checked against the cash asset on the balance sheet.",
        ],
    }


def _inr(v):
    return "Rs.%s" % format(round(v, 2), ",.2f")


def export_text(r, fmt):
    p, b, c = r["profit_and_loss"], r["balance_sheet"], r["cash_flow"]
    lines = [r["title"], "",
             "PROFIT & LOSS",
             "Total income: %s" % _inr(p["total_income"]),
             "Gross profit: %s" % _inr(p["gross_profit"]),
             "Operating profit: %s" % _inr(p["operating_profit"]),
             "Profit before tax: %s" % _inr(p["profit_before_tax"]),
             "Profit after tax: %s" % _inr(p["profit_after_tax"]),
             "",
             "BALANCE SHEET",
             "Total assets: %s" % _inr(b["total_assets"]),
             "Total liabilities + equity: %s" % _inr(b["liabilities_plus_equity"]),
             "Difference: %s — %s" % (_inr(b["difference"]), "BALANCES" if b["balances"] else "DOES NOT BALANCE"),
             "",
             "CASH FLOW",
             "Net change in cash: %s" % _inr(c["net_change_in_cash"]),
             "Closing cash: %s" % _inr(c["closing_cash"]),
             "Cash matches balance sheet: %s" % ("yes" if c["cash_matches_balance_sheet"] else "NO")]
    for f in r["flags"]:
        lines.append("FLAG: " + f)
    if fmt == "md":
        return "# " + r["title"] + "\n\n" + "\n".join(lines[1:]) + "\n"
    return "\n".join(lines) + "\n"
