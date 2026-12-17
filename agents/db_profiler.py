import os
import re
from sqlalchemy import text, inspect
from sqlalchemy.sql.elements import quoted_name
from graph.state import AgentState
from core.database import get_db_engine, get_schema_name


def _extract_foreign_keys(inspector, tables: list, schema: str) -> dict:
    """
    Extracts foreign key relationships between tables.
    Returns a dict describing source → target relationships.
    """
    relationships = {}

    for table in tables:
        try:
            fks = inspector.get_foreign_keys(table, schema=schema)
            for fk in fks:
                rel = {
                    "source_table": table,
                    "source_column": fk["constrained_columns"][0] if fk["constrained_columns"] else None,
                    "target_table": fk["referred_table"],
                    "target_column": fk["referred_columns"][0] if fk["referred_columns"] else None,
                }
                if table not in relationships:
                    relationships[table] = []
                relationships[table].append(rel)
        except Exception:
            continue

    return relationships


# ---------------------------------------------------------------- privacy mode (25/11, revised 10/12)
# P1_PRIVACY=mask: values that can identify a person (names, e-mails, IBANs, phones, tax ids: many distinct values or
# a personal-data shape) are never sent to the language model. What is sent instead is computed on the premises:
#   - the shape of the samples (letters -> A/a, digits -> 9), keeping format prefixes that are not personal: a prefix
#     shared by (almost) every value of the column (CUST, BR, 'Κατάστημα ') or a short upper-case code before a digit
#     or a space found in at least 5% of the values (country codes such as EL, GR);
#   - counts: distinct values, filled rows, unique per row; the most frequent formats, when the column has a format;
#   - the type of personal data, detected with standard formats and checksums (e-mail, phone, IBAN, payment card,
#     EU VAT / Greek tax number, postal code, web or IP address), as data-loss-prevention tools do.
# Low-cardinality codes (ATM, Married, Gold) are business vocabulary and are kept: they are the main evidence of
# what an anonymised column means. Feedback of the work supervisor: client data must not leave the premises.
# The privacy run of 10/12 (first version: shape + distinct count only) lost 34 points on the hidden columns:
# 'CUST000001' became 'AAAA999999' ('Masked Account Number'), and tax ids and phones had the same shape.
PRIVACY_MAX_CATEGORIES = 30
PRIVACY_LOCAL_SAMPLE = 500          # values read on the premises for formats and type detection; never sent
PRIVACY_PREFIX_SHARE = 0.95         # a kept common prefix must start this share of the filled rows
PRIVACY_MARKER_SHARE = 0.05
_PII = re.compile(r"@|^\+?[\d\s\-()]{7,}$|^[A-Z]{2}\d{2}[A-Z0-9]{10,}$|^\d{9,}$", re.I)
_MARKER = re.compile(r"^([A-ZΑ-Ω]{2,4})(?=[\d\s\-/.])")
_EU_VAT = {"AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "EL", "ES", "FI", "FR", "HR", "HU", "IE", "IT", "LT", "LU",
           "LV", "MT", "NL", "PL", "PT", "RO", "SE", "SI", "SK"}
HIDDEN = "[Personal data hidden by the platform; the stored values are real and only their shape is shown: "


def privacy_enabled() -> bool:
    return os.environ.get("P1_PRIVACY", "").lower() in ("1", "mask", "on", "true")


def shape(value: str, limit: int = 30, keep=()) -> str:
    """'Γιώργος Παπ.' -> 'Aaaaaaa Aaa.'; 'GR1601101250000000012300695' -> 'AA9999…'; keeps punctuation and spaces,
    and a leading format prefix listed in keep ('CUST000001' with keep={'CUST'} -> 'CUST999999')."""
    s = str(value)
    head = next((k for k in sorted(keep, key=len, reverse=True) if k and s.startswith(k)), "")
    out = head + "".join("9" if ch.isdigit() else ("A" if ch.isupper() else "a") if ch.isalpha() else ch
                         for ch in s[len(head):])
    return out[:limit] + ("…" if len(out) > limit else "")


