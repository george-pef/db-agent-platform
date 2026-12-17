"""
Project 4 — Baseline run of the dashboard pipeline (before any changes).

Runs a fixed set of dashboard/chart requests through the SAME function the UI
calls (/api/intelligence → social_orchestrator.run_intelligence) and stores
everything needed for a before/after comparison: intent, generated questions,
SQL, rows, chart decision, insight, errors.

Usage (from project root):
  PYTHONPATH=. python3proj evaluation/p4_baseline.py                 # all requests
  PYTHONPATH=. python3proj evaluation/p4_baseline.py --schema crm_dw # one schema
  PYTHONPATH=. python3proj evaluation/p4_baseline.py --ids S1,C3     # some requests
  PYTHONPATH=. python3proj evaluation/p4_baseline.py --label after_phase3
  PYTHONPATH=. python3proj evaluation/p4_baseline.py --set heldout --label phase7   # formal evaluation (22/11)

Output: evaluation/p4_runs/<label>_<timestamp>.json (+ a short summary in the terminal).
"""

import argparse
import json
import os
import sys
import time
from datetime import datetime
from decimal import Decimal

from dotenv import load_dotenv

load_dotenv()

from social.pipeline.social_orchestrator import run_intelligence

# Fixed request set — same requests before/after every phase.
REQUESTS = [
    # social_db
    {"id": "S1", "schema": "social_db", "input": "Give me a dashboard comparing Company 1 with its competitors on sentiment"},
    {"id": "S2", "schema": "social_db", "input": "Full analysis of how brand sentiment evolved over the last months"},
    {"id": "S3", "schema": "social_db", "input": "Dashboard: which topics drive negative sentiment for each brand?"},
    {"id": "S4", "schema": "social_db", "input": "Show me a line chart of the monthly average sentiment score per brand"},
    {"id": "S5", "schema": "social_db", "input": "Quick overview of engagement (likes, replies, retweets) per brand"},
    # crm_dw
    {"id": "C1", "schema": "crm_dw", "input": "Give me a dashboard of customer risk and loan performance"},
    {"id": "C2", "schema": "crm_dw", "input": "Full analysis of transaction volume per channel and month"},
    {"id": "C3", "schema": "crm_dw", "input": "Dashboard of branch performance by region"},
    {"id": "C4", "schema": "crm_dw", "input": "Show me a pie chart of customers per segment"},
    {"id": "C5", "schema": "crm_dw", "input": "Quick overview of customer interactions and their outcomes"},
]

# Phase 7 (22/11) — HELD-OUT set for the formal dashboard evaluation. None of these requests was used during
# development (S1–C5 above) or in the browser tests (Company 1 pricing/quality, digital vs physical, complaints by
# region and channel, topics that hurt/help, monthly sentiment & engagement, legal overdue/costs). They cover
# every chart purpose, a competitor-focused and an own-vs-competitors request, two-dimension requests, a
# derived duration, and one request about data the warehouse does not contain (honesty test, H-C6).
HELDOUT = [
    # social_db
    {"id": "H-S1", "schema": "social_db", "input": "Give me a dashboard of Company 4's performance on social media: posts, engagement and sentiment compared with the other brands"},
    {"id": "H-S2", "schema": "social_db", "input": "Which aspects do customers praise the most for each brand? Show me a dashboard"},
    {"id": "H-S3", "schema": "social_db", "input": "Dashboard of how the share of negative posts changed month by month for each brand"},
    {"id": "H-S4", "schema": "social_db", "input": "How does sentiment differ between our own brand and the competitors across topics? Give me a dashboard"},
    {"id": "H-S5", "schema": "social_db", "input": "Give me a dashboard about the authors: who posts the most, how many followers they have and how they talk about the brands"},
    # crm_dw (schema_1_updated)
    {"id": "H-C1", "schema": "crm_dw", "input": "Give me a dashboard of loan payments: late payments, days late and outstanding balance by product and customer segment"},
    {"id": "H-C2", "schema": "crm_dw", "input": "Dashboard of marketing campaigns: responses, conversions, revenue and cost per campaign type"},
    {"id": "H-C3", "schema": "crm_dw", "input": "Give me a dashboard of account balances by account status and currency"},
    {"id": "H-C4", "schema": "crm_dw", "input": "Dashboard of employee workload: customer interactions handled per department and the satisfaction scores they get"},
    {"id": "H-C5", "schema": "crm_dw", "input": "Give me a dashboard of legal processes by action category: number of processes, cost, outcomes and how long they take to complete"},
    {"id": "H-C6", "schema": "crm_dw", "input": "Dashboard of customer churn and customer lifetime value by segment"},
]
# Phase 7b (25/11) — SECOND held-out set, written after the corrections made on the first one. Run in the UI.
HELDOUT2 = [
    {"id": "G-S1", "schema": "social_db", "input": "Give me a dashboard of how each topic's sentiment evolved month by month"},
    {"id": "G-S2", "schema": "social_db", "input": "Dashboard of Company 2 versus the other brands: share of negative posts, likes per post and the topics people complain about"},
    {"id": "G-S3", "schema": "social_db", "input": "Which brands get the most engagement per post, and does engagement relate to sentiment? Give me a dashboard"},
    {"id": "G-C1", "schema": "crm_dw", "input": "Dashboard of customer interactions by channel: number of interactions, resolution rate, duration and satisfaction"},
    {"id": "G-C2", "schema": "crm_dw", "input": "Give me a dashboard of transactions in 2025: volume and amount by channel category, transaction type and month"},
    {"id": "G-C3", "schema": "crm_dw", "input": "Dashboard of legal processes by law firm: number of processes, overdue share, cost and how long they take to complete"},
    {"id": "G-C4", "schema": "crm_dw", "input": "Give me a dashboard of loan risk: late payment rate by customer segment and product, and the current outstanding balance"},
    {"id": "H-C6", "schema": "crm_dw", "input": "Dashboard of customer churn and customer lifetime value by segment"},
]
SETS = {"dev": REQUESTS, "heldout": HELDOUT, "heldout2": HELDOUT2}

