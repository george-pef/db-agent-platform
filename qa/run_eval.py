"""
Runs the Q&A evaluation question set and writes an Excel file — Project 2.

Every question runs on its own fresh thread (qa/runner.py). Data values are
written as TEXT with '.' as the decimal point, so Excel with Greek regional
settings cannot reinterpret 15.6268 as 156268. The file is saved after every
question, so nothing is lost if a run is interrupted.

Usage (from project1/):
  python qa/run_eval.py                                   # all 45, Condition A doc
  python qa/run_eval.py --doc generated_docs/<B2>_documentation.json --label B2
  python qa/run_eval.py --ids 18,37,40                    # only some questions
  python qa/run_eval.py --questions evaluation/qa_gold_crm_dw.json --out my.xlsx

Columns: No | Level | Question | Expected behavior | Status | Answer | Clarifying question |
         Data | Rows | SQL | Grounding | Grounding issues | Gold SQL | Correct (you) | Notes | Seconds
Status: answered | refused | clarify | error
"""
import json
import os
import sys
import time
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from qa.runner import ask, resolve_doc_path

LEVEL = {"simple": "Simple", "join": "Intermediate", "complex": "Complex",
         "ambiguous": "Vague", "unanswerable": "Unanswerable"}
EXPECTED = {"answer": "answer", "clarify": "ask for clarification", "refuse": "refuse"}
HEADERS = ["No", "Level", "Question", "Expected behavior", "Status", "Answer",
           "Clarifying question", "Data", "Rows", "SQL", "Grounding", "Grounding issues",
           "Gold SQL", "Correct (you)", "Notes", "Seconds"]
WIDTHS = [5, 13, 45, 18, 11, 60, 40, 50, 6, 60, 10, 50, 50, 12, 25, 8]
DATA_PREVIEW_ROWS = 20


def _arg(args, name, default=None):
    if name in args:
        i = args.index(name)
        val = args[i + 1]
        del args[i:i + 2]
        return val
    return default


def _new_sheet(label: str):
    wb = Workbook()
    ws = wb.active
    ws.title = f"Q&A {label}"[:31]
    ws.append(HEADERS)
    for i, w in enumerate(WIDTHS, start=1):
        ws.column_dimensions[ws.cell(1, i).column_letter].width = w
        c = ws.cell(1, i)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F4E78")
    ws.freeze_panes = "A2"
    return wb, ws


def _row_for(q: dict, res: dict, seconds: float, with_gold: bool) -> list:
    final = res.get("final")
    data, rows, grounding, issues = "", "", "", ""
    if final is not None and res["status"] == "answered":
        result = getattr(final, "result", None)
        if result is not None and getattr(result, "success", False):
            data = result.preview(max_rows=DATA_PREVIEW_ROWS)      # str(): '.' decimals
            rows = result.row_count
        grounding = "Passed" if getattr(final, "grounding_passed", True) else "Failed"
        issues = "\n".join(getattr(final, "grounding_issues", None) or [])
    return [
        int(q["id"][1:]), LEVEL.get(q.get("category"), q.get("category", "")), q["question"],
        EXPECTED.get(q.get("expected_behavior"), ""), res["status"], res.get("answer", ""),
        res.get("clarifying_question", ""), data, rows, res.get("sql", ""), grounding, issues,
        (q.get("gold_sql") or "") if with_gold else "", "", res.get("error", ""), round(seconds, 1),
    ]


def run_all(graph, questions: list, doc_path: str, out_path: str, label: str,
            with_gold: bool = True) -> str:
    wb, ws = _new_sheet(label)
    for q in questions:
        print(f"\n### {q['id']} — {q['question']}")
        t0 = time.time()
        try:
            res = ask(graph, q["question"], doc_path, on_clarify=None)   # batch: never block
        except Exception as e:                                         # one failure ≠ lost run
            res = dict(status="error", answer="", clarifying_question="", sql="", final=None,
                       error=f"{type(e).__name__}: {e}")
        ws.append(_row_for(q, res, time.time() - t0, with_gold))
        r = ws.max_row
        for col in (6, 7, 8, 10, 12, 13):                               # text + wrap
            cell = ws.cell(r, col)
            cell.number_format = "@"
            cell.alignment = Alignment(wrap_text=True, vertical="top")
        wb.save(out_path)
        print(f"    → {res['status']}")
    return out_path


def main():
    args = sys.argv[1:]
    doc_path, args = resolve_doc_path(args)
    qfile = _arg(args, "--questions", "evaluation/qa_gold_crm_dw.json")
    ids = _arg(args, "--ids")
    label = _arg(args, "--label", os.path.splitext(os.path.basename(doc_path))[0])
    out = _arg(args, "--out", f"evaluation/qa_results_{label}_{datetime.now():%Y%m%d_%H%M}.xlsx")

    questions = json.load(open(qfile, encoding="utf-8"))
    if ids:
        wanted = {int(x) for x in ids.split(",")}
        questions = [q for q in questions if int(q["id"][1:]) in wanted]

    from dotenv import load_dotenv
    load_dotenv()
    os.environ["QA_NO_GOLDEN"] = "1"      # golden examples (cache, few-shot) never influence an evaluation run
    from qa.indexing.index_cache import build_or_load_index
    from qa.graph.qa_workflow import qa_graph, set_index_bundle
    set_index_bundle(build_or_load_index(doc_path))

    # Gold SQL is written for the real schema (Condition A); hide it for other docs.
    with_gold = "_2" not in label and "anon" not in doc_path
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    run_all(qa_graph, questions, doc_path, out, label, with_gold)
    print(f"\n✅ {len(questions)} question(s) → {out}")


if __name__ == "__main__":
    main()
