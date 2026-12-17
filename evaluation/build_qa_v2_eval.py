"""
Option β (05/12): Q&A evaluation of A, C and B2 with the same code and the same-pipeline documentation.
Grades: evaluation/qa_v2_grades.json (mine; Georgios checks in 'your_label').

  PYTHONPATH=. python3proj evaluation/build_qa_v2_eval.py  ->  evaluation/QA_evaluation_v2_same_code.xlsx
  PYTHONPATH=. python3proj evaluation/build_qa_v2_eval.py evaluation/qa_final_grades.json evaluation/QA_evaluation_FINAL.xlsx
"""
import json
import sys

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

GRADES = sys.argv[1] if len(sys.argv) > 1 else "evaluation/qa_v2_grades.json"
OUT = sys.argv[2] if len(sys.argv) > 2 else "evaluation/QA_evaluation_v2_same_code.xlsx"
PREFIX = {"dev": "", "heldout": "H", "heldout2": "G"}
LEVELS = ("Simple", "Intermediate", "Complex")


def main():
    g = json.load(open(GRADES))
    wb = openpyxl.Workbook()
    summ = wb.active; summ.title = "Summary"
    summ.append(["Run", "Set", "Simple", "Intermediate", "Complex", "EX strict", "EX lenient", "Clarify", "Refuse"])
    for name, run in g["runs"].items():
        rows = list(openpyxl.load_workbook(run["file"]).active.iter_rows(values_only=True))[1:]
        ws = wb.create_sheet(name[:31])
        ws.append(["No", "Level", "Question", "Expected", "Status", "Answer", "Correct", "Notes", "your_label"])
        t = {}
        for r in rows:
            no = f"{PREFIX[run['set']]}{r[0]}"
            wrong = run["wrong"].get(no)
            len_ = no in run.get("lenient", [])
            ok = 0 if wrong else 1
            ws.append([no, r[1], r[2], r[3], r[4], r[5] or r[6], "lenient" if len_ else ok,
                       wrong or run.get("notes", {}).get(no, ""), None])
            s = t.setdefault(r[1], [0, 0, 0]); s[0] += 1; s[1] += ok; s[2] += ok or len_
        for c in ws[1]:
            c.font = Font(bold=True); c.fill = PatternFill("solid", fgColor="E7E6E6")
        for col, w in zip("ABCDEFGHI", (6, 12, 50, 12, 10, 60, 9, 60, 10)):
            ws.column_dimensions[col].width = w
        for row in ws.iter_rows(min_row=2):
            for i in (2, 5, 7):
                row[i].alignment = Alignment(wrap_text=True, vertical="top")
        ans = [t[l] for l in t if l in LEVELS or l.lower() in ("simple", "join", "complex", "intermediate")]
        n, ok, len_ = (sum(v[i] for v in ans) for i in range(3))
        cell = lambda l: f"{t[l][1]}/{t[l][0]}" if l in t else ""
        summ.append([name, run["set"], *(cell(l) for l in LEVELS), f"{ok}/{n} = {ok / n:.1%}", f"{len_}/{n} = {len_ / n:.1%}",
                     cell("Vague"), cell("Unanswerable")])
        print(name, f"EX {ok}/{n} = {ok / n:.1%} (lenient {len_ / n:.1%})", {l: cell(l) for l in t})
    for c in summ[1]:
        c.font = Font(bold=True); c.fill = PatternFill("solid", fgColor="E7E6E6")
    for col, w in zip("ABCDEFGHI", (16, 9, 9, 13, 9, 16, 16, 9, 9)):
        summ.column_dimensions[col].width = w
    wb.save(OUT)


if __name__ == "__main__":
    main()
