"""
crm_dw extension — legal actions (processes) on customers and accounts.

NOT part of the P2 evaluation (the 45 gold questions and schema_1_documentation.json
stay untouched). Used for our own tests and, mainly, for dashboards.

Creates (never drops; stops if the tables already hold rows):
  dim_legal_action   the catalogue of legal actions, with the level they apply to
                     (Customer or Account) and their category
  dim_law_firm       external law firms that run the actions
  fact_process       one row per legal action taken on a customer, or on one of the
                     customer's accounts (account_key filled only for account-level actions)
  fact_process_step  one row per step of a process (1 process : N steps)

Data: synthetic but consistent with the warehouse — processes are opened for customers
with late loan payments, account-level actions point to one of their loan accounts,
actions follow escalation chains (notice → termination → payment order → lawsuit;
property search → mortgage pre-notation → garnishment / auction), every date exists in
dim_date (data snapshot = 2026-06-21, the last day of dim_date).

Run from the project root:  PYTHONPATH=. python3proj evaluation/crm_dw_legal_extension.py
"""
import random
from datetime import date, timedelta

from dotenv import dotenv_values
from sqlalchemy import create_engine, text

SEED = 20261109
SNAPSHOT = date(2026, 6, 21)          # last date in dim_date
START = date(2024, 7, 1)              # first month of the warehouse activity
N_CUSTOMERS = 1000

DDL = [
    """CREATE TABLE IF NOT EXISTS dim_legal_action (
      legal_action_key INT NOT NULL AUTO_INCREMENT,
      action_code VARCHAR(30) NOT NULL,
      action_name VARCHAR(80) NOT NULL,
      action_category VARCHAR(40) NOT NULL,
      target_level VARCHAR(20) NOT NULL,
      typical_duration_days SMALLINT NOT NULL,
      is_active TINYINT(1) NOT NULL DEFAULT 1,
      PRIMARY KEY (legal_action_key),
      UNIQUE KEY ux_legal_action_code (action_code)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
      COMMENT='Κατάλογος νομικών ενεργειών (σε πελάτη ή λογαριασμό).'""",
    """CREATE TABLE IF NOT EXISTS dim_law_firm (
      law_firm_key INT NOT NULL AUTO_INCREMENT,
      firm_code VARCHAR(20) NOT NULL,
      firm_name VARCHAR(120) NOT NULL,
      city VARCHAR(60) NOT NULL,
      is_active TINYINT(1) NOT NULL DEFAULT 1,
      PRIMARY KEY (law_firm_key),
      UNIQUE KEY ux_law_firm_code (firm_code)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
      COMMENT='Συνεργαζόμενα δικηγορικά γραφεία.'""",
    """CREATE TABLE IF NOT EXISTS fact_process (
      process_key BIGINT NOT NULL AUTO_INCREMENT,
      process_id VARCHAR(20) NOT NULL,
      customer_key INT NOT NULL,
      account_key INT DEFAULT NULL,
      legal_action_key INT NOT NULL,
      initiated_date_key INT NOT NULL,
      completed_date_key INT DEFAULT NULL,
      deadline_date_key INT NOT NULL,
      assignee_employee_key INT DEFAULT NULL,
      law_firm_key INT DEFAULT NULL,
      process_status VARCHAR(20) NOT NULL,
      process_outcome VARCHAR(80) NOT NULL,
      cost_amount DECIMAL(12,2) NOT NULL DEFAULT 0,
      PRIMARY KEY (process_key),
      UNIQUE KEY ux_process_id (process_id),
      KEY fk_fp_customer (customer_key), KEY fk_fp_account (account_key), KEY fk_fp_action (legal_action_key),
      KEY fk_fp_init_date (initiated_date_key), KEY fk_fp_done_date (completed_date_key),
      KEY fk_fp_deadline (deadline_date_key), KEY fk_fp_assignee (assignee_employee_key), KEY fk_fp_firm (law_firm_key),
      CONSTRAINT fk_fp_customer FOREIGN KEY (customer_key) REFERENCES dim_customer (customer_key),
      CONSTRAINT fk_fp_account FOREIGN KEY (account_key) REFERENCES dim_account (account_key),
      CONSTRAINT fk_fp_action FOREIGN KEY (legal_action_key) REFERENCES dim_legal_action (legal_action_key),
      CONSTRAINT fk_fp_init_date FOREIGN KEY (initiated_date_key) REFERENCES dim_date (date_key),
      CONSTRAINT fk_fp_done_date FOREIGN KEY (completed_date_key) REFERENCES dim_date (date_key),
      CONSTRAINT fk_fp_deadline FOREIGN KEY (deadline_date_key) REFERENCES dim_date (date_key),
      CONSTRAINT fk_fp_assignee FOREIGN KEY (assignee_employee_key) REFERENCES dim_employee (employee_key),
      CONSTRAINT fk_fp_firm FOREIGN KEY (law_firm_key) REFERENCES dim_law_firm (law_firm_key)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
      COMMENT='Fact νομικών ενεργειών (processes) σε πελάτες/λογαριασμούς.'""",
    """CREATE TABLE IF NOT EXISTS fact_process_step (
      step_key BIGINT NOT NULL AUTO_INCREMENT,
      process_key BIGINT NOT NULL,
      step_number SMALLINT NOT NULL,
      step_action VARCHAR(80) NOT NULL,
      step_date_key INT NOT NULL,
      is_completed TINYINT(1) NOT NULL DEFAULT 0,
      PRIMARY KEY (step_key),
      KEY fk_fps_process (process_key), KEY fk_fps_date (step_date_key),
      CONSTRAINT fk_fps_process FOREIGN KEY (process_key) REFERENCES fact_process (process_key),
      CONSTRAINT fk_fps_date FOREIGN KEY (step_date_key) REFERENCES dim_date (date_key)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
      COMMENT='Βήματα των νομικών ενεργειών (1 process : N steps).'""",
]