def common_prefix(values: list) -> str:
    """Prefix shared by all the values, cut before a trailing digit run ('CUST000' -> 'CUST'); '' unless it has two or
    more characters, a letter, and is shorter than every value. The caller checks it against the whole column."""
    vals = [str(v) for v in values if str(v)]
    if len(vals) < 2:
        return ""
    p = re.sub(r"\d+$", "", os.path.commonprefix(vals))
    return p if len(p) >= 2 and any(ch.isalpha() for ch in p) and all(len(v) > len(p) for v in vals) else ""


def format_markers(values: list) -> set:
    """Short upper-case codes before a digit or a space (EL705410897, ΤΚ 379 40) found in 5% or more of the values."""
    found = [m.group(1) for v in values if (m := _MARKER.match(str(v)))]
    return {k for k in set(found) if found.count(k) >= PRIVACY_MARKER_SHARE * max(len(values), 1)}


def _digits(v: str) -> str:
    return re.sub(r"\D", "", v)


def _luhn(d: str) -> bool:
    total = 0
    for i, ch in enumerate(reversed(d)):
        n = int(ch) * (2 if i % 2 else 1)
        total += n - 9 if n > 9 else n
    return total % 10 == 0


def _iban_ok(v: str) -> bool:
    v = v.replace(" ", "")
    return int("".join(str(int(c, 36)) for c in v[4:] + v[:4])) % 97 == 1


def _afm_ok(d: str) -> bool:
    """Greek tax number (ΑΦΜ): 9 digits, the last one a mod-11 check digit."""
    return sum(int(d[i]) * 2 ** (8 - i) for i in range(8)) % 11 % 10 == int(d[8])


