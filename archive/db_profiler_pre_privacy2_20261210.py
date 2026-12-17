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


# ---------------------------------------------------------------- privacy mode (25/11)
# P1_PRIVACY=mask: values that can identify a person (names, e-mails, IBANs, phones, tax ids: many distinct values or
# a personal-data shape) are never sent to the language model; only their shape and number of distinct values are.
# Low-cardinality codes (ATM, Married, Gold) are business vocabulary and are kept: they are the main evidence of
# what an anonymised column means. Feedback of the work supervisor: client data must not leave the premises.
PRIVACY_MAX_CATEGORIES = 30
_PII = re.compile(r"@|^\+?[\d\s\-()]{7,}$|^[A-Z]{2}\d{2}[A-Z0-9]{10,}$|^\d{9,}$", re.I)


def privacy_enabled() -> bool:
    return os.environ.get("P1_PRIVACY", "").lower() in ("1", "mask", "on", "true")


def shape(value: str, limit: int = 30) -> str:
    """'Γιώργος Παπ.' -> 'Aaaaaaa Aaa.'; 'GR1601101250000000012300695' -> 'AA9999…'; keeps punctuation and spaces."""
    out = "".join("9" if ch.isdigit() else ("A" if ch.isupper() else "a") if ch.isalpha() else ch for ch in str(value))
    return out[:limit] + ("…" if len(out) > limit else "")


def privacy_mask(samples: list, distinct: int) -> list:
    """Masked samples for a text column, or the samples unchanged when they are business codes."""
    real = [s for s in samples if not str(s).startswith("[")]
    if distinct <= PRIVACY_MAX_CATEGORIES and not any(_PII.search(str(s)) for s in real):
        return samples
    return [shape(s) for s in real] + [f"[Masked for privacy: {distinct} distinct values; only the shape is shown]"]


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
                            if privacy_enabled() and not is_integer:
                                n_distinct = connection.execute(text(
                                    f"SELECT COUNT(DISTINCT {safe_col}) FROM {safe_table}")).scalar() or 0
                                samples = privacy_mask(samples, int(n_distinct))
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