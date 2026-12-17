"""
Data-steward corrections that persist across regenerations of the documentation (core/overrides.py).

  list   PYTHONPATH=. python3proj tools/steward.py list crm_dw_cryptic
  set    PYTHONPATH=. python3proj tools/steward.py set crm_dw_cryptic M_CUST ATTR2 --name "Customer Type" \
             --description "Individual or Corporate customer." --reason "ATTR2 holds the customer type"
  table  PYTHONPATH=. python3proj tools/steward.py set crm_dw_cryptic T_CMRSP --entity "Campaign Contact" \
             --table-description "One row per campaign contact of a customer."
  remove PYTHONPATH=. python3proj tools/steward.py remove crm_dw_cryptic M_CUST ATTR2
  questions    PYTHONPATH=. python3proj tools/steward.py questions schema_1_updated
         (best-practice questions: default date, snapshot values, 'active', currency, fiscal year, columns that
          contradict each other in the data)
  suggestions  PYTHONPATH=. python3proj tools/steward.py suggestions schema_1_updated
         (answers users marked as wrong in the UI, with the reason: material for overrides)
  apply  PYTHONPATH=. python3proj tools/steward.py apply crm_dw_cryptic
         (applies the overrides to generated_docs/<schema>_documentation.json now, without regenerating; the
          documentation workflow applies them automatically on every run)
"""
import json
import shutil
import sys

sys.path.insert(0, ".")
from core import overrides as ov


def opt(args, name):
    return args[args.index(name) + 1] if name in args else ""


def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)
    cmd, schema = argv[0], argv[1]
    if cmd == "list":
        for o in ov.load(schema):
            print(f"{o['table']}.{o.get('column') or '(table)'}: {o.get('business_name') or o.get('entity') or ''} "
                  f"[{o['source']}, {o['date']}] {o.get('reason') or ''}")
    elif cmd == "set":
        table = argv[2]
        column = argv[3] if len(argv) > 3 and not argv[3].startswith("--") else None
        o = ov.upsert(schema, table, column, opt(argv, "--name"), opt(argv, "--description"), opt(argv, "--entity"),
                      opt(argv, "--table-description"), "steward", opt(argv, "--reason"))
        print("saved:", o)
    elif cmd == "remove":
        table, column = argv[2], (argv[3] if len(argv) > 3 else None)
        ov.save(schema, [o for o in ov.load(schema) if not (o["table"] == table and o.get("column") == column)])
        print("removed")
    elif cmd == "questions":
        # best-practice questions (dates, snapshots, active, currency, fiscal year, contradicting columns)
        import os
        from dotenv import load_dotenv
        load_dotenv()
        from core.steward_questions import generate
        from core.database import get_db_engine
        doc = json.load(open(f"generated_docs/{schema}_documentation.json", encoding="utf-8"))
        with get_db_engine().connect() as c:
            qs = generate(doc, c)
        json.dump(qs, open(f"generated_docs/{schema}_steward_questions.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        for q in qs:
            print(f"[{q['rule']}] {q['question']}")
        print(f"\n{len(qs)} question(s); answer with: tools/steward.py set {schema} <table> <column> --name ... --description ...")
    elif cmd == "suggestions":
        # answers users marked as wrong, with their reason and the columns used: candidates for an override
        from qa import golden
        doc = f"generated_docs/{schema}_documentation.json"
        sug = golden.suggestions(doc)
        if not sug:
            print("No answers marked as wrong.")
        for g in sug:
            print(f"- {g['question']}\n    reason: {g['reason'] or '(none)'}\n    columns used: {', '.join(g['columns']) or '-'}")
    elif cmd == "apply":
        path = f"generated_docs/{schema}_documentation.json"
        shutil.copy(path, path + ".bak")
        doc = json.load(open(path, encoding="utf-8"))
        applied = ov.apply(doc, ov.load(schema))
        json.dump(doc, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print(f"{len(applied)} override(s) applied to {path} (backup: {path}.bak)")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
