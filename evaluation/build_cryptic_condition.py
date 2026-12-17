"""
Condition C ("cryptic"), 25/11 — feedback of the work supervisor: real legacy schemas do not have column_17
names, they have names that exist but say little (SAP KUNNR, ATTRIBUTE1..15, UDF_01, Greek abbreviations).
This builds the SAME banking warehouse (20 tables, same rows, same 45 foreign keys) with legacy-style names:

  tables   dim_customer -> M_CUST, fact_transaction -> T_TRX, ...        (M_ = master data, T_ = transactions)
  columns  word abbreviations: transaction_amount -> TRX_AMT, is_weekend -> WKND_FL, customer_key -> CUST_NO
           (first version: about 20% of the plain attributes of each DIMENSION -> generic ATTR1..ATTRn; since 05/12 none)

so that the evaluation has three levels: readable (A) -> cryptic (C) -> anonymised (B2, worst case).

Writes:  schemas/crm_dw_cryptic.sql (DDL for Project 1, no comments, like the B2 DDL)
         evaluation/crm_dw_cryptic.mapping.json (original table.column -> cryptic)
         new tables in crm_dw (CREATE + INSERT ... SELECT + PRIMARY/FOREIGN KEYs). Never drops anything; stops if
         the tables already exist.

Run from the project root:  PYTHONPATH=. python3proj evaluation/build_cryptic_condition.py
"""
import json
import random
import re
import sys

from dotenv import dotenv_values
from sqlalchemy import create_engine, text

SEED = 20261125
# 05/12: 0.0 — the target companies abbreviate EVERY column (no user-defined ATTRn fields). The first version used 0.20
# (29 ATTRn columns in dimensions; kept in archive/cryptic_attrn_20261205/). Existing tables: evaluation/cryptic_rename_generic.py
GENERIC_SHARE = 0.0
TABLES = {
    "dim_date": "M_CAL", "dim_geography": "M_GEO", "dim_currency": "M_CURR", "dim_channel": "M_CHNL",
    "dim_customer_segment": "M_CSEG", "dim_account_status": "M_ACST", "dim_transaction_type": "M_TRXTP",
    "dim_relationship_type": "M_RELTP", "dim_product": "M_PROD", "dim_branch": "M_BRNCH", "dim_employee": "M_EMP",
    "dim_customer": "M_CUST", "dim_account": "M_ACCT", "dim_campaign": "M_CMPGN", "fact_transaction": "T_TRX",
    "fact_account_balance": "T_ACBAL", "fact_customer_account_relationship": "T_CUACR",
    "fact_customer_interaction": "T_CINTR", "fact_campaign_response": "T_CMRSP", "fact_loan_payment": "T_LNPMT",
}
WORDS = {
    "account": "ACCT", "accrued": "ACCR", "active": "ACT", "address": "ADDR", "after": "AFT", "amount": "AMT",
    "annual": "ANNL", "average": "AVG", "balance": "BAL", "base": "BAS", "birth": "BRTH", "bracket": "BRKT",
    "branch": "BRNCH", "budget": "BDGT", "campaign": "CMPGN", "category": "CAT", "channel": "CHNL", "city": "CTY",
    "close": "CLS", "closing": "CLS", "code": "CD", "company": "CMPNY", "consent": "CNST", "continent": "CONT",
    "converted": "CONV", "cost": "CST", "count": "CNT", "counterparty": "CPTY", "country": "CTRY", "credit": "CRD",
    "credits": "CR", "currency": "CURR", "current": "CUR", "customer": "CUST", "date": "DT", "day": "DY",
    "days": "DYS", "debits": "DR", "department": "DEPT", "description": "DSCR", "duration": "DUR", "education": "EDU",
    "effective": "EFF", "email": "EML", "employee": "EMP", "end": "END", "exchange": "FX", "fee": "FEE",
    "first": "FRST", "fiscal": "FSC", "full": "FULL", "gender": "GNDR", "generated": "GEN", "geography": "GEO",
    "hire": "HIRE", "holiday": "HLDY", "iban": "IBAN", "id": "ID", "income": "INC", "interaction": "INTR",
    "interest": "INT", "job": "JOB", "joint": "JNT", "key": "NO", "kyc": "KYC", "language": "LANG", "last": "LST",
    "late": "LT", "latitude": "LAT", "launch": "LNCH", "level": "LVL", "limit": "LMT", "line": "LN1", "loan": "LN",
    "longitude": "LON", "manager": "MGR", "marital": "MRTL", "marketing": "MKT", "max": "MAX", "min": "MIN",
    "minutes": "MNS", "mobile": "MOB", "month": "MON", "monthly": "MTHLY", "name": "NM", "national": "NATL",
    "nationality": "NAT", "number": "NUM", "objective": "OBJ", "occupation": "OCC", "of": "", "onboarding": "ONB",
    "open": "OPN", "opening": "OPN", "outcome": "OUTC", "outstanding": "OUTST", "overdraft": "OVD",
    "ownership": "OWN", "payment": "PMT", "percentage": "PCT", "phone": "TEL", "postal": "PST", "preferred": "PREF",
    "primary": "PRIM", "principal": "PRNC", "product": "PROD", "profile": "PRF", "quarter": "QTR", "rate": "RT",
    "region": "RGN", "relationship": "REL", "resolved": "RSLV", "responded": "RESP", "response": "RESP",
    "revenue": "REV", "risk": "RSK", "role": "ROLE", "satisfaction": "SAT", "scd": "SCD", "score": "SCR",
    "segment": "SEG", "start": "STRT", "status": "STAT", "subcategory": "SUBCAT", "subject": "SUBJ",
    "symbol": "SYM", "target": "TRGT", "tax": "TAX", "termination": "TERM", "tier": "TIER", "timestamp": "TS",
    "title": "TTL", "total": "TOT", "transaction": "TRX", "type": "TP", "value": "VAL", "version": "VER",
    "week": "WK", "weekend": "WKND", "year": "YR",
}

