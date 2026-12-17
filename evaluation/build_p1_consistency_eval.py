"""
Accuracy of the Project 1 consistency runs (Condition B2) — step 7, 09/12/2026.

Reads the three runs in evaluation/p1_runs/run_<k>.json, the human labels of the evaluated documentation
(docs/evaluation.xlsx, sheet 'Evaluation Project 1') and evaluation/p1_consistency_grades.json, and adds the sheets
'Accuracy per run' and 'Accuracy per column' to evaluation/P1_consistency.xlsx (written by p1_consistency.py analyse).
Same measures as the main evaluation: coverage (named columns / 179), accuracy on the answered ones, overall
(abstentions count 0), dimensions vs facts.

Run from the project root:  python3proj evaluation/build_p1_consistency_eval.py
"""
import json
import re
import statistics as st

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

norm = lambda s: re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()
wb_ev = openpyxl.load_workbook("docs/evaluation.xlsx", read_only=True)
rows = list(wb_ev["Evaluation Project 1"].iter_rows(values_only=True))
hdr = rows[0]
attrs = [dict(zip(hdr, r)) for r in rows[1:] if r[0] and r[4] == "attribute"]
runs = [json.load(open(f"evaluation/p1_runs/run_{k}.json", encoding="utf-8")) for k in (1, 2, 3)]
names = [{(t["table_name"], c["column_name"]): c.get("inferred_business_name") or "" for t in d["tables"]
          for c in t["columns"]} for d in runs]
G = json.load(open("evaluation/p1_consistency_grades.json", encoding="utf-8"))
labels, suspect = G["labels"], G["_suspect_human_labels"]

table = []           # (key, real, original name, original label, [names], [labels])
for e in attrs:
    key = f"{e['table']}.{e['column']}"
    orig, ol = e["agent_column_name"] or "", e["human_label"]
    ns = [n.get((e["table"], e["column"]), "") for n in names]
    if key in labels:
        ls = labels[key]
        for i, n in enumerate(ns):            # same name as the evaluated one: same label, unless flagged
            if norm(n) == norm(orig) and ls[i] != ol and key not in suspect:
                print(f"note: {key} run {i + 1} '{n}' = evaluated name, label {ls[i]} vs human {ol}")
    else:
        assert all(norm(n) == norm(orig) for n in ns), key
        ls = [ol, ol, ol]
    table.append((key, f"{e['real_table']}.{e['real_column']}", orig, ol, ns, ls))
assert len(table) == 179 and set(labels) <= {t[0] for t in table}


def measures(ls, sel=lambda k: True):
    v = [l for (k, *_), l in zip(table, ls) if sel(k)]
    ans = [x for x in v if x is not None]
    return len(ans) / len(v), sum(ans) / len(ans), sum(ans) / len(v), len(v)


is_dim = lambda k: k.startswith("dim_")
cols = {"evaluated (15/10, human labels)": [t[3] for t in table]}
for i in range(3):
    cols[f"run {i + 1} (09/12)"] = [t[5][i] for t in table]

wb = openpyxl.load_workbook("evaluation/P1_consistency.xlsx")
for name in ("Accuracy per run", "Accuracy per column"):
    if name in wb.sheetnames:
        del wb[name]
s = wb.create_sheet("Accuracy per run", 1)
s.append(["Documentation", "Coverage", "Accuracy on answered", "Overall", "Dimensions overall", "Facts overall"])
overall = {}
for name, ls in cols.items():
    c, a, o, _ = measures(ls)
    overall[name] = o
    s.append([name, f"{100 * c:.1f}%", f"{100 * a:.1f}%", f"{100 * o:.1f}%",
              f"{100 * measures(ls, is_dim)[2]:.1f}%", f"{100 * measures(ls, lambda k: not is_dim(k))[2]:.1f}%"])
new = [overall[k] for k in cols if k.startswith("run")]
allv = list(overall.values())
s.append([])
s.append(["Overall, 3 new runs: mean ± sd", f"{100 * st.mean(new):.1f}% ± {100 * st.stdev(new):.1f}"])
s.append(["Overall, all 4 documentations: mean ± sd", f"{100 * st.mean(allv):.1f}% ± {100 * st.stdev(allv):.1f}"])
lab = [t[5] for t in table]
always = sum(1 for ls in lab if all(x == 1 for x in ls))
never = sum(1 for ls in lab if all(x in (0, None) for x in ls))
stable = sum(1 for ls in lab if len({x for x in ls}) == 1)
s.append(["Columns correct in all 3 runs", f"{always}/179 = {100 * always / 179:.1f}%"])
s.append(["Columns wrong (or unresolved) in all 3 runs", f"{never}/179 = {100 * never / 179:.1f}%"])
s.append(["Columns with the same grade in all 3 runs", f"{stable}/179 = {100 * stable / 179:.1f}%"])
s.append([])
s.append(["Method", G["_method"]])
s.append(["Suspect human labels (not changed)", "; ".join(f"{k}: {v}" for k, v in suspect.items())])
for c in s[1]:
    c.font, c.fill = Font(bold=True), PatternFill("solid", fgColor="E7E6E6")
for r in s.iter_rows():
    for c in r:
        c.alignment = Alignment(wrap_text=True, vertical="top")
for col, w in zip("ABCDEF", [42, 16, 20, 14, 18, 14]):
    s.column_dimensions[col].width = w

p = wb.create_sheet("Accuracy per column", 2)
p.append(["anonymised column", "real column", "evaluated name", "human label", "run 1", "label 1", "run 2", "label 2",
          "run 3", "label 3", "your 1", "your 2", "your 3"])
for key, real, orig, ol, ns, ls in table:
    p.append([key, real, orig, ol, ns[0], ls[0], ns[1], ls[1], ns[2], ls[2], None, None, None])
    if len(set(ls)) > 1:
        for c in p[p.max_row]:
            c.fill = PatternFill("solid", fgColor="FFF2CC")
for c in p[1]:
    c.font = Font(bold=True)
for col, w in zip("ABCDEFGHIJ", [34, 40, 26, 8, 26, 8, 26, 8, 26, 8]):
    p.column_dimensions[col].width = w
p.freeze_panes = "A2"
wb.save("evaluation/P1_consistency.xlsx")
for r in s.iter_rows(values_only=True):
    if any(r):
        print(r)
