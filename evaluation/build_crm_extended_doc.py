"""
Builds generated_docs/schema_1_updated_documentation.json (+ .md):
schema_1_documentation.json (unchanged, still used by the P2 evaluation) + the legal-actions
extension (dim_legal_action, dim_law_firm, fact_process, fact_process_step), written in the
same format as Project 1's output, so the Q&A and dashboard layers read it as-is.

The extension documentation plays the role of a reviewed (human-curated) Project 1 run:
descriptions are written by hand from the design, sample values are read from the database.

Run from the project root:  PYTHONPATH=. python3proj evaluation/build_crm_extended_doc.py
"""
import json

from dotenv import dotenv_values
from sqlalchemy import create_engine, text

BASE = "generated_docs/schema_1_documentation.json"
OUT_JSON = "generated_docs/schema_1_updated_documentation.json"
OUT_MD = "generated_docs/schema_1_updated_documentation.md"

NO_SAMPLES = {"process_key", "step_key", "legal_action_key", "law_firm_key"}

TABLES = [
    ("dim_legal_action", "Legal Action Type",
     "Catalogue of the legal actions the bank can take against a debtor, with the level each action applies to "
     "(the customer as a person/company, or one specific account) and its category.", [
        ("legal_action_key", "Legal Action Key", "INT", "Unique identifier of the legal action type (primary key)."),
        ("action_code", "Action Code", "VARCHAR(30)", "Short code of the legal action, e.g. PAYMENT_ORDER, AUCTION."),
        ("action_name", "Legal Action Name", "VARCHAR(80)",
         "Name of the legal action in Greek, e.g. 'Διαταγή πληρωμής' (payment order), 'Πλειστηριασμός' (auction), "
         "'Έρευνα ακίνητης περιουσίας' (property search). Use it to group processes by action."),
        ("action_category", "Action Category", "VARCHAR(40)",
         "Stage of the debt-recovery path: 'Εξωδικαστική' (out-of-court), 'Δικαστική' (court), "
         "'Αναγκαστική εκτέλεση' (enforcement)."),
        ("target_level", "Target Level", "VARCHAR(20)",
         "What the action is taken on: 'Customer' (the debtor, e.g. property search, auction) or 'Account' "
         "(one account of the debtor, e.g. payment order). Account-level processes carry an account key."),
        ("typical_duration_days", "Typical Duration (days)", "SMALLINT",
         "Usual number of days from start to completion of this action; reference value, not a measure of a process."),
        ("is_active", "Is Active", "TINYINT(1)", "1 = the action type is in use. All action types are active."),
    ]),
    ("dim_law_firm", "Law Firm",
     "External law firms that run the bank's legal actions.", [
        ("law_firm_key", "Law Firm Key", "INT", "Unique identifier of the law firm (primary key)."),
        ("firm_code", "Law Firm Code", "VARCHAR(20)", "Short code of the law firm."),
        ("firm_name", "Law Firm Name", "VARCHAR(120)", "Name of the law firm that runs the process."),
        ("city", "Law Firm City", "VARCHAR(60)", "City where the law firm is based."),
        ("is_active", "Is Active", "TINYINT(1)", "1 = the firm currently works with the bank. All firms are active."),
    ]),
    ("fact_process", "Legal Process",
     "One row per legal action (process) taken against a customer, or against one of the customer's accounts, "
     "with its status, outcome, dates, assignee, law firm and cost.", [
        ("process_key", "Process Key", "BIGINT",
         "Primary key — one row per legal process. COUNT(*) = number of legal processes."),
        ("process_id", "Process ID", "VARCHAR(20)", "Unique business code of the process, e.g. PRC-000123."),
        ("customer_key", "Customer Key", "INT",
         "The customer the process concerns (FK to dim_customer). Always filled, for customer- and account-level actions."),
        ("account_key", "Account Key", "INT",
         "The account the process is taken on (FK to dim_account). Filled ONLY for account-level actions "
         "(dim_legal_action.target_level = 'Account'); NULL for actions taken on the customer."),
        ("legal_action_key", "Legal Action Key", "INT", "The type of legal action (FK to dim_legal_action)."),
        ("initiated_date_key", "Initiated Date", "INT",
         "Date the process started (FK to dim_date, YYYYMMDD integer). Use it for trends of new processes."),
        ("completed_date_key", "Completed Date", "INT",
         "Date the process was carried out / completed (FK to dim_date). Filled only when process_status = 'Closed'; "
         "NULL for open and cancelled processes."),
        ("deadline_date_key", "Deadline Date", "INT",
         "Deadline of the process (FK to dim_date). A closed process is overdue when completed_date_key > "
         "deadline_date_key."),
        ("assignee_employee_key", "Assignee Employee Key", "INT",
         "Bank employee responsible for the process (FK to dim_employee)."),
        ("law_firm_key", "Law Firm Key", "INT", "Law firm that runs the process (FK to dim_law_firm)."),
        ("process_status", "Process Status", "VARCHAR(20)",
         "State of the process: 'Open' (in progress), 'Closed' (completed), 'Cancelled'."),
        ("process_outcome", "Process Outcome", "VARCHAR(80)",
         "Result of the process in Greek; every process has one, depending on the action and on what happened, e.g. "
         "'Επιδόθηκε' (served), 'Εκδόθηκε' (order issued), 'Κατακυρώθηκε' (auction sold), 'Ρύθμιση οφειλής' "
         "(debt settled). Open processes have 'Σε εξέλιξη' (in progress); cancelled ones the cancellation reason."),
        ("cost_amount", "Legal Cost (EUR)", "DECIMAL(12,2)",
         "Legal cost of the process in euros so far (lawyer fees, court and bailiff expenses). Additive: SUM for "
         "the total legal cost, AVG for the average cost per process."),
    ]),
    ("fact_process_step", "Legal Process Step",
     "One row per step of a legal process; a process has several steps, a step belongs to one process.", [
        ("step_key", "Step Key", "BIGINT",
         "Primary key — one row per step of a legal process. COUNT(*) = number of steps (not of processes)."),
        ("process_key", "Process Key", "BIGINT",
         "The process the step belongs to (FK to fact_process). Use COUNT(DISTINCT process_key) to count processes."),
        ("step_number", "Step Number", "SMALLINT", "Order of the step within its process, starting at 1."),
        ("step_action", "Step Action", "VARCHAR(80)",
         "Name of the step in Greek, e.g. 'Κατάθεση στο δικαστήριο' (filing in court), 'Επίδοση στον οφειλέτη' "
         "(service on the debtor)."),
        ("step_date_key", "Step Date", "INT",
         "Date the step took place, or its planned date when it is not completed yet (FK to dim_date)."),
        ("is_completed", "Is Step Completed", "TINYINT(1)",
         "1 = the step has been carried out, 0 = still pending. Steps carry no outcome; the outcome is on the process."),
    ]),
]