# code, name, category, level, typical days, cost range (EUR), closed outcomes (name, weight), steps
ACTIONS = [
    ("EXTRAJUDICIAL_NOTICE", "Εξώδικη όχληση", "Εξωδικαστική", "Account", 15, (50, 200),
     [("Επιδόθηκε", 6), ("Εξόφληση μετά την όχληση", 2), ("Ρύθμιση οφειλής", 2)],
     ["Σύνταξη εξωδίκου", "Επίδοση με δικαστικό επιμελητή", "Παρακολούθηση προθεσμίας"]),
    ("CONTRACT_TERMINATION", "Καταγγελία σύμβασης", "Εξωδικαστική", "Account", 20, (100, 400),
     [("Επιδόθηκε", 8), ("Ρύθμιση οφειλής", 2)],
     ["Έγκριση καταγγελίας", "Σύνταξη καταγγελίας", "Επίδοση στον οφειλέτη"]),
    ("PAYMENT_ORDER", "Διαταγή πληρωμής", "Δικαστική", "Account", 90, (400, 1500),
     [("Εκδόθηκε", 7), ("Απορρίφθηκε", 1), ("Ρύθμιση οφειλής", 2)],
     ["Σύνταξη αίτησης", "Κατάθεση στο δικαστήριο", "Έκδοση διαταγής", "Επίδοση στον οφειλέτη"]),
    ("LAWSUIT", "Αγωγή", "Δικαστική", "Account", 240, (1500, 6000),
     [("Δικαίωση τράπεζας", 6), ("Απόρριψη αγωγής", 1), ("Συμβιβασμός", 3)],
     ["Σύνταξη δικογράφου", "Κατάθεση αγωγής", "Επίδοση", "Συζήτηση στο δικαστήριο", "Έκδοση απόφασης"]),
    ("PROPERTY_SEARCH", "Έρευνα ακίνητης περιουσίας", "Εξωδικαστική", "Customer", 30, (80, 300),
     [("Εντοπίστηκε ακίνητη περιουσία", 5), ("Δεν εντοπίστηκε περιουσία", 5)],
     ["Αίτημα στο Κτηματολόγιο", "Έλεγχος υποθηκοφυλακείου", "Σύνταξη έκθεσης έρευνας"]),
    ("MORTGAGE_PRENOTATION", "Εγγραφή προσημείωσης υποθήκης", "Δικαστική", "Customer", 60, (300, 1200),
     [("Εγγράφηκε προσημείωση", 8), ("Απορρίφθηκε", 2)],
     ["Αίτηση ασφαλιστικών μέτρων", "Έκδοση απόφασης", "Εγγραφή στο υποθηκοφυλακείο"]),
    ("GARNISHMENT", "Κατάσχεση εις χείρας τρίτων", "Αναγκαστική εκτέλεση", "Customer", 45, (200, 800),
     [("Δεσμεύτηκαν ποσά", 6), ("Αρνητική δήλωση τρίτου", 4)],
     ["Σύνταξη κατασχετηρίου", "Επίδοση σε τράπεζες/εργοδότη", "Δήλωση τρίτου", "Απόδοση ποσών"]),
    ("AUCTION", "Πλειστηριασμός", "Αναγκαστική εκτέλεση", "Customer", 180, (1500, 7000),
     [("Κατακυρώθηκε", 5), ("Άγονος πλειστηριασμός", 3), ("Αναστολή με δικαστική απόφαση", 2)],
     ["Επίδοση επιταγής προς πληρωμή", "Κατάσχεση ακινήτου", "Εκτίμηση ακινήτου",
      "Δημοσίευση περίληψης κατασχετήριας", "Διενέργεια πλειστηριασμού"]),
]
CANCEL_OUTCOMES = [("Ακύρωση λόγω εξόφλησης", 4), ("Ακύρωση λόγω ρύθμισης οφειλής", 6)]
OPEN_OUTCOME = "Σε εξέλιξη"

