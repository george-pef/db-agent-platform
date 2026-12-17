"""
Accuracy of the Project 1 privacy runs (P1_PRIVACY=mask) — step 7b, 10/12/2026. Same 179 attributes and scale as
the main evaluation; the columns whose values were hidden are reported separately.

  B2 (column_N names):  privacy v1 (shape + distinct count)            generated_docs/crm_dw_anonymized_2_private_*
                        privacy v2 (prefixes, counts, formats, type)   generated_docs/crm_dw_anonymized_2_private2_*
                        compared with the 3 consistency runs of 09/12 (same code, values sent to the model)
  Cryptic (ERP names):  privacy v2                                     generated_docs/crm_dw_cryptic_private_*
                        compared with the cryptic documentation of 05/12 (values sent)

Labels: B2 — human label when the name equals the evaluated one, a consistency run's label when it equals that
run's name, the first privacy run's label when it equals its name, otherwise Claude's grade (p1_privacy_grades.json
for v1, p1_privacy2_grades.json for v2). Cryptic — the grade of the 05/12 documentation when the name is the same,
otherwise p1_privacy2_grades.json. Writes evaluation/P1_privacy.xlsx.

Run from the project root:  python3proj evaluation/build_p1_privacy_eval.py
"""
import importlib.util
import json
import re
import statistics as st

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

norm = lambda s: re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()
SHAPE = re.compile(r"^[Aa9\W_]*[Aa9][Aa9\W_]*…?$")
cols_of = lambda p, up=False: {((t["table_name"].upper(), c["column_name"].upper()) if up else
                                (t["table_name"], c["column_name"])): c
                               for t in json.load(open(p, encoding="utf-8"))["tables"] for c in t["columns"]}
rows = list(openpyxl.load_workbook("docs/evaluation.xlsx", read_only=True)["Evaluation Project 1"].iter_rows(values_only=True))
attrs = [dict(zip(rows[0], r)) for r in rows[1:] if r[0] and r[4] == "attribute"]
runs = [cols_of(f"evaluation/p1_runs/run_{k}.json") for k in (1, 2, 3)]
B2 = cols_of("generated_docs/crm_dw_anonymized_2_documentation.json")
V1 = cols_of("generated_docs/crm_dw_anonymized_2_private_documentation.json")
V2 = cols_of("generated_docs/crm_dw_anonymized_2_private2_documentation.json")
CG = json.load(open("evaluation/p1_consistency_grades.json", encoding="utf-8"))["labels"]
G1 = json.load(open("evaluation/p1_privacy_grades.json", encoding="utf-8"))
G2 = json.load(open("evaluation/p1_privacy2_grades.json", encoding="utf-8"))
MAP = json.load(open("evaluation/crm_dw_cryptic.mapping.json", encoding="utf-8"))
C = cols_of("generated_docs/crm_dw_cryptic_documentation.json", up=True)
CP = cols_of("generated_docs/crm_dw_cryptic_private_documentation.json", up=True)
spec = importlib.util.spec_from_file_location("cryptic_eval", "evaluation/build_p1_cryptic_eval.py")
ce = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ce)
ref = list(openpyxl.load_workbook(ce.REF)["Evaluation P1 - Condition A"].iter_rows(values_only=True))[1:]
C_LABEL = {f"{r[0]}.{r[1]}": ce.GRADES.get(i, 1) for i, r in enumerate(ref)}


def hidden(k):
    """True when the first privacy run saw only the shape of the column's values (same data -> same columns)."""
    s = [str(x) for x in V1[k].get("sample_values") or []]
    if any(x.startswith("[Masked for privacy") for x in s):
        return True
    real = [x for x in s if not x.startswith("[")]
    orig = [str(x) for x in B2[k].get("sample_values") or [] if not str(x).startswith("[")]
    return bool(real) and all(SHAPE.match(x) for x in real) and real != orig