RELATIONSHIPS = [
    ("fact_process", "customer_key", "dim_customer", "customer_key", "Legal Process references Customer"),
    ("fact_process", "account_key", "dim_account", "account_key", "Legal Process references Account"),
    ("fact_process", "legal_action_key", "dim_legal_action", "legal_action_key", "Legal Process references Legal Action Type"),
    ("fact_process", "initiated_date_key", "dim_date", "date_key", "Legal Process references Date Dimension (initiated)"),
    ("fact_process", "completed_date_key", "dim_date", "date_key", "Legal Process references Date Dimension (completed)"),
    ("fact_process", "deadline_date_key", "dim_date", "date_key", "Legal Process references Date Dimension (deadline)"),
    ("fact_process", "assignee_employee_key", "dim_employee", "employee_key", "Legal Process references Employee (assignee)"),
    ("fact_process", "law_firm_key", "dim_law_firm", "law_firm_key", "Legal Process references Law Firm"),
    ("fact_process_step", "process_key", "fact_process", "process_key", "Process Step references Legal Process"),
    ("fact_process_step", "step_date_key", "dim_date", "date_key", "Process Step references Date Dimension"),
]

# Data-steward corrections of the base documentation (role of the human feedback step), applied only to the
# extended documentation used by the dashboards; schema_1_documentation.json stays as the P2 evaluation used it.
CURATION = {
    # Phase 7 (H-C2): "total campaign responses" counted every contact row, including 'Sent' and 'Unsubscribed'
    ("fact_campaign_response", None): "One row per campaign CONTACT of a customer (sent, opened, clicked, converted, "
                                      "unsubscribed). COUNT(*) = number of contacts, not of responses.",
    ("fact_campaign_response", "response_key"): "Primary key: one row per campaign contact of a customer. COUNT(*) = "
                                                "number of contacts; the number of responses is SUM(responded).",
    ("fact_campaign_response", "responded"): "1 = the customer responded to the contact, 0 = no response. "
                                             "Number of responses = SUM(responded); response rate = AVG(responded).",
    ("fact_campaign_response", "response_type"): "Outcome of the contact: 'Sent' (no reaction), 'Opened', 'Clicked', "
                                                 "'Converted', 'Unsubscribed'.",
}