DDL_IN, DDL_OUT = "schemas/schema_1.sql", "schemas/crm_dw_cryptic.sql"
MAP_OUT = "evaluation/crm_dw_cryptic.mapping.json"


def abbreviate(col: str) -> str:
    parts = col.split("_")
    flag = parts[0] == "is"
    words = [WORDS.get(p, p[:4].upper()) for p in (parts[1:] if flag else parts)]
    name = "_".join(w for w in words if w)
    return name + "_FL" if flag else name


def parse_ddl(path):
    """{table: [(column, definition-without-name-and-comment)]} in DDL order."""
    out, cur = {}, None
    for line in open(path, encoding="utf-8"):
        m = re.match(r"\s*CREATE TABLE (\w+)", line)
        if m:
            cur = m.group(1)
            out[cur] = []
            continue
        if cur and re.match(r"\s*\)", line):
            cur = None
            continue
        m = re.match(r"\s+(\w+)\s+(.*?)\s*,?\s*(--.*)?$", line)
        if cur and m and m.group(1).upper() not in ("PRIMARY", "KEY", "UNIQUE", "INDEX", "CONSTRAINT", "FOREIGN"):
            definition = re.sub(r"\s*COMMENT\s+'[^']*'", "", m.group(2)).rstrip(",").strip()
            out[cur].append((m.group(1), definition))
    return out