MAX_ROWS_SAVED = 50


def _jsonable(v):
    if isinstance(v, Decimal):
        return float(v)
    if hasattr(v, "isoformat"):
        return v.isoformat()
    return v


def _item(c):
    """v2 item (dashboard.pipeline.DashboardItem) or v1 ChartResult."""
    if hasattr(c, "spec"):
        return {
            "question": c.question, "purpose": c.purpose, "status": c.status, "message": c.message,
            "sql": c.sql, "columns": c.columns, "row_count": len(c.rows),
            "rows": [[_jsonable(v) for v in r] for r in c.rows[:MAX_ROWS_SAVED]],
            "has_chart": c.has_chart, "spec": c.spec, "title": c.title, "insight": c.insight,
            "grounding_passed": c.grounding_passed, "grounding_issues": c.grounding_issues,
            "decision": {"chart_type": (c.spec or {}).get("type", "-")} if c.spec else None,
            "error": c.message if c.status != "answered" else None,
        }
    d = c.decision
    return {
        "question": c.question, "sql": c.sql, "columns": c.columns, "row_count": len(c.rows),
        "rows": [[_jsonable(v) for v in r] for r in c.rows[:MAX_ROWS_SAVED]],
        "has_chart": c.has_chart, "decision": d.model_dump() if d is not None else None, "error": c.error,
    }


def _serialize(req, result, seconds):
    it = result.intent
    dash = getattr(result, "dashboard", None)
    return {
        **req,
        "seconds": round(seconds, 1),
        "intent": it.model_dump() if hasattr(it, "model_dump") else str(it),
        "status": getattr(result, "status", None),
        "text_answer": result.text_answer,
        "error": result.error,
        "dashboard": ({"title": dash.title, "not_available": dash.not_available,
                       "summary": getattr(dash, "summary", []), "period": getattr(dash, "period", None),
                       "plan": dash.plan.model_dump() if dash.plan else None} if dash else None),
        "kpis": [_item(k) for k in getattr(result, "kpis", [])],
        "charts": [_item(c) for c in result.charts],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--schema", help="social_db or crm_dw")
    ap.add_argument("--ids", help="comma-separated request ids, e.g. S1,C3")
    ap.add_argument("--label", default="baseline")
    ap.add_argument("--set", default="dev", choices=sorted(SETS), help="dev (S1–C5) or heldout (Phase 7, H-*)")
    args = ap.parse_args()

    reqs = SETS[args.set]
    if args.schema:
        reqs = [r for r in reqs if r["schema"] == args.schema]
    if args.ids:
        wanted = {i.strip() for i in args.ids.split(",")}
        reqs = [r for r in reqs if r["id"] in wanted]
    if not reqs:
        sys.exit("No requests selected.")

    os.makedirs("evaluation/p4_runs", exist_ok=True)
    out_path = f"evaluation/p4_runs/{args.label}_{datetime.now():%Y%m%d_%H%M}.json"
    results = []

    for req in reqs:
        print(f"\n{'=' * 70}\n[{req['id']}] ({req['schema']}) {req['input']}\n{'=' * 70}")
        t0 = time.time()
        try:
            res = run_intelligence(req["input"], req["schema"], [])
            entry = _serialize(req, res, time.time() - t0)
        except Exception as e:
            entry = {**req, "seconds": round(time.time() - t0, 1), "error": f"CRASH: {e}", "charts": []}
        results.append(entry)
        # Save after every request so a crash does not lose earlier results.
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2, default=str)

    print(f"\n{'=' * 70}\nSUMMARY  →  {out_path}\n{'=' * 70}")
    for e in results:
        intent = e.get("intent", {}).get("intent") if isinstance(e.get("intent"), dict) else "?"
        charts = e.get("charts", [])
        ok = sum(1 for c in charts if c["has_chart"])
        types = ", ".join((c["decision"] or {}).get("chart_type", "-") for c in charts)
        kp = e.get("kpis", [])
        kpi_txt = f"kpis {sum(k.get('status') == 'answered' for k in kp)}/{len(kp)}  " if kp else ""
        print(f"{e['id']:4} {intent or '?':9} {kpi_txt}charts {ok}/{len(charts)}  [{types}]  {e['seconds']}s"
              + (f"  ERROR: {e['error']}" if e.get("error") else ""))


if __name__ == "__main__":
    main()
