from typing import Dict, List
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from sqlalchemy import inspect
from core.database import get_db_engine


class InferredRelationship(BaseModel):
    """A single LLM-inferred (not formally declared) foreign key relationship."""
    source_table: str = Field(description="Table containing the column that likely references another table")
    source_column: str = Field(description="The column name that looks like a foreign key")
    target_table: str = Field(description="The table likely being referenced")
    target_column: str = Field(description="The column likely being referenced, usually that table's primary key")
    confidence: str = Field(description="One of: high, medium, low — how confident you are in this inference")
    reasoning: str = Field(description="One short sentence explaining why you believe this relationship exists")


class InferredRelationshipsOutput(BaseModel):
    relationships: List[InferredRelationship] = Field(
        default_factory=list,
        description="All plausible foreign key relationships inferred from table/column names and types alone"
    )


def _get_schema_skeleton(tables: List[str], schema: str) -> str:
    """
    Builds a lightweight text description of every table's columns and
    types — NO sample data, NO row counts. Just structure, so this stays
    a single cheap LLM call regardless of how much data is in the tables.
    """
    engine = get_db_engine()
    inspector = inspect(engine)

    lines = []
    for table in tables:
        try:
            columns = inspector.get_columns(table, schema=schema)
            pk = inspector.get_pk_constraint(table, schema=schema)
            pk_cols = pk.get("constrained_columns", [])
        except Exception:
            continue

        col_descriptions = [
            f"{c['name']} ({str(c['type'])})" + (" [PRIMARY KEY]" if c["name"] in pk_cols else "")
            for c in columns
        ]
        lines.append(f"Table '{table}':\n  " + "\n  ".join(col_descriptions))

    return "\n\n".join(lines)


def infer_foreign_keys_with_llm(tables: List[str], schema: str) -> List[InferredRelationship]:
    """
    Uses a single LLM call to infer plausible foreign key relationships
    based ONLY on table/column names and data types — no sample data.

    This is a FALLBACK used only when the database has no formally
    declared FOREIGN KEY constraints (e.g. some data warehouse schemas
    document relationships via comments instead of enforced constraints).
    The LLM looks for patterns like a column in one table matching the
    primary key name/type of another table (e.g. fact_transaction.account_key
    -> dim_account.account_key), but can also catch near-matches that a
    strict name-equality check would miss (e.g. customer_id vs cust_key).

    Relationships returned here are INFERRED, not verified — they should
    always be tagged as such wherever they're surfaced (e.g. in the
    Table Relationships markdown section), never presented as if they
    were confirmed database constraints.

    A defensive filter at the end discards any relationship that references
    a table not actually present in the schema, since the LLM can sometimes
    hallucinate plausible-but-nonexistent tables (e.g. inventing generic
    'orders'/'customers' tables for an anonymized schema whose real tables
    are named 'table_1'/'table_2').
    """
    skeleton = _get_schema_skeleton(tables, schema)

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    structured_llm = llm.with_structured_output(InferredRelationshipsOutput)

    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are a database schema analyst. You will be given a list of
        tables with their column names and data types, but NO sample data and NO
        formally declared foreign key constraints (this schema documents relationships
        only through naming conventions or comments, not enforced FK constraints).

        Your job: infer which columns are LIKELY foreign keys referencing another
        table's primary key, based purely on naming patterns and types. Common patterns:
        - A column named '<entity>_key' or '<entity>_id' in one table matching the
          primary key column name of another table (e.g. 'account_key' in a fact table
          matching the primary key 'account_key' of a 'dim_account' table).
        - Near-matches with slightly different naming (e.g. 'customer_id' vs a primary
          key named 'cust_key' on a clearly customer-related table) — use the TABLE NAME
          and semantic context to judge these, not just exact string matching.
        - Matching data types (a VARCHAR foreign key should reference a VARCHAR primary
          key, an INT one should reference an INT primary key).

        CRITICAL: Only infer relationships between tables that ACTUALLY APPEAR in the
        schema skeleton provided below. Never invent or assume the existence of tables
        that are not explicitly listed. If the table names are generic or anonymized
        (e.g. 'table_1', 'table_2') and you cannot find meaningful relationships among
        the ACTUAL listed tables, return an empty list rather than guessing typical
        schemas.

        Only report relationships you are reasonably confident about. Mark uncertain ones
        as confidence='low' rather than omitting them — downstream clustering will use
        even low-confidence links, but documentation will flag them as inferred."""),
        ("human", "Here is the schema skeleton (table names, columns, types, primary keys):\n\n{skeleton}")
    ])

    chain = prompt | structured_llm
    result: InferredRelationshipsOutput = chain.invoke({"skeleton": skeleton})

    # Defensive filter: discard any inferred relationship that references a
    # table not actually present in the schema. The LLM can hallucinate
    # plausible-but-nonexistent tables (e.g. inventing 'orders'/'customers'
    # for an anonymized schema), so we keep only relationships where BOTH
    # endpoints are real tables.
    valid_table_set = set(tables)
    filtered = [
        rel for rel in result.relationships
        if rel.source_table in valid_table_set and rel.target_table in valid_table_set
    ]

    discarded = len(result.relationships) - len(filtered)
    if discarded > 0:
        print(f"  [fk_inference] Discarded {discarded} hallucinated relationship(s) "
              f"referencing non-existent tables.")

    return filtered


def build_adjacency_from_inferred(
    tables: List[str],
    inferred: List[InferredRelationship]
) -> Dict[str, List[str]]:
    """
    Converts a flat list of InferredRelationship objects into the same
    {table: [connected_tables]} adjacency format used by the declared-FK
    path, so the rest of the Selector's clustering logic doesn't need to
    know whether relationships came from real constraints or LLM inference.
    """
    adjacency: Dict[str, List[str]] = {t: [] for t in tables}

    for rel in inferred:
        src, tgt = rel.source_table, rel.target_table
        if src in adjacency and tgt in adjacency:
            if tgt not in adjacency[src]:
                adjacency[src].append(tgt)
            if src not in adjacency[tgt]:
                adjacency[tgt].append(src)

    return adjacency