#!/usr/bin/env python3
"""Live-server tests for financial-reports-generator.

Run: python3 test_live.py
Starts app.py on a scratch port, exercises the real HTTP endpoints
(calc / save / list / open / export / delete / status / 400s),
then shuts the server down. No LLM key needed (rule mode).
"""
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
PORT = 8955
URL = "http://127.0.0.1:%d" % PORT

PASSED = 0
FAILED = []


def check(name, cond, extra=""):
    global PASSED
    if cond:
        PASSED += 1
    else:
        FAILED.append("%s %s" % (name, extra))


def req(method, path, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    r = urllib.request.Request(URL + path, data=data, method=method,
                               headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=10) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def _get(d, path):
    cur = d
    for part in path.split("."):
        if isinstance(cur, dict):
            cur = cur.get(part)
        else:
            return None
    return cur


def main():
    env = dict(os.environ, PORT=str(PORT))
    proc = subprocess.Popen([sys.executable, "app.py"], cwd=BASE, env=env,
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                status, _ = req("GET", "/api/status")
                if status == 200:
                    break
            except Exception:
                time.sleep(0.1)
        else:
            check("server boots", False, "no /api/status after 5s")
            return 1
        check("status ok", status == 200)
        status, body = req("GET", "/")
        check("index serves", status == 200 and b"Financial Reports Generator" in body and b"Generate report" in body)
        status, body = req("POST", "/api/calc", {"business_name": "Test Traders", "period": "Apr 2026", "pnl": {"revenue": 1000000, "other_income": 20000, "cogs": 600000, "operating_expenses": 250000, "interest": 30000, "tax": 28000}, "balance_sheet": {"cash": 200000, "receivables": 150000, "inventory": 100000, "other_current_assets": 50000, "fixed_assets": 500000, "payables": 120000, "short_term_loans": 80000, "long_term_loans": 300000, "capital": 400000, "retained_earnings": 100000}, "cash_flow": {"operating": 120000, "investing": -50000, "financing": -20000, "opening_cash": 150000}})
        check("calc 200", status == 200, str(status) + " " + body[:200].decode(errors="replace"))
        j = json.loads(body)
        val = _get(j["result"], "profit_and_loss.profit_after_tax")
        check("calc value profit_and_loss.profit_after_tax == 112000",
              val is not None and abs(val - 112000) < 0.05 if isinstance(val, (int, float)) else val == 112000,
              str(val))
        status, body = req("POST", "/api/calc", {})
        check("bad input 400s", status == 400, str(status))
        status, body = req("POST", "/api/save", {"result": j["result"]})
        check("save 200", status == 200, str(status))
        eid = json.loads(body)["id"]
        status, body = req("GET", "/api/items")
        check("list shows saved", status == 200 and eid.encode() in body)
        status, body = req("GET", "/api/item/" + eid)
        check("open saved", status == 200 and eid.encode() in body)
        status, body = req("GET", "/api/export/" + eid + "?fmt=md")
        check("export md", status == 200 and len(body) > 20)
        status, body = req("GET", "/api/export/" + eid + "?fmt=json")
        check("export json", status == 200)
        status, body = req("GET", "/api/export/" + eid + "?fmt=zzz")
        check("export bad fmt 400s", status == 400)
        status, body = req("POST", "/api/delete", {"id": eid})
        check("delete ok", status == 200)
        status, body = req("GET", "/api/item/" + eid)
        check("deleted gone", status == 404)
        status, body = req("POST", "/api/calc", "not a dict")
        check("non-dict body 400s", status == 400)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
    print("%d passed, %d failed" % (PASSED, len(FAILED)))
    for f in FAILED:
        print("FAIL:", f)
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