def detect_type(values: list) -> str:
    """Type of personal data of a column from a local sample of its values ('' when none is clear)."""
    vals = [str(v).strip() for v in values if str(v).strip()]
    if not vals:
        return ""
    share = lambda f: sum(1 for v in vals if f(v)) / len(vals)
    if share(lambda v: re.fullmatch(r"[^@\s]+@[^@\s]+\.[A-Za-z]{2,}", v)) >= 0.8:
        return "e-mail address"
    if share(lambda v: re.fullmatch(r"(?:https?://|www\.)\S+", v)) >= 0.8:
        return "web address"
    if share(lambda v: re.fullmatch(r"(?:\d{1,3}\.){3}\d{1,3}", v)) >= 0.8:
        return "IP address"
    if share(lambda v: re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{10,30}", v.replace(" ", ""))) >= 0.8:
        valid = share(lambda v: re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{10,30}", v.replace(" ", "")) and _iban_ok(v))
        return "IBAN-format bank account number" + (" (valid IBAN checksums)" if valid >= 0.8 else "")
    if share(lambda v: re.fullmatch(r"[\d\s-]+", v) and 13 <= len(_digits(v)) <= 19 and _luhn(_digits(v))) >= 0.8:
        return "payment card number (Luhn checksum)"
    vat = share(lambda v: (m := re.fullmatch(r"([A-Z]{2})\d{8,12}", v)) is not None and m.group(1) in _EU_VAT)
    if vat > 0 and share(lambda v: re.fullmatch(r"(?:[A-Z]{2})?\d{8,12}", v)) >= 0.95:
        return f"tax / VAT number (EU VAT country prefix in {vat:.0%} of the values)"
    if share(lambda v: re.fullmatch(r"\d{9}", v) and _afm_ok(v)) >= 0.8:
        return "Greek tax number (ΑΦΜ check digit)"
    if share(lambda v: re.fullmatch(r"[\d\s()+\-.]+", v) and 8 <= len(_digits(v)) <= 15) >= 0.9 and \
            share(lambda v: re.search(r"^\+|^00|\(|\d[\s\-.]\d", v)) >= 0.3:
        return "phone number"
    if share(lambda v: re.fullmatch(r"(?:ΤΚ|Τ\.Κ\.)?\s?\d{3}\s?\d{2}", v)) >= 0.8:
        return "postal code"
    return ""


def formats(values: list, keep=(), top: int = 3) -> str:
    """The most frequent shapes with their shares, only when they cover half of the values (the column has a format)."""
    counts: dict = {}
    for v in values:
        s = shape(v, keep=keep)
        counts[s] = counts.get(s, 0) + 1
    common = sorted(counts.items(), key=lambda kv: -kv[1])[:top]
    if len(values) < 10 or sum(n for _, n in common) < 0.5 * len(values):
        return ""
    return ", ".join(f"{s} {n / len(values):.0%}" for s, n in common)


def privacy_mask(samples: list, distinct: int, local: list | None = None, filled: int | None = None,
                 rows: int | None = None, prefix: str = "") -> list:
    """Hidden samples for a text column (shapes + what was measured on the premises), or the samples unchanged when
    they are business codes. local = up to PRIVACY_LOCAL_SAMPLE values read on the premises, never sent; prefix = a
    common prefix already checked against the whole column."""
    real = [str(s) for s in samples if not str(s).startswith("[")]
    local = [str(v) for v in (local if local is not None else real)]
    if distinct <= PRIVACY_MAX_CATEGORIES and not any(_PII.search(s) for s in real + local):
        return samples
    keep = format_markers(local) | ({prefix} if prefix else set())
    count = f"{distinct} distinct values"
    if filled is not None and rows:
        count += f" in {filled} of {rows} rows" + (", unique per row" if distinct == filled else "")
    info = [count]
    if prefix:
        info.append(f"every value starts with '{prefix}'")
    fm = formats(local, keep)
    if fm:
        info.append("formats: " + fm)
    kind = detect_type(local)
    if kind:
        info.append("type detected on the premises: " + kind)
    return [shape(s, keep=keep) for s in real] + [HIDDEN + "; ".join(info) + "]"]


def _identifier_like_int(local: list) -> bool:
    """An integer column that looks like an identifier, phone or tax number (7+ digits, nearly all of one length) and
    not like a YYYYMMDD date key: in privacy mode its values and range are hidden too."""
    vals = [v.lstrip("-") for v in local if v.lstrip("-").isdigit()]
    if not vals:
        return False
    top = max(set(len(v) for v in vals), key=lambda n: sum(len(v) == n for v in vals))
    same = sum(len(v) == top for v in vals) / len(vals)
    dates = sum(bool(re.fullmatch(r"(19|20)\d\d(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])", v)) for v in vals) / len(vals)
    return top >= 7 and same >= 0.9 and dates < 0.9


def _privacy_sample(connection, safe_table: str, safe_col: str) -> tuple:
    """(distinct, filled, rows, local values, verified common prefix) of a column, all read on the premises."""
    n_distinct, n_filled, n_rows = connection.execute(text(
        f"SELECT COUNT(DISTINCT {safe_col}), COUNT({safe_col}), COUNT(*) FROM {safe_table}")).fetchone()
    local = [str(r[0]) for r in connection.execute(text(
        f"SELECT DISTINCT {safe_col} FROM {safe_table} WHERE {safe_col} IS NOT NULL LIMIT {PRIVACY_LOCAL_SAMPLE}"))]
    prefix = common_prefix(local)
    if prefix and n_filled:
        hits = connection.execute(text(f"SELECT SUM(CASE WHEN SUBSTR({safe_col}, 1, :n) = :p THEN 1 ELSE 0 END) "
                                       f"FROM {safe_table}"), {"n": len(prefix), "p": prefix}).scalar() or 0
        if hits < PRIVACY_PREFIX_SHARE * n_filled:
            prefix = ""
    return int(n_distinct or 0), int(n_filled or 0), int(n_rows or 0), local, prefix


def _profile_table_cluster(tables_to_profile: list, schema: str) -> tuple:
    """
    Profiles a single cluster of tables: connects to the DB, samples data
    per column using the heuristic rules, and extracts FK relationships
    scoped to just this cluster.

    Returns (profile_results, fk_relationships) for this cluster only.
    """
    engine = get_db_engine()
    profile_results = {}
    inspector = None

    try:
        inspector = inspect(engine)

        # Pre-fetch PK and FK metadata for all tables in the cluster so that
        # Rule C can distinguish true surrogate/system keys (PK or FK endpoint)
        # from business identifier columns that happen to end in _id or _key
        # (e.g. branch_id VARCHAR(20), employee_id VARCHAR(10)).
        # Those business IDs carry real, interpretable values and MUST be sampled.
        pk_cols_by_table: dict[str, set] = {}
        fk_cols_by_table: dict[str, set] = {}
        for t in tables_to_profile:
            try:
                pk = inspector.get_pk_constraint(t, schema=schema)
                pk_cols_by_table[t] = set(pk.get("constrained_columns", []))
            except Exception:
                pk_cols_by_table[t] = set()
            try:
                fks = inspector.get_foreign_keys(t, schema=schema)
                fk_cols_by_table[t] = {
                    fk["constrained_columns"][0]
                    for fk in fks
                    if fk.get("constrained_columns")
                }
            except Exception:
                fk_cols_by_table[t] = set()

        with engine.connect() as connection:
            for table in tables_to_profile:
                profile_results[table] = {}
                try:
                    col_info = inspector.get_columns(table, schema=schema)
                except Exception:
                    continue

                table_pk_cols = pk_cols_by_table.get(table, set())
                table_fk_cols = fk_cols_by_table.get(table, set())

                for col in col_info:
                    col_name = col["name"]
                    col_type = str(col["type"]).upper()

                    # identifiers are back-quoted (06/12): quoted_name renders unquoted inside an f-string, so a table
                    # named after a reserved word (BIRD financial: `order`) failed silently and was profiled empty
                    safe_col = "`" + str(col_name).replace("`", "``") + "`"
                    safe_table = "`" + str(table).replace("`", "``") + "`"

                    # Rule A: Temporal fields — MIN/MAX range (no raw samples).
                    # The range is what makes dates interpretable without names:
                    # e.g. Max=9999-12-31 → SCD Type 2 end date; a range ending
                    # in the past → historical event date (hire/close date).
                    if any(t_word in col_type for t_word in ["DATE", "TIME", "TIMESTAMP"]):
                        try:
                            rr = connection.execute(text(
                                f"SELECT MIN({safe_col}), MAX({safe_col}), "
                                f"COUNT(DISTINCT {safe_col}), "
                                f"SUM(CASE WHEN {safe_col} IS NULL THEN 1 ELSE 0 END), COUNT(*) "
                                f"FROM {safe_table}"
                            )).fetchone()
                            if rr and rr[0] is not None:
                                profile_results[table][col_name] = [
                                    f"[Date Range: Min={rr[0]}, Max={rr[1]}, "
                                    f"Distinct={rr[2]}, Nulls={rr[3]}/{rr[4]}]"
                                ]
                            else:
                                profile_results[table][col_name] = [
                                    f"[Temporal Data Type: {col_type} - All NULL]"
                                ]
                        except Exception:
                            profile_results[table][col_name] = [
                                f"[Temporal Data Type: {col_type} - Samples Omitted]"
                            ]
                        continue

                    # Rule C: Skip surrogate/system keys.
                    # A column is treated as a surrogate/system key (and skipped) when:
                    #   1. Its name is the generic anonymised placeholder 'col_1', OR
                    #   2. Its name ends in '_key' or '_id' AND it is a declared PK or FK.
                    # Columns whose name ends in '_key'/'_id' but are NEITHER a PK nor a
                    # FK (e.g. branch_id VARCHAR, customer_id VARCHAR) carry real business
                    # values and are passed through to Rule B/D for sampling.
                    col_lower = col_name.lower()
                    is_surrogate_name = col_lower == "col_1" or \
                        col_lower.endswith("_key") or col_lower.endswith("_id")
                    is_pk_or_fk = col_name in table_pk_cols or col_name in table_fk_cols
                    if is_surrogate_name and is_pk_or_fk:
                        profile_results[table][col_name] = [
                            "[System/Surrogate Key - Samples Omitted]"
                        ]
                        continue
                    # Also skip col_1 unconditionally (anonymised schema PK placeholder).
                    if col_lower == "col_1":
                        profile_results[table][col_name] = [
                            "[System/Surrogate Key - Samples Omitted]"
                        ]
                        continue

                    try:
                        # Rule B: Numeric fields — MIN/MAX range only
                        if any(n_word in col_type for n_word in ["DECIMAL", "NUMERIC", "FLOAT", "DOUBLE"]):
                            range_query = text(
                                f"SELECT MIN({safe_col}), MAX({safe_col}) "
                                f"FROM {safe_table} WHERE {safe_col} IS NOT NULL"
                            )
                            range_res = connection.execute(range_query).fetchone()
                            if range_res and range_res[0] is not None:
                                profile_results[table][col_name] = [
                                    f"[Numeric Range: Min={range_res[0]}, Max={range_res[1]}]"
                                ]
                            else:
                                profile_results[table][col_name] = ["[Numeric Data - Empty]"]

                        # Rule D: String/Varchar — 3 distinct samples
                        else:
                            query = text(
                                f"SELECT DISTINCT {safe_col} FROM {safe_table} "
                                f"WHERE {safe_col} IS NOT NULL LIMIT 3"
                            )
                            result_samples = connection.execute(query)
                            samples = [str(row[0]) for row in result_samples]

                            # Rule E: Integer attributes (not PK/FK) — add range +
                            # cardinality. Three samples like '1, 2, 3' are identical
                            # for day_of_week / day_of_month / month / quarter; the
                            # range (1-7 vs 1-31 vs 1-12 vs 1-4) is what tells them apart.
                            is_integer = "INT" in col_type and "POINT" not in col_type
                            if is_integer and not is_pk_or_fk:
                                st = connection.execute(text(
                                    f"SELECT MIN({safe_col}), MAX({safe_col}), "
                                    f"COUNT(DISTINCT {safe_col}) "
                                    f"FROM {safe_table} WHERE {safe_col} IS NOT NULL"
                                )).fetchone()
                                if st and st[0] is not None:
                                    samples.append(
                                        f"[Integer Stats: Min={st[0]}, Max={st[1]}, "
                                        f"Distinct={st[2]}]"
                                    )
                                # privacy: an integer phone / tax id / customer number is personal data too
                                if privacy_enabled() and st and st[1] is not None and \
                                        abs(int(st[1])) >= 10 ** 6 and int(st[2]) > PRIVACY_MAX_CATEGORIES:
                                    n_distinct, n_filled, n_rows, local, prefix = _privacy_sample(
                                        connection, safe_table, safe_col)
                                    if _identifier_like_int(local):
                                        samples = privacy_mask(samples[:-1], n_distinct, local, n_filled, n_rows)
                            if privacy_enabled() and not is_integer:
                                n_distinct, n_filled, n_rows, local, prefix = _privacy_sample(
                                    connection, safe_table, safe_col)
                                samples = privacy_mask(samples, n_distinct, local, n_filled, n_rows, prefix)
                            profile_results[table][col_name] = samples

                    except Exception:
                        profile_results[table][col_name] = []

    except Exception as e:
        profile_results = {"error": str(e)}

    fk_relationships = {}
    if inspector is not None:
        fk_relationships = _extract_foreign_keys(inspector, tables_to_profile, schema)

    return profile_results, fk_relationships


def db_profiler_node(state: AgentState):
    """
    Node 3: Profiles the live database, ONE CLUSTER AT A TIME, using the
    table groupings produced by the Selector node.

    For each cluster in state["table_clusters"]:
      - Connects to the DB and samples data per column (heuristic rules A-D)
      - Extracts FK relationships scoped to that cluster

    Results from all clusters are merged back into the same flat
    profiled_data / foreign_keys structure that doc_merger expects, so
    downstream code doesn't need to know clustering happened at all.

    Falls back to treating the entire DDL as a single cluster if no
    table_clusters were provided (e.g. if Selector was skipped).
    """
    schema = get_schema_name()

    clusters = state.get("table_clusters")
    if not clusters:
        # Fallback: no Selector output, extract tables directly from DDL
        table_pattern = re.compile(
            r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?([a-zA-Z0-9_`\"\.]+)",
            re.IGNORECASE
        )
        raw_tables = table_pattern.findall(state["ddl_content"])
        tables = []
        for t in raw_tables:
            clean_name = t.replace("`", "").replace('"', "").split(".")[-1].strip()
            if clean_name and clean_name not in tables:
                tables.append(clean_name)
        clusters = [tables]  # single cluster with everything

    combined_profile_results = {}
    combined_fk_relationships = {}

    for i, cluster in enumerate(clusters, 1):
        print(f"  [db_profiler] Profiling cluster {i}/{len(clusters)}: {cluster}")
        cluster_profile, cluster_fks = _profile_table_cluster(cluster, schema)
        combined_profile_results.update(cluster_profile)
        combined_fk_relationships.update(cluster_fks)

    return {
        "profiled_data": combined_profile_results,
        "foreign_keys": combined_fk_relationships
    }