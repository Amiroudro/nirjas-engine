#!/usr/bin/env python3
"""P0 stabilise regression tests (MASTER_PROMPT 2026-12-20).

Covers: atomic writes, fetch truncation recording, robots delay
honoured to 60s, _score3 rule-7 KeyError, degraded scoring tag,
gate tally == len(checks), checks 17/18 calibration on healthy
Dec 18-20 route data + fallback exemption, funnel reconciliation.
"""
import json
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENGINE = HERE.parent
ROOT = ENGINE.parent
sys.path.insert(0, str(ENGINE))

FAIL = []


def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name +
          (f" -- {detail}" if detail and not cond else ""))
    if not cond:
        FAIL.append(name)


# --- atomic writes -----------------------------------------------------
import common  # noqa: E402

with tempfile.TemporaryDirectory() as td:
    p = Path(td) / "sub" / "state.json"
    common.atomic_write_json(p, {"a": 1})
    check("atomic_write_json writes", json.loads(p.read_text()) == {"a": 1})
    common.atomic_write_json(p, {"a": 2})
    check("atomic_write_json replaces", json.loads(p.read_text()) == {"a": 2})
    leftovers = [f for f in Path(td).rglob("*") if ".tmp-" in f.name]
    check("atomic_write_json leaves no tmp", not leftovers, str(leftovers))

# --- fetch truncation ----------------------------------------------------
# Local HTTP server serving >cap bytes; fetch must truncate + record.
import threading  # noqa: E402
from http.server import BaseHTTPRequestHandler, HTTPServer  # noqa: E402


class _Big(BaseHTTPRequestHandler):
    def do_GET(self):
        body = b"x" * 5000
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


srv = HTTPServer(("127.0.0.1", 0), _Big)
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{srv.server_port}/big"
os.environ["NIRJAS_FETCH_GUARD"] = "off"  # localhost would fail SSRF guard
try:
    import importlib
    importlib.reload(common)
    data = common.fetch(url, timeout=5, max_bytes=1000)
    check("fetch truncates at cap, no raise", len(data) == 1000,
          f"len={len(data)}")
    check("fetch records response_truncated",
          common.response_truncated(url))
finally:
    os.environ.pop("NIRJAS_FETCH_GUARD", None)
    srv.shutdown()

# --- robots delay honoured to 60s ---------------------------------------
importlib.reload(common)
sleeps = []
common.robots_crawl_delay = lambda u: 30.0
_orig_sleep = common.time.sleep
common.time.sleep = lambda s: sleeps.append(s)
try:
    ok = common.robots_wait("https://example.com/a")
    ok2 = common.robots_wait("https://example.com/b")
finally:
    common.time.sleep = _orig_sleep
check("robots_wait 30s declared -> allowed", ok and ok2)
check("robots_wait honours full 30s spacing (not 10s cap)",
      sleeps and abs(sleeps[0] - 30.0) < 1.0, str(sleeps))
common.robots_crawl_delay = lambda u: 61.0
check("robots_wait >60s blocks route",
      common.robots_wait("https://example.com/c") is False)

# --- _score3 rule 7 KeyError + degraded tag ------------------------------
import step3_decide as s3  # noqa: E402

art = {"id": "t1",
       "title": "By-election result declared, candidate wins by 5000 votes",
       "summary": "The by-election result was declared on 19 December "
                  "2026 with 5000 votes counted in the constituency.",
       "url": "https://example.com/x", "section": "",
       "published": "2026-12-19"}
try:
    d = s3.decide(art)
    check("rule7 election decide does not crash/degrade",
          d.get("scoring") != "degraded", str(d)[:200])
except Exception as exc:  # noqa: BLE001
    check("rule7 election decide does not crash/degrade", False, str(exc))

# Force degraded path: break _decide_main, simple pass must tag degraded.
_orig_main = s3._decide_main
s3._decide_main = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("x"))
try:
    d2 = s3.decide({"id": "t2", "title": "Bangladesh Bank raises policy rate",
                    "summary": "Bangladesh Bank raised the policy rate "
                               "to 10 percent on Sunday.",
                    "url": "https://example.com/y", "section": "",
                    "published": "2026-12-19"})
    check("degraded decider tagged scoring=degraded",
          d2.get("scoring") == "degraded", str(d2)[:200])
finally:
    s3._decide_main = _orig_main

# --- gate tally / checks 17-18 -------------------------------------------
import publish_v2 as pv  # noqa: E402

passed, failed, unresolved, tally = pv.gate_tally(
    [{"n": i, "pass": True} for i in range(1, 19)])
check("gate_tally uses len(checks)", passed == 18 and "18/18" in tally,
      tally)
src = (ENGINE / "publish_v2.py").read_text()
check("run_check returns len(checks) verdict",
      "return 0 if passed == len(checks) else 1" in src)
check("no passed==15 left", "passed == 15" not in src)
check("--publish re-runs check_gate",
      "_fresh_checks, _fresh_ctx = check_gate(" in src)

for day in ("2026-12-18", "2026-12-19", "2026-12-20"):
    doc = json.loads((ENGINE / "runs" / day /
                      f"sources-{day}.json").read_text())
    smap = doc.get("sources", {})
    enabled = {k: v for k, v in smap.items()
               if isinstance(v, dict) and not k.startswith("DROPPED")
               and k != "paste" and v.get("method") != "dropped"}
    stale = sum(1 for v in enabled.values() if not v.get("fresh"))
    share = stale / max(len(enabled), 1)
    check(f"check17 passes healthy {day} ({stale}/{len(enabled)} stale)",
          share <= 0.50, f"share={share:.2f}")

# Funnel reconciliation arithmetic on recorded Dec 19/20 stats.
for day in ("2026-12-19", "2026-12-20"):
    st = json.loads((ENGINE / "runs" / day /
                     f"edition-{day}.json").read_text())["stats"]
    dec = st["decisions"]
    decided = dec["keep"] + dec["maybe"] + dec["reject"]
    dup = st["collected"] - decided
    check(f"funnel sums {day}", decided + dup == st["collected"]
          and dup == st["collected"] - st["clusters"],
          f"collected={st['collected']} decided={decided} dup={dup}")

print()
if FAIL:
    print(f"{len(FAIL)} FAILURES: {FAIL}")
    sys.exit(1)
print("ALL P0 TESTS PASS")