def main():
    rels = json.load(open("generated_docs/schema_1_documentation.json", encoding="utf-8"))["relationships"]
    fk_cols = {(r["source_table"], r["source_column"]) for r in rels}
    tables = parse_ddl(DDL_IN)
    assert set(tables) == set(TABLES), set(tables) ^ set(TABLES)
    rnd = random.Random(SEED)
    mapping = {}
    for t, cols in tables.items():
        # user-defined/generic fields live in master data (dimensions), not in the measures of transactions
        plain = [c for c, d in cols if "PRIMARY KEY" not in d.upper() and (t, c) not in fk_cols] if t.startswith("dim_") else []
        generic = set(rnd.sample(plain, round(GENERIC_SHARE * len(plain))))
        n, used = 0, set()
        for c, d in cols:
            if c in generic:
                n += 1
                new = f"ATTR{n}"
            else:
                new = abbreviate(c)
            while new in used:                     # e.g. two words abbreviating to the same token
                new += "2"
            used.add(new)
            mapping[f"{t}.{c}"] = f"{TABLES[t]}.{new}"
    col = lambda t, c: mapping[f"{t}.{c}"].split(".")[1]

    # ---- DDL for Project 1 (same style as the B2 DDL: no comments)
    lines = ["-- crm_dw, Condition C (cryptic legacy names). Generated by evaluation/build_cryptic_condition.py", "",
             "USE crm_dw;", ""]
    for t, cols in tables.items():
        lines.append(f"CREATE TABLE {TABLES[t]} (")
        lines.append(",\n".join(f"    {col(t, c)} {d}" for c, d in cols))
        lines.append(") ENGINE=InnoDB ;\n")
    lines.append("-- Foreign keys")
    for r in rels:
        lines.append(f"ALTER TABLE {TABLES[r['source_table']]} ADD CONSTRAINT FK_{TABLES[r['source_table']]}_"
                     f"{col(r['source_table'], r['source_column'])} FOREIGN KEY ({col(r['source_table'], r['source_column'])}) "
                     f"REFERENCES {TABLES[r['target_table']]} ({col(r['target_table'], r['target_column'])});")
    ddl = "\n".join(lines) + "\n"
    open(DDL_OUT, "w", encoding="utf-8").write(ddl)
    json.dump(mapping, open(MAP_OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{DDL_OUT}, {MAP_OUT}: {len(tables)} tables, {len(mapping)} columns, "
          f"{sum(v.split('.')[1].startswith('ATTR') for v in mapping.values())} generic ATTRn")
    if "--ddl-only" in sys.argv:
        return

    # ---- database: new tables, same rows, same keys
    env = dotenv_values(".env")
    eng = create_engine(f"mysql+pymysql://{env['DB_USER']}:{env['DB_PASSWORD']}"
                        f"@{env.get('DB_HOST', '127.0.0.1')}:{env.get('DB_PORT', '3306')}/crm_dw")
    with eng.begin() as c:
        have = {r[0].lower() for r in c.execute(text("SHOW TABLES"))}
        if any(v.lower() in have for v in TABLES.values()):
            sys.exit("Cryptic tables already exist in crm_dw: nothing done.")
        for t, cols in tables.items():
            body = ",\n".join(f"  `{col(t, cn)}` {re.sub(r'AUTO_INCREMENT', '', d)}" for cn, d in cols)
            c.execute(text(f"CREATE TABLE `{TABLES[t]}` (\n{body}\n) ENGINE=InnoDB"))
            c.execute(text(f"INSERT INTO `{TABLES[t]}` ({', '.join(f'`{col(t, cn)}`' for cn, _ in cols)}) "
                           f"SELECT {', '.join(f'`{cn}`' for cn, _ in cols)} FROM `{t}`"))
            print(f"  {t} -> {TABLES[t]}: {c.execute(text(f'SELECT COUNT(*) FROM `{TABLES[t]}`')).scalar():,} rows")
        for r in rels:
            st, sc = TABLES[r["source_table"]], col(r["source_table"], r["source_column"])
            c.execute(text(f"ALTER TABLE `{st}` ADD CONSTRAINT `FK_{st}_{sc}` FOREIGN KEY (`{sc}`) REFERENCES "
                           f"`{TABLES[r['target_table']]}` (`{col(r['target_table'], r['target_column'])}`)"))
        print(f"  {len(rels)} foreign keys added")


if __name__ == "__main__":
    main()
