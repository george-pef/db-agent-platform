"""
Condition C, 05/12: the target companies abbreviate EVERY column, so the 29 generic ATTRn columns of the first
version are renamed to abbreviations (e.g. M_EMP.ATTR1 -> M_EMP.HIRE_DT). Same data, same keys: only
ALTER TABLE ... RENAME COLUMN on the existing cryptic tables, nothing is dropped.

Old mapping: archive/cryptic_attrn_20261205/crm_dw_cryptic.mapping.json; new mapping and DDL: written by
evaluation/build_cryptic_condition.py --ddl-only (GENERIC_SHARE = 0). Safe to run twice: a column is renamed only
while it still has its old name.

  PYTHONPATH=. python3proj evaluation/cryptic_rename_generic.py
"""
import json

from dotenv import dotenv_values
from sqlalchemy import create_engine, text

OLD = "archive/cryptic_attrn_20261205/crm_dw_cryptic.mapping.json"
NEW = "evaluation/crm_dw_cryptic.mapping.json"


def main():
    old, new = json.load(open(OLD)), json.load(open(NEW))
    changes = [(old[k].split("."), new[k].split(".")[1]) for k in old if old[k] != new[k]]
    assert all(o[1].startswith("ATTR") for o, _ in changes), "only ATTRn columns may change"
    env = dotenv_values(".env")
    eng = create_engine(f"mysql+pymysql://{env['DB_USER']}:{env['DB_PASSWORD']}"
                        f"@{env.get('DB_HOST', '127.0.0.1')}:{env.get('DB_PORT', '3306')}/crm_dw")
    done = 0
    with eng.begin() as c:
        for (table, col), new_col in changes:
            cols = {r[0] for r in c.execute(text(f"SHOW COLUMNS FROM `{table}`"))}
            if col in cols:
                c.execute(text(f"ALTER TABLE `{table}` RENAME COLUMN `{col}` TO `{new_col}`"))
                done += 1
                print(f"  {table}.{col} -> {new_col}")
            elif new_col not in cols:
                raise SystemExit(f"{table}: neither {col} nor {new_col} exists")
        # every column of the new DDL must exist in the database
        for k, v in new.items():
            t, cn = v.split(".")
            assert cn in {r[0] for r in c.execute(text(f"SHOW COLUMNS FROM `{t}`"))}, v
        left = c.execute(text("SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() "
                              "AND COLUMN_NAME LIKE 'ATTR%' AND (TABLE_NAME LIKE 'M\\_%' OR TABLE_NAME LIKE 'T\\_%')")).scalar()
    print(f"{done} column(s) renamed; all {len(new)} columns of the new DDL exist; ATTRn left: {left}")


if __name__ == "__main__":
    main()