def b2_label(k, key, name, e, rl, extra=None, grades=None):
    if norm(name) == norm(e["agent_column_name"]):
        return e["human_label"], "human (evaluated name)"
    for i, r in enumerate(runs):
        if norm(r[k].get("inferred_business_name")) == norm(name):
            return rl[i], f"consistency run {i + 1}"
    if extra and norm(extra[0]) == norm(name):
        return extra[1], "privacy v1"
    return grades[key], "new (Claude)"


table, used1, used2, usedc = [], set(), set(), set()
for e in attrs:
    k, key = (e["table"], e["column"]), f"{e['table']}.{e['column']}"
    real = f"{e['real_table']}.{e['real_column']}"
    rl = CG.get(key, [e["human_label"]] * 3)
    n1, n2 = V1[k].get("inferred_business_name") or "", V2[k].get("inferred_business_name") or ""
    l1, s1 = b2_label(k, key, n1, e, rl, grades=G1["labels"])
    l2, s2 = b2_label(k, key, n2, e, rl, extra=(n1, l1), grades=G2["b2"])
    used1 |= {key} if s1.startswith("new") else set()
    used2 |= {key} if s2.startswith("new") else set()
    ck = tuple(MAP[real].upper().split("."))
    cn, cpn = C[ck].get("inferred_business_name") or "", CP[ck].get("inferred_business_name") or ""
    if norm(cn) == norm(cpn):
        lc, sc = C_LABEL[real], "same as cryptic 05/12"
    else:
        lc, sc = G2["cryptic"][real], "new (Claude)"
        usedc.add(real)
    table.append(dict(key=key, real=real, cryptic=".".join(ck), hidden=hidden(k), rl=rl, runs=[r[k].get("inferred_business_name") for r in runs],
                      n1=n1, l1=l1, s1=s1, n2=n2, l2=l2, s2=s2, cn=cn, lc0=C_LABEL[real], cpn=cpn, lc=lc, sc=sc,
                      note=G2["b2_notes"].get(key, "") if s2.startswith("new") else "", cnote=G2["cryptic_notes"].get(real, "")))
assert len(table) == 179
assert used1 == set(G1["labels"]) and used2 == set(G2["b2"]) and usedc == set(G2["cryptic"]), \
    (set(G1["labels"]) ^ used1, set(G2["b2"]) ^ used2, set(G2["cryptic"]) ^ usedc)
assert sum(t["hidden"] for t in table) == 30


def overall(ls):
    return sum(x for x in ls if x is not None) / len(ls)


subsets = {"All 179 attributes": lambda t: True, "Columns with hidden values": lambda t: t["hidden"],
           "Columns not hidden": lambda t: not t["hidden"], "Dimensions": lambda t: t["key"].startswith("dim_"),
           "Facts": lambda t: t["key"].startswith("fact_")}
pc = lambda x: f"{100 * x:.1f}%"
wb = openpyxl.Workbook()
s = wb.active
s.title = "Summary"
s.append(["Privacy mode of Project 1 (P1_PRIVACY=mask): overall accuracy on the 179 attributes (unresolved = 0)"])
s.append([])
s.append(["Subset", "n", "B2: values sent (3 runs, mean ± sd)", "B2: privacy v1", "B2: privacy v2",
          "Cryptic: values sent (05/12)", "Cryptic: privacy v2"])
for name, f in subsets.items():
    sub = [t for t in table if f(t)]
    ro = [overall([t["rl"][i] for t in sub]) for i in range(3)]
    s.append([name, len(sub), f"{pc(st.mean(ro))} ± {100 * st.stdev(ro):.1f}", pc(overall([t["l1"] for t in sub])),
              pc(overall([t["l2"] for t in sub])), pc(overall([t["lc0"] for t in sub])), pc(overall([t["lc"] for t in sub]))])
s.append([])
cov = lambda key: sum(t[key] is not None for t in table)
s.append(["Coverage (named attributes)", "", "99.4–100%", f"{cov('l1')}/179", f"{cov('l2')}/179",
          f"{sum(t['lc0'] is not None for t in table)}/179", f"{cov('lc')}/179"])