SUMMARY_ADD = (" The warehouse also covers debt recovery: legal processes taken on customers or on their accounts "
               "(fact_process, with status, outcome, deadline, assignee, law firm and cost) and the steps of each "
               "process (fact_process_step).")


def samples(conn, table, col, dtype):
    if col in NO_SAMPLES or dtype.startswith("BIGINT"):
        return []
    rows = conn.execute(text(f"SELECT `{col}`, COUNT(*) n FROM `{table}` WHERE `{col}` IS NOT NULL "
                             f"GROUP BY `{col}` ORDER BY n DESC LIMIT 3")).fetchall()
    return [str(r[0]) for r in rows]


def render_md(doc):
    out = ["# Database Documentation", "", "## Overview", "", doc["overall_summary"], "", "## Table Relationships", "",
           "| Source Table | Source Column | Target Table | Target Column | Relationship | Source |",
           "|-------------|--------------|-------------|--------------|-------------|--------|"]
    for r in doc["relationships"]:
        src = "🔗 DB Foreign Key" if r["relationship_source"] == "database_fk" else r["relationship_source"]
        out.append(f"| `{r['source_table']}` | `{r['source_column']}` | `{r['target_table']}` | `{r['target_column']}` "
                   f"| {r['relationship_label']} | {src} |")
    for t in doc["tables"]:
        out += ["", f"## Table: `{t['table_name']}`", "", f"**Business Entity:** {t['inferred_business_entity']}", "",
                t["table_description"], "", "### Columns", "",
                "| Column | Business Name | Type | Sample Values | Description |",
                "|--------|--------------|------|---------------|-------------|"]
        for c in t["columns"]:
            sv = ", ".join(c.get("sample_values") or []) or "—"
            flag = " ⚠️ *needs feedback*" if c.get("needs_human_feedback") else ""
            out.append(f"| `{c['column_name']}` | {c['inferred_business_name']} | {c['data_type']} | {sv} | "
                       f"{c['business_description']}{flag} |")
    return "\n".join(out) + "\n"


def main():
    doc = json.load(open(BASE, encoding="utf-8"))
    names = {t["table_name"] for t in doc["tables"]}
    env = dotenv_values(".env")
    eng = create_engine(f"mysql+pymysql://{env['DB_USER']}:{env['DB_PASSWORD']}"
                        f"@{env.get('DB_HOST', '127.0.0.1')}:{env.get('DB_PORT', '3306')}/crm_dw")
    with eng.connect() as conn:
        for tname, entity, desc, cols in TABLES:
            if tname in names:
                continue
            columns = [dict(column_name=c, inferred_business_name=bn, data_type=dt,
                            sample_values=samples(conn, tname, c, dt), business_description=d,
                            needs_human_feedback=False, feedback_question=None)
                       for c, bn, dt, d in sorted(cols)]
            doc["tables"].append(dict(table_name=tname, inferred_business_entity=entity,
                                      table_description=desc, columns=columns))
    for t in doc["tables"]:
        if (t["table_name"], None) in CURATION:
            t["table_description"] = CURATION[(t["table_name"], None)]
        for c in t["columns"]:
            if (t["table_name"], c["column_name"]) in CURATION:
                c["business_description"] = CURATION[(t["table_name"], c["column_name"])]
    have = {(r["source_table"], r["source_column"], r["target_table"]) for r in doc["relationships"]}
    for s, sc, t, tc, label in RELATIONSHIPS:
        if (s, sc, t) not in have:
            doc["relationships"].append(dict(source_table=s, source_column=sc, target_table=t, target_column=tc,
                                             relationship_label=label, relationship_source="database_fk"))
    if SUMMARY_ADD.strip() not in doc["overall_summary"]:
        doc["overall_summary"] += SUMMARY_ADD
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
    with open(OUT_MD, "w", encoding="utf-8") as f:
        f.write(render_md(doc))
    print(f"Written {OUT_JSON} and {OUT_MD}: {len(doc['tables'])} tables, {len(doc['relationships'])} relationships.")


if __name__ == "__main__":
    main()
