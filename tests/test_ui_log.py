"""
Optional record of /api/intelligence responses (server.py, UI_LOG_DIR, 06/12): with the variable set, each response
is written to a JSON file (so the screenshots of a dashboard and the data graded from it come from the same run);
without it nothing is written. The pipeline is replaced by a fake, no LLM, no DB.

Run:  PYTHONPATH=. python3proj tests/test_ui_log.py
"""
import glob
import json
import os
import sys
import tempfile
from types import SimpleNamespace as NS

from fastapi.testclient import TestClient

import social.pipeline.social_orchestrator as orch

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    ok, fail = ok + bool(cond), fail + (not cond)
    print(("PASS " if cond else "FAIL ") + name + (f"  {info}" if info and not cond else ""))


chart = NS(question="q", purpose="trend", status="answered", message="", sql="SELECT 1", columns=["a"], rows=[(1,)],
           spec={"type": "line"}, title="T", insight="I", grounding_passed=True, grounding_issues=[], has_chart=True)
fake = NS(intent=NS(intent="dashboard", focus="f", explicit_chart_type=None), status="answered", needs_hitl=False,
          text_answer=None, sql=None, dashboard=NS(title="D", not_available=[], summary=[], summary_grounded=True,
                                                   period=None, layout=None), kpis=[], charts=[chart], error=None)
orch.run_intelligence = lambda **kw: fake

import server  # noqa: E402  (after the fake is in place)

client = TestClient(server.app)
with tempfile.TemporaryDirectory() as d:
    os.environ.pop("UI_LOG_DIR", None)
    r = client.post("/api/intelligence", json={"input": "dashboard please", "schema": "crm_dw"})
    check("response unchanged without the variable", r.status_code == 200 and r.json()["charts"][0]["sql"] == "SELECT 1")
    check("nothing written without the variable", not glob.glob(os.path.join(d, "*.json")))
    os.environ["UI_LOG_DIR"] = d
    r = client.post("/api/intelligence", json={"input": "dashboard please", "schema": "crm_dw"})
    files = glob.glob(os.path.join(d, "ui_*.json"))
    check("one file written with the variable", len(files) == 1, files)
    if files:
        saved = json.load(open(files[0], encoding="utf-8"))
        check("file holds the response the UI received", saved == r.json())
    os.environ.pop("UI_LOG_DIR", None)

print(f"\n{ok}/{ok + fail} passed")
sys.exit(1 if fail else 0)