ACCOUNT_CHAIN = ["EXTRAJUDICIAL_NOTICE", "CONTRACT_TERMINATION", "PAYMENT_ORDER", "LAWSUIT"]
CUSTOMER_CHAIN = ["PROPERTY_SEARCH", "MORTGAGE_PRENOTATION", ["GARNISHMENT", "AUCTION"]]

FIRMS = [
    ("LF01", "Παπαδόπουλος & Συνεργάτες Δικηγορική Εταιρεία", "Αθήνα"),
    ("LF02", "Γεωργίου - Νικολάου Δικηγορική Εταιρεία", "Αθήνα"),
    ("LF03", "Κωνσταντίνου Legal", "Αθήνα"),
    ("LF04", "Ιωάννου & Αλεξίου Δικηγόροι", "Θεσσαλονίκη"),
    ("LF05", "Μακρή Δικηγορικό Γραφείο", "Θεσσαλονίκη"),
    ("LF06", "Δημητρίου & Συνεργάτες", "Πάτρα"),
    ("LF07", "Βασιλείου Δικηγορική Εταιρεία", "Ηράκλειο"),
    ("LF08", "Αντωνίου Νομικές Υπηρεσίες", "Λάρισα"),
]


def dk(d: date) -> int:
    return d.year * 10000 + d.month * 100 + d.day


def pick(rng, weighted):
    names, weights = zip(*weighted)
    return rng.choices(names, weights=weights, k=1)[0]