hd = [t for t in table if t["hidden"]]
s.append(["Hidden columns: B2 privacy v2 below / above all 3 B2 runs",
          f"{sum((t['l2'] or 0) < min(x or 0 for x in t['rl']) for t in hd)} / "
          f"{sum((t['l2'] or 0) > max(x or 0 for x in t['rl']) for t in hd)} of {len(hd)}"])
s.append(["Hidden columns: B2 privacy v2 better / worse than v1",
          f"{sum((t['l2'] or 0) > (t['l1'] or 0) for t in hd)} / {sum((t['l2'] or 0) < (t['l1'] or 0) for t in hd)} of {len(hd)}"])
for lab, key in (("B2 privacy v1", "s1"), ("B2 privacy v2", "s2")):
    src = [t[key].split(" (")[0].split(" run")[0] for t in table]
    s.append([f"Labels, {lab}", ", ".join(f"{src.count(x)} {x}" for x in dict.fromkeys(src))])
s.append(["Labels, cryptic privacy v2", f"{sum(t['sc'].startswith('same') for t in table)} same name as the cryptic "
          f"documentation of 05/12, {len(usedc)} new by Claude"])
s.append(["Method", G2["_method"]])
s["A1"].font = Font(bold=True, size=12)
for c in s[3]:
    c.font, c.fill, c.alignment = Font(bold=True), PatternFill("solid", fgColor="E7E6E6"), Alignment(wrap_text=True)
for r in s.iter_rows(min_row=4):
    for c in r:
        c.alignment = Alignment(wrap_text=True, vertical="top")
for col, w in zip("ABCDEFG", [44, 6, 20, 14, 14, 18, 16]):
    s.column_dimensions[col].width = w

YELLOW = PatternFill("solid", fgColor="FFF2CC")
p = wb.create_sheet("B2 per column")
p.append(["anonymised column", "real column", "hidden", "B2 runs (names)", "B2 run labels", "privacy v1 name", "v1 label",
          "v1 source", "privacy v2 name", "v2 label", "v2 source", "note", "your v1", "your v2"])
for t in table:
    p.append([t["key"], t["real"], "yes" if t["hidden"] else "", " | ".join(t["runs"]), str(t["rl"]), t["n1"], t["l1"],
              t["s1"], t["n2"], t["l2"], t["s2"], t["note"], None, None])
    if t["hidden"]:
        for c in p[p.max_row]:
            c.fill = YELLOW
q = wb.create_sheet("Cryptic per column")
q.append(["real column", "cryptic column", "hidden", "name, values sent (05/12)", "label 05/12", "name, privacy v2",
          "privacy label", "source", "note", "your label"])
for t in table:
    q.append([t["real"], t["cryptic"], "yes" if t["hidden"] else "", t["cn"], t["lc0"], t["cpn"], t["lc"], t["sc"], t["cnote"], None])
    if t["hidden"]:
        for c in q[q.max_row]:
            c.fill = YELLOW
for sh, widths in ((p, [32, 38, 7, 50, 14, 26, 8, 20, 26, 8, 20, 40]), (q, [38, 22, 7, 30, 8, 30, 8, 20, 40])):
    for c in sh[1]:
        c.font = Font(bold=True)
    for i, w in enumerate(widths):
        sh.column_dimensions[openpyxl.utils.get_column_letter(i + 1)].width = w
    sh.freeze_panes = "A2"
wb.save("evaluation/P1_privacy.xlsx")
for r in s.iter_rows(min_row=3, values_only=True):
    if any(r) and r[0] != "Method":
        print([x for x in r if x not in (None, "")])
print("hidden columns, v1 -> v2:", ", ".join(f"{t['real'].split('.')[1]} {t['l1']}->{t['l2']}" for t in hd if t["l1"] != t["l2"]))
