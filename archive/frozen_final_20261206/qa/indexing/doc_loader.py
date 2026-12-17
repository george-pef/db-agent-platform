import json
import os
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class ColumnDoc:
    """A single documented column, loaded from the project-1 JSON artifact."""
    table_name: str
    column_name: str
    business_name: str
    data_type: str
    business_description: str
    sample_values: List[str] = field(default_factory=list)
    needs_human_feedback: bool = False


@dataclass
class RelationshipDoc:
    """A single documented relationship between two columns/tables."""
    source_table: str
    source_column: str
    target_table: str
    target_column: str
    relationship_label: str
    relationship_source: str  # "database_fk" | "human_feedback" | "inferred"


@dataclass
class LoadedDocumentation:
    """
    The full documentation artifact produced by project 1, parsed into
    convenient Python objects. This is the single entry point the Q&A
    system uses to consume the semantic layer — it never re-parses the
    raw database schema or re-infers meanings.
    """
    columns: List[ColumnDoc] = field(default_factory=list)
    relationships: List[RelationshipDoc] = field(default_factory=list)
    tables: List[str] = field(default_factory=list)
    # table -> business entity named by project 1 (used by qa/agents/aliasing.py, 06/12)
    table_entities: dict = field(default_factory=dict)

    def columns_for_table(self, table_name: str) -> List[ColumnDoc]:
        return [c for c in self.columns if c.table_name == table_name]


def load_documentation(json_path: str) -> LoadedDocumentation:
    """
    Loads and parses a project-1 documentation JSON artifact (produced by
    doc_merger's model_dump_json export) into a LoadedDocumentation object.

    This is the 'contract boundary' between the two projects: project 1
    writes generated_docs/<schema>_documentation.json, project 2 reads it
    here. If the documentation is regenerated (schema changed, feedback
    added), project 2 simply re-loads the updated artifact — it trusts the
    semantic layer rather than re-deriving it.
    """
    if not os.path.exists(json_path):
        raise FileNotFoundError(
            f"Documentation artifact not found: {json_path}. "
            f"Run project 1 (main.py) first to generate it."
        )

    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    columns: List[ColumnDoc] = []
    tables: List[str] = []
    table_entities: dict = {}

    for table in data.get("tables", []):
        table_name = table["table_name"]
        tables.append(table_name)
        table_entities[table_name] = table.get("inferred_business_entity", "") or ""
        for col in table.get("columns", []):
            columns.append(ColumnDoc(
                table_name=table_name,
                column_name=col["column_name"],
                business_name=col.get("inferred_business_name", ""),
                data_type=col.get("data_type", ""),
                business_description=col.get("business_description", ""),
                sample_values=col.get("sample_values", []) or [],
                needs_human_feedback=col.get("needs_human_feedback", False),
            ))

    relationships: List[RelationshipDoc] = []
    for rel in data.get("relationships", []):
        relationships.append(RelationshipDoc(
            source_table=rel["source_table"],
            source_column=rel["source_column"],
            target_table=rel["target_table"],
            target_column=rel["target_column"],
            relationship_label=rel.get("relationship_label", ""),
            relationship_source=rel.get("relationship_source", "database_fk"),
        ))

    return LoadedDocumentation(
        columns=columns,
        relationships=relationships,
        tables=tables,
        table_entities=table_entities,
    )