def main():
    env = dotenv_values(".env")
    eng = create_engine(f"mysql+pymysql://{env['DB_USER']}:{env['DB_PASSWORD']}"
                        f"@{env.get('DB_HOST', '127.0.0.1')}:{env.get('DB_PORT', '3306')}/crm_dw")
    rng = random.Random(SEED)
    with eng.begin() as c:
        for ddl in DDL:
            c.execute(text(ddl))
        for t in ("dim_legal_action", "dim_law_firm", "fact_process", "fact_process_step"):
            if c.execute(text(f"SELECT COUNT(*) FROM {t}")).scalar():
                raise SystemExit(f"{t} already has rows — nothing changed (this script never deletes data).")

        for code, name, cat, level, days, *_ in ACTIONS:
            c.execute(text("INSERT INTO dim_legal_action (action_code, action_name, action_category, target_level, "
                           "typical_duration_days) VALUES (:c,:n,:k,:l,:d)"),
                      dict(c=code, n=name, k=cat, l=level, d=days))
        for code, name, city in FIRMS:
            c.execute(text("INSERT INTO dim_law_firm (firm_code, firm_name, city) VALUES (:c,:n,:t)"),
                      dict(c=code, n=name, t=city))
        action_key = dict(c.execute(text("SELECT action_code, legal_action_key FROM dim_legal_action")).fetchall())
        firm_keys = [r[0] for r in c.execute(text("SELECT law_firm_key FROM dim_law_firm ORDER BY firm_code"))]
        firm_weights = [16, 14, 12, 12, 10, 8, 8, 6]
        assignees = [r[0] for r in c.execute(text(
            "SELECT employee_key FROM dim_employee WHERE scd_is_current = 1 AND is_active = 1 "
            "AND department IN ('Credit','Risk Management','Compliance') ORDER BY employee_key"))]

        # customers with late loan payments and their late loan accounts
        late = c.execute(text(
            "SELECT customer_key, account_key, MIN(date_key) FROM fact_loan_payment WHERE is_late = 1 "
            "GROUP BY customer_key, account_key ORDER BY customer_key, account_key")).fetchall()
        by_customer = {}
        for cust, acc, first_late in late:
            by_customer.setdefault(cust, []).append((acc, first_late))
        customers = rng.sample(sorted(by_customer), min(N_CUSTOMERS, len(by_customer)))

        spec = {a[0]: a for a in ACTIONS}
        processes, steps = [], []

        def add_process(cust, acc, code, start):
            """Returns the date the next action in the chain may start, or None to stop the chain."""
            _, _, _, level, days, (lo, hi), outcomes, step_names = spec[code]
            dur = max(5, int(rng.gauss(days, days * 0.35)))
            deadline = min(start + timedelta(days=int(days * 1.25)), SNAPSHOT)
            end = start + timedelta(days=dur)
            if rng.random() < 0.08:                                    # cancelled part-way
                status, outcome = "Cancelled", pick(rng, CANCEL_OUTCOMES)
                stop_at = start + timedelta(days=max(2, dur // 3))
                if stop_at > SNAPSHOT:
                    stop_at = SNAPSHOT
                completed, cost = None, round(rng.uniform(lo, hi) * 0.35, 2)
                n_done = max(1, len(step_names) // 3)
                nxt = None
            elif end > SNAPSHOT:                                       # still running at the snapshot
                status, outcome, completed = "Open", OPEN_OUTCOME, None
                progress = (SNAPSHOT - start).days / max(dur, 1)
                n_done = min(len(step_names) - 1, int(progress * len(step_names)))
                cost = round(rng.uniform(lo, hi) * max(0.2, progress), 2)
                stop_at, nxt = None, None
            else:
                status, outcome, completed = "Closed", pick(rng, outcomes), end
                n_done, cost, stop_at = len(step_names), round(rng.uniform(lo, hi), 2), None
                settled = any(w in outcome for w in ("Ρύθμιση", "Εξόφληση", "Συμβιβασμός"))
                nxt = None if settled or rng.random() < 0.35 else end + timedelta(days=rng.randint(10, 60))
            pid = len(processes) + 1
            processes.append(dict(
                process_id=f"PRC-{pid:06d}", customer_key=cust, account_key=acc if level == "Account" else None,
                legal_action_key=action_key[code], initiated_date_key=dk(start),
                completed_date_key=dk(completed) if completed else None, deadline_date_key=dk(deadline),
                assignee_employee_key=rng.choice(assignees),
                law_firm_key=rng.choices(firm_keys, weights=firm_weights, k=1)[0],
                process_status=status, process_outcome=outcome, cost_amount=cost))
            # steps: completed ones spread over the elapsed time; open processes also get their planned steps
            last = completed or stop_at or SNAPSHOT
            span = max(1, (last - start).days)
            n_steps = len(step_names) if status != "Cancelled" else n_done
            for i in range(n_steps):
                if i < n_done:
                    # first step on the start date, the last completed one on the completion date
                    d = start + timedelta(days=int(span * i / max(n_done - 1, 1)))
                    d = min(d, last)
                    done = 1
                else:
                    d = min(start + timedelta(days=int(dur * (i + 1) / len(step_names))), SNAPSHOT)
                    done = 0
                steps.append(dict(pid=pid, step_number=i + 1, step_action=step_names[i],
                                  step_date_key=dk(d), is_completed=done))
            return nxt

        for cust in customers:
            accounts = by_customer[cust]
            acc, first_late = rng.choice(accounts)
            f = str(first_late)
            base = max(date(int(f[:4]), int(f[4:6]), int(f[6:])) + timedelta(days=rng.randint(20, 120)), START)
            if base >= SNAPSHOT - timedelta(days=10):
                continue
            # account chain always starts; a customer chain for about 45% of the customers
            t = base
            for code in ACCOUNT_CHAIN:
                if t is None or t >= SNAPSHOT:
                    break
                t = add_process(cust, acc, code, t)
            if rng.random() < 0.45:
                t = base + timedelta(days=rng.randint(30, 200))
                for code in CUSTOMER_CHAIN:
                    if t is None or t >= SNAPSHOT:
                        break
                    code = rng.choice(code) if isinstance(code, list) else code
                    t = add_process(cust, None, code, t)

        for p in processes:
            c.execute(text(
                "INSERT INTO fact_process (process_id, customer_key, account_key, legal_action_key, "
                "initiated_date_key, completed_date_key, deadline_date_key, assignee_employee_key, law_firm_key, "
                "process_status, process_outcome, cost_amount) VALUES (:process_id,:customer_key,:account_key,"
                ":legal_action_key,:initiated_date_key,:completed_date_key,:deadline_date_key,"
                ":assignee_employee_key,:law_firm_key,:process_status,:process_outcome,:cost_amount)"), p)
        keys = dict(c.execute(text("SELECT process_id, process_key FROM fact_process")).fetchall())
        for s in steps:
            c.execute(text("INSERT INTO fact_process_step (process_key, step_number, step_action, step_date_key, "
                           "is_completed) VALUES (:pk,:step_number,:step_action,:step_date_key,:is_completed)"),
                      dict(s, pk=keys[f"PRC-{s['pid']:06d}"]))
    print(f"Inserted {len(processes)} processes and {len(steps)} steps for {len(customers)} sampled customers.")


if __name__ == "__main__":
    main()
