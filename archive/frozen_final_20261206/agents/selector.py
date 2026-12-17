import re
from typing import List, Dict
from sqlalchemy import inspect
from graph.state import AgentState
from core.database import get_db_engine, get_schema_name
from agents.fk_inference import infer_foreign_keys_with_llm, build_adjacency_from_inferred


def _extract_table_names_from_ddl(ddl_content: str) -> List[str]:
    """
    Extracts all table names from the raw DDL text using regex,
    without touching the live database.
    """
    table_pattern = re.compile(
        r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?([a-zA-Z0-9_`\"\.]+)",
        re.IGNORECASE
    )
    raw_tables = table_pattern.findall(ddl_content)

    tables = []
    for t in raw_tables:
        clean_name = t.replace("`", "").replace('"', "").split(".")[-1].strip()
        if clean_name and clean_name not in tables:
            tables.append(clean_name)
    return tables


def _get_declared_fk_map(tables: List[str], schema: str) -> Dict[str, List[str]]:
    """
    Performs a CHEAP foreign-key-only lookup using formally declared
    FOREIGN KEY constraints in the database (no column sampling, no data
    queries).

    Returns an adjacency map: {table_name: [list of connected table names]}.
    May be EMPTY if the schema doesn't use declared FK constraints (common
    in some data warehouse designs that document relationships only via
    comments) — in that case the Selector falls back to LLM-based
    inference (see agents/fk_inference.py).
    """
    engine = get_db_engine()
    adjacency: Dict[str, List[str]] = {t: [] for t in tables}

    try:
        inspector = inspect(engine)
        for table in tables:
            try:
                fks = inspector.get_foreign_keys(table, schema=schema)
            except Exception:
                continue

            for fk in fks:
                referred_table = fk.get("referred_table")
                if referred_table and referred_table in adjacency:
                    if referred_table not in adjacency[table]:
                        adjacency[table].append(referred_table)
                    if table not in adjacency[referred_table]:
                        adjacency[referred_table].append(table)
    except Exception as e:
        print(f"  [selector] WARNING: Declared FK lookup raised an error: {e}")

    return adjacency


def _get_lightweight_fk_map(tables: List[str], schema: str) -> tuple:
    """
    Builds the adjacency map used for clustering, trying strategies in
    order of reliability:

      1. Declared FOREIGN KEY constraints (ground truth, no LLM needed).
      2. LLM-based inference (agents/fk_inference.py) if #1 finds NOTHING —
         a single cheap LLM call over table/column names and types (no
         sample data) to infer plausible relationships when the schema
         only documents them via comments/naming conventions.
      3. Fully-connected fallback (last resort if the live DB connection
         itself fails) — groups everything into one safe single cluster.

    Returns (adjacency, inferred_relationships) — the second element is
    non-empty only if LLM inference (#2) was used, so downstream code can
    later surface these as explicitly "inferred" relationships rather than
    confirmed database constraints.
    """
    adjacency = _get_declared_fk_map(tables, schema)
    total_declared_edges = sum(len(v) for v in adjacency.values())
    inferred_relationships = []

    if total_declared_edges == 0:
        print("  [selector] No declared FK constraints found. "
              "Falling back to LLM-based relationship inference...")
        inferred_relationships = infer_foreign_keys_with_llm(tables, schema)
        print(f"  [selector] LLM inferred {len(inferred_relationships)} relationship(s):")
        for rel in inferred_relationships:
            print(f"    {rel.source_table}.{rel.source_column} -> "
                  f"{rel.target_table}.{rel.target_column} "
                  f"(confidence={rel.confidence}: {rel.reasoning})")

        adjacency = build_adjacency_from_inferred(tables, inferred_relationships)
        total_inferred_edges = sum(len(v) for v in adjacency.values())

        if total_inferred_edges == 0:
            print("  [selector] WARNING: LLM inference found no relationships either. "
                  "Falling back to a SINGLE cluster containing all tables.")
            for t in tables:
                adjacency[t] = [other for other in tables if other != t]

    return adjacency, inferred_relationships


def _cluster_by_connectivity(tables: List[str], adjacency: Dict[str, List[str]]) -> List[List[str]]:
    """
    Groups tables into clusters using connected-components (BFS) on the
    FK adjacency graph (whether from declared constraints or LLM inference).
    """
    visited = set()
    clusters: List[List[str]] = []

    for table in tables:
        if table in visited:
            continue

        cluster = []
        queue = [table]
        while queue:
            current = queue.pop(0)
            if current in visited:
                continue
            visited.add(current)
            cluster.append(current)
            for neighbor in adjacency.get(current, []):
                if neighbor not in visited:
                    queue.append(neighbor)

        clusters.append(cluster)

    return clusters


def selector_node(state: AgentState):
    """
    Selector Node (MAC-SQL-inspired pattern, adapted for full-schema mode):

    Groups tables into FK-connected clusters before profiling, trying:
      1. Declared FOREIGN KEY constraints (ground truth)
      2. LLM-based inference as a fallback (agents/fk_inference.py) — a
         single cheap call over table/column names and types, used when
         the schema documents relationships only via comments/naming
         conventions instead of enforced constraints
      3. A single all-tables cluster as a last resort if the DB connection
         itself is unavailable

    Also returns `inferred_relationships` (empty if declared FKs were
    found) so the doc_merger can later surface these explicitly as
    LLM-inferred relationships, distinct from confirmed database
    constraints, in the final documentation.
    """
    tables = _extract_table_names_from_ddl(state["ddl_content"])
    schema = get_schema_name()

    print(f"  [selector] Found {len(tables)} table(s) in DDL: {tables}")

    adjacency, inferred_relationships = _get_lightweight_fk_map(tables, schema)
    clusters = _cluster_by_connectivity(tables, adjacency)

    print(f"  [selector] Grouped into {len(clusters)} cluster(s):")
    for i, cluster in enumerate(clusters, 1):
        print(f"    Cluster {i}: {cluster}")

    return {
        "table_clusters": clusters,
        "inferred_relationships": [r.model_dump() for r in inferred_relationships]
    